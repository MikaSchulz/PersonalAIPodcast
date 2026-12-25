"""Writes the script from the finished dossier and keeps track of what each section is based on.

A script consists of sections with spoken lines. Every section names the key points and claims it
covers, so a marked moment can be traced back later. Claims and sources that do not exist are taken
out here. Whether the lines really say what the claims say is checked by the final edit.
Rules: docs/quality.md, docs/decisions/0011 and 0016.
"""

from collections.abc import Callable
from datetime import date

from podcast import material, planning
from podcast.ai import AI, AnswerError
from podcast.prompting import TEXT, bullets, list_of, object_of, one_of, system_prompt, wish

FIRST, SECOND, PAUSE = "a", "b", "pause"
SPEAKER_NAMES = {FIRST: "A", SECOND: "B"}
OPENING, CLOSING, BRIEFS = "opening", "closing", "briefs"
FORMS = (OPENING, "story", "explanation", "example", "question", "comparison", "objection", BRIEFS, CLOSING)

MIN_KEY_POINTS, MAX_KEY_POINTS = 2, 4
TOLERANCE = 0.2  # how far the length may be off
CHARACTERS_PER_WORD = 6.3  # spoken German including the space, assumed
MINUTES_PER_SECTION = 1.5
# An overview: a few stories in depth and short news in between, see docs/decisions/0029
MINUTES_PER_DEEP_STORY, MAX_DEEP_STORIES = 5, 4
MINUTES_PER_BRIEF, MIN_BRIEFS, MAX_BRIEFS = 3, 2, 6
BRIEF_CHARACTERS = 350  # about 20 seconds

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
CHANGE_SCHEMA = object_of(sections=list_of(object_of(number={"type": "integer"}, **SECTION)))


def write(order: dict, dossier: dict, claude: AI, model: str, today: date, chars_per_minute: int) -> dict:
    """Returns the script. `order` must include what the profile says about the listener."""
    target = round(order["length_minutes"] * chars_per_minute)
    system = _instructions(order, target, dossier["kind"])
    answer = claude.ask(
        "write", model, system, briefing(order, dossier, today), _max_written(order), schema=SCRIPT_SCHEMA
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
    return abs(script["characters"] - script["target_characters"]) > TOLERANCE * script["target_characters"]


def fit_length(order: dict, dossier: dict, script: dict, claude: AI, model: str, today: date) -> dict:
    """Returns the script with some sections rewritten to come closer to the wanted length."""
    target, current = script["target_characters"], script["characters"]
    task = (
        f"The script exists already, but it has {current:,} characters instead of {target:,}. "
        f"Make it about {abs(target - current):,} characters {'shorter' if current > target else 'longer'}. "
        "Shorten where the listener would miss least. Lengthen where a claim that is not used yet, a cause or "
        "a better example helps, never with repetition."
    )
    result, _ = _rewrite("fit_length", order, dossier, script, task, claude, model, today)
    closer = abs(result["characters"] - target) < abs(current - target)
    return result if closer else script


def revise(
    order: dict, dossier: dict, script: dict, weaknesses: list[str], claude: AI, model: str, today: date
) -> tuple[dict, list[int]]:
    """Returns the script with its weak passages rewritten, and the numbers of the changed sections."""
    task = (
        "The script exists already. An editor who does not know how it came about found these weaknesses:\n"
        f"{bullets(weaknesses)}\nRewrite the passages that cause them and nothing else. Keep the length."
    )
    return _rewrite("revise", order, dossier, script, task, claude, model, today)


def _rewrite(
    step: str, order: dict, dossier: dict, script: dict, task: str, claude: AI, model: str, today: date
) -> tuple[dict, list[int]]:
    """Has single sections replaced. A change that breaks something the program can see is dropped."""
    prompt = (
        f"{briefing(order, dossier, today)}\n\n{listing(script)}\n\n{task} "
        "Return only the sections you change, complete and with their number. Do not add or remove sections. "
        "Keep the opening question, the key points and the closing question."
    )
    system = _instructions(order, script["target_characters"], dossier["kind"])
    answer = claude.ask(step, model, system, prompt, _max_written(order), schema=CHANGE_SCHEMA).data
    known = {claim["id"] for claim in usable_claims(dossier)}
    sections, changed = list(script["sections"]), set()
    for rewritten in answer["sections"]:
        section, number = _section(rewritten, known, len(script["key_points"])), rewritten["number"]
        if 1 <= number <= len(sections) and _spoken([section]):
            sections[number - 1] = section
            changed.add(number)
    result = with_sections(script, sections, dossier)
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
    if script["gaps"]:
        parts += ["## Was noch nicht stimmt", bullets(script["gaps"])]
    return "\n\n".join(parts) + "\n"


def _correction(entry: dict) -> str:
    after = f"„{entry['after']}“" if entry["after"] else "gestrichen"
    place = f"Abschnitt {entry['section']}" if entry["section"] else "Kernpunkte"
    return f"- {place}: „{entry['before']}“ → {after}. Grund: {entry['reason']}"


def _instructions(order: dict, target: int, kind: str) -> str:
    minutes = order["length_minutes"]
    sections = max(4, round(minutes / MINUTES_PER_SECTION))
    overview = ""
    if kind == planning.OVERVIEW:
        deep = max(1, min(MAX_DEEP_STORIES, round(minutes / MINUTES_PER_DEEP_STORY)))
        overview = system_prompt(
            "write_overview",
            deep_stories="one story" if deep == 1 else f"{deep} stories",
            briefs=max(MIN_BRIEFS, min(MAX_BRIEFS, round(minutes / MINUTES_PER_BRIEF))),
            brief_characters=BRIEF_CHARACTERS,
        )
    return system_prompt(
        "write",
        characters=f"{target:,}",
        words=f"{round(target / CHARACTERS_PER_WORD, -1):,.0f}",
        sections=sections,
        per_section=f"{round(target / sections, -2):,}",
        min_key_points=MIN_KEY_POINTS,
        max_key_points=MAX_KEY_POINTS,
        overview=overview,
    )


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
        f"Today is {today}. The research is from {dossier['researched']}.\n\n{wish(order)}\n"
        f"<format>{order['format']}</format>\n<tone>{order['tone']}</tone>\n"
        f"<language_style>{order['language_style']}</language_style>\n\n"
        f"<listener>\nprior knowledge: {order.get('prior_knowledge') or 'not given'}\n"
        f"about: {order.get('about') or 'not given'}\n"
        f"interests: {', '.join(order.get('interests') or ()) or 'not given'}\n</listener>\n\n"
        f"<kind>{planning.KIND_NAMES[dossier['kind']]}</kind>\n<question>{dossier['question']}</question>\n"
        f"<points>\n{bullets(dossier['points'])}\n</points>\n\n<claims>\n{claims}\n</claims>\n\n"
        f"<likely_questions>\n{bullets(questions)}\n</likely_questions>\n"
        f"<contradictions>\n{bullets(contradictions)}\n</contradictions>\n"
        f"<not_found>\n{bullets(still_open + dossier['missing'])}\n</not_found>"
    )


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
    gaps = _missing(result)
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


def _spoken(sections: list[dict]) -> int:
    return sum(len(line["text"]) for section in sections for line in section["lines"])


def _lines(section: dict, between: str = "\n") -> str:
    return between.join(
        "(Pause)" if line["speaker"] == PAUSE else f"**{SPEAKER_NAMES[line['speaker']]}:** {line['text']}"
        for line in section["lines"]
    )
