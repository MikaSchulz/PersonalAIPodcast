"""Tests what differs from place to place: files, writing guide and sign-in. Pays nothing.

After every update on Google Cloud, this runs there before anyone starts an episode: docs/decisions/0036.
"""

from collections.abc import Callable
from uuid import uuid4

from podcast import guide, storage
from podcast.ai import AIError
from podcast.claude_api import signed_in
from podcast.order import OrderError, has_profile, load_profile

TEXT = "Wärmepumpe"


class Missing(Exception):
    """Something is not set up yet. The program works without it, or says so later."""


def run(config: dict) -> int:
    """Prints one line per part. Returns 1 if a part is broken, not if it is only missing."""
    settings = config["episode"]
    parts: dict[str, Callable[[], str]] = {
        "Files": _files,
        "Profile": lambda: _profile(settings),
        "Writing guide": _guide,
        "Claude": lambda: _claude(settings["models"]["plan"]),
    }
    broken = False
    for name, part in parts.items():
        try:
            result = f"ok, {part()}"
        except Missing as exc:
            result = f"not set up yet: {exc}"
        except (storage.StorageError, guide.GuideError, OrderError, AIError, OSError) as exc:
            broken, result = True, f"BROKEN: {exc}"
        print(f"{name + ':':<15}{result}")
    return 1 if broken else 0


def _files() -> str:
    files, name = storage.files(), f"private/check-{uuid4().hex}.txt"
    try:
        made = files.create(name, "x")
        files.write(name, TEXT)
        if not made or files.create(name, "x") or files.read(name) != TEXT:
            raise storage.StorageError("Files do not come back as they were written.")
    finally:
        files.delete(name)
    return files.address("private")


def _profile(settings: dict) -> str:
    if not has_profile(settings["profile_path"]):
        raise Missing(f"there is no {settings['profile_path']}, so episodes are not tailored")
    load_profile(settings["profile_path"], settings["min_minutes"], settings["max_minutes"])
    return settings["profile_path"]


def _guide() -> str:
    if not guide.exists():
        raise Missing("episodes do not need it yet")
    found = guide.load()
    return f"version {found['version']} with {len(found['parts'])} parts"


def _claude(model: str) -> str:
    signed_in(model)
    return "the sign-in is accepted"
