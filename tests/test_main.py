import sys
from pathlib import Path

import main

REPO = Path(__file__).resolve().parent.parent


def parse(monkeypatch, *argv):
    monkeypatch.setattr(sys, "argv", ["main.py", *argv])
    return main.parse_args()


def test_overrides_replace_config_values(monkeypatch):
    args = parse(monkeypatch, "--minutes", "10", "--num-topics", "5", "--categories", "politik:2, tech")
    config = {"podcast_length_minutes": 30, "num_topics": 40, "categories": {"welt": 1}, "chars_per_minute": 1000}

    main.apply_overrides(config, args)

    assert config["target_chars"] == 10_000
    assert config["num_topics"] == 5
    assert config["categories"] == {"politik": 2.0, "tech": 1.0}


def test_committed_config_has_feeds_for_every_active_category(monkeypatch):
    config = main.apply_overrides(main.load_config(str(REPO / "config.yaml")), parse(monkeypatch))

    assert config["target_chars"] > 0
    assert all(config["feeds"].get(name) for name, weight in config["categories"].items() if weight > 0)


def test_script_file_is_synthesized_and_uploaded(monkeypatch, tmp_path):
    (tmp_path / "script.txt").write_text("  Hallo Welt.\n", encoding="utf-8")
    calls = []
    monkeypatch.setattr(main.tts, "synthesize", lambda script, config, path: calls.append(("tts", script)))
    monkeypatch.setattr(main.drive_uploader, "upload_file", lambda path, config: calls.append(("upload", path)))

    exit_code = main.run_from_script_file("script.txt", {"output_dir": "out"})

    assert exit_code == 0
    assert calls[0] == ("tts", "Hallo Welt.")
    assert calls[1][0] == "upload"


def test_empty_script_fails_without_synthesizing(monkeypatch, tmp_path):
    (tmp_path / "script.txt").write_text(" \n", encoding="utf-8")
    calls = []
    monkeypatch.setattr(main.tts, "synthesize", lambda *args: calls.append(args))
    monkeypatch.setattr(main.drive_uploader, "upload_file", lambda *args: calls.append(args))

    assert main.run_from_script_file("script.txt", {"output_dir": "out"}) == 1
    assert calls == []
