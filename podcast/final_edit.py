"""The final edit: a fresh look at the finished script, its facts and how it works as a whole.

The editor sees the script, the material and the order, but not how the script came about. It marks
statements that the material does not back and gives a few pieces of advice. It does not rewrite:
the writer repairs once, and what is still unsupported in the repaired sections is cut.
Rules: docs/quality.md and docs/decisions/0030.
"""

import re
from datetime import date

from podcast import costs, material, script, styles
from podcast.ai import AI
from podcast.prompting import TEXT, bullets, list_of, object_of, one_of, system_prompt

# What the check reports as seen. It is information for the listener and leads to no rewrite.
CRITERIA = {
    "open_question": "an open question at the start, answered later",
    "key_points": "key points that stand out",
    "examples": "key points made concrete at the level of the listener",
    "listener_questions": "likely questions of the listener, one of them critical, answered",
    "return": "the most important key point returns in a new way",
    "closing_question": "a closing question with a pause and an answer",
    "no_filler": "no repetition and nothing that could be cut",
    "variety": "sections that work differently",
    "audience": "spoken to someone, not read out",
    "by_ear": "easy to follow by ear",
    "tact": "no joke about people who were hurt",
}
MAX_ADVICE = 3
KEY_POINTS = 0  # stands for the key points where sections are counted from 1
NOT_BACKED = "nicht belegt"
NOT_SORTED = "von der Prüfung nicht eingeordnet"
NO_BACKGROUND = "Zahlen und Daten sind kein Hintergrundwissen"
NO_STATEMENT = "no statement"
# What a program can recognise as a figure or a date. Small numbers in words ("zwei Kammern") are left to the checker.
FIGURE_OR_DATE = re.compile(
    r"hundert|tausend|million|milliarde|billion|prozent|\b(januar|februar|märz|april|juni|juli|august|september"
    r"|oktober|november|dezember)\b",
    re.IGNORECASE,
)
LINE_NAME = re.compile(r"k\d+|\d+\.\d+")

SUPPORTED, BACKGROUND = "supported", "background"
PROBLEMS = ("unsupported", "contradicts", "overstated", "doubtful")

# Only problems get a sentence. With one for every fact, the first real run hit its token limit.
CHECK_SCHEMA = object_of(
    supported=list_of(object_of(line=TEXT, claims=list_of(TEXT))),
    background=list_of(TEXT),
    no_statement=list_of(TEXT),
    problems=list_of(
        object_of(line=TEXT, statement=TEXT, claims=list_of(TEXT), verdict=one_of(*PROBLEMS), reason=TEXT)
    ),
    advice=list_of(object_of(section={"type": "integer"}, text=TEXT)),
    criteria_met=list_of(one_of(*CRITERIA)),
)


def edit(order: dict, dossier: dict, draft: dict, claude: AI, model: str, today: date) -> dict:
    """Checks the whole script. Returns what the editor marked, and the script with the claims it found."""
    everything = list(range(KEY_POINTS, len(draft["sections"]) + 1))
    room = costs.final_edit_room(order["length_minutes"])
    return _examine("final_edit", order, dossier, draft, everything, True, claude, model, today, room)


def marked(edited: dict) -> list[str]:
    """What the writer should repair, in the words of the editor."""
    facts = [
        f"[{mark['line']}] {mark['verdict']}: {mark['statement']}. {mark['reason']}".strip() for mark in edited["marks"]
    ]
    advice = [
        f"{'the whole script' if entry['section'] == KEY_POINTS else 'section ' + str(entry['section'])}: "
        f"{entry['text']}"
        for entry in edited["advice"]
    ]
    return facts + advice


def check_changes(
    order: dict,
    dossier: dict,
    edited: dict,
    repaired: dict,
    changed: list[int],
    claude: AI,
    model: str,
    today: date,
) -> dict:
    """Compares the repaired sections once more and returns the final script."""
    room = costs.check_changes_room(order["length_minutes"])
    checked = _examine("check_changes", order, dossier, repaired, changed, False, claude, model, today, room)
    facts = [fact for fact in edited["facts"] if fact["section"] not in changed] + checked["facts"]
    # Nobody looks after this check. A new line that it did not sort has not been checked by anyone.
    before = _texts(edited["script"])
    unseen = [
        line | {"verdict": "unsupported", "statement": NOT_SORTED, "reason": NOT_SORTED}
        for line in checked["unsorted"]
        if (line["section"], line["text"]) not in before
    ]
    return finish(edited, dossier, checked["script"], facts, edited["marks"] + checked["marks"] + unseen)


def finish(
    edited: dict,
    dossier: dict,
    repaired: dict | None = None,
    facts: list[dict] | None = None,
    marks: list[dict] | None = None,
    unchecked: bool = False,
) -> dict:
    """The final script with the result of the check. What is still missing is named.

    Without `repaired`, the script is the one the editor saw. A marked line that is still there is
    cut. `unchecked` says that a repair was made but could not be checked, and is left out.
    """
    checked = repaired or edited["script"]
    facts = edited["facts"] if facts is None else facts
    marks = edited["marks"] if marks is None else marks
    left = {(mark["section"], mark["text"]): mark for mark in marks}
    points = [point for point in checked["key_points"] if (KEY_POINTS, point["text"]) not in left]
    kept = {point["id"] for point in points}
    sections = [
        section
        | {
            "lines": _cut(section["lines"], number, left, checked["format"] == "dialogue"),
            "key_points": [point for point in section["key_points"] if point in kept],
        }
        for number, section in enumerate(checked["sections"], 1)
    ]
    there = _texts(checked)
    corrections = [
        {
            "section": mark["section"],
            "before": mark["text"],
            "after": "",
            "rewritten": (mark["section"], mark["text"]) not in there,
            "reason": mark["reason"] or NOT_BACKED,
        }
        for mark in left.values()
    ]
    result = script.with_sections(checked | {"key_points": points}, sections, dossier)

    gaps = [f"the check did not see: {CRITERIA[name]}" for name in CRITERIA if name not in edited["quality"]]
    still = _texts(checked) - set(left)  # before lines of the same host were joined
    unsorted = [line for line in edited.get("unsorted", []) if (line["section"], line["text"]) in still]
    if unsorted:
        places = "; ".join(f"section {line['section']}: {line['text'][:60]}" for line in unsorted)
        gaps.append(f"the check did not sort these lines: {places}")
    if edited.get("lost"):
        gaps.append(f"the check named problems in lines that do not exist: {', '.join(edited['lost'])}")
    if unchecked:
        gaps.append("the repair could not be checked and was left out")
    compared = {fact["section"] for fact in facts}
    if KEY_POINTS not in compared:
        gaps.append("the check did not compare the key points")
    for number, section in enumerate(result["sections"], 1):
        if not any(line["text"] for line in section["lines"]):
            gaps.append(f"section {number} has no text left")
        elif section["claims"] and number not in compared:
            gaps.append(f"section {number}: the check did not compare any fact")
    return result | {
        "quality": {name: name in edited["quality"] for name in CRITERIA},
        "advice": edited["advice"],
        "facts": facts,
        "corrections": corrections,
        "gaps": result["gaps"] + gaps,
    }


def describe(final: dict) -> str:
    cut = sum(not entry["rewritten"] for entry in final["corrections"])
    return (
        f"Checked: {len(final['facts'])} passages compared with the material, "
        f"{len(final['corrections']) - cut} rewritten and {cut} cut after a mark, "
        f"{sum(final['quality'].values())} of {len(CRITERIA)} quality criteria seen as met"
    )


def _examine(
    step: str,
    order: dict,
    dossier: dict,
    examined: dict,
    sections: list[int],
    whole: bool,
    claude: AI,
    model: str,
    today: date,
    room: int,
) -> dict:
    """Has these sections compared with the material and, with `whole`, the script judged as a whole."""
    names = ["key points" if number == KEY_POINTS else str(number) for number in sections]
    prompt = (
        f"{script.briefing(order, dossier, today)}\n\n{script.listing(examined)}\n\n"
        f"<compare_facts_in_sections>{', '.join(names)}</compare_facts_in_sections>\n"
        f"<judge_the_whole>{'yes' if whole else 'no'}</judge_the_whole>\n"
        f"<figures_not_in_the_claims>\n{bullets(_strange_figures(examined, dossier, sections))}\n"
        "</figures_not_in_the_claims>"
    )
    system = system_prompt("final_edit", style=styles.of(order)["final_edit"])
    answer = claude.ask(step, model, system, prompt, room, schema=CHECK_SCHEMA).data

    places = {
        f"{number}.{place}": (number, line["text"])
        for number, section in enumerate(examined["sections"], 1)
        for place, line in enumerate(section["lines"], 1)
        if number in sections and line["speaker"] != script.PAUSE
    }
    if KEY_POINTS in sections:
        places |= {point["id"]: (KEY_POINTS, point["text"]) for point in examined["key_points"]}
    existing = {claim["id"] for claim in script.usable_claims(dossier)}

    empty = {"statement": "", "claims": [], "reason": ""}
    figures_in_claims = {figure for claim in script.usable_claims(dossier) for figure in _figures(claim["text"])}
    # The strictest list first: a line that is listed as wrong and as fine is wrong, and one that is
    # listed as a statement and as none is a statement
    listed = (
        answer["problems"]
        + [empty | entry | {"verdict": SUPPORTED} for entry in answer["supported"]]
        + [empty | {"line": line, "verdict": BACKGROUND} for line in answer["background"]]
        + [empty | {"line": line, "verdict": NO_STATEMENT} for line in answer["no_statement"]]
    )
    # The checker may write "Zeile 2.1" or "2.1-2.2"
    entries = [(entry, LINE_NAME.findall(entry["line"])) for entry in listed]
    lost = [
        entry["line"]
        for entry, names in entries
        if entry["verdict"] in PROBLEMS and not any(name in places for name in names)
    ]
    facts, marks, seen = [], [], set()
    for entry, name in [(entry, name) for entry, names in entries for name in names]:
        if name not in places or name in seen:
            continue
        seen.add(name)
        if entry["verdict"] == NO_STATEMENT:
            continue
        section, text = places[name]
        claims = material.known(entry["claims"], existing)
        # "Supported" without saying by what is no proof
        verdict = "unsupported" if entry["verdict"] == SUPPORTED and not claims else entry["verdict"]
        if verdict == BACKGROUND and _own_figure(text, figures_in_claims):
            verdict, entry = "unsupported", entry | {"statement": NO_BACKGROUND, "reason": NO_BACKGROUND}
        fact = {"section": section, "line": name, "statement": entry["statement"], "claims": claims}
        facts.append(fact | {"verdict": verdict, "note": entry["reason"]})
        if verdict in PROBLEMS:
            mark = {"section": section, "line": name, "text": text, "verdict": verdict}
            marks.append(mark | {"statement": entry["statement"] or NOT_BACKED, "reason": entry["reason"]})

    changed = []
    for number, section in enumerate(examined["sections"], 1):
        found = [claim for fact in facts if fact["section"] == number for claim in fact["claims"]]
        changed.append(section | {"claims": list(dict.fromkeys(section["claims"] + found))})
    count = len(examined["sections"])
    advice = [
        {"section": entry["section"] if 0 <= entry["section"] <= count else KEY_POINTS, "text": entry["text"].strip()}
        for entry in answer["advice"]
        if entry["text"].strip()
    ]
    return {
        "script": script.with_sections(examined, changed, dossier),
        "facts": facts,
        "marks": marks,
        "unsorted": [
            {"section": section, "line": name, "text": text}
            for name, (section, text) in places.items()
            if name not in seen
        ],
        "lost": lost,
        "advice": advice[:MAX_ADVICE] if whole else [],
        "quality": [name for name in CRITERIA if name in answer["criteria_met"]] if whole else [],
    }


def _cut(lines: list[dict], number: int, left: dict, dialogue: bool) -> list[dict]:
    kept = [line for line in lines if (number, line["text"]) not in left]
    return _joined(kept) if dialogue and len(kept) < len(lines) else kept


def _own_figure(text: str, figures_in_claims: set[str]) -> bool:
    """A figure or date that the claims do not contain. A figure from the claims may be explained as background."""
    return any(figure not in figures_in_claims for figure in _figures(text)) or bool(
        FIGURE_OR_DATE.search(re.sub(r"\d", "", text))
    )


def _joined(lines: list[dict]) -> list[dict]:
    """After a cut the same host may speak twice in a row. Both lines become one."""
    joined: list[dict] = []
    for line in lines:
        last = joined[-1] if joined else None
        if last and line["text"] and last["text"] and last["speaker"] == line["speaker"] != script.PAUSE:
            joined[-1] = last | {"text": f"{last['text']} {line['text']}"}
        else:
            joined.append(line)
    return joined


def _texts(examined: dict) -> set[tuple[int, str]]:
    """Every key point and line with the number of its section."""
    return {(KEY_POINTS, point["text"]) for point in examined["key_points"]} | {
        (number, line["text"]) for number, section in enumerate(examined["sections"], 1) for line in section["lines"]
    }


def _strange_figures(examined: dict, dossier: dict, sections: list[int]) -> list[str]:
    """Figures that no claim of their section contains. Often only rounded, but worth a look."""
    texts = {claim["id"]: claim["text"] for claim in dossier["claims"]}
    found = []
    for point in examined["key_points"] if KEY_POINTS in sections else ():
        backed = {figure for claim in point["claims"] for figure in _figures(texts[claim])}
        found += [f"[{point['id']}] {figure}" for figure in _figures(point["text"]) if figure not in backed]
    for number in filter(None, sections):
        section = examined["sections"][number - 1]
        backed = {figure for claim in section["claims"] for figure in _figures(texts[claim])}
        for place, line in enumerate(section["lines"], 1):
            found += [f"[{number}.{place}] {figure}" for figure in _figures(line["text"]) if figure not in backed]
    return found


def _figures(text: str) -> list[str]:
    """Figures written with digits, without separators for thousands."""
    return [re.sub(r"[.,\s](?=\d{3}(?!\d))", "", figure) for figure in re.findall(r"\d+(?:[.,]\d+)*", text)]
