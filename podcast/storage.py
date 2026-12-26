"""Where the private files are: a folder on this computer or a private bucket. Nobody else knows which one it is.

The variable PODCAST_STORAGE decides, for example `gs://my-bucket`. Without it, the files are in the folder
the program was started in. File names are the same in both places: docs/decisions/0022 and 0036.
"""

import os
import tempfile
from functools import cache
from pathlib import Path
from typing import Protocol

PLACE = "PODCAST_STORAGE"
BUCKET = "gs://"


class StorageError(Exception):
    """The place for the files cannot be used."""


class Files(Protocol):
    def read(self, name: str) -> str | None:
        """The text of a file, or None if there is no such file."""

    def write(self, name: str, text: str) -> None:
        """Writes a file completely or not at all, so an interrupted run leaves no half file."""

    def create(self, name: str, text: str) -> bool:
        """Writes a new file. Returns False and changes nothing if it exists. Only one of two runs can win."""

    def delete(self, name: str) -> None:
        """Removes a file. It is fine if it is gone already."""

    def claim_folder(self, name: str) -> bool:
        """Makes a new folder. Returns False if it exists. Only one of two runs can win."""

    def names(self, folder: str) -> list[str]:
        """The files directly in this folder, sorted. Empty if there is no such folder."""

    def address(self, name: str) -> str:
        """Where a person finds this file."""


class Folder:
    def __init__(self, root: str | Path = ""):
        self._root = Path(root)

    def read(self, name: str) -> str | None:
        try:
            return (self._root / name).read_text(encoding="utf-8")
        except FileNotFoundError:
            return None

    def write(self, name: str, text: str) -> None:
        path = self._root / name
        path.parent.mkdir(parents=True, exist_ok=True)
        handle, temporary = tempfile.mkstemp(dir=path.parent, suffix=".tmp")
        try:
            with os.fdopen(handle, "w", encoding="utf-8") as f:
                f.write(text)
            os.replace(temporary, path)
        except BaseException:
            os.unlink(temporary)
            raise

    def create(self, name: str, text: str) -> bool:
        path = self._root / name
        path.parent.mkdir(parents=True, exist_ok=True)
        try:
            with path.open("x", encoding="utf-8") as f:
                f.write(text)
        except FileExistsError:
            return False
        return True

    def delete(self, name: str) -> None:
        (self._root / name).unlink(missing_ok=True)

    def claim_folder(self, name: str) -> bool:
        path = self._root / name
        path.parent.mkdir(parents=True, exist_ok=True)
        try:
            path.mkdir()
        except FileExistsError:
            return False
        return True

    def names(self, folder: str) -> list[str]:
        path = self._root / folder
        return sorted(entry.name for entry in path.iterdir() if entry.is_file()) if path.is_dir() else []

    def address(self, name: str) -> str:
        return str(self._root / name)


def in_cloud() -> bool:
    return bool(os.environ.get(PLACE))


def files() -> Files:
    """The place for all private files of this run."""
    place = os.environ.get(PLACE, "")
    if not place:
        return Folder()
    if not place.startswith(BUCKET):
        raise StorageError(f"{PLACE} must be the address of a bucket, such as {BUCKET}my-bucket, not '{place}'.")
    return _bucket(place.removeprefix(BUCKET).strip("/"))


@cache
def _bucket(name: str) -> Files:
    from podcast.google_cloud import Bucket  # takes a second to load, and the Mac does not need it

    return Bucket(name)
