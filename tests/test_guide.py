"""The folder and the database must give the same writing guide. All texts here are made up."""

import pytest
import yaml

from podcast import google_cloud, guide
from podcast.guide import GuideError

STEP = {"von": 1, "bis": 10, "text": "Ruhig."}
FILES = {
    "fassungen/1.yaml": {
        "nummer": 1, "stand": "abgelöst", "bausteine": {"ton": 1, "bau": 1}, "eigenschaften": {"tempo": 1},
    },
    "fassungen/2.yaml": {"nummer": 2, "stand": "gilt", "basis": 1, "ersetzt": {"ton": 2, "tempo": 2}},
    "fassungen/3.yaml": {"nummer": 3, "stand": "Kandidat", "basis": 2, "ersetzt": {"bau": 2}},
    "eigenschaften/tempo/2.yaml": {
        "name": "Tempo", "typ": "skala", "eins": "langsam", "zehn": "schnell", "anmerkung": "privat",
        "stufen": [STEP | {"stand": "im Einsatz"}, {"von": 11, "bis": 12, "text": "Nie.", "stand": "Entwurf"}],
    },
}  # fmt: skip
SCALE = {"nummer": 2, "name": "Tempo", "typ": "skala", "eins": "langsam", "zehn": "schnell", "stufen": [STEP]}
WANTED = {"version": 2, "parts": {"ton": "Neu.", "bau": "Bau."}, "scales": {"tempo": SCALE}}


@pytest.fixture
def folder(tmp_path):
    root = tmp_path / guide.FOLDER
    texts = {"bausteine/ton/1.txt": "Alt.\n", "bausteine/ton/2.txt": "Neu.\n", "bausteine/bau/1.txt": "Bau.\n"}
    for name, content in (FILES | texts).items():
        (root / name).parent.mkdir(parents=True, exist_ok=True)
        text = content if isinstance(content, str) else yaml.safe_dump(content, allow_unicode=True)
        (root / name).write_text(text, encoding="utf-8")
    return root


@pytest.fixture
def database(monkeypatch):
    entries = {
        "aktuell": {"fassung": 2},
        "fassung-2": {
            "fassung": 2,
            "bausteine": {"ton": {"nummer": 2, "text": "Neu."}, "bau": {"nummer": 1, "text": "Bau."}},
            "eigenschaften": {"tempo": SCALE},
        },
    }
    monkeypatch.setenv("PODCAST_STORAGE", "gs://b")
    monkeypatch.setattr(google_cloud, "document", lambda collection, name: entries.get(name))
    return entries


def test_the_version_in_force_is_read_from_the_folder(folder):
    assert guide.exists()
    assert guide.load() == WANTED


def test_the_database_gives_the_same(database):
    assert guide.exists()
    assert guide.load() == WANTED


def test_a_guide_that_is_incomplete_is_refused(folder, database, monkeypatch):
    del database["fassung-2"]
    with pytest.raises(GuideError, match="Version 2"):
        guide.load()
    database.clear()
    assert not guide.exists()
    monkeypatch.delenv("PODCAST_STORAGE")
    (folder / "bausteine/ton/2.txt").unlink()
    with pytest.raises(GuideError, match="2.txt"):
        guide.load()
    (folder / "fassungen/2.yaml").unlink()
    with pytest.raises(GuideError, match="exactly one"):
        guide.load()
