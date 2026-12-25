"""Keeps the results of each step of an episode. The only module that knows where they are stored.

Files on the owner's computer for now, a private bucket later (docs/decisions/0006 and 0013).
"""

import json
import os
import re
import tempfile
import unicodedata
from datetime import datetime
from pathlib import Path


class EpisodeStore:
    def __init__(self, root: str):
        self.root = Path(root)

    def create(self, topic: str, now: datetime | None = None) -> str:
        """Creates an empty episode and returns its ID, e.g. '2026-12-25-battery-storage'."""
        base = f"{(now or datetime.now()):%Y-%m-%d}-{_slug(topic)}"
        self.root.mkdir(parents=True, exist_ok=True)
        number = 1
        while True:
            episode_id = base if number == 1 else f"{base}-{number}"
            try:
                (self.root / episode_id).mkdir()
                return episode_id
            except FileExistsError:
                number += 1

    def path(self, episode_id: str) -> Path:
        return self.root / episode_id

    def save(self, episode_id: str, name: str, data: dict) -> None:
        """Writes a result completely or not at all, so an interrupted run leaves no half file."""
        self._write(episode_id, f"{name}.json", json.dumps(data, ensure_ascii=False, indent=2))

    def save_text(self, episode_id: str, name: str, text: str) -> None:
        """Writes a file for people to read. No step depends on it."""
        self._write(episode_id, f"{name}.md", text)

    def _write(self, episode_id: str, file_name: str, text: str) -> None:
        folder = self.path(episode_id)
        handle, temporary = tempfile.mkstemp(dir=folder, suffix=".tmp")
        try:
            with os.fdopen(handle, "w", encoding="utf-8") as f:
                f.write(text)
            os.replace(temporary, folder / file_name)
        except BaseException:
            os.unlink(temporary)
            raise

    def load(self, episode_id: str, name: str) -> dict | None:
        """Returns a saved result, or None if that step has not finished yet."""
        try:
            return json.loads((self.path(episode_id) / f"{name}.json").read_text(encoding="utf-8"))
        except FileNotFoundError:
            return None


def _slug(text: str) -> str:
    for umlaut, plain in (("ä", "ae"), ("ö", "oe"), ("ü", "ue"), ("ß", "ss")):
        text = text.lower().replace(umlaut, plain)
    ascii_text = unicodedata.normalize("NFKD", text).encode("ascii", "ignore").decode()
    return re.sub(r"[^a-z0-9]+", "-", ascii_text)[:40].strip("-") or "episode"
