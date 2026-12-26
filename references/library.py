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
from references.transcript import (
    Passage,
    clock,
    guess_names,
    join_voices,
    measure,
    passages,
    readable,
    rename,
)

logger = logging.getLogger(__name__)

MAX_AUDIO_BYTES = 1_000_000_000
MAX_AUDIO_SECONDS = 1800

ABOUT = """\
# An example of how a good podcast sounds. Stays on this computer (docs/decisions/0035).
# Write under "what_i_like" what you like or dislike, best with the minute. Everything else is filled in.
"""


SPEAKERS = """
# Who is who? Guessed from the sound of the voices, and from how long and where they are heard. You can
# correct it: the same name joins two speakers. Then run: main.py speakers
speakers:
"""


def run(
    source: str,
    config: dict,
    show: str | None = None,
    speakers: int | None = None,
    again: bool = False,
    find=lookup.find,
    download=web.download,
    transcribe=speech.transcribe,
    voices=speech.voices,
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
        if not again and (known := _known(store, link)):
            print(f"Already transcribed: {known}\nAdd --again for a second transcript. The first one stays.")
            return 0
        if transcribe is speech.transcribe:
            speech.require_packages()
        models = Path(settings["models_dir"])
        if lookup.is_link(source):
            episode = find(link, show=show, country=settings["country"])
            print(f'Found: "{episode.title}" from "{episode.show}"')
            checker = checker or OptOutCheck(lookup.outside_spotify(web.fetch), never_use=_never_use(config))
            may_read, reason = _ai_may_read(episode, checker)
            with tempfile.TemporaryDirectory() as folder:  # the audio is gone afterwards, whatever happens
                audio = Path(folder) / "audio"
                with Progress("Loading the episode") as progress:
                    limits = {"max_bytes": MAX_AUDIO_BYTES, "max_seconds": MAX_AUDIO_SECONDS}
                    limits["refuse"] = lookup.is_spotify
                    download(episode.audio, audio, progress=progress, **limits)
                words, turns, seconds = transcribe(audio, models, speakers)
                spoken = passages(words, turns)
                heard = {} if speakers else voices(audio, models, spoken)
        else:
            episode = lookup.Episode(show=show or "", title=file.stem)
            may_read, reason = False, "own file, nobody checked where it comes from"
            words, turns, seconds = transcribe(file, models, speakers)
            spoken = passages(words, turns)
            heard = {} if speakers else voices(file, models, spoken)
    except (lookup.LookupFailed, speech.SpeechError, web.WebError) as exc:
        print(exc if not isinstance(exc, web.WebError) else f"The audio could not be loaded ({exc}).")
        return 1

    names = guess_names(spoken, join_voices(heard))
    speaker_list = _speaker_list(measure(spoken, seconds), names)
    named = rename(spoken, names)
    measured = measure(named, seconds)
    about = {
        "what_i_like": "",
        **{name: value for name, value in asdict(episode).items() if value},
        "length_minutes": round(seconds / 60, 1),
        "source": link,
        "transcribed": f"{date.today():%Y-%m-%d}",
        "number_of_speakers": f"{speakers}, given with --speakers" if speakers else "recognised by the program",
        "ai_may_read_transcript": may_read,
        "ai_reason": reason,
    }
    published = datetime.fromisoformat(episode.published) if episode.published else None
    name = store.create(f"{episode.show} {episode.title}", published)
    store.save(name, "transcript", {"passages": [asdict(passage) for passage in spoken]})
    store.save_text(name, "transcript", readable(episode.title, named))
    store.save(name, "measures", measured)
    # Last, because only an episode with this file counts as finished.
    text = ABOUT + yaml.safe_dump(about, allow_unicode=True, sort_keys=False) + speaker_list
    (store.path(name) / "about.yaml").write_text(text, encoding="utf-8")
    _show(store.path(name), measured)
    if not may_read:
        print(f"  The transcript is not given to an AI, only the numbers and your notes ({reason})")
    return 0


def name_speakers(source: str | None, config: dict) -> int:
    """Applies the names in about.yaml to the transcript and the measurements, without transcribing again.

    Without `source`, this is the example whose about.yaml was changed last. transcript.json stays as
    recognised, so names can be changed as often as you like.
    """
    store = EpisodeStore(config["references"]["examples_dir"])
    files = sorted(store.root.glob("*/about.yaml"), key=lambda file: file.stat().st_mtime)
    if source:
        name = Path(source).expanduser().resolve().name
        files = [file for file in files if file.parent.name == name]
    if not files:
        print(f"There is no example {source}." if source else "There are no examples yet.")
        return 1
    file = files[-1]
    try:
        about = yaml.safe_load(file.read_text(encoding="utf-8"))
        names = about.get("speakers") or {}
        if not isinstance(names, dict):
            raise ValueError
    except (yaml.YAMLError, ValueError, AttributeError):
        print(f'{file} cannot be read. Write one line for each speaker, such as   1: "Host A"')
        return 1
    example = file.parent.name
    saved, measured = store.load(example, "transcript"), store.load(example, "measures")
    if not saved or not measured:
        print(f"The transcript in {file.parent} is not complete. Delete the folder and transcribe again.")
        return 1
    spoken = [Passage(**passage) for passage in saved["passages"]]
    numbers = {passage.speaker for passage in spoken}
    for number, given in names.items():
        fits = given is None or isinstance(given, str) or (type(given) is int and given in numbers)
        if type(number) is not int or number not in numbers or not fits:
            print(f"{file}: this line fits no speaker:   {number}: {given}\nNothing was changed.")
            return 1
    seconds = measured["length_seconds"]
    if "speakers" not in about:  # transcribed before names were possible
        with file.open("a", encoding="utf-8") as f:
            f.write(_speaker_list(measure(spoken, seconds), {}))
    named = rename(spoken, names)
    measured = measure(named, seconds)
    store.save_text(example, "transcript", readable(about.get("title", ""), named))
    store.save(example, "measures", measured)
    _show(file.parent, measured)
    return 0


def _speaker_list(measured: dict, names: dict[int, str]) -> str:
    lines = [
        f'  {number}: "{names.get(number, "")}"'
        f"  # first at {clock(values['first_at'])}, {values['share_of_talk']:.0%} of the talk time\n"
        for number, values in enumerate(measured["speakers"].values(), 1)
    ]
    return SPEAKERS + "".join(lines)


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


def _show(folder: Path, measured: dict) -> None:
    print(f"\nSaved in {folder}")
    for name, values in measured["speakers"].items():
        print(f"  {name}: {values['share_of_talk']:.0%} of the talk time, first at {clock(values['first_at'])}")
    print(f"  Speakers take turns {measured['handovers']} times, {measured['words_per_minute']} words per minute")
    if sentence := measured["words_per_sentence"]:
        print(f"  A typical sentence has {sentence['typical']} words")
    print("Who is who is a guess. Correct it in about.yaml if you like, then run: main.py speakers")
