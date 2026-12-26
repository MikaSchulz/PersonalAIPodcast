"""Example episodes: from the link to the feed, from words to passages, and into a private folder."""

import hashlib
import io
import json
import subprocess
import sys
from pathlib import Path
from types import SimpleNamespace
from unittest.mock import MagicMock
from urllib.parse import parse_qs, urlsplit

import pytest
import yaml

from podcast import optout, web
from references import library, lookup, speech
from references.progress import Progress
from references.transcript import (
    Passage,
    Turn,
    Word,
    guess_names,
    join_voices,
    measure,
    passages,
    readable,
    rename,
)

ID = "0123456789abcdefABCDEF"
LINK = f"https://open.spotify.com/intl-de/episode/{ID}?si=abc"
FEED = "https://feeds.example.org/show"
ITEM = (
    "<item><title>{title}</title><pubDate>Fri, 25 Dec 2026 19:00:00 GMT</pubDate>"
    '<itunes:keywords>lage</itunes:keywords><enclosure url="https://cdn.example.org/{file}" type="{kind}"/></item>'
)


def feed(*titles, kind="audio/mpeg"):
    items = "".join(ITEM.format(title=title, file=f"{n}.mp3", kind=kind) for n, title in enumerate(titles))
    return (
        '<rss version="2.0" xmlns:itunes="http://www.itunes.com/dtds/podcast-1.0.dtd"><channel>'
        "<title>Der Probecast</title>"
        "<link>https://show.example.org/</link><language>de</language><itunes:author>Haus</itunes:author>"
        f"{items}</channel></rss>"
    ).encode()


def hit(**changes):
    return {
        "trackName": "Folge 1: Über Öl",
        "collectionName": "Der Probecast",
        "collectionId": 7,
        "feedUrl": FEED,
        "genres": [{"name": "News"}, {"name": "Podcasts"}],
    } | changes


class Net:
    """Stands in for Spotify, Apple and the feeds."""

    def __init__(self, hits=(), title="Folge 1: Über Öl", feeds=None, shows=()):
        self.hits, self.title, self.shows = list(hits), title, list(shows)
        self.feeds = feeds or {FEED: feed("Folge 1: Über Öl", "Folge 2")}
        self.asked = []

    def __call__(self, url):
        self.asked.append(url)
        parts, query = urlsplit(url), parse_qs(urlsplit(url).query)
        if parts.hostname == "open.spotify.com":
            assert parts.path == "/oembed"
            return web.Response(url, 200, {}, json.dumps({"title": self.title}).encode())
        if parts.hostname == "itunes.apple.com":
            if parts.path == "/lookup" or query["entity"] == ["podcast"]:
                return web.Response(url, 200, {}, json.dumps({"results": self.shows}).encode())
            return web.Response(url, 200, {}, json.dumps({"results": self.hits}).encode())
        return web.Response(url, 200, {}, self.feeds[url])


def test_finds_the_episode_in_the_public_feed():
    net = Net([hit(), hit(trackName="Something else", collectionId=8, feedUrl="https://other.example.org")])
    found = lookup.find(LINK, fetch=net)
    assert (found.show, found.title, found.published) == ("Der Probecast", "Folge 1: Über Öl", "2026-12-25")
    assert (found.publisher, found.language, found.genres, found.keywords) == ("Haus", "de", ["News"], ["lage"])
    assert found.audio == "https://cdn.example.org/0.mp3"


def test_titles_match_despite_small_differences():
    assert lookup.find(LINK, fetch=Net([hit(trackName="FOLGE 1 – Über Öl ")])).show == "Der Probecast"


def test_asks_for_the_show_if_several_fit():
    other = hit(collectionName="Andere", collectionId=8, feedUrl="https://other.example.org")
    with pytest.raises(lookup.LookupFailed, match='"Andere", "Der Probecast"'):
        lookup.find(LINK, fetch=Net([hit(), other]))


def test_the_name_of_the_show_leads_to_the_feed():
    show = hit()
    del show["trackName"]
    assert lookup.find(LINK, show="der probecast", fetch=Net(shows=[show])).title == "Folge 1: Über Öl"


def test_looks_up_the_feed_if_the_search_leaves_it_out():
    assert lookup.find(LINK, fetch=Net([hit(feedUrl=None)], shows=[hit()])).feed == FEED


def test_a_show_without_a_feed_is_not_silently_passed_over():
    exclusive = hit(collectionName="Exklusiv", collectionId=8, feedUrl=None)
    with pytest.raises(lookup.LookupFailed, match="several shows.*Exklusiv"):
        lookup.find(LINK, fetch=Net([hit(), exclusive]))
    with pytest.raises(lookup.LookupFailed, match="no public feed"):
        lookup.find(LINK, fetch=Net([exclusive]))


def test_one_hit_proves_nothing_if_the_list_is_cut_off():
    many = [hit(), *(hit(trackName=f"Folge {n}", collectionId=n) for n in range(100, 299))]
    with pytest.raises(lookup.LookupFailed, match="--show"):
        lookup.find(LINK, fetch=Net(many))


@pytest.mark.parametrize("other", ["Folge 12", "Folge 1,2 Extra", None, "", "C"])
def test_different_titles_stay_different(other):
    assert lookup._same(other) not in (lookup._same("Folge 1.2"), lookup._same("C++"))


def test_the_date_is_the_day_where_the_show_is_made():
    late = feed("Folge 1: Über Öl").replace(b"19:00:00 GMT", b"00:05:00 +0100")
    assert lookup.find(LINK, fetch=Net([hit()], feeds={FEED: late})).published == "2026-12-25"


@pytest.mark.parametrize(
    "net, message",
    [
        (Net(), "only on Spotify"),
        (Net([hit()], feeds={FEED: feed("Folge 2")}), "is not in"),
        (Net([hit()], feeds={FEED: feed("Folge 1: Über Öl", "Folge 1: Über Öl")}), "more than once"),
        (Net([hit()], feeds={FEED: feed("Folge 1: Über Öl", kind="video/mp4")}), "no audio"),
        (Net([hit()], title=""), "no title"),
    ],
)
def test_does_not_guess(net, message):
    with pytest.raises(lookup.LookupFailed, match=message):
        lookup.find(LINK, fetch=net)


@pytest.mark.parametrize(
    "link",
    [
        f"https://open.spotify.com/show/{ID}",
        f"https://open.spotify.com/track/{ID}",
        f"https://evil.example.org/episode/{ID}",
        "spotify:track:x",
    ],
)
def test_accepts_only_links_to_an_episode(link):
    with pytest.raises(lookup.LookupFailed):
        lookup.spotify_id(link)


def test_accepts_the_other_form_of_the_link():
    assert lookup.spotify_id(f"spotify:episode:{ID}") == ID == lookup.spotify_id(LINK)


def words(text, start=0.0, each=0.4):
    return [Word(word, start + n * each, start + (n + 1) * each) for n, word in enumerate(text.split())]


def test_passages_follow_the_speakers():
    spoken = passages(words("Guten Abend zusammen. Ja, genau so."), [Turn(0, 1.2, 5), Turn(1.2, 9, 2)])
    assert [(p.speaker, p.text) for p in spoken] == [(1, "Guten Abend zusammen."), (2, "Ja, genau so.")]


def test_a_sentence_is_not_torn_apart_by_an_inexact_change():
    # The change is recognised one word too early
    spoken = passages(words("Das ist heute unser Thema. Und zwar dieses."), [Turn(0, 1.6, 0), Turn(1.6, 9, 1)])
    assert [p.text for p in spoken] == ["Das ist heute unser Thema.", "Und zwar dieses."]


def test_a_real_change_within_a_sentence_stays():
    spoken = passages(words("ich dachte eigentlich nein das stimmt nicht"), [Turn(0, 1.2, 0), Turn(1.2, 9, 1)])
    assert len(spoken) == 2


def test_words_between_two_turns_go_to_the_nearer_one():
    spoken = passages([Word("Hallo", 5.0, 5.2)], [Turn(0, 1, 0), Turn(5.5, 9, 1), Turn(20, 30, 2)])
    assert len(spoken) == 1
    assert passages(words("Hallo du"), [])[0].speaker == 1


def test_measures():
    spoken = [
        Passage(1, 11, 1, "Am 23. Dezember war es ruhig. Dr. Meier kam."),
        Passage(14, 24, 1, "Dann ging es weiter."),
        Passage(24.5, 25.5, 2, "Ja, genau."),
        Passage(26, 36, 1, "Und so endet der Tag."),
    ]
    found = measure(spoken, 40)
    assert found["handovers"] == 0  # "Ja, genau." does not interrupt speaker 1
    assert found["interjections"] == 1
    assert found["first_word_at"] == 1
    assert found["seconds_per_turn"]["longest"] == 35
    assert found["words_per_turn"]["longest"] == 18
    assert found["pause_at_handover"] is None
    assert found["words_per_sentence"] == {"typical": 4, "average": 4, "shortest": 2, "longest": 6}
    assert found["words"] == 20
    assert found["words_per_minute"] == round(20 / 31 * 60)
    assert sum(speaker["share_of_talk"] for speaker in found["speakers"].values()) == pytest.approx(1, abs=0.01)


def test_handovers_count_when_the_other_one_really_takes_over():
    spoken = [
        Passage(0, 1, 1, "Guten Abend."),
        Passage(1.5, 5, 2, "Guten Abend, heute geht es um Strom."),
        Passage(5.5, 9, 1, "Genau, und zwar um den Preis."),
    ]
    found = measure(spoken, 9)
    assert (found["handovers"], found["interjections"]) == (2, 0)
    assert found["words_per_turn"] == {"typical": 6, "average": 5, "shortest": 2, "longest": 7}
    assert found["pause_at_handover"]["typical"] == 0.5


def test_the_readable_version_has_times_and_speakers():
    assert "**01:05 Speaker 2:** Ja." in readable("Titel", [Passage(65.4, 66, 2, "Ja.")])


def test_pieces_become_words():
    joined = speech.join_tokens([" Gu", "ten", " Tag", "."], [0.0, 0.2, 0.5, 0.8], [0.1, 0.2, 0.2, 0.1], 10)
    assert [word.text for word in joined] == ["Guten", "Tag."]
    assert (joined[0].start, joined[1].end) == (10, pytest.approx(10.9))


def test_cuts_where_it_is_quiet():
    loudness = [1.0] * 100
    loudness[27] = loudness[52] = 0.0
    found = speech.cuts(loudness, window=30, search=8)
    assert found[:2] == [28, 53]
    assert all(after - before <= 30 for before, after in zip([0, *found], [*found, 100]))


def test_only_accepts_the_model_that_was_tested(tmp_path):
    good = speech.Model("m.onnx", "https://example.org/m.onnx", hashlib.sha256(b"model").hexdigest(), 1)

    def gives(content):
        return lambda url, target, **limits: target.write_bytes(content)

    with pytest.raises(speech.SpeechError, match="not the file we tested"):
        speech._model(good, tmp_path, gives(b"other"))
    assert list(tmp_path.iterdir()) == []
    assert speech._model(good, tmp_path, gives(b"model")).read_bytes() == b"model"
    assert speech._model(good, tmp_path, gives(b"other")).read_bytes() == b"model"  # not loaded again


class Rules:
    def __init__(self, status=optout.ALLOWED):
        self.status = status

    def check(self, url):
        return optout.Result(self.status, url, "robots.txt")

    check_site = check


@pytest.fixture
def config(tmp_path):
    return {
        "episode": {},
        "references": {"examples_dir": str(tmp_path / "ex"), "models_dir": str(tmp_path / "m"), "country": "DE"},
    }


def run(config, source=LINK, rules=None, **changes):
    used = []

    def download(url, target, **limits):
        used.append(target)
        target.write_bytes(b"audio")

    def transcribe(audio, models, speakers):
        assert audio.read_bytes() == b"audio"
        return words("Guten Abend zusammen. Ja, genau so."), [Turn(0, 1.2, 0), Turn(1.2, 9, 1)], 3.0

    given = {
        "find": lambda link, **_: lookup.find(link, fetch=Net([hit()])),
        "download": download,
        "transcribe": transcribe,
        "voices": lambda audio, models, spoken: {1: [1.0, 0.0], 2: [0.0, 1.0]},
        "checker": rules or Rules(),
    } | changes
    return library.run(source, config, **given), used


def test_saves_everything_and_deletes_the_audio(config, tmp_path):
    code, used = run(config)
    assert code == 0
    assert not used[0].exists()
    (folder,) = (tmp_path / "ex").iterdir()
    assert folder.name.startswith("2026-12-25-der-probecast")
    assert {file.name for file in folder.iterdir()} == {
        "about.yaml", "transcript.json", "transcript.md", "measures.json",
    }  # fmt: skip
    about = yaml.safe_load((folder / "about.yaml").read_text(encoding="utf-8"))
    assert about["what_i_like"] == ""
    assert (about["show"], about["genres"], about["ai_may_read_transcript"]) == ("Der Probecast", ["News"], True)
    first = json.loads((folder / "transcript.json").read_text(encoding="utf-8"))["passages"][0]
    assert first == {"start": 0.0, "end": 1.2, "speaker": 1, "text": "Guten Abend zusammen."}


def test_does_not_transcribe_an_episode_twice(config, capsys):
    run(config)
    code, used = run(config)
    assert (code, used) == (0, [])
    assert "Already transcribed" in capsys.readouterr().out


@pytest.mark.parametrize("status", [optout.OPTED_OUT, optout.UNCLEAR, optout.UNREADABLE])
def test_an_ai_may_not_read_shows_that_opt_out_or_are_unclear(config, tmp_path, status):
    run(config, rules=Rules(status))
    about = yaml.safe_load(next((tmp_path / "ex").glob("*/about.yaml")).read_text(encoding="utf-8"))
    assert about["ai_may_read_transcript"] is False


@pytest.mark.parametrize(
    "reserved, header, expected",
    [
        (None, {}, True),
        (b'[{"location": "*", "tdm-reservation": 1}]', {}, False),
        (None, {"tdm-reservation": "1"}, False),
    ],
)
def test_an_opt_out_for_the_feed_counts_too(reserved, header, expected):
    def fetch(url):
        if url == FEED:
            return web.Response(url, 200, {"content-type": "application/rss+xml"} | header, feed("x"))
        if url == "https://feeds.example.org/.well-known/tdmrep.json" and reserved:
            return web.Response(url, 200, {}, reserved)
        if url == "https://show.example.org/":
            return web.Response(url, 200, {"content-type": "text/html"}, b"<html><body>")
        return web.Response(url, 404, {}, b"")

    episode = lookup.Episode("Der Probecast", "x", website="https://show.example.org/", feed=FEED)
    assert library._ai_may_read(episode, optout.OptOutCheck(fetch))[0] is expected


def test_the_check_loads_nothing_from_spotify():
    def fetch(url):
        pytest.fail(url)

    episode = lookup.Episode("Der Probecast", "x", website="https://open.spotify.com/show/x", feed=FEED)
    assert library._ai_may_read(episode, optout.OptOutCheck(fetch))[0] is False


def test_an_own_file_works_and_is_not_deleted(config, tmp_path):
    file = tmp_path / "Meine Folge.mp3"
    file.write_bytes(b"audio")
    code, used = run(config, source=str(file))
    assert (code, used, file.exists()) == (0, [], True)
    about = yaml.safe_load(next((tmp_path / "ex").glob("*/about.yaml")).read_text(encoding="utf-8"))
    assert (about["title"], about["ai_may_read_transcript"]) == ("Meine Folge", False)


def test_a_failure_is_explained_and_leaves_nothing(config, tmp_path, capsys):
    def broken(*_, **__):
        raise web.WebError("status 404")

    assert run(config, download=broken)[0] == 1
    assert "status 404" in capsys.readouterr().out
    assert not (tmp_path / "ex").exists()


def test_git_ignores_examples_and_models():
    root = Path(__file__).parent.parent
    settings = yaml.safe_load((root / "config.yaml").read_text(encoding="utf-8"))["references"]
    for name in ("examples_dir", "models_dir"):
        path = f"{settings[name]}/x/transcript.md"
        assert subprocess.run(["git", "check-ignore", "-q", path], cwd=root).returncode == 0, path


class Terminal(io.StringIO):
    def isatty(self):
        return True


def test_progress_shows_the_share_and_the_time_left():
    terminal, times = Terminal(), iter([0, 60, 120])
    with Progress("Words", terminal, clock=lambda: next(times)) as progress:
        assert [progress(done, 100) for done in (10, 40, 100)] == [0, 0, 0]
    lines = terminal.getvalue().split("\r")
    assert "10%" in lines[2] and "left" not in lines[2]
    assert "40%, about 2 min left" in lines[3]
    assert "100%" in lines[4] and "left" not in lines[4]
    assert terminal.getvalue().endswith("\n")


def test_progress_is_silent_without_a_terminal_and_without_a_total():
    file = io.StringIO()
    with Progress("Words", file) as progress:
        progress(1, 2)
    assert file.getvalue() == ""
    with Progress("Loading", Terminal()) as progress:
        assert progress(1, None) == 0


def test_the_same_name_joins_a_voice_that_was_split():
    spoken = [Passage(0, 2, 1, "Guten Abend"), Passage(2.5, 4, 3, "zusammen."), Passage(5, 6, 2, "Hallo.")]
    joined = rename(spoken, {1: "Anna", 2: "", 3: "Anna"})
    assert [(p.speaker, p.text) for p in joined] == [("Anna", "Guten Abend zusammen."), ("Speaker 2", "Hallo.")]
    assert rename(spoken, {1: "Anna", 3: 1}) == joined  # "3: 1" means the same
    assert rename(spoken, {1: 3, 3: 1})  # a circle does not hang


def edit(folder, before, after):
    file = folder / "about.yaml"
    text = file.read_text(encoding="utf-8")
    assert before in text
    file.write_text(text.replace(before, after), encoding="utf-8")


def test_names_from_about_reach_transcript_and_measures(config, tmp_path):
    run(config)
    (folder,) = (tmp_path / "ex").iterdir()
    recognised = (folder / "transcript.json").read_bytes()
    edit(folder, '1: "Host A"', '1: "Anna"')
    assert library.name_speakers(None, config) == 0
    assert "**00:00 Anna:** Guten Abend" in (folder / "transcript.md").read_text(encoding="utf-8")
    assert list(json.loads((folder / "measures.json").read_text(encoding="utf-8"))["speakers"]) == [
        "Anna",
        "Host B",
    ]
    edit(folder, '2: "Host B"', '2: "Anna"')
    assert library.name_speakers(str(folder), config) == 0
    assert json.loads((folder / "measures.json").read_text(encoding="utf-8"))["handovers"] == 0
    assert (folder / "transcript.json").read_bytes() == recognised


def test_an_older_example_gets_the_list_and_keeps_the_notes(config, tmp_path):
    run(config)
    (folder,) = (tmp_path / "ex").iterdir()
    file = folder / "about.yaml"
    file.write_text(file.read_text(encoding="utf-8").split("\n# Who is who")[0], encoding="utf-8")
    edit(folder, "what_i_like: ''", "what_i_like: der Einstieg")
    assert library.name_speakers(None, config) == 0
    about = yaml.safe_load(file.read_text(encoding="utf-8"))
    assert (about["what_i_like"], about["speakers"]) == ("der Einstieg", {1: "", 2: ""})


@pytest.mark.parametrize("broken", ["1: [", "- 1"])
def test_a_broken_list_is_explained_and_changes_nothing(config, tmp_path, capsys, broken):
    run(config)
    (folder,) = (tmp_path / "ex").iterdir()
    before = (folder / "transcript.md").read_bytes()
    edit(folder, '1: "Host A"', broken)
    assert library.name_speakers(None, config) == 1
    assert "cannot be read" in capsys.readouterr().out
    assert (folder / "transcript.md").read_bytes() == before


def test_names_need_an_example(config, capsys):
    assert library.name_speakers(None, config) == 1
    assert "no examples yet" in capsys.readouterr().out


def test_a_redirect_to_spotify_is_not_followed():
    def fetch(url):
        assert "spotify" not in url
        target = {"location": "https://podcasters.spotify.com/pod/show/x"}
        if url.endswith((".txt", ".json")):
            return web.Response(url, 404, {}, b"")
        return web.Response(url, 302, target, b"")

    guarded = lookup.outside_spotify(fetch)
    episode = lookup.Episode("Der Probecast", "x", website="https://anchor.fm/show", feed=FEED)
    assert library._ai_may_read(episode, optout.OptOutCheck(guarded))[0] is False


def test_the_feed_never_comes_from_spotify():
    with pytest.raises(lookup.LookupFailed, match="leads to Spotify"):
        lookup.find(LINK, fetch=Net([hit(feedUrl="https://feeds.spotify.com/x")]))


def test_the_download_gets_a_progress_bar_and_refuses_spotify(config):
    given = {}

    def download(url, target, **options):
        given.update(options)
        target.write_bytes(b"audio")

    run(config, download=download)
    assert isinstance(given["progress"], Progress)
    assert given["refuse"]("https://audio.spotify.com/x") and not given["refuse"]("https://cdn.example.org/x")


def test_both_steps_report_their_progress(monkeypatch):
    seen = []
    result = SimpleNamespace(tokens=[" Hallo"], timestamps=[0.0], durations=[0.1])
    recognizer = MagicMock()
    recognizer.create_stream.return_value.result = result
    found = speech._recognise(recognizer, [0.0] * 40, [0, 10, 40], lambda *numbers: seen.append(numbers))
    assert seen == [(10, 40), (40, 40)]
    assert len(found) == 2

    tool = MagicMock()
    monkeypatch.setitem(sys.modules, "sherpa_onnx", tool)
    speech._turns([0.0], Path("a"), Path("b"), None, seen.append)
    assert tool.OfflineSpeakerDiarization.return_value.process.call_args.kwargs == {"callback": seen.append}


def test_a_second_transcript_stands_next_to_the_first(config, tmp_path):
    run(config)
    assert run(config, again=True)[0] == 0
    assert len(list((tmp_path / "ex").iterdir())) == 2


@pytest.mark.parametrize("wrong", ['7: "X"', "1: yes", "1: 1.5", "1: 2024", '"1": "X"'])
def test_a_line_that_fits_no_speaker_is_named(config, tmp_path, capsys, wrong):
    run(config)
    (folder,) = (tmp_path / "ex").iterdir()
    edit(folder, '1: "Host A"', wrong)
    assert library.name_speakers(None, config) == 1
    assert "fits no speaker" in capsys.readouterr().out


def test_similar_voices_are_joined_step_by_step():
    voices = {1: [10.0, 0, 0], 2: [0, 3.0, 1.0], 3: [2.0, 0.3, 0], 4: [0, 0, 5.0]}
    assert join_voices(voices) == {1: 1, 3: 1, 2: 2, 4: 4}
    assert join_voices({}) == {}
    # 3 lies between 1 and 2. Once it belongs to 1, it does not pull 2 along
    assert join_voices({1: [10.0, 0], 2: [0, 10.0], 3: [1.0, 0.9]}) == {1: 1, 3: 1, 2: 2}


def test_names_follow_from_how_long_and_where_somebody_talks():
    spoken = [
        Passage(0, 100, 1, "a"),
        Passage(100, 104, 2, "b"),
        Passage(104, 200, 3, "c"),
        Passage(200, 230, 4, "d"),
        Passage(230, 300, 5, "e"),
        Passage(300, 380, 3, "f"),
        Passage(380, 384, 2, "g"),
    ]
    assert guess_names(spoken, {1: 1, 5: 1, 2: 2, 3: 3, 4: 4}) == {
        1: "Host A", 5: "Host A", 2: "Station voice", 3: "Host B", 4: "Guest 1",
    }  # fmt: skip
    assert guess_names([Passage(0, 9, 1, "a")], {}) == {1: "Host A"}
    assert guess_names([], {}) == {}


def test_a_split_voice_is_joined_without_the_owner(config, tmp_path):
    run(config, voices=lambda *_: {1: [1.0, 0.1], 2: [1.0, 0.0]})
    (folder,) = (tmp_path / "ex").iterdir()
    about = yaml.safe_load((folder / "about.yaml").read_text(encoding="utf-8"))
    assert about["speakers"] == {1: "Host A", 2: "Host A"}
    assert json.loads((folder / "measures.json").read_text(encoding="utf-8"))["handovers"] == 0
    # What was recognised stays, so that a wrong guess can be taken back
    saved = json.loads((folder / "transcript.json").read_text(encoding="utf-8"))["passages"]
    assert [passage["speaker"] for passage in saved] == [1, 2]
    assert "1.0" not in (folder / "about.yaml").read_text(encoding="utf-8")


def test_a_number_given_by_the_owner_is_not_changed(config, tmp_path):
    run(config, speakers=2, voices=lambda *_: pytest.fail("compared"))
    assert len(list((tmp_path / "ex").iterdir())) == 1


def test_only_who_is_heard_throughout_is_host_or_station_voice():
    spoken = [Passage(0, 30, 1, "a"), Passage(30, 32, 2, "b"), Passage(32, 35, 2, "c"), Passage(35, 100, 3, "d")]
    assert guess_names(spoken, {}) == {1: "Guest 1", 2: "Guest 2", 3: "Host A"}


def test_a_moment_of_speech_does_not_make_a_guest():
    spoken = [Passage(0, 50, 1, "a"), Passage(50, 50.7, 2, "b"), Passage(51, 52, 3, "c"), Passage(52, 100, 1, "d")]
    assert guess_names(spoken, {1: 1}) == {1: "Host A", 2: "Unclear 1", 3: "Unclear 2"}


def test_the_opt_out_check_of_a_real_run_is_guarded(config, monkeypatch):
    fetches = []

    def check(fetch, never_use):
        fetches.append(fetch)
        return Rules()

    monkeypatch.setattr(library, "OptOutCheck", check)
    episode = {"download": lambda url, target, **_: target.write_bytes(b""), "voices": lambda *_: {}}
    assert (
        library.run(
            LINK,
            config,
            find=lambda link, **_: lookup.find(link, fetch=Net([hit()])),
            transcribe=lambda *_: (words("Guten Abend."), [], 1.0),
            **episode,
        )
        == 0
    )
    for address in ("https://podcasters.spotify.com/x", "https://i.scdn.co/x", "https://a.spotifycdn.com/x"):
        with pytest.raises(web.WebError, match="Spotify"):
            fetches[0](address)
