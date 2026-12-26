"""Transcribes one example episode and keeps it in a private folder on the owner's computer."""

import logging
import tempfile
from dataclasses import asdict
from datetime import date, datetime
from pathlib import Path

import yaml

from podcast import web
from podcast.episode_store import EpisodeStore
from podcast.optout import ALLOWED, NOT_A_WEB_PAGE, OptOutCheck
from references import lookup, speech
from references.progress import Progress
from references.transcript import measure, passages, readable

logger = logging.getLogger(__name__)

MAX_AUDIO_BYTES = 1_000_000_000
MAX_AUDIO_SECONDS = 1800

ABOUT = """\
# An example of how a good podcast sounds. Stays on this computer (docs/decisions/0035).
# Write under "what_i_like" what you like or dislike, best with the minute. Everything else is filled in.
"""


def run(
    source: str,
    config: dict,
    show: str | None = None,
    speakers: int | None = None,
    find=lookup.find,
    download=web.download,
    transcribe=speech.transcribe,
    checker: OptOutCheck | None = None,
) -> int:
    settings = config["references"]
    store = EpisodeStore(settings["examples_dir"])
    try:
        if lookup.is_link(source):
            link = f"https://open.spotify.com/episode/{lookup.spotify_id(source)}"
        else:
            file = Path(source).expanduser().resolve()
            if not file.is_file():
                print(f"There is no file {source}.")
                return 1
            link = str(file)
        if known := _known(store, link):
            print(f"Already transcribed: {known}")
            return 0
        if transcribe is speech.transcribe:
            speech.require_packages()
        models = Path(settings["models_dir"])
        if lookup.is_link(source):
            episode = find(link, show=show, country=settings["country"])
            print(f'Found: "{episode.title}" from "{episode.show}"')
            checker = checker or OptOutCheck(never_use=_never_use(config))
            may_read, reason = _ai_may_read(episode, checker)
            with tempfile.TemporaryDirectory() as folder:  # the audio is gone afterwards, whatever happens
                audio = Path(folder) / "audio"
                with Progress("Loading the episode") as progress:
                    limits = {"max_bytes": MAX_AUDIO_BYTES, "max_seconds": MAX_AUDIO_SECONDS}
                    download(episode.audio, audio, progress=progress, **limits)
                words, turns, seconds = transcribe(audio, models, speakers)
        else:
            episode = lookup.Episode(show=show or "", title=file.stem)
            may_read, reason = False, "own file, nobody checked where it comes from"
            words, turns, seconds = transcribe(file, models, speakers)
    except (lookup.LookupFailed, speech.SpeechError, web.WebError) as exc:
        print(exc if not isinstance(exc, web.WebError) else f"The audio could not be loaded ({exc}).")
        return 1

    spoken = passages(words, turns)
    measured = measure(spoken, seconds)
    about = {
        "what_i_like": "",
        **{name: value for name, value in asdict(episode).items() if value},
        "length_minutes": round(seconds / 60, 1),
        "source": link,
        "transcribed": f"{date.today():%Y-%m-%d}",
        "ai_may_read_transcript": may_read,
        "ai_reason": reason,
    }
    published = datetime.fromisoformat(episode.published) if episode.published else None
    name = store.create(f"{episode.show} {episode.title}", published)
    store.save(name, "transcript", {"passages": [asdict(passage) for passage in spoken]})
    store.save_text(name, "transcript", readable(episode.title, spoken))
    store.save(name, "measures", measured)
    # Last, because only an episode with this file counts as finished.
    text = ABOUT + yaml.safe_dump(about, allow_unicode=True, sort_keys=False)
    (store.path(name) / "about.yaml").write_text(text, encoding="utf-8")
    _show(store.path(name), measured, may_read, reason)
    return 0


def _never_use(config: dict) -> list[str]:
    rules = config["episode"]
    return [site for name in ("never_use", "state_media", "summarisers") for site in rules.get(name) or []]


def _ai_may_read(episode: lookup.Episode, checker: OptOutCheck) -> tuple[bool, str]:
    """Whether the show lets an AI use its content. If it is unclear, it does not."""
    for address in (episode.website, episode.feed):
        if not address or lookup.is_spotify(address):  # nothing but the title is loaded from Spotify
            return False, "the show names no website of its own, so its rules are unknown"
        result = checker.check(address)
        if address == episode.feed and result.detail == NOT_A_WEB_PAGE:
            continue  # a feed is none, and nothing on its site or in its header reserves it
        if result.status != ALLOWED:
            return False, f"{result.url}: {result.detail or result.status}"
    return True, "nothing found against it"


def _known(store: EpisodeStore, link: str) -> Path | None:
    for file in sorted(store.root.glob("*/about.yaml")):
        try:
            about = yaml.safe_load(file.read_text(encoding="utf-8"))
        except (yaml.YAMLError, UnicodeDecodeError):
            logger.warning("%s cannot be read, so it is skipped.", file)
            continue
        if isinstance(about, dict) and about.get("source") == link:
            return file.parent
    return None


def _show(folder: Path, measured: dict, may_read: bool, reason: str) -> None:
    print(f"\nSaved in {folder}")
    for name, values in measured["speakers"].items():
        print(f"  {name}: {values['share_of_talk']:.0%} of the talk time")
    print(f"  Speakers take turns {measured['handovers']} times, {measured['words_per_minute']} words per minute")
    if sentence := measured["words_per_sentence"]:
        print(f"  A typical sentence has {sentence['typical']} words")
    if not may_read:
        print(f"  The transcript is not given to an AI, only the numbers and your notes ({reason})")
    print("Check a few handovers in transcript.md. If the number of speakers is wrong, delete the folder and")
    print("start again with --speakers <number>.")
