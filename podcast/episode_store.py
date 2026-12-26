"""Keeps the results of each step of an episode. Steps do not know where they are stored.

Where that is, a folder or a private bucket, is decided in `storage.py`.
"""

import json
import re
import unicodedata
from collections.abc import Iterator
from contextlib import contextmanager
from datetime import UTC, datetime
from pathlib import Path

from podcast import storage

RUNNING = "running.txt"


class AlreadyRunning(Exception):
    """Another run is working on this episode, so both would pay for the same steps."""


class EpisodeStore:
    def __init__(self, root: str, files: storage.Files | None = None):
        self.root = Path(root)
        self._files = files or storage.files()

    def create(self, topic: str, now: datetime | None = None) -> str:
        """Creates an empty episode and returns its ID, e.g. '2026-12-25-battery-storage'."""
        base = f"{(now or datetime.now()):%Y-%m-%d}-{_slug(topic)}"
        number = 1
        while True:
            episode_id = base if number == 1 else f"{base}-{number}"
            if self._files.claim_folder(str(self.path(episode_id))):
                return episode_id
            number += 1

    def path(self, episode_id: str) -> Path:
        return self.root / episode_id

    def address(self, episode_id: str, file_name: str = "") -> str:
        """Where a person finds the episode or one of its files."""
        return self._files.address(str(self.path(episode_id) / file_name))

    def save(self, episode_id: str, name: str, data: dict) -> None:
        """Writes a result completely or not at all, so an interrupted run leaves no half file."""
        self._write(episode_id, f"{name}.json", json.dumps(data, ensure_ascii=False, indent=2))

    def save_text(self, episode_id: str, name: str, text: str) -> None:
        """Writes a file for people to read. No step depends on it."""
        self._write(episode_id, f"{name}.md", text)

    def _write(self, episode_id: str, file_name: str, text: str) -> None:
        self._files.write(str(self.path(episode_id) / file_name), text)

    def load(self, episode_id: str, name: str) -> dict | None:
        """Returns a saved result, or None if that step has not finished yet."""
        text = self._files.read(str(self.path(episode_id) / f"{name}.json"))
        return None if text is None else json.loads(text)

    @contextmanager
    def only_run(self, episode_id: str, take_over: bool = False) -> Iterator[None]:
        """Makes sure that no second run works on the episode, on this computer or elsewhere.

        A run that was killed cannot take its mark away. `take_over` ignores the mark.
        """
        mark = str(self.path(episode_id) / RUNNING)
        if take_over:
            self._files.delete(mark)
        now = f"{datetime.now(UTC):%Y-%m-%d %H:%M} UTC"
        if not self._files.create(mark, now):
            since = self._files.read(mark) or "just now"
            raise AlreadyRunning(f"A run has been working on this episode since {since}.")
        try:
            yield
        finally:
            self._files.delete(mark)


def _slug(text: str) -> str:
    for umlaut, plain in (("ä", "ae"), ("ö", "oe"), ("ü", "ue"), ("ß", "ss")):
        text = text.lower().replace(umlaut, plain)
    ascii_text = unicodedata.normalize("NFKD", text).encode("ascii", "ignore").decode()
    return re.sub(r"[^a-z0-9]+", "-", ascii_text)[:40].strip("-") or "episode"
