"""Reads what the listener wants: the order for one episode and the general profile.

The order wins over the profile, the profile wins over the defaults. Free text is
only ever passed on as a description. The limits come from config.yaml and cannot
be changed by an order, see docs/decisions/0011-free-wish-fixed-order.md.
"""

import difflib
from dataclasses import asdict, dataclass
from urllib.parse import urlparse

import yaml

from podcast import storage

FORMATS = ("dialogue", "monologue")
DEFAULTS = {
    "type": "single",
    "format": "dialogue",
    "tone": "relaxed, but factual",
    "language_style": "everyday language, technical terms explained",
    "length_minutes": 15,
}

# Longest allowed text per field, in characters. Keeps orders readable and calls cheap.
TEXT_LIMITS = {
    "topic": 300,
    "prior_knowledge": 1000,
    "tone": 200,
    "language_style": 200,
    "note": 500,
    "about": 1000,
}
LIST_LIMITS = {"interests": 20, "feeds": 30}
MAX_LIST_ITEM_LENGTH = 300

SHARED_FIELDS = ("format", "prior_knowledge", "tone", "language_style", "length_minutes", "interests", "feeds")
ORDER_FIELDS = ("type", "topic", "note", *SHARED_FIELDS)
PROFILE_FIELDS = ("about", *SHARED_FIELDS)
# Personal details that stay in the profile and are not copied into episodes (docs/decisions/0009).
PERSONAL_FIELDS = ("about", "prior_knowledge", "interests")


class OrderError(ValueError):
    """The order or profile cannot be used. Lists every problem, so all can be fixed at once."""

    def __init__(self, source: str, problems: list[str]):
        self.problems = problems
        super().__init__(f"{source}:\n" + "\n".join(f"  - {p}" for p in problems))


@dataclass(frozen=True)
class Order:
    topic: str
    type: str
    format: str
    tone: str
    language_style: str
    length_minutes: float
    prior_knowledge: str = ""
    note: str = ""
    about: str = ""
    interests: tuple[str, ...] = ()
    feeds: tuple[str, ...] = ()
    from_profile: tuple[str, ...] = ()  # names of the personal fields taken from the profile

    def to_dict(self) -> dict:
        """The order as saved with the episode, without the personal details from the profile."""
        data = {name: value for name, value in asdict(self).items() if name not in self.from_profile}
        return {name: list(value) if isinstance(value, tuple) else value for name, value in data.items()}


def load_order(order_path: str, profile_path: str, min_minutes: float, max_minutes: float) -> Order:
    order = _read(order_path, ORDER_FIELDS, min_minutes, max_minutes)
    if not order.get("topic"):
        raise OrderError(order_path, ["'topic' is missing. What should the episode be about?"])
    profile = load_profile(profile_path, min_minutes, max_minutes) if has_profile(profile_path) else {}

    merged = {**DEFAULTS, **profile, **order}
    for name in LIST_LIMITS:
        merged[name] = tuple(merged.get(name, ()))
    from_profile = tuple(name for name in PERSONAL_FIELDS if name in profile and name not in order)
    return Order(**merged, from_profile=from_profile)


def has_profile(profile_path: str) -> bool:
    return storage.files().read(profile_path) is not None


def load_profile(profile_path: str, min_minutes: float, max_minutes: float) -> dict:
    return _read(profile_path, PROFILE_FIELDS, min_minutes, max_minutes)


def with_profile(
    saved: dict, profile_path: str, min_minutes: float, max_minutes: float, fields: tuple[str, ...] = PERSONAL_FIELDS
) -> dict:
    """The saved order with these personal fields from the profile. They are not copied into the saved order."""
    if all(name in saved for name in fields) or not has_profile(profile_path):
        return saved
    profile = load_profile(profile_path, min_minutes, max_minutes)
    return {name: profile[name] for name in fields if name in profile} | saved


def _read(path: str, allowed: tuple[str, ...], min_minutes: float, max_minutes: float) -> dict:
    """Returns the filled-in fields of a YAML file. Empty fields count as not given."""
    try:
        text = storage.files().read(path)
        if text is None:
            raise OrderError(path, ["cannot be read: No such file or directory"])
        data = yaml.safe_load(text)
    except OSError as exc:
        raise OrderError(path, [f"cannot be read: {exc.strerror}"]) from exc
    except (yaml.YAMLError, UnicodeDecodeError) as exc:
        raise OrderError(path, [f"is not valid YAML: {exc}"]) from exc
    if data is None:
        data = {}
    if not isinstance(data, dict):
        raise OrderError(path, ["must consist of 'field: value' lines"])

    fields, problems = {}, []
    for name, value in data.items():
        if name not in allowed:
            problems.append(_unknown_field(str(name), allowed))
            continue
        if isinstance(value, str):
            value = value.strip()
        if value is None or value == "" or value == []:
            continue
        problem = _check(name, value, min_minutes, max_minutes)
        if problem:
            problems.append(f"'{name}' {problem}")
        elif name in LIST_LIMITS:
            fields[name] = [item.strip() for item in value]
        else:
            fields[name] = value
    if problems:
        raise OrderError(path, problems)
    return fields


def _unknown_field(name: str, allowed: tuple[str, ...]) -> str:
    if name == "rhythm":
        return "'rhythm' is not supported yet, episodes are started one at a time"
    close = difflib.get_close_matches(name, allowed, n=1)
    hint = f"did you mean '{close[0]}'?" if close else f"possible fields: {', '.join(allowed)}"
    return f"'{name}' is not a known field, {hint}"


def _check(name: str, value, min_minutes: float, max_minutes: float) -> str | None:
    """Returns what is wrong with a value, or None."""
    if name == "length_minutes":
        if isinstance(value, bool) or not isinstance(value, (int, float)):
            return "must be a number"
        if not min_minutes <= value <= max_minutes:
            return f"must be between {min_minutes:g} and {max_minutes:g}"
        return None
    if name in LIST_LIMITS:
        return _check_list(name, value)
    if not isinstance(value, str):
        return "must be text. Put it in quotes if it is a number, a date or yes/no"
    if name == "type":
        if value == "series":
            return "'series' is not supported yet, only 'single'"
        return None if value == "single" else "must be 'single'"
    if name == "format":
        return None if value in FORMATS else f"must be one of: {', '.join(FORMATS)}"
    if len(value) > TEXT_LIMITS[name]:
        return f"is too long: {len(value)} characters, at most {TEXT_LIMITS[name]}"
    return None


def _check_list(name: str, value) -> str | None:
    if not isinstance(value, list) or not all(isinstance(item, str) and item.strip() for item in value):
        return "must be a list with one text per line, each starting with '- '"
    if len(value) > LIST_LIMITS[name]:
        return f"has {len(value)} entries, at most {LIST_LIMITS[name]}"
    for item in value:
        if len(item) > MAX_LIST_ITEM_LENGTH:
            return f"has an entry with more than {MAX_LIST_ITEM_LENGTH} characters"
        if name == "feeds" and not _is_web_address(item.strip()):
            return f"has an entry that is not a web address: {item}"
    return None


def _is_web_address(text: str) -> bool:
    try:
        parts = urlparse(text)
        return parts.scheme in ("http", "https") and bool(parts.hostname)
    except ValueError:
        return False
