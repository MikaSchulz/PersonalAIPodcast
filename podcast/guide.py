"""The listener's own writing guide: how scripts are planned, written and checked. Private, never in the repository.

The original is a folder with a history. Google Cloud has a copy of the released versions in the database.
Both give the same result, so the steps do not know where it came from: docs/decisions/0036.
"""

from pathlib import Path

import yaml

from podcast import storage

FOLDER = "private/stilwissen"
COLLECTION = "stilwissen"
IN_FORCE = "gilt"


class GuideError(Exception):
    """There is no usable writing guide."""


def exists() -> bool:
    if storage.in_cloud():
        return _document("aktuell") is not None
    return Path(FOLDER).is_dir()


def load() -> dict:
    """The version in force: its number, the text of every part, and the scales with what each step of them means."""
    return _from_database() if storage.in_cloud() else _from_folder(Path(FOLDER))


def _from_database() -> dict:
    current = _document("aktuell")
    if not current:
        raise GuideError("The database has no writing guide yet.")
    guide = _document(f"fassung-{current['fassung']}")
    if not guide:
        raise GuideError(f"Version {current['fassung']} of the writing guide is not in the database.")
    return _guide(
        guide["fassung"], {name: part["text"] for name, part in guide["bausteine"].items()}, guide["eigenschaften"]
    )


def _document(name: str) -> dict | None:
    from podcast.google_cloud import document  # takes a second to load, and the Mac does not need it

    return document(COLLECTION, name)


def _from_folder(folder: Path) -> dict:
    versions = [_yaml(path) for path in sorted((folder / "fassungen").glob("*.yaml"))]
    in_force = [version["nummer"] for version in versions if version["stand"] == IN_FORCE]
    if len(in_force) != 1:
        raise GuideError(f"{folder}: exactly one version must be in force, there are {len(in_force)}.")
    parts, scales = _numbers(folder, in_force[0])
    return _guide(
        in_force[0],
        {name: _text(folder / "bausteine" / name / f"{number}.txt") for name, number in parts.items()},
        {name: _scale(folder / "eigenschaften" / name / f"{number}.yaml", number) for name, number in scales.items()},
    )


def _numbers(folder: Path, version: int | str) -> tuple[dict, dict]:
    """Which number of each part and scale belongs to a version. One with a base only names what it replaces."""
    given = _yaml(folder / "fassungen" / f"{version}.yaml")
    if "basis" not in given:
        return dict(given["bausteine"]), dict(given["eigenschaften"])
    parts, scales = _numbers(folder, given["basis"])
    for name, number in given["ersetzt"].items():
        (scales if name in scales else parts)[name] = number
    return parts, scales


def _scale(path: Path, number: int) -> dict:
    """Without drafts and remarks, just as the copy in the database."""
    given = _yaml(path)
    scale = {"nummer": number, "name": given["name"], "typ": given["typ"]}
    if given["typ"] == "auswahl":
        return scale | {"auswahl": given["auswahl"]}
    steps = [
        {key: step[key] for key in ("von", "bis", "text")} for step in given["stufen"] if step["stand"] == "im Einsatz"
    ]
    return scale | {"eins": given["eins"], "zehn": given["zehn"], "stufen": steps}


def _guide(version: int | str, parts: dict[str, str], scales: dict[str, dict]) -> dict:
    return {"version": version, "parts": parts, "scales": scales}


def _text(path: Path) -> str:
    try:
        return path.read_text(encoding="utf-8").strip()
    except OSError as exc:
        raise GuideError(f"{path} cannot be read: {exc.strerror}") from exc


def _yaml(path: Path) -> dict:
    try:
        return yaml.safe_load(_text(path))
    except yaml.YAMLError as exc:
        raise GuideError(f"{path} is not valid YAML: {exc}") from exc
