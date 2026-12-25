import json
import subprocess
import sys
from pathlib import Path

import pytest

import main
from podcast import episode, research
from podcast.ai import AIError
from podcast.costs import LimitReached
from podcast.optout import OptOutCheck

REPO = Path(__file__).resolve().parent.parent


DOSSIER = {"sources": [], "claims": [], "contradictions": [], "skipped": []}
DOSSIER |= {"missing": [], "failed_feeds": [], "excluded_sites": [], "excluded_entries": {}, "failed_searches": []}


@pytest.fixture(autouse=True)
def fake_research(monkeypatch):
    """Research without AI and network. Tests can replace single steps and look at the calls."""
    calls = []
    monkeypatch.setattr(research, "search", lambda *args: calls.append("search") or {"pages": []})
    monkeypatch.setattr(research, "choose", lambda *args: calls.append("choose") or {"pages": []})
    monkeypatch.setattr(research, "read", lambda *args: calls.append("read") or DOSSIER)
    monkeypatch.setattr(research, "compare", lambda *args: calls.append("compare") or DOSSIER)
    monkeypatch.setattr(episode, "Claude", lambda meter: None)
    return calls


@pytest.fixture
def start(monkeypatch, tmp_path):
    """Runs `main.py episode order.yaml` in an empty folder with the committed settings."""

    def run(order="topic: Heat pumps", answer=None, *flags):
        (tmp_path / "order.yaml").write_text(order, encoding="utf-8")

        def reply(prompt):
            if answer is None:
                raise EOFError
            return answer

        monkeypatch.setattr("builtins.input", reply)
        monkeypatch.setattr(sys, "argv", ["main.py", "--config", str(REPO / "config.yaml"), "episode", "order.yaml"])
        sys.argv.extend(flags)
        return main.main()

    return run


def saved_orders(tmp_path):
    return [json.loads(p.read_text(encoding="utf-8")) for p in tmp_path.glob("private/episodes/*/order.json")]


def test_confirmed_order_is_shown_with_cost_and_saved(start, tmp_path, capsys):
    assert start(answer="y") == 0

    assert [order["topic"] for order in saved_orders(tmp_path)] == ["Heat pumps"]
    output = capsys.readouterr().out
    assert "about $0.49" in output
    assert "Stops at $1.00" in output


def test_everything_that_was_ordered_is_shown_before_the_question(start, tmp_path, capsys):
    (tmp_path / "private").mkdir()
    (tmp_path / "private" / "profile.yaml").write_text("about: A carpenter\ninterests: [cooking]", encoding="utf-8")
    order = """
topic: Heat pumps
format: monologue
length_minutes: 7
tone: serious
language_style: technical
prior_knowledge: a little
feeds: ["https://www.example.org/feed.xml"]
note: Include numbers.
"""
    start(order, "n")

    shown = dict(line.split(":", 1) for line in capsys.readouterr().out.splitlines() if ":" in line)
    shown = {name: value.strip() for name, value in shown.items()}
    del shown["Estimated cost"]
    assert shown == {
        "Topic": "Heat pumps",
        "Type": "single",
        "Format": "monologue",
        "Length": "7 minutes",
        "Tone": "serious",
        "Language style": "technical",
        "About you": "A carpenter",
        "Prior knowledge": "a little",
        "Interests": "cooking",
        "Own feeds": "1",
        "Note": "Include numbers.",
    }


def test_missing_profile_is_pointed_out(start, capsys):
    start(answer="n")

    assert "No profile found at private/profile.yaml" in capsys.readouterr().out


def test_options_of_the_daily_podcast_are_refused(monkeypatch, capsys):
    monkeypatch.setattr(sys, "argv", ["main.py", "--minutes", "5", "episode", "order.yaml"])

    with pytest.raises(SystemExit):
        main.main()
    assert "only apply to the daily podcast" in capsys.readouterr().err


@pytest.mark.parametrize("answer", ["", "n", None])
def test_nothing_is_started_without_a_yes(start, tmp_path, answer):
    assert start(answer=answer) == 1
    assert saved_orders(tmp_path) == []


def test_yes_flag_skips_the_question(start, tmp_path):
    assert start("topic: Heat pumps", None, "--yes") == 0
    assert len(saved_orders(tmp_path)) == 1


def test_unusable_order_is_explained(start, tmp_path, capsys):
    assert start("topic: x\nlength_minutes: 200", "y") == 2
    assert "between 3 and 30" in capsys.readouterr().out
    assert saved_orders(tmp_path) == []


def test_estimate_above_the_limit_is_refused(tmp_path, monkeypatch, capsys):
    config = main.load_config(str(REPO / "config.yaml"))
    config["episode"]["limit_usd"] = 0.40
    (tmp_path / "order.yaml").write_text("topic: x", encoding="utf-8")

    assert main.episode.run("order.yaml", config, assume_yes=True) == 2
    assert "above the limit" in capsys.readouterr().out
    assert saved_orders(tmp_path) == []


@pytest.mark.parametrize(
    "path",
    ["private/profile.yaml", "private/order.yaml", "private/episodes/x/order.json", "order.yaml", "profile.yml"],
)
def test_personal_files_are_ignored_by_git(path):
    settings = main.load_config(str(REPO / "config.yaml"))["episode"]
    assert settings["profile_path"].startswith("private/") and settings["episodes_dir"].startswith("private/")
    assert subprocess.run(["git", "check-ignore", "-q", path], cwd=REPO).returncode == 0


def test_examples_are_not_ignored_by_git():
    assert subprocess.run(["git", "check-ignore", "-q", "examples/order.yaml"], cwd=REPO).returncode == 1


def test_costs_of_an_episode_are_shown(start, tmp_path, monkeypatch, capsys):
    start(answer="y")
    [folder] = (tmp_path / "private/episodes").iterdir()
    call = {"step": "write", "model": "claude-sonnet-5-6", "status": "done", "read": 1, "written": 2, "cost_usd": 0.12}
    (folder / "usage.json").write_text(json.dumps({"calls": [call]}), encoding="utf-8")
    monkeypatch.setattr(sys, "argv", ["main.py", "--config", str(REPO / "config.yaml"), "costs", folder.name])

    assert main.main() == 0
    output = capsys.readouterr().out
    assert "$0.120" in output and "$0.486" in output


def test_costs_of_an_unknown_episode(monkeypatch, capsys):
    monkeypatch.setattr(sys, "argv", ["main.py", "--config", str(REPO / "config.yaml"), "costs", "missing"])

    assert main.main() == 2
    assert "No episode 'missing'" in capsys.readouterr().out


def run_command(monkeypatch, *arguments):
    monkeypatch.setattr(sys, "argv", ["main.py", "--config", str(REPO / "config.yaml"), *arguments])
    return main.main()


def test_dossier_is_saved_and_summed_up(start, tmp_path, capsys):
    assert start(answer="y") == 0
    [saved] = tmp_path.glob("private/episodes/*/dossier.json")
    assert json.loads(saved.read_text(encoding="utf-8")) == DOSSIER
    assert "Sources read: 0" in capsys.readouterr().out


@pytest.mark.parametrize("error", [AIError("problem"), LimitReached("problem")])
def test_interrupted_episode_goes_on_after_the_last_finished_step(
    start, tmp_path, monkeypatch, capsys, fake_research, error
):
    def fail(*args):
        raise error

    with monkeypatch.context() as broken:
        broken.setattr(research, "compare", fail)
        assert start(answer="y") == 1
    [folder] = (tmp_path / "private/episodes").iterdir()
    output = capsys.readouterr().out
    assert "problem" in output and f"continue {folder.name}" in output

    assert run_command(monkeypatch, "continue", folder.name) == 0
    assert fake_research == ["search", "choose", "read", "compare"]


def test_unknown_episode_cannot_be_continued(monkeypatch, capsys):
    assert run_command(monkeypatch, "continue", "missing") == 2
    assert "No episode 'missing'" in capsys.readouterr().out


def test_too_little_material_is_kept_and_asks_for_a_new_order(start, tmp_path, monkeypatch, capsys):
    def fail(*args):
        raise research.TooFewSources("Not enough.")

    monkeypatch.setattr(research, "compare", fail)
    assert start(answer="y") == 1
    assert list(tmp_path.glob("private/episodes/*/notes.json"))
    output = capsys.readouterr().out
    assert "Not enough." in output and "new order" in output and "continue" not in output


def test_the_sites_from_the_settings_are_left_out(start, monkeypatch):
    calls = []
    monkeypatch.setattr(research, "search", lambda *args: calls.append(args) or {"pages": []})
    start(answer="y")
    *_, check_site, known_sites = calls[0]
    assert check_site("https://www.bbc.co.uk/news").status == "opted_out"
    assert {"bbc.co.uk", "spiegel.de"} <= set(known_sites)


def test_reading_uses_the_real_opt_out_check(start, monkeypatch):
    checks = []
    monkeypatch.setattr(research, "read", lambda *args: checks.append(args[-1]) or DOSSIER)
    start(answer="y")
    assert checks[0].__func__ is OptOutCheck.check
