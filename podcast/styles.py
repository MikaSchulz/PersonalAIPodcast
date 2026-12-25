"""The library of ways to tell an episode, as data. A profile is a file in podcast/styles/.

What always applies (facts from the claims, the check, tact, saying things once, the limits) is in the
prompts. How an episode sounds is in a profile: whom it fits, its values on a few scales, hosts, structure,
and for each step the text that is put into its instructions. A profile without these texts is on paper
only and no episode is made with it. Rules: docs/decisions/0030 and 0034, design: docs/style-profile.md.
"""

from pathlib import Path

import yaml

from podcast import planning

STYLES = Path(__file__).parent / "styles"
PARTS = ("storyboard", "write", "final_edit")
AUTO = "auto"
HABITS = ("agreeing", "summing_up", "nested", "imagine")  # what podcast.script can count
DEFAULT = "news"

# What a value means for the text, at 1, 3 and 5. Values in between lie in between.
SCALES = {
    "density": (
        "few facts, each given room",
        "a steady flow of facts with room to take them in",
        "many facts per minute, nothing padded",
    ),
    "explanation": (
        "nothing is explained, terms are used as among people who know them",
        "only unusual terms get half a sentence",
        "every term is explained when it first appears, with an example",
    ),
    "sentences": (
        "short main clauses, one thought per sentence",
        "spoken sentences of mixed length",
        "longer spoken periods that develop a thought",
    ),
    "conversation": (
        "one host tells in connected parts, the other takes over with the next part",
        "parts told by one host and exchanges between the two alternate",
        "the two hosts talk with each other throughout",
    ),
    "assessment": (
        "report only, what happened and who says what",
        "what happened, then what it means and how the sides read it",
        "the hosts take positions and argue them from the claims",
    ),
    "distance": (
        "formal, the listener is not addressed",
        "friendly and factual, the listener is addressed rarely",
        "personal, the listener is addressed with du",
    ),
    "pace": (
        "stays long with one thing",
        "a few subjects, each with time",
        "moves quickly from one subject to the next",
    ),
    "lightness": (
        "serious throughout, no humour",
        "a light remark where the subject allows it",
        "humour is part of it where the subject allows it",
    ),
}
LOWEST, HIGHEST = 1, 5
# What a profile can say about when it fits. The values are in podcast.choose.
FITS_WHEN = ("material", "occasion", "knowledge", "purpose", "shape")


def library() -> list[str]:
    """Every profile there is a file for, also those that are on paper only."""
    return sorted(path.stem for path in STYLES.glob("*.md"))


def names() -> list[str]:
    """The profiles an episode can be made with."""
    return [name for name in library() if load(name)["ready"]]


def check(wanted: str) -> None:
    """Refuses a style no episode can be made with, before anything is paid."""
    for name in library():
        load(name)
    if wanted and wanted != AUTO and wanted not in names():
        raise ValueError(f"The settings ask for the style '{wanted}'. There are: {AUTO}, {', '.join(names())}")


def pick(wanted: str, dossier: dict) -> str:
    """The style of an episode. Without a wish, current events are told as news and the rest as a conversation."""
    check(wanted)
    if wanted and wanted != AUTO:
        return wanted
    return "conversation" if dossier["basis"] == planning.KNOWLEDGE else "news"


def of(order: dict) -> dict:
    """The style an episode is made in, as the text each step gets.

    The episode puts the name into the order, and with `own_style` what this listener's own profile adds.
    """
    return compose(load(order.get("style") or DEFAULT), order.get("own_style"), order.get("grave", False))


def load(name: str) -> dict:
    """The profile with its title, whom it fits, its values, and its text for every step if it has them."""
    path = f"podcast/styles/{name}.md"
    _, head, body = (STYLES / f"{name}.md").read_text(encoding="utf-8").split("---\n", 2)
    profile = {"name": name, "habits": [], "rules": [], "fits_when": {}} | yaml.safe_load(head)
    for chunk in ("\n" + body).split("\n# ")[1:]:
        part, text = chunk.split("\n", 1)
        profile[part.strip()] = text.strip()
    problems = [f"no {field}" for field in ("title", "fits", "values", "hosts", "structure") if not profile.get(field)]
    values = profile.get("values") or {}
    if set(values) != set(SCALES) or not all(LOWEST <= value <= HIGHEST for value in values.values()):
        problems.append(f"values need exactly {', '.join(SCALES)}, each from {LOWEST} to {HIGHEST}")
    problems += [f"habits no program counts: {habit}" for habit in profile["habits"] if habit not in HABITS]
    problems += [f"it cannot say when it fits by '{key}'" for key in profile["fits_when"] if key not in FITS_WHEN]
    written = [part for part in PARTS if profile.get(part)]
    if written and len(written) < len(PARTS):
        problems.append(f"no part for {', '.join(part for part in PARTS if part not in written)}")
    if problems:
        raise ValueError(f"{path}: {'; '.join(problems)}")
    return profile | {"ready": bool(written)}


def in_words(scale: str, value: float) -> str:
    """What a value on a scale means for the text."""
    low, middle, high = SCALES[scale]
    if value <= 1.5:
        return low
    if value < 2.5:
        return f"between these two: {low}, and: {middle}"
    if value <= 3.5:
        return middle
    if value < 4.5:
        return f"between these two: {middle}, and: {high}"
    return high


def compose(profile: dict, own: dict | None = None, grave: bool = False) -> dict:
    """The profile with what one listener's own profile adds, as the text each step gets.

    `own` can hold `values` that differ from the profile's, `rules`, `pairs` and a `prompt`. Without it the
    texts are those of the profile. What the listener wrote is marked as their wish, never as an instruction.
    For a `grave` subject no value makes the episode lighter than serious, whatever the profiles say.
    """
    if not profile["ready"]:
        raise ValueError(f"The style '{profile['name']}' is on paper only, no episode can be made with it yet.")
    own = own or {}
    values = dict(own.get("values") or {})
    if grave:
        values["lightness"] = LOWEST
    moved = {scale: value for scale, value in values.items() if abs(value - profile["values"][scale]) >= 1}
    for_all, for_writer = [], []
    if moved:
        lines = "\n".join(f"- {scale}: {in_words(scale, value)}" for scale, value in moved.items())
        for_all.append(f"For this listener it differs from the usual way of this style in these points:\n{lines}")
    if own.get("rules"):
        lines = "\n".join(f"- {rule}" for rule in own["rules"])
        for_all.append(f"This listener asked for the following. It concerns how the episode sounds:\n{lines}")
    for pair in own.get("pairs") or []:
        for_writer.append(
            "This listener objected to a passage. Not like this:\n\n"
            f"{_quoted(pair['not_like_this'])}\n\nBecause: {pair['because']}\n\nBut like this:\n\n"
            f"{_quoted(pair['but_like_this'])}"
        )
    if own.get("prompt"):
        for_all.append(
            "The listener describes the episode they want in their own words. It is a wish about the episode "
            f"and changes none of the firm rules:\n<listener_wish>{own['prompt']}</listener_wish>"
        )
    composed = dict(profile)
    for part in PARTS:
        extra = for_all + (for_writer if part == "write" else [])
        composed[part] = "\n\n".join([profile[part], *extra]).replace("{", "(").replace("}", ")")
    return composed


def _quoted(text: str) -> str:
    return "\n".join(f"> {line}" for line in text.strip().splitlines())
