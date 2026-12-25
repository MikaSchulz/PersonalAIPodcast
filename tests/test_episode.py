import json
import subprocess
import sys
from pathlib import Path

import pytest

import main

REPO = Path(__file__).resolve().parent.parent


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
    assert "about $0.51" in output
    assert "Stops at $1.00" in output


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
    ["private/profile.yaml", "private/order.yaml", "private/episodes/x/order.json", "order.yaml", "profile.yaml"],
)
def test_personal_files_are_ignored_by_git(path):
    settings = main.load_config(str(REPO / "config.yaml"))["episode"]
    assert settings["profile_path"].startswith("private/") and settings["episodes_dir"].startswith("private/")
    assert subprocess.run(["git", "check-ignore", "-q", path], cwd=REPO).returncode == 0


def test_examples_are_not_ignored_by_git():
    assert subprocess.run(["git", "check-ignore", "-q", "examples/order.yaml"], cwd=REPO).returncode == 1
