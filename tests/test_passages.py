import json

import pytest

from podcast import passages, styles
from podcast.costs import LimitReached
from podcast.prompting import system_prompt
from tests.fakes import FakeClaude
from tests.test_episode import run_command

WRITTEN = {
    "material": "In Talheim wird die Brücke gesperrt.",
    "passages": ["a: Eins.", "a: Zwei.", "a: Drei."],
    "first_draft": "a: Hallo zusammen!",
    "why_not": "It greets and sums up.",
}
SORTED = {"weakest": "2", "reason": "Sounds read out."}


@pytest.fixture
def claude(monkeypatch):
    fake = FakeClaude(passages=WRITTEN, sorting=SORTED)
    monkeypatch.setattr("podcast.episode._connect", lambda store, episode_id, meter: fake)
    return fake


def test_the_model_reads_the_whole_profile_with_its_values_in_words():
    text = passages.describe(styles.load("how_to"))
    assert "<title>Practical help</title>" in text and "when to ask a professional" in text
    assert "- explanation: " in text and "lightness: 3" not in text


def test_the_weakest_passage_is_dropped_and_the_other_two_keep_their_order():
    made = passages.make("how_to", FakeClaude(passages=WRITTEN, sorting=SORTED), "model")
    assert (made["a"], made["b"], made["dropped"]) == ("a: Eins.", "a: Drei.", "a: Zwei.")
    assert made["first_draft"] == "a: Hallo zusammen!" and made["title"] == "Practical help"


def test_the_judge_sees_the_profile_and_the_three_numbered_passages():
    fake = FakeClaude(passages=WRITTEN, sorting=SORTED)
    passages.make("background", fake, "model")
    [prompt] = fake.prompts("sorting")
    assert "<title>Background to one current topic</title>" in prompt
    assert '<passage number="3">\na: Drei.\n</passage>' in prompt and "Hallo zusammen" not in prompt


def test_fewer_than_three_passages_are_refused():
    fake = FakeClaude(passages=WRITTEN | {"passages": ["a: Eins.", " "]}, sorting=SORTED)
    with pytest.raises(ValueError, match="3 passages were asked for, 1 came back"):
        passages.make("how_to", fake, "model")
    assert fake.steps() == ["passages"]


def test_what_the_human_reads_has_no_favourite_and_not_the_dropped_passage():
    made = passages.make("how_to", FakeClaude(passages=WRITTEN, sorting=SORTED), "model")
    text = passages.readable([made])
    assert (
        "### A\n\na: Eins." in text and "### B\n\na: Drei." in text and "In Talheim wird die Brücke gesperrt." in text
    )
    assert "Zwei" not in text and "Sounds read out" not in text and "Hallo" not in text


def test_the_instructions_ask_for_invented_material_and_have_no_open_fields():
    for name in ("passages", "sorting"):
        assert "{" not in system_prompt(name)
    assert "Nothing about real people, real companies or real events" in system_prompt("passages")
    assert "No jokes of your own" in system_prompt("passages")
    assert "Each is the opening of the episode" in system_prompt("passages")
    assert "a person who is only there as an example is left out" in system_prompt("passages")


def test_the_command_keeps_the_pairs_to_read_and_makes_no_episode(claude, tmp_path, monkeypatch, capsys):
    monkeypatch.chdir(tmp_path)
    assert run_command(monkeypatch, "passages", "how_to", "background") == 0
    assert claude.steps() == ["passages", "sorting"] * 2
    [trial] = (tmp_path / "private" / "profiles" / "trials").iterdir()
    kept = json.loads((trial / "passages.json").read_text(encoding="utf-8"))["passages"]
    assert [entry["profile"] for entry in kept] == ["how_to", "background"]
    assert "## Background to one current topic" in (trial / "a_or_b.md").read_text(encoding="utf-8")
    assert "two passages to choose from" in capsys.readouterr().out
    assert not (tmp_path / "private" / "episodes").exists()


def test_the_passages_are_kept_even_if_the_sorting_fails(claude, tmp_path, monkeypatch, capsys):
    monkeypatch.chdir(tmp_path)
    claude.replies["sorting"] = LimitReached("Stopped before step 'sorting'")
    assert run_command(monkeypatch, "passages", "how_to") == 1
    [trial] = (tmp_path / "private" / "profiles" / "trials").iterdir()
    kept = json.loads((trial / "written_how_to.json").read_text(encoding="utf-8"))
    assert kept["passages"] == WRITTEN["passages"] and "Stopped" in capsys.readouterr().out


def test_lines_of_speech_stand_apart_for_reading():
    made = passages.make(
        "how_to",
        FakeClaude(passages=WRITTEN | {"passages": ["a: Eins.\nb: Ja.", "a: Zwei.", "a: Drei."]}, sorting=SORTED),
        "model",
    )
    assert "a: Eins.\n\nb: Ja." in passages.readable([made])


def test_a_profile_there_is_none_of_is_refused_before_anything_is_paid(claude, tmp_path, monkeypatch, capsys):
    monkeypatch.chdir(tmp_path)
    assert run_command(monkeypatch, "passages", "how_to", "poem") == 2
    assert claude.steps() == [] and "No such profile: poem" in capsys.readouterr().out
