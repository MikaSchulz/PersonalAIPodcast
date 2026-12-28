"""Writes the script from the storyboard and the dossier and keeps track of what each section is based on.

A script consists of sections with spoken lines. Every section names the key points and claims it
covers, so a marked moment can be traced back later. Claims and sources that do not exist are taken
out here. Whether the lines really say what the claims say is checked by the final edit, and the
writer repairs once what it marked.
Rules: docs/quality.md, docs/decisions/0011, 0016 and 0030.
"""

import re
from collections.abc import Callable
from datetime import date

from podcast import material, planning, styles
from podcast.ai import AI, AnswerError
from podcast.prompting import TEXT, bullets, list_of, object_of, one_of, system_prompt, wish

FIRST, SECOND, PAUSE = "a", "b", "pause"
SPEAKER_NAMES = {FIRST: "A", SECOND: "B"}
OPENING, CLOSING, BRIEFS = "opening", "closing", "briefs"
FORMS = (OPENING, "story", "explanation", "example", "question", "comparison", "objection", BRIEFS, CLOSING)

MIN_KEY_POINTS, MAX_KEY_POINTS = 2, 4
# How far the length may be off. A script that says everything in less is fine: filling it up is worse than
# ending early. In both measured runs the writer delivered 82 to 83% of the length.
TOO_LONG, TOO_SHORT = 0.1, 0.3
# Without this, "not given" is read as "knows nothing", and the episode explains everything.
NO_PRIOR_KNOWLEDGE = "not given. Assume an informed adult who follows the news and knows its common terms"
CHARACTERS_PER_WORD = 6.3  # spoken German including the space, assumed

SECTION = {
    "title": TEXT,
    "form": one_of(*FORMS),
    "key_points": list_of({"type": "integer"}),
    "claims": list_of(TEXT),
    "lines": list_of(object_of(speaker=one_of(FIRST, SECOND, PAUSE), text=TEXT)),
}
SCRIPT_SCHEMA = object_of(
    title=TEXT,
    key_points=list_of(object_of(text=TEXT, claims=list_of(TEXT))),
    sections=list_of(object_of(**SECTION)),
)
NUMBER = {"type": "integer"}
CHANGE_SCHEMA = object_of(
    key_points=list_of(object_of(number=NUMBER, text=TEXT, claims=list_of(TEXT))),
    sections=list_of(object_of(number=NUMBER, **SECTION)),
)


def write(order: dict, dossier: dict, storyboard: str, claude: AI, model: str, today: date, target: int) -> dict:
    """Returns the script with about `target` characters, written from the storyboard as the writer gets it.

    `order` must include what the profile says about the listener.
    """
    prompt = f"{briefing(order, dossier, today)}\n\n{storyboard}"
    answer = claude.ask(
        "write",
        model,
        _instructions(target, order),
        prompt,
        _max_written(order),
        schema=SCRIPT_SCHEMA,
    ).data
    usable = {claim["id"] for claim in usable_claims(dossier)}
    key_points = [
        {"id": f"k{number}", "text": point["text"], "claims": material.known(point["claims"], usable)}
        for number, point in enumerate(answer["key_points"][:MAX_KEY_POINTS], 1)
    ]
    sections = [_section(section, usable, len(key_points)) for section in answer["sections"]]
    sections = [section for section in sections if _spoken([section])]
    if not key_points or not sections:
        raise AnswerError("The script has no key points or no text.")
    return _complete(
        {
            "title": answer["title"],
            "format": order["format"],
            "kind": dossier["kind"],
            "key_points": key_points,
            "sections": sections,
        },
        dossier,
        target,
    )


def length_is_off(script: dict) -> bool:
    target = script["target_characters"]
    return not (1 - TOO_SHORT) * target <= script["characters"] <= (1 + TOO_LONG) * target


def findings(script: dict) -> list[str]:
    """What a program can see and the writer can repair."""
    found = list(script["gaps"])
    target, current = script["target_characters"], script["characters"]
    if length_is_off(script):
        found[-1] = (  # the last gap is the length
            f"The script has {current:,} characters instead of {target:,}. Make it "
            + (
                f"about {current - target:,} characters shorter. "
                if current > target
                else f"at least {round((1 - TOO_SHORT) * target) - current:,} characters longer. "
            )
            + "Shorten where "
            "the listener would miss least. Lengthen only with a claim that is not "
            "used yet or with assessment the claims carry, never with repetition."
        )
    return found


# Habits of generated text that a program can count. One of them is fine, a row of them is a tic.
# The writer is not told them beforehand: a list of bans tends to bring in what it bans. A style names
# the habits that count for it.
AGREEING = re.compile(
    r"^(genau|ja|richtig|eben|stimmt|exakt|absolut|korrekt|so ist es)\b\s*[.,!](?!\s*(aber|nur|doch)\b)", re.IGNORECASE
)
IMAGINE = re.compile(r"\bstell(e|t)?\s+(dir|euch)\b.{0,40}\bvor\b", re.IGNORECASE)
# not after a day such as 22. Dezember
SENTENCE_END = re.compile(r"(?<=[.!?])(?<!\b\d\.)(?<!\b\d\d\.)\s+(?=[A-ZÄÖÜ])")
COMMA = re.compile(r"(?<!\d),|,(?!\d)")  # not the comma in 2,3 Prozent


def _nested(text: str) -> bool:
    """A sentence with three or more commas."""
    return any(len(COMMA.findall(sentence)) >= 3 for sentence in SENTENCE_END.split(text))


# name: what the writer is told, how a line is recognised, and above which share of the lines it is a habit
HABITS = {
    "agreeing": (
        "start by agreeing, such as Genau or Stimmt. Delete the agreement where the line works without it",
        lambda text: bool(AGREEING.search(text)),
        1 / 15,
    ),
    "summing_up": (
        "start with Also and sum up what was just said. Delete what only repeats",
        lambda text: text.lower().startswith("also "),
        1 / 25,
    ),
    "nested": (
        "have a sentence with three or more commas. Split a nested sentence into main clauses, a plain list may stay",
        _nested,
        1 / 10,
    ),
    "imagine": (
        "ask the listener to imagine something (Stell dir vor). Keep at most one",
        lambda text: bool(IMAGINE.search(text)),
        1 / 100,
    ),
}


def habits(script: dict, which: list[str], sections: set[int] | None = None) -> list[str]:
    """Turns of phrase that come too often, each with its lines. For the writer, when a repair is made anyway.

    With `sections`, only lines in these sections are named, so that no section is rewritten for a habit alone.
    """
    lines = [
        (f"{number}.{place}", line["text"])
        for number, section in enumerate(script["sections"], 1)
        for place, line in enumerate(section["lines"], 1)
        if line["text"]
    ]
    found = []
    for what, found_in, share in (HABITS[name] for name in which):
        places = [name for name, text in lines if found_in(text)]
        often = len(places) > max(1, share * len(lines))
        places = [name for name in places if sections is None or int(name.split(".")[0]) in sections]
        if often and places:
            found.append(f"{len(places)} of {len(lines)} lines {what}: {', '.join(places)}")
    return found


def repair(
    order: dict, dossier: dict, storyboard: str, script: dict, marked: list[str], claude: AI, model: str, today: date
) -> tuple[dict, list[int]]:
    """Has the writer mend what was marked. Returns the script and the numbers of the changed sections.

    0 stands for the key points.
    """
    task = (
        "The script exists already. An editor who does not know how it came about, and a program, marked this:\n"
        f"{bullets(marked)}\n\n"
        "Rewrite the sections concerned, each as a whole, so that the conversation still joins: every question "
        "gets its answer and nobody is mentioned who was not introduced. Keep the way the section is delivered. "
        "For a marked statement: say it as the claim has it, weaken it, name who says it, or leave it out and "
        "tell something else from the claims instead. Leave alone what was not marked, and add no reactions, "
        "confirmations or repetitions. A section may get shorter, and gets longer only if the length is marked. "
        "Where a program counted a habit of speech: delete or simplify, and put no other flourish in its place. "
        "Return only the sections you change, complete and with their number, and do not add or remove "
        "sections. Return a key point only if it is marked, with its number, otherwise leave `key_points` empty."
    )
    prompt = f"{briefing(order, dossier, today)}\n\n{storyboard}\n\n{listing(script)}\n\n{task}"
    system = _instructions(script["target_characters"], order)
    answer = claude.ask("revise", model, system, prompt, _max_written(order), schema=CHANGE_SCHEMA).data
    known = {claim["id"] for claim in usable_claims(dossier)}
    points, sections, changed = list(script["key_points"]), list(script["sections"]), set()
    for rewritten in answer["key_points"]:
        number, text = rewritten["number"], rewritten["text"].strip()
        if 1 <= number <= len(points) and text:
            claims = material.known(rewritten["claims"], known)
            points[number - 1] = points[number - 1] | {"text": text, "claims": claims}
            changed.add(0)
    for rewritten in answer["sections"]:
        section, number = _section(rewritten, known, len(points)), rewritten["number"]
        if 1 <= number <= len(sections) and _spoken([section]):
            sections[number - 1] = section
            changed.add(number)
    result = with_sections(script | {"key_points": points}, sections, dossier)
    # A repair that breaks something a program can see is worse than none
    if not set(_missing(result)) <= set(_missing(script)):
        return script, []
    return result, sorted(changed)


def with_sections(script: dict, sections: list[dict], dossier: dict) -> dict:
    """The script with these sections, and everything that follows from them worked out again."""
    return _complete(script | {"sections": sections}, dossier, script["target_characters"])


def listing(script: dict) -> str:
    """The finished script for the AI. Every line has a number such as 3.2."""
    listed = []
    for number, section in enumerate(script["sections"], 1):
        lines = "\n".join(
            f"[{number}.{place}] {'(pause)' if line['speaker'] == PAUSE else line['speaker'] + ': ' + line['text']}"
            for place, line in enumerate(section["lines"], 1)
        )
        listed.append(
            f'<section number="{number}" form="{section["form"]}" characters="{_spoken([section])}" '
            f'key_points="{", ".join(section["key_points"])}" claims="{", ".join(section["claims"])}">\n'
            f"{section['title']}\n{lines}\n</section>"
        )
    key_points = "\n".join(f"{point['id']}: {point['text']}" for point in script["key_points"])
    sections = "\n\n".join(listed)
    return f"<finished_script>\n<key_points>\n{key_points}\n</key_points>\n\n{sections}\n</finished_script>"


def without_sources(dossier: dict, refused: Callable[[str], bool]) -> dict:
    """The dossier without sources that went on one of our lists after they were read."""
    gone = {source["id"] for source in dossier["sources"] if refused(source["url"])}
    lost = {claim["id"] for claim in dossier["claims"] if claim["source"] in gone}
    return dossier | {
        "sources": [source for source in dossier["sources"] if source["id"] not in gone],
        "claims": [claim for claim in dossier["claims"] if claim["id"] not in lost],
        "contradictions": [entry for entry in dossier["contradictions"] if not lost & set(entry["claims"])],
        "questions": [entry for entry in dossier["questions"] if not lost & set(entry["claims"])],
    }


def describe(script: dict) -> str:
    """Says in a few lines what was written and what is missing."""
    percent = round(100 * script["characters"] / script["target_characters"])
    rows = [
        f"Script: {script['title']}",
        f"Length: {script['characters']:,} characters, {percent}% of the target",
        "Key points:",
        *(f"  {number}. {point['text']}" for number, point in enumerate(script["key_points"], 1)),
        f"Sources used: {len(script['sources'])}, claims from the AI's own knowledge: {len(script['own_knowledge'])}",
        *(f"Not as it should be: {gap}" for gap in script["gaps"]),
    ]
    return "\n".join(rows)


def readable(script: dict) -> str:
    """The script as a German text file for reading, with key points and sources."""
    parts = [f"# {script['title']}", "## Kernpunkte"]
    parts.append("\n".join(f"{number}. {point['text']}" for number, point in enumerate(script["key_points"], 1)))
    for section in script["sections"]:
        basis = ", ".join(section["key_points"] + section["claims"])
        parts += [f"## {section['title']}", _lines(section, "\n\n"), f"_{section['form']}: {basis or 'ohne Aussagen'}_"]
    parts.append("## Quellen")
    sources = [
        f"- {source['publisher']}: [{source['title']}]({source['url']}), {source['published'] or 'ohne Datum'}"
        for source in script["sources"]
    ]
    if script["own_knowledge"]:
        numbers = ", ".join(script["own_knowledge"])
        sources.append(f"- Eigenes Wissen der KI, nicht durch eine Quelle belegt: {numbers}")
    parts.append("\n".join(sources) or "Keine.")
    if "corrections" not in script:
        parts.insert(1, "**Noch nicht geprüft:** Fakten und Qualität hat noch niemand kontrolliert.")
    elif script["corrections"]:
        parts += ["## Korrekturen", "\n".join(_correction(entry) for entry in script["corrections"])]
    if script.get("advice"):
        advice = [
            f"{'Abschnitt ' + str(entry['section']) if entry['section'] else 'Ganzes Skript'}: {entry['text']}"
            for entry in script["advice"]
        ]
        parts += ["## Rat der Schlussredaktion", bullets(advice)]
    if script["gaps"]:
        parts += ["## Was noch nicht stimmt", bullets(script["gaps"])]
    return "\n\n".join(parts) + "\n"


def _correction(entry: dict) -> str:
    after = "neu geschrieben" if entry["rewritten"] else "gestrichen"
    place = f"Abschnitt {entry['section']}" if entry["section"] else "Kernpunkte"
    return f"- {place}: „{entry['before']}“ → {after}. Grund: {entry['reason']}"


def _instructions(target: int, order: dict) -> str:
    words = f"{round(target / CHARACTERS_PER_WORD, -1):,.0f}"
    return system_prompt("write", characters=f"{target:,}", words=words, style=styles.of(order)["write"])


def briefing(order: dict, dossier: dict, today: date) -> str:
    """Everything about the order, the listener and the material that writing and checking need."""
    publishers = {source["id"]: source["publisher"] for source in dossier["sources"]}
    claims = "\n".join(
        f"[{claim['id']}] ({material.origin(claim, publishers)}) {claim['text']}" for claim in usable_claims(dossier)
    )
    answered = [entry for entry in dossier["questions"] if entry["based_on"] != material.OPEN]
    still_open = [entry["question"] for entry in dossier["questions"] if entry["based_on"] == material.OPEN]
    questions = [f"{entry['question']} {entry['answer']} ({', '.join(entry['claims'])})" for entry in answered]
    contradictions = [f"{', '.join(entry['claims'])}: {entry['note']}" for entry in dossier["contradictions"]]
    return (
        f"<day>{_day(dossier, today)}</day>\nThe research is from {dossier['researched']}.\n\n{wish(order)}\n"
        f"<format>{order['format']}</format>\n<tone>{order['tone']}</tone>\n"
        f"<language_style>{order['language_style']}</language_style>\n\n"
        f"<listener>\nprior knowledge: {order.get('prior_knowledge') or NO_PRIOR_KNOWLEDGE}\n"
        f"about: {order.get('about') or 'not given'}\n"
        f"interests: {', '.join(order.get('interests') or ()) or 'not given'}\n</listener>\n\n"
        f"<kind>{planning.KIND_NAMES[dossier['kind']]}</kind>\n<question>{dossier['question']}</question>\n"
        f"<points>\n{bullets(dossier['points'])}\n</points>\n\n<claims>\n{claims}\n</claims>\n\n"
        f"<likely_questions>\n{bullets(questions)}\n</likely_questions>\n"
        f"<contradictions>\n{bullets(contradictions)}\n</contradictions>\n"
        f"<not_found>\n{bullets(still_open + dossier['missing'])}\n</not_found>"
    )


def _day(dossier: dict, today: date) -> str:
    """The day the episode is made for, with its weekday, and whether days can be told from it."""
    current = dossier.get("basis") != planning.KNOWLEDGE
    kind = (
        "It is about current events and is heard on this day or shortly after."
        if current
        else "It is not tied to a day and may be heard much later."
    )
    return f"The episode is made for {today:%A}, {today}. {kind}"


def usable_claims(dossier: dict) -> list[dict]:
    """The claims without irrelevant ones, unless a question or contradiction refers to them."""
    needed = {number for entry in dossier["questions"] + dossier["contradictions"] for number in entry["claims"]}
    left_out = set(dossier["irrelevant"]) - needed
    return [claim for claim in dossier["claims"] if claim["id"] not in left_out]


def _max_written(order: dict) -> int:
    """Room for thinking and the script. If it is too little, the whole answer is lost."""
    return round(8_000 + 800 * order["length_minutes"])


def _section(section: dict, usable: set[str], key_points: int) -> dict:
    lines = [
        {"speaker": line["speaker"], "text": "" if line["speaker"] == PAUSE else line["text"].strip()}
        for line in section["lines"]
    ]
    return {
        "title": section["title"],
        "form": section["form"],
        "key_points": [f"k{n}" for n in dict.fromkeys(section["key_points"]) if 1 <= n <= key_points],
        "claims": material.known(section["claims"], usable),
        "lines": [line for line in lines if line["text"] or line["speaker"] == PAUSE],
    }


def _complete(script: dict, dossier: dict, target: int) -> dict:
    """Adds what follows from the sections: length, sources used and what is visibly missing."""
    sections = script["sections"]
    used = {number for part in (*sections, *script["key_points"]) for number in part["claims"]}
    claims = [claim for claim in dossier["claims"] if claim["id"] in used]
    read = {claim["source"] for claim in claims}
    fields = ("id", "title", "publisher", "url", "published")
    result = script | {
        "characters": _spoken(sections),
        "target_characters": target,
        "sources": [{key: source[key] for key in fields} for source in dossier["sources"] if source["id"] in read],
        "own_knowledge": [claim["id"] for claim in claims if claim["origin"] == material.MODEL],
    }
    gaps = _missing(result) + _same_speaker_twice(result)
    if length_is_off(result):
        gaps.append(f"{result['characters']:,} characters instead of {target:,}")
    return result | {"gaps": gaps}


def _missing(script: dict) -> list[str]:
    """What code can see without judging the text. The rest is up to the final edit."""
    sections, gaps = script["sections"], []
    if len(script["key_points"]) < MIN_KEY_POINTS:
        gaps.append(f"fewer than {MIN_KEY_POINTS} key points")
    covered = {number for section in sections for number in section["key_points"]}
    for point in script["key_points"]:
        if point["id"] not in covered:
            gaps.append(f"no section covers key point {point['id']}")
        if not point["claims"]:
            gaps.append(f"key point {point['id']} names no claim")
    for number, section in enumerate(sections, 1):
        frame = section["form"] in (OPENING, CLOSING)
        if not section["claims"] and (section["key_points"] or not frame):
            gaps.append(f"section {number} names no claim")
        if section["form"] == BRIEFS and section["key_points"]:
            gaps.append(f"section {number} is short news and covers a key point")
    forms = [section["form"] for section in sections]
    # Scripts written before overviews had short news do not say what kind they are
    kind = script.get("kind")
    if kind == planning.OVERVIEW and BRIEFS not in forms:
        gaps.append("an overview without short news")
    if kind == planning.DEEP and BRIEFS in forms:
        gaps.append("short news in an episode on one topic")
    if len(forms) > 1 and forms[-2] == BRIEFS:
        gaps.append("short news right before the closing")
    if sections[-1]["form"] != CLOSING or not any(line["speaker"] == PAUSE for line in sections[-1]["lines"]):
        gaps.append("no closing question with a pause to think")
    speakers = {line["speaker"] for section in sections for line in section["lines"]} - {PAUSE}
    if len(speakers) != (2 if script["format"] == "dialogue" else 1):
        gaps.append(f"{len(speakers)} speaker(s) in a {script['format']}")
    return gaps


def _same_speaker_twice(script: dict) -> list[str]:
    """Where a host answers themselves in a dialogue. It usually means that a line between is missing."""
    if script["format"] != "dialogue":
        return []
    found = []
    for number, section in enumerate(script["sections"], 1):
        speakers = [line["speaker"] for line in section["lines"]]  # after a pause, the same host may go on
        if any(first == second != PAUSE for first, second in zip(speakers, speakers[1:], strict=False)):
            found.append(f"section {number}: the same host speaks twice in a row")
    return found


def _spoken(sections: list[dict]) -> int:
    return sum(len(line["text"]) for section in sections for line in section["lines"])


def _lines(section: dict, between: str = "\n") -> str:
    return between.join(
        "(Pause)" if line["speaker"] == PAUSE else f"**{SPEAKER_NAMES[line['speaker']]}:** {line['text']}"
        for line in section["lines"]
    )
