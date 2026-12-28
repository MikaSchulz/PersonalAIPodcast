"""An episode made of short pieces, each planned, written and checked by the listener's own writing guide.

The repository knows the steps and holds none of the texts. The guide (podcast.guide) brings every instruction
and also the recipe: which of its parts make up the order for each step. A private file says for whom the
pieces are written. Without guide or brief, the episode is made the other way, from a storyboard.
"""

import re
from collections.abc import Callable
from datetime import date

import yaml

from podcast import facts, material, measure, rules, script, storage
from podcast.ai import AI, AIError
from podcast.guide import GuideError
from podcast.prompting import TEXT, list_of, object_of, system_prompt

RECIPE = "ablauf"  # the part of the guide that holds the recipe, as YAML
ORDERS = ("plan", "check", "correct", "write")
CHECK_PLAN = "check_plan"  # one more order, only if the recipe has it: a plan is checked for more than a text
RESHAPE = "reshape"  # one more order, only if the recipe has it: new wording for the sentences that stand out
NUMBERED = re.compile(r"^\s*(\d+)[:.)]\s*(.+)$", re.MULTILINE)
SETTINGS = ("brief", "plan_ends_at", "plan_check_drops", "nothing_to_change", "today_mark")
SCHEMA = object_of(stories=list_of(object_of(title=TEXT, claims=list_of(TEXT))))
# The orders of the guide are complete in themselves and were tried as one message. This only frames them.
SYSTEM = "Carry out the order in the message exactly as it says, and answer with nothing but what it asks for."
PLACEHOLDER = re.compile(r"\[\[(part|value|field|rules) ([^\]?]+?)( \?)?\]\]")
WEEKDAYS = ("Montag", "Dienstag", "Mittwoch", "Donnerstag", "Freitag", "Samstag", "Sonntag")
MONTHS = (
    "Januar", "Februar", "März", "April", "Mai", "Juni", "Juli", "August", "September", "Oktober", "November",
    "Dezember",
)  # fmt: skip
MAX_WRITTEN = {"choose": 4_000, "plan": 16_000, "check": 16_000, "correct": 6_000, "write": 6_000, "reshape": 4_000}
MAX_CORRECTIONS = 2  # a check often finds in the corrected version what it missed before


def recipe(guide: dict) -> dict:
    """How the orders are put together from the parts of the guide. It is one of its parts."""
    if RECIPE not in guide["parts"]:
        raise GuideError(f"Version {guide['version']} of the writing guide has no part '{RECIPE}' with the recipe.")
    try:
        given = yaml.safe_load(guide["parts"][RECIPE])
    except yaml.YAMLError as exc:
        raise GuideError(f"The recipe of the writing guide is not valid YAML: {exc}") from exc
    missing = [key for key in ORDERS + SETTINGS if not isinstance(given, dict) or key not in given]
    if missing:
        raise GuideError(f"The recipe of the writing guide lacks: {', '.join(missing)}")
    empty = [key for key in ORDERS + SETTINGS if not given[key] or not isinstance(given[key], str | list)]
    if empty:
        raise GuideError(f"The recipe of the writing guide says nothing for: {', '.join(empty)}")
    return given


def limits(guide: dict, brief: dict) -> dict:
    """What the guide counts as too long for this brief. A choice, such as one voice, can bring limits of its own."""
    values = settle(guide, brief["values"])
    chosen = [_meaning(guide, name, values) for name in values if "auswahl" in guide["scales"].get(name, {})]
    found: dict = {}
    for given in [recipe(guide), *chosen]:
        wrong = measure.problem(given.get("limits", {}))
        if wrong:
            raise GuideError(f"The limits in the writing guide do not work: {wrong}.")
        found |= given.get("limits", {})
    return found


def load_brief(path: str) -> dict | None:
    """For whom the pieces are written: lines about the listener, values on the scales of the guide, a length."""
    text = storage.files().read(path)
    if text is None:
        return None
    try:
        brief = yaml.safe_load(text)
    except yaml.YAMLError as exc:
        raise GuideError(f"{path} is not valid YAML: {exc}") from exc
    missing = [key for key in ("listener", "values", "length") if not isinstance(brief, dict) or not brief.get(key)]
    if missing:
        raise GuideError(f"{path} lacks: {', '.join(missing)}")
    brief = {"extra": "", "pieces": 3} | brief
    if type(brief["pieces"]) is not int or brief["pieces"] < 1:
        raise GuideError(f"{path}: pieces must be a whole number from 1, not '{brief['pieces']}'.")
    return brief


def day(today: date) -> str:
    """The day as it is said in German, for example Samstag, der 26. Dezember 2026."""
    return f"{WEEKDAYS[today.weekday()]}, der {today.day}. {MONTHS[today.month - 1]} {today.year}"


def render(template: str, guide: dict, values: dict, fields: dict, today: str, today_mark: str) -> str:
    """Fills a template of the recipe.

    `[[part name]]` is a part of the guide, `[[part via scale.key]]` the part that the chosen value of a scale
    names, `[[value scale]]` what a value means in words, `[[value scale.key]]` another entry of a chosen value,
    `[[rules step]]` the rules of the guide that hold for a step and these values (podcast.rules),
    `[[field name]]` something the program supplies. With ` ?` before the brackets it may be empty, and the
    whole line is then left out.
    """

    def part(name: str) -> str:
        if name not in guide["parts"]:
            raise GuideError(f"The writing guide has no part '{name}'.")
        return guide["parts"][name].replace(today_mark, today)

    def fill(found: re.Match) -> str:
        kind, name, optional = found.group(1), found.group(2).strip(), bool(found.group(3))
        if kind == "field":
            text = fields.get(name) or ""
        elif kind == "rules":
            text = rules.lines(guide, name, values).replace(today_mark, today)
        elif kind == "value":
            scale, _, key = name.partition(".")
            chosen = {} if optional and scale not in values else _meaning(guide, scale, values)
            text = chosen.get(key or "text") or ""
        elif name.startswith("via "):
            scale, _, key = name.removeprefix("via ").partition(".")
            named = _meaning(guide, scale, values).get(key)
            text = part(named) if named else ""
        else:
            text = part(name)
        if not text and not optional:
            raise GuideError(f"The recipe asks for '{kind} {name}', and there is nothing for it.")
        return text or DROPPED

    lines = [PLACEHOLDER.sub(fill, line) for line in template.strip().split("\n")]
    kept = "\n".join(line for line in lines if DROPPED not in line)
    return re.sub(r"\n{3,}", "\n\n", kept)


DROPPED = "\x00"


def settle(guide: dict, values: dict) -> dict:
    """The values with what a choice brings along: `startwerte` fill what is not set, `entfaellt` takes away."""
    chosen = [_meaning(guide, name, values) for name in values if "auswahl" in guide["scales"].get(name, {})]
    starting = {name: value for choice in chosen for name, value in choice.get("startwerte", {}).items()}
    without = {name for choice in chosen for name in choice.get("entfaellt", [])}
    return {name: value for name, value in (starting | values).items() if name not in without}


def _meaning(guide: dict, scale: str, values: dict) -> dict:
    """What the listener's value on a scale brings into an order."""
    if scale not in guide["scales"] or scale not in values:
        raise GuideError(f"The brief or the writing guide lacks the scale '{scale}'.")
    given, value = guide["scales"][scale], values[scale]
    if "auswahl" in given:
        if value not in given["auswahl"]:
            raise GuideError(f"'{value}' is no choice of the scale '{scale}'.")
        return given["auswahl"][value]
    for step in given["stufen"]:
        if isinstance(value, int | float) and step["von"] <= value <= step["bis"]:
            return step
    raise GuideError(f"The value {value} of the scale '{scale}' has no released wording yet.")


def choose(order: dict, dossier: dict, count: int, claude: AI, model: str) -> list[dict]:
    """Picks the stories of the episode and their order. Each gets a title and the claims that belong to it."""
    publishers = {source["id"]: source["publisher"] for source in dossier["sources"]}
    claims = [claim for claim in script.usable_claims(dossier) if claim.get("sure", True)]
    listing = "\n".join(f"[{claim['id']}] ({material.origin(claim, publishers)}) {claim['text']}" for claim in claims)
    prompt = (
        f"<topic>{order['topic']}</topic>\n<question>{dossier['question']}</question>\n\n<claims>\n{listing}\n</claims>"
    )
    system = system_prompt("pieces", count=count)
    answer = claude.ask("pieces", model, system, prompt, MAX_WRITTEN["choose"], schema=SCHEMA)
    known = {claim["id"] for claim in claims}
    stories = [
        {"title": story["title"], "claims": material.known(story["claims"], known)}
        for story in answer.data["stories"][:count]
    ]
    stories = [story for story in stories if story["claims"]]
    if not stories:
        raise AIError("The choice of stories named no story with claims from the material. Nothing was written.")
    return stories


def material_of(story: dict, dossier: dict) -> str:
    """The claims of a story as the text every step of the guide compares with."""
    publishers = {source["id"]: source["publisher"] for source in dossier["sources"]}
    wanted = [claim for claim in dossier["claims"] if claim["id"] in story["claims"]]
    return "\n".join(f"{claim['text']} ({facts.source_of(claim, publishers)})" for claim in wanted)


def place(number: int, count: int, before: str = "") -> dict[str, str]:
    """Where a piece stands in the episode, and who begins: the speaker who did not have the last word before it."""
    lines = [line for line in before.split("\n") if line.startswith(("a:", "b:"))]
    begins = "b" if lines and lines[-1].startswith("a:") else "a"
    return {"number": str(number), "count": str(count), "begins": begins}


def orders(guide: dict, brief: dict, title: str, claims: str, today: date, where: dict | None = None) -> "Orders":
    return Orders(guide, brief, title, claims, today, where or place(1, 1))


class Orders:
    """The orders for one piece, word for word as the recipe of the guide puts them together."""

    def __init__(self, guide: dict, brief: dict, title: str, claims: str, today: date, where: dict[str, str]):
        self.guide, self.values, self.recipe = guide, settle(guide, brief["values"]), recipe(guide)
        self.today = day(today)
        self.fields = where | {"title": title, "listener": brief["listener"].strip(), "material": claims}
        self.fields |= {"extra": brief["extra"], "length": brief["length"]}
        self.fields["brief"] = self._fill(self.recipe["brief"]).strip()

    def _fill(self, template: str, **more: str) -> str:
        fields = self.fields | more
        return render(template, self.guide, self.values, fields, self.today, self.recipe["today_mark"]) + "\n"

    def plan(self, sheet: str) -> str:
        """Planned from the fact sheet. Every check compares with the claims themselves."""
        return self._fill(self.recipe["plan"], material=sheet)

    def plan_of(self, answer: str) -> str:
        """The plan without emphasis marks and without the list of what was left out."""
        return answer.replace("**", "").split(self.recipe["plan_ends_at"])[0].strip()

    def check_plan(self, plan: str) -> str:
        dropped = tuple(self.recipe["plan_check_drops"])
        kept = "\n".join(line for line in plan.split("\n") if not line.strip().startswith(dropped))
        return self._fill(self.recipe.get(CHECK_PLAN) or self.recipe["check"], text=kept)

    def check_text(self, text: str, objected: str = "") -> str:
        """`[[field objected ?]]` in the recipe is what the checks of the plan found, empty if they found nothing."""
        return self._fill(self.recipe["check"], text=text, objected=objected)

    def correct(self, text: str, findings: str) -> str:
        return self._fill(self.recipe["correct"], text=text, findings=findings.strip())

    def write(self, plan: str) -> str:
        return self._fill(self.recipe["write"], plan=plan)

    def is_fine(self, findings: str) -> bool:
        """A check ends with its verdict, so only its last line counts."""
        lines = [line.strip() for line in findings.split("\n") if line.strip()]
        return bool(lines) and lines[-1].replace("**", "") == self.recipe["nothing_to_change"]

    def can_reshape(self) -> bool:
        return bool(self.recipe.get(RESHAPE))

    def reshape(self, text: str, marked: str) -> str:
        return self._fill(self.recipe[RESHAPE], text=text, marked=marked)


def check(guide: dict, brief: dict, today: date) -> None:
    """Puts every order together once, so that a brief that does not fit the guide is refused before it costs."""
    trial = orders(guide, brief, "-", "-", today)
    trial.plan("-"), trial.check_plan("-"), trial.check_text("-"), trial.correct("-", "-"), trial.write("-")
    if trial.can_reshape():
        trial.reshape("-", "-")
    limits(guide, brief)


def make(
    story: dict,
    dossier: dict,
    guide: dict,
    brief: dict,
    claude: AI,
    models: dict,
    today: date,
    where: dict | None = None,
) -> dict:
    """One piece: fact sheet, plan, check, correct, write, check, correct, at most once new wording for outliers.

    What was corrected is checked again, and corrected at most MAX_CORRECTIONS times. What is open after that is kept
    and shown. The checks of the text are told what was objected to in the plan, so that it does not come back unseen.

    Everything that was asked and answered is kept.
    """

    def ask(step: str, model: str, order: str) -> str:
        return claude.ask(f"piece_{step}", model, SYSTEM, order, MAX_WRITTEN[step]).text.strip()

    asked = orders(guide, brief, story["title"], material_of(story, dossier), today, where)
    sheet = facts.sheet(story, dossier, claude, models["check"])
    plan = asked.plan_of(ask("plan", models["storyboard"], asked.plan(facts.as_text(sheet, dossier))))

    def until_fine(text: str, order: Callable[[str], str], tidy: Callable[[str], str] = str) -> tuple[str, list[str]]:
        """The text, corrected and checked again while a check finds something, and what every check found."""
        found = [ask("check", models["final_edit"], order(text))]
        while not asked.is_fine(found[-1]) and len(found) <= MAX_CORRECTIONS:
            text = tidy(ask("correct", models["revise"], asked.correct(text, found[-1])))
            found.append(ask("check", models["final_edit"], order(text)))
        return text, found

    plan, in_plan = until_fine(plan, asked.check_plan, asked.plan_of)
    objected = "\n\n".join(found for found in in_plan if not asked.is_fine(found))
    first = ask("write", models["write"], asked.write(plan))
    text, in_text = until_fine(first, lambda text: asked.check_text(text, objected))

    def still_open(found: list[str]) -> str:
        return "" if asked.is_fine(found[-1]) else found[-1]

    checked = text
    text, reshaped = _reshape(text, objected, limits(guide, brief), asked, ask, models)
    return story | {
        "facts": sheet, "plan": plan, "plan_findings": in_plan[0], "plan_still_open": still_open(in_plan),
        "written": first, "findings": in_text[0], "text": text,
        "corrected": checked != first, "still_open": still_open(in_text), "reshaped": reshaped,
    }  # fmt: skip


def _reshape(
    text: str, objected: str, beyond: dict, asked: "Orders", ask: Callable, models: dict
) -> tuple[str, dict | None]:
    """Has only the sentences that stand out reworded, once. The program puts them in, so the rest stays as it is.

    The text stays unchanged if that does not help, or if the check finds anything in the new sentences.
    """
    outliers = measure.measure(text, beyond)["outliers"]
    reasons: dict[str, list[str]] = {}
    for outlier in outliers:
        for sentence in outlier["sentences"]:
            if text.count(sentence) == 1:
                reasons.setdefault(sentence, []).append(outlier["reason"])
    if not reasons or not asked.can_reshape():
        return text, None
    old = list(reasons)
    marked = "\n".join(f"{at}: {sentence}\n   ({'; '.join(reasons[sentence])})" for at, sentence in enumerate(old, 1))
    answer = ask("reshape", models["revise"], asked.reshape(text, marked))
    new = {int(at): measure.SPEAKER.sub("", wording).strip() for at, wording in NUMBERED.findall(answer)}
    changes = [[old[at - 1], new[at]] for at in sorted(new) if 1 <= at <= len(old) and new[at] != old[at - 1]]
    result = text
    for before, after in changes:
        result = result.replace(before, after)
    kept = {"changes": changes, "findings": "", "used": False}
    if not changes or len(measure.measure(result, beyond)["outliers"]) >= len(outliers):
        return text, kept
    findings = ask("check", models["final_edit"], asked.check_text("\n".join(after for _, after in changes), objected))
    if not asked.is_fine(findings):
        return text, kept | {"findings": findings}
    return result, kept | {"findings": findings, "used": True}


def readable(pieces: dict) -> str:
    """The pieces one after the other, for reading. Nothing joins them yet."""
    parts = [f"# {pieces['topic']}", f"_Schreibanweisung Fassung {pieces['guide']}, {len(pieces['pieces'])} Stücke_"]
    for piece in pieces["pieces"]:
        note = "nach der Belegprüfung berichtigt" if piece["corrected"] else "unverändert nach der Belegprüfung"
        parts += [f"## {piece['title']}", piece["text"], f"_{', '.join(piece['claims'])}: {note}_"]
        if piece["corrected"]:
            parts.append(f"Befund der Belegprüfung:\n\n{piece['findings']}")
        if piece["still_open"]:
            parts.append(f"**Nach der Berichtigung noch offen:**\n\n{piece['still_open']}")
        if piece.get("plan_still_open"):
            parts.append(f"Im Plan nach der Berichtigung noch offen:\n\n{piece['plan_still_open']}")
        parts += _of_the_facts(piece["facts"]) if "facts" in piece else []
        if piece.get("reshaped"):
            used = piece["reshaped"]["used"]
            parts.append("Nach der Messung neu formuliert:" if used else "Neu formuliert, aber nicht übernommen:")
            parts += [f"- alt: {before}\n- neu: {after}" for before, after in piece["reshaped"]["changes"]]
        if "measured" in piece:
            parts.append(f"_{measure.summary(piece['measured'])}_")
            parts += [f"- Auffällig: {_named(outlier)}" for outlier in piece["measured"]["outliers"]]
    return "\n\n".join(parts) + "\n"


def _of_the_facts(sheet: dict) -> list[str]:
    """What a reader should see of the fact sheet: where sources disagree and what none of them says."""
    rows = [f"- Widerspruch in den Quellen: {entry['note']}" for entry in sheet["contradictions"]]
    rows += [f"- Nicht im Material: wer oder was {name} ist" for name in sheet["unexplained"]]
    rows += [f"- Nicht im Material: {text}" for text in sheet["missing"]]
    return ["\n".join(rows)] if rows else []


def _named(outlier: dict) -> str:
    return ": ".join([outlier["reason"], *[" / ".join(outlier["sentences"])] * bool(outlier["sentences"])])


def describe(pieces: dict) -> str:
    corrected = sum(piece["corrected"] for piece in pieces["pieces"])
    still = sum(bool(piece["still_open"]) for piece in pieces["pieces"])
    words = sum(len(piece["text"].split()) for piece in pieces["pieces"])
    outliers = [(piece["title"], _named(one)) for piece in pieces["pieces"] for one in piece["measured"]["outliers"]]
    return (
        f"Pieces: {len(pieces['pieces'])}, written with version {pieces['guide']} of the writing guide, "
        f"{words} words in all, {corrected} corrected after the check against the material, "
        f"{still} with findings still open, {len(outliers)} outliers in what was measured"
        + "".join(f"\n  {title}: {text}" for title, text in outliers)
    )
