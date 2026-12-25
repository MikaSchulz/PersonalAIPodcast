"""What is kept about one listener and how their episodes are told. Private, never in the repository.

Four kinds of records (docs/style-profile.md): the listener with background and notes, style profiles with
versions, pairs of "not like this, because, but like this", and feedback. `ProfileStore` is the interface.
`FileProfiles` keeps them as YAML files in a folder that Git ignores. A database can take its place later.
"""

import shutil
from datetime import date
from pathlib import Path
from typing import Protocol

import yaml

from podcast import styles

# The top of the tree of topics. Below it a listener names what they like in their own words, for example
# sport/cycling or culture/film/documentaries.
AREAS = (
    "politics",
    "economy",
    "technology",
    "science",
    "health",
    "culture",
    "sport",
    "history",
    "society",
    "nature",
    "everyday life",
    "other",
)
DEEPEST_TOPIC = 3  # levels of the tree
LONGEST_ABOUT = 1_000  # characters of the free text about oneself
LEVELS = ("new", "follows", "works_in_it")
AGE_GROUPS = ("18 to 29", "30 to 49", "50 to 69", "70 and over")  # an age group is enough, and no children yet
# Where a value or a rule of a profile came from. What the listener set themselves is never overwritten by a guess.
SOURCES = ("default", "derived", "sample correction", "feedback", "set by user")
SCOPES = ("everything", "area", "series")
NOTE_SOURCES = ("wish", "feedback", "listening", "correction")
# From topics someone listens to, nothing is concluded about these. Only the listener writes such a thing down.
NEVER_DERIVED = ("health", "religion", "political views", "sexuality", "origin")
EVENTS_BEFORE_A_NOTE_COUNTS = 2  # one episode stopped on a train is not a taste


class ProfileError(ValueError):
    """A record that cannot be kept as it is."""


def new_listener() -> dict:
    """A listener who skipped the first screen. Every field is optional."""
    return {
        "background": {"areas": [], "work": "", "study": "", "age_group": ""},
        "about": "",  # a few sentences about oneself, in one's own words
        # "sport/cycling" -> {"interest": True, "knowledge": "follows", "source": ...}. Interest and knowledge are
        # kept apart: interest helps to propose topics and to find examples, knowledge decides level and style.
        "topics": {},
        "knowledge": {},  # area -> {"level": ..., "source": ..., "date": ...}
        "defaults": {},
        "notes": [],
        "learning": True,
    }


def check_listener(listener: dict) -> dict:
    background = listener.get("background") or {}
    problems = [f"unknown area '{area}'" for area in background.get("areas") or [] if area not in AREAS]
    if background.get("age_group") and background["age_group"] not in AGE_GROUPS:
        problems.append(f"age group must be one of: {', '.join(AGE_GROUPS)}")
    for area, known in (listener.get("knowledge") or {}).items():
        if area not in AREAS or known.get("level") not in LEVELS or known.get("source") not in SOURCES:
            problems.append(f"knowledge of '{area}' needs a level ({', '.join(LEVELS)}) and a source")
    if len(listener.get("about") or "") > LONGEST_ABOUT:
        problems.append(f"the text about oneself has at most {LONGEST_ABOUT} characters")
    for path, topic in (listener.get("topics") or {}).items():
        parts = path.split("/")
        fine = parts[0] in AREAS and len(parts) <= DEEPEST_TOPIC and all(part.strip() for part in parts)
        known = topic.get("knowledge")
        if not fine or (known and known not in LEVELS) or topic.get("source") not in SOURCES:
            problems.append(
                f"topic '{path}' must start with an area, go {DEEPEST_TOPIC} levels deep at most, and name a source"
            )
    for note in listener.get("notes") or []:
        if not note.get("text") or note.get("source") not in NOTE_SOURCES or not note.get("date"):
            problems.append("a note needs a text, a date and a source: " + ", ".join(NOTE_SOURCES))
    if problems:
        raise ProfileError("The listener cannot be saved: " + "; ".join(problems))
    return new_listener() | listener


def note(listener: dict, text: str, source: str, today: date, said_outright: bool = False) -> dict:
    """The listener with one more thing learned about them, or unchanged if learning is switched off.

    The same note again counts as one more event. A note only counts once it rests on enough events, unless
    the listener said it outright.
    """
    if not listener.get("learning", True):
        return listener
    notes = [dict(entry) for entry in listener.get("notes") or []]
    for entry in notes:
        if entry["text"] == text:
            entry["events"] += 1
            entry["date"] = str(today)
            break
    else:
        notes.append({"text": text, "source": source, "date": str(today), "events": 1, "said": said_outright})
    return listener | {"notes": notes}


def notes_that_count(listener: dict) -> list[str]:
    return [
        entry["text"]
        for entry in listener.get("notes") or []
        if entry.get("said") or entry.get("events", 1) >= EVENTS_BEFORE_A_NOTE_COUNTS
    ]


def check_style(profile: dict) -> dict:
    """A listener's own style profile: which library profile it started from and what differs."""
    problems = []
    if profile.get("from_library") not in styles.library():
        problems.append(f"it must start from a library profile: {', '.join(styles.library())}")
    if profile.get("scope", "everything") not in SCOPES:
        problems.append(f"scope must be one of: {', '.join(SCOPES)}")
    for scale, entry in (profile.get("values") or {}).items():
        fine = scale in styles.SCALES and styles.LOWEST <= entry.get("value", 0) <= styles.HIGHEST
        if not fine or entry.get("source") not in SOURCES:
            problems.append(f"value '{scale}' needs a value from {styles.LOWEST} to {styles.HIGHEST} and a source")
    for rule in profile.get("rules") or []:
        if not rule.get("text") or rule.get("source") not in SOURCES:
            problems.append("a rule needs a text and a source")
    if problems:
        raise ProfileError("The style profile cannot be saved: " + "; ".join(problems))
    return {"scope": "everything", "values": {}, "rules": [], "pairs": [], "prompt": ""} | profile


def check_pair(pair: dict) -> dict:
    missing = [name for name in ("not_like_this", "because", "but_like_this") if not pair.get(name)]
    if missing:
        raise ProfileError(f"The pair cannot be saved: no {', '.join(missing)}")
    return pair


def for_composing(profile: dict, pairs: dict[str, dict]) -> dict:
    """A listener's style profile in the form `styles.compose` takes."""
    return {
        "values": {scale: entry["value"] for scale, entry in profile["values"].items()},
        "rules": [rule["text"] for rule in profile["rules"]],
        "pairs": [pairs[name] for name in profile["pairs"] if name in pairs],
        "prompt": profile["prompt"],
    }


class ProfileStore(Protocol):
    """Everything kept about one listener. A listener can see all of it and delete all of it."""

    def listener(self) -> dict: ...
    def save_listener(self, listener: dict) -> None: ...
    def style(self, name: str, version: int | None = None) -> dict | None: ...
    def save_style(self, name: str, profile: dict) -> int: ...
    def versions(self, name: str) -> list[int]: ...
    def styles(self) -> list[str]: ...
    def pairs(self) -> dict[str, dict]: ...
    def save_pair(self, pair: dict) -> str: ...
    def feedback(self) -> list[dict]: ...
    def save_feedback(self, entry: dict) -> None: ...
    def delete_everything(self) -> None: ...


class FileProfiles:
    """The records as YAML files, readable and changeable by hand."""

    def __init__(self, root: str):
        self.root = Path(root)

    def listener(self) -> dict:
        return check_listener(self._read(self.root / "listener.yaml") or {})

    def save_listener(self, listener: dict) -> None:
        self._write(self.root / "listener.yaml", check_listener(listener))

    def style(self, name: str, version: int | None = None) -> dict | None:
        """The newest version, or the one asked for."""
        known = self.versions(name)
        if not known or (version is not None and version not in known):
            return None
        return self._read(self._style_file(name, version or known[-1]))

    def save_style(self, name: str, profile: dict) -> int:
        """Saves a new version and returns its number. Earlier versions stay and can be loaded again."""
        version = (self.versions(name) or [0])[-1] + 1
        self._write(self._style_file(name, version), check_style(profile) | {"version": version})
        return version

    def versions(self, name: str) -> list[int]:
        return sorted(int(path.stem[1:]) for path in (self.root / "styles" / name).glob("v*.yaml"))

    def styles(self) -> list[str]:
        return sorted(path.name for path in (self.root / "styles").glob("*") if path.is_dir())

    def pairs(self) -> dict[str, dict]:
        return {path.stem: self._read(path) for path in sorted((self.root / "pairs").glob("*.yaml"))}

    def save_pair(self, pair: dict) -> str:
        numbers = [int(name.rpartition("-")[2]) for name in self.pairs()]
        name = f"pair-{max(numbers, default=0) + 1}"
        self._write(self.root / "pairs" / f"{name}.yaml", check_pair(pair))
        return name

    def feedback(self) -> list[dict]:
        return [self._read(path) for path in sorted((self.root / "feedback").glob("*.yaml"))]

    def save_feedback(self, entry: dict) -> None:
        numbers = [int(path.stem) for path in (self.root / "feedback").glob("*.yaml")]
        self._write(self.root / "feedback" / f"{max(numbers, default=0) + 1:04}.yaml", entry)

    def delete_everything(self) -> None:
        if self.root.exists():
            shutil.rmtree(self.root)

    def _style_file(self, name: str, version: int) -> Path:
        return self.root / "styles" / name / f"v{version}.yaml"

    @staticmethod
    def _read(path: Path) -> dict | None:
        if not path.exists():
            return None
        return yaml.safe_load(path.read_text(encoding="utf-8")) or {}

    @staticmethod
    def _write(path: Path, data: dict) -> None:
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(yaml.safe_dump(data, allow_unicode=True, sort_keys=False), encoding="utf-8")
