"""How an episode is told. A style is a file the listener keeps in a private folder, outside the repository.

What always applies (facts from the claims, the check, tact, saying things once, the limits) is in the
prompts. How an episode sounds is a style: a title and, for each step, the text that is put into its
instructions. The repository holds no styles, only the plain one below, which every episode gets when the
folder is missing or names nothing that fits. Why: docs/decisions/0030.
"""

from pathlib import Path

import yaml

FOLDER = Path("private/styles")  # Git ignores it. `use` sets another one
PARTS = ("storyboard", "write", "final_edit")
AUTO = "auto"
PLAIN = "plain"
HABITS = ("agreeing", "summing_up", "nested", "imagine")  # what podcast.script can count
BASES = ("current", "mixed", "knowledge")  # what a style can say about the episodes `auto` takes it for

_PLAIN = {
    "name": PLAIN,
    "title": "Plain",
    "habits": ["imagine"],
    "basis": [],
    "storyboard": (
        "No particular style was chosen for this episode. Choose the `delivery` of each section as its material "
        "suggests, and take level and tone from what the order says about the listener."
    ),
    "write": (
        "No particular style was chosen for this episode. Tell it in clear spoken German, at the level and in "
        "the tone the order asks for."
    ),
    "final_edit": (
        "No particular style was chosen for this episode. Judge it by the order: its tone, its language style "
        "and what the listener knows."
    ),
}


def use(folder: str | Path) -> None:
    """Sets the folder the styles are read from."""
    global FOLDER
    FOLDER = Path(folder)


def names() -> list[str]:
    """The styles an episode can be made with: the plain one, and every file of the folder."""
    return [PLAIN, *sorted(path.stem for path in FOLDER.glob("*.md") if path.stem != PLAIN)]


def check(wanted: str) -> None:
    """Refuses a broken style file, and a style there is no file for, before anything is paid."""
    for name in names():
        load(name)
    if wanted and wanted != AUTO and wanted not in names():
        raise ValueError(
            f"The settings ask for the style '{wanted}'. There are: {AUTO}, {', '.join(names())}. "
            f"A style is a file in {FOLDER}/, see the README."
        )


def pick(wanted: str, dossier: dict) -> str:
    """The style of an episode. Without a wish, the first style that names this kind of episode, else plain."""
    check(wanted)
    if wanted and wanted != AUTO:
        return wanted
    return next((name for name in names() if dossier["basis"] in load(name)["basis"]), PLAIN)


def of(order: dict) -> dict:
    """The style an episode is made in, as the text each step gets. The episode puts its name into the order."""
    style = load(order.get("style") or PLAIN)
    # the texts are put into prompts with str.format
    return style | {part: style[part].replace("{", "(").replace("}", ")") for part in PARTS}


def load(name: str) -> dict:
    """The style with its title, the habits a program counts for it, and its text for every step."""
    if name == PLAIN:
        return dict(_PLAIN)
    path = FOLDER / f"{name}.md"
    if not path.is_file():
        raise ValueError(f"There is no style '{name}': {path} is missing.")
    try:
        _, head, body = path.read_text(encoding="utf-8").split("---\n", 2)
        given = yaml.safe_load(head) or {}
        if not isinstance(given, dict):
            raise ValueError("the head is not a list of keys and values")
        style = {"name": name, "habits": [], "basis": []} | given
    except (ValueError, yaml.YAMLError) as exc:
        raise ValueError(f"{path}: it needs a head between two lines of ---, then the parts ({exc})") from exc
    for chunk in ("\n" + body).split("\n# ")[1:]:
        part, text = chunk.split("\n", 1) if "\n" in chunk else (chunk, "")
        style[part.strip()] = text.strip()
    problems = [] if style.get("title") else ["no title"]
    problems += [f"{key} must be a list" for key in ("habits", "basis") if not isinstance(style[key], list)]
    if problems:
        raise ValueError(f"{path}: {'; '.join(problems)}")
    problems += [f"no part for {part}" for part in PARTS if not style.get(part)]
    problems += [f"habits no program counts: {habit}" for habit in style["habits"] if habit not in HABITS]
    problems += [f"it cannot be for '{basis}' episodes" for basis in style["basis"] if basis not in BASES]
    if problems:
        raise ValueError(f"{path}: {'; '.join(problems)}")
    return style
