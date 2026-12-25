"""Ways of telling an episode, as data. A style is a file in podcast/styles/ with a part for each step.

What always applies (facts from the claims, the check, tact, saying things once, the limits) is in the
prompts. How an episode sounds is in the style: how long one host speaks, how sentences are built, how
days are named, an example passage. A new style is a new file. Rules: docs/decisions/0030 and 0034.
"""

from pathlib import Path

import yaml

from podcast import planning

STYLES = Path(__file__).parent / "styles"
PARTS = ("storyboard", "write", "final_edit")
AUTO = "auto"
HABITS = ("agreeing", "summing_up", "nested", "imagine")  # what podcast.script can count
DEFAULT = "news"


def names() -> list[str]:
    return sorted(path.stem for path in STYLES.glob("*.md"))


def check(wanted: str) -> None:
    """Refuses a style there is no file for, before anything is paid."""
    if wanted and wanted != AUTO and wanted not in names():
        raise ValueError(f"The settings ask for the style '{wanted}'. There are: {AUTO}, {', '.join(names())}")
    for name in names() if not wanted or wanted == AUTO else [wanted]:
        load(name)


def pick(wanted: str, dossier: dict) -> str:
    """The style of an episode. Without a wish, current events are told as news and the rest as a conversation."""
    check(wanted)
    if wanted and wanted != AUTO:
        return wanted
    return "conversation" if dossier["basis"] == planning.KNOWLEDGE else "news"


def of(order: dict) -> dict:
    """The style an episode is made in. The episode puts its name into the order the steps get."""
    return load(order.get("style") or DEFAULT)


def load(name: str) -> dict:
    """The style with its title, the habits a program counts for it, and its text for every step."""
    _, head, body = (STYLES / f"{name}.md").read_text(encoding="utf-8").split("---\n", 2)
    style = {"name": name} | yaml.safe_load(head)
    for chunk in ("\n" + body).split("\n# ")[1:]:
        part, text = chunk.split("\n", 1)
        style[part.strip()] = text.strip()
    missing = [part for part in PARTS if not style.get(part)]
    if missing:
        raise ValueError(f"podcast/styles/{name}.md has no part for {', '.join(missing)}")
    unknown = [habit for habit in style.get("habits") or [] if habit not in HABITS]
    if unknown:
        raise ValueError(f"podcast/styles/{name}.md names habits no program counts: {', '.join(unknown)}")
    style["habits"] = style.get("habits") or []
    return style
