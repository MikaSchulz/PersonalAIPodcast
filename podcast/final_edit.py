"""The final edit: a fresh look at the finished script, its quality and every fact in it.

The editor sees the script, the material and the order, but not how the script came about. Wrong or
unsupported statements are corrected right away and with a reason. Weak passages are revised once by
the writer. Then everything that changed is checked again, and what is still unsupported is cut.
Rules: docs/quality.md and docs/decisions/0016.
"""

import re
from datetime import date

from podcast import material, script
from podcast.ai import Claude
from podcast.prompting import TEXT, bullets, list_of, object_of, one_of, system_prompt

CRITERIA = {
    "open_question": "an open question at the start, answered later",
    "key_points": "key points that stand out",
    "examples": "a concrete example for every key point",
    "listener_questions": "at least two likely questions, one of them critical, answered right away",
    "return": "key points that return in a new way",
    "closing_question": "a closing question with a pause and an answer",
    "no_filler": "no repetition and nothing that could be cut",
    "variety": "sections that work differently",
    "audience": "a conversation the listener is part of",
}
# These cannot be shown with one passage, because they are about the whole script.
WITHOUT_QUOTE = ("no_filler", "variety")
NOT_BACKED = "nicht belegt"
MET, MISSING, UNPROVEN = "met", "missing", "unproven"

SUPPORTED = "supported"
VERDICTS = (SUPPORTED, "unsupported", "contradicts", "overstated", "doubtful")

EDIT_SCHEMA = object_of(
    facts=list_of(object_of(line=TEXT, statement=TEXT, claims=list_of(TEXT), verdict=one_of(*VERDICTS), note=TEXT)),
    corrections=list_of(object_of(line=TEXT, replacement=TEXT, reason=TEXT)),
    criteria=list_of(object_of(name=one_of(*CRITERIA), met={"type": "boolean"}, quote=TEXT, missing=TEXT)),
)


def edit(order: dict, dossier: dict, draft: dict, claude: Claude, model: str, today: date) -> dict:
    """Checks the whole script. Returns it with corrected facts, and what the editor found."""
    everything = list(range(1, len(draft["sections"]) + 1))
    room = round(8_000 + 600 * order["length_minutes"])
    return _examine(
        "final_edit", order, dossier, draft, everything, list(CRITERIA), claude, model, today, room, cut=False
    )


def weaknesses(edited: dict) -> list[str]:
    """What the writer should improve."""
    return [
        f"{CRITERIA[name]}: {entry['missing'] or 'not met'}"
        for name, entry in edited["quality"].items()
        if entry["status"] == MISSING
    ]


def to_check(edited: dict, revised: list[int]) -> list[int]:
    """The numbers of the sections that nobody has checked in their present form."""
    return sorted({*revised, *edited["corrected"], *(entry["section"] for entry in edited["unsettled"])})


def check_changes(
    order: dict,
    dossier: dict,
    edited: dict,
    revised: dict,
    sections: list[int],
    claude: Claude,
    model: str,
    today: date,
) -> dict:
    """Checks the changed sections once more and returns the final script."""
    was_revised = revised != edited["script"]
    text = _text(revised)
    criteria = [
        name
        for name, entry in edited["quality"].items()
        # A revision can also take away what was good before
        if entry["status"] != MET or (was_revised and (name in WITHOUT_QUOTE or not _contains(text, entry["quote"])))
    ]
    room = round(4_000 + 300 * order["length_minutes"])
    checked = _examine(
        "check_changes", order, dossier, revised, sections, criteria, claude, model, today, room, cut=True
    )
    return finish(
        {
            "script": checked["script"],
            "quality": edited["quality"] | checked["quality"],
            "facts": [entry for entry in edited["facts"] if entry["section"] not in sections] + checked["facts"],
            "corrections": edited["corrections"] + checked["corrections"],
            "unsettled": checked["unsettled"],
        },
        dossier,
    )


def finish(edited: dict, dossier: dict, unchecked: bool = False) -> dict:
    """The final script with the result of the check. What is still missing is named.

    Lines with a statement that nobody could settle are cut. `unchecked` says that the corrections
    were not checked again.
    """
    lost = {(entry["section"], entry["text"]): entry for entry in edited["unsettled"]}
    sections = [
        section | {"lines": [line for line in section["lines"] if (number, line["text"]) not in lost]}
        for number, section in enumerate(edited["script"]["sections"], 1)
    ]
    cut = [
        {"section": number, "before": text, "after": "", "reason": entry["note"] or NOT_BACKED}
        for (number, text), entry in lost.items()
    ]
    result = script.with_sections(edited["script"], sections, dossier)
    gaps = [
        f"{CRITERIA[name]}: {entry['missing'] or 'not met'}"
        if entry["status"] == MISSING
        else f"{CRITERIA[name]}: the check did not name a passage that shows it"
        for name, entry in edited["quality"].items()
        if entry["status"] != MET
    ]
    if unchecked:
        gaps.append("the corrections were not checked again")
    compared = {entry["section"] for entry in edited["facts"]}
    for number, section in enumerate(result["sections"], 1):
        if not any(line["text"] for line in section["lines"]):
            gaps.append(f"section {number} has no text left")
        elif section["claims"] and number not in compared:
            gaps.append(f"section {number}: the check did not compare any fact")
    return result | {
        "quality": edited["quality"],
        "facts": edited["facts"],
        "corrections": edited["corrections"] + cut,
        "gaps": result["gaps"] + gaps,
    }


def describe(final: dict) -> str:
    met = sum(entry["status"] == MET for entry in final["quality"].values())
    return (
        f"Checked: {met} of {len(CRITERIA)} quality criteria met, {len(final['facts'])} facts compared with the "
        f"material, {len(final['corrections'])} passages corrected"
    )


def _examine(
    step: str,
    order: dict,
    dossier: dict,
    examined: dict,
    sections: list[int],
    criteria: list[str],
    claude: Claude,
    model: str,
    today: date,
    room: int,
    cut: bool,
) -> dict:
    """Has these sections compared with the material and these criteria judged, and applies the corrections.

    With `cut`, a line with an unsupported statement that was not corrected is taken out.
    """
    prompt = (
        f"{script.briefing(order, dossier, today)}\n\n{script.listing(examined)}\n\n"
        f"<compare_facts_in_sections>{', '.join(map(str, sections))}</compare_facts_in_sections>\n"
        f"<judge_criteria>{', '.join(criteria) or 'none'}</judge_criteria>\n"
        f"<figures_not_in_the_claims>\n{bullets(_strange_figures(examined, dossier, sections))}\n"
        "</figures_not_in_the_claims>"
    )
    answer = claude.ask(step, model, system_prompt("final_edit"), prompt, room, schema=EDIT_SCHEMA).data

    places = {
        f"{number}.{place}": (number, line)
        for number, section in enumerate(examined["sections"], 1)
        for place, line in enumerate(section["lines"], 1)
        if number in sections and line["speaker"] != script.PAUSE
    }
    existing = {claim["id"] for claim in script.usable_claims(dossier)}
    corrections = {}
    for entry in answer["corrections"]:
        name = entry["line"].strip("[] ")
        if name in places and entry["replacement"].strip() != places[name][1]["text"]:
            corrections.setdefault(name, (entry["replacement"].strip(), entry["reason"]))

    facts, unsettled = [], []
    for entry in answer["facts"]:
        name = entry["line"].strip("[] ")
        if name not in places:
            continue
        claims = material.known(entry["claims"], existing)
        # "Supported" without saying by what is no proof
        verdict = "unsupported" if entry["verdict"] == SUPPORTED and not claims else entry["verdict"]
        fact = {"section": places[name][0], "statement": entry["statement"], "claims": claims, "verdict": verdict}
        facts.append(fact | {"note": entry["note"]})
        if verdict != SUPPORTED and name not in corrections:
            if cut:
                corrections[name] = ("", entry["note"] or NOT_BACKED)
            else:
                unsettled.append(facts[-1] | {"text": places[name][1]["text"]})

    changed = []
    for number, section in enumerate(examined["sections"], 1):
        lines = []
        for place, line in enumerate(section["lines"], 1):
            text = corrections.get(f"{number}.{place}", (line["text"],))[0]
            if text or line["speaker"] == script.PAUSE:
                lines.append(line | {"text": text})
        found = [claim for fact in facts if fact["section"] == number for claim in fact["claims"]]
        changed.append(section | {"lines": lines, "claims": list(dict.fromkeys(section["claims"] + found))})
    return {
        "script": script.with_sections(examined, changed, dossier),
        "quality": _quality(answer["criteria"], criteria, examined),
        "facts": facts,
        "corrections": [
            {"section": places[name][0], "before": places[name][1]["text"], "after": after, "reason": reason}
            for name, (after, reason) in corrections.items()
        ],
        "corrected": sorted({places[name][0] for name in corrections}),
        "unsettled": unsettled,
    }


def _quality(entries: list[dict], wanted: list[str], examined: dict) -> dict[str, dict]:
    """The verdict per criterion. A quote that is not in the script proves nothing."""
    text = _text(examined)
    given = {entry["name"]: entry for entry in entries}
    quality = {}
    for name in wanted:
        entry = given.get(name)
        if entry is None:
            quality[name] = {"status": UNPROVEN, "quote": "", "missing": ""}
            continue
        proven = name in WITHOUT_QUOTE or _contains(text, entry["quote"])
        status = MISSING if not entry["met"] else MET if proven else UNPROVEN
        quality[name] = {"status": status, "quote": entry["quote"], "missing": entry["missing"]}
    return quality


def _text(examined: dict) -> str:
    return _plain(" ".join(line["text"] for section in examined["sections"] for line in section["lines"]))


def _contains(text: str, quote: str) -> bool:
    """Whether all parts of a quote are in the text. The parts may be joined with dots."""
    parts = [part for part in map(_plain, re.split(r"…|\.\.\.|\[|\]", quote)) if part]
    return bool(parts) and all(part in text for part in parts)


def _plain(text: str) -> str:
    """Only letters and digits, so that different quotation marks or spaces do not matter."""
    return " ".join(re.findall(r"\w+", text.lower()))


def _strange_figures(examined: dict, dossier: dict, sections: list[int]) -> list[str]:
    """Figures that no claim of their section contains. Often only rounded, but worth a look."""
    texts = {claim["id"]: claim["text"] for claim in dossier["claims"]}
    found = []
    for number in sections:
        section = examined["sections"][number - 1]
        backed = {figure for claim in section["claims"] for figure in _figures(texts[claim])}
        for place, line in enumerate(section["lines"], 1):
            found += [f"[{number}.{place}] {figure}" for figure in _figures(line["text"]) if figure not in backed]
    return found


def _figures(text: str) -> list[str]:
    """Figures written with digits, without separators for thousands."""
    return [re.sub(r"[.,\s](?=\d{3}(?!\d))", "", figure) for figure in re.findall(r"\d+(?:[.,]\d+)*", text)]
