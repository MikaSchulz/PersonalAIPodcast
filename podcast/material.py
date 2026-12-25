"""The material for a script, called the dossier: what the AI knows, what was read, and what is missing.

Every claim says where it comes from: `origin` is "source", with a link, or "model" for the AI's own
knowledge, which is never presented as a source. Rules: docs/decisions/0008, 0010 and 0016.
"""

from collections import Counter
from collections.abc import Container
from datetime import date

from podcast import costs, optout, planning
from podcast.ai import Claude
from podcast.prompting import SEARCHES, TEXT, bullets, list_of, object_of, one_of, system_prompt, wish

MIN_SOURCES = 3
MAX_KNOWN = 25
MAX_CLAIM_LENGTH = 500

SOURCE, MODEL = "source", "model"
FROM_MATERIAL, FROM_MODEL, OPEN = "material", "model", "open"

KNOWLEDGE_SCHEMA = object_of(claims=list_of(object_of(text=TEXT, topic=TEXT, sure={"type": "boolean"})))
CHECK_SCHEMA = object_of(
    contradictions=list_of(object_of(claims=list_of(TEXT), note=TEXT)),
    irrelevant=list_of(TEXT),
    questions=list_of(
        object_of(
            earlier=TEXT,
            question=TEXT,
            answer=TEXT,
            based_on=one_of(FROM_MATERIAL, FROM_MODEL, OPEN),
            claims=list_of(TEXT),
        )
    ),
    covered=list_of(TEXT),
    points=list_of(TEXT),
    searches=SEARCHES,
)


class TooFewSources(Exception):
    """An episode from this material would not be worth listening to."""


def start(plan: dict, today: date) -> dict:
    """An empty dossier for an approved plan."""
    return {
        "researched": today.isoformat(),
        **{key: plan[key] for key in ("kind", "basis", "question", "points")},
        "sources": [],
        "claims": [],
        "contradictions": [],
        "irrelevant": [],
        "questions": [],
        "skipped": [],
        "missing": [],
        "failed_feeds": plan["failed_feeds"],
        "failed_searches": [],
        "excluded_sites": [],
        "excluded_entries": plan["excluded_entries"],
        "rounds": 0,
        "stopped": "",
    }


def add_claim(claims: list[dict], text: str, topic: str, kind: str, **origin) -> str:
    """Appends a claim and returns its number, which is unique within the episode."""
    number = f"c{len(claims) + 1}"
    empty = {"published": None, "source": None, "link": None}
    claims.append({"id": number, "text": text[:MAX_CLAIM_LENGTH], "topic": topic, "type": kind, **empty, **origin})
    return number


def know(order: dict, dossier: dict, claude: Claude, model: str) -> dict:
    """Returns the dossier with what the model knows about the topic without looking anything up."""
    system = system_prompt("knowledge", max_claims=MAX_KNOWN)
    answer = claude.ask("knowledge", model, system, _plan(order, dossier), 10_000, schema=KNOWLEDGE_SCHEMA).data
    claims = list(dossier["claims"])
    for claim in answer["claims"][:MAX_KNOWN]:
        add_claim(claims, claim["text"], claim["topic"], "basic", origin=MODEL, sure=claim["sure"])
    return dossier | {"claims": claims}


def sources_needed(dossier: dict) -> int:
    """How many readable sources are missing before it is worth going on."""
    needed = 0 if dossier["basis"] == planning.KNOWLEDGE else MIN_SOURCES
    return max(0, needed - len(dossier["sources"]))


def require_enough(dossier: dict) -> None:
    """Stops before more is paid if there is too little to write about."""
    if sources_needed(dossier) or not dossier["claims"]:
        raise TooFewSources(f"There is not enough material for a good episode.\n{describe(dossier)}")


def check(order: dict, dossier: dict, claude: Claude, model: str, today: date, no_search: str = "") -> dict:
    """Looks at the material like an editor. Returns the dossier and the searches it still needs.

    `no_search` is the reason why no further search is possible, or empty.
    """
    require_enough(dossier)
    publishers = {source["id"]: source["publisher"] for source in dossier["sources"]}
    listed = "\n".join(f"[{claim['id']}] ({origin(claim, publishers)}) {claim['text']}" for claim in dossier["claims"])
    still_open, answered = [], []
    for entry in dossier["questions"]:
        if entry["based_on"] == OPEN:
            still_open.append(f"[{entry['id']}] {entry['question']}")
        else:
            answered.append(f"[{entry['id']}] {entry['question']} {entry['answer']}")
    gaps = {f"a{number}": angle for number, angle in enumerate(dossier["missing"], 1)}
    listed_gaps = [f"[{number}] {angle}" for number, angle in gaps.items()]
    prompt = (
        f"Today is {today}.\n\n{_plan(order, dossier)}\n\n<claims>\n{listed}\n</claims>\n\n"
        f"<open_questions>\n{bullets(still_open)}\n</open_questions>\n"
        f"<answered_questions>\n{bullets(answered)}\n</answered_questions>\n"
        f"<angles_without_a_page>\n{bullets(listed_gaps)}\n</angles_without_a_page>"
    )
    limit = 0 if no_search else costs.ROUND.searches
    system = system_prompt("check", max_searches=limit, max_points=planning.MAX_POINTS)
    answer = claude.ask("check", model, system, prompt, 9_000, schema=CHECK_SCHEMA).data

    source_of = {claim["id"]: claim["source"] for claim in dossier["claims"]}
    claims = list(dossier["claims"])
    questions = {entry["id"]: entry for entry in dossier["questions"]}  # what the answer leaves out stays open
    for entry in answer["questions"]:
        based_on, ids = entry["based_on"], known(entry["claims"], source_of)
        if based_on == FROM_MATERIAL and not ids:
            based_on = FROM_MODEL  # says that it is in the material, but not where
        if not entry["answer"].strip():
            based_on = OPEN
        earlier = questions.get(entry["earlier"].strip("[] "))
        if earlier and earlier["based_on"] != OPEN and based_on != FROM_MATERIAL:
            continue  # an answer that was already found is only replaced by one with a source
        if based_on == FROM_MODEL:
            ids = [add_claim(claims, entry["answer"], "Nachfrage", "basic", origin=MODEL, sure=False)]
        number = earlier["id"] if earlier else f"q{len(questions) + 1}"
        questions[number] = {
            "id": number,
            "question": earlier["question"] if earlier else entry["question"],
            "answer": "" if based_on == OPEN else entry["answer"][:MAX_CLAIM_LENGTH],
            "based_on": based_on,
            "claims": [] if based_on == OPEN else ids,
        }
    covered = {number.strip("[] ") for number in answer["covered"]}
    contradictions = []
    for entry in answer["contradictions"]:
        ids = known(entry["claims"], source_of)
        if len({source_of[number] for number in ids}) > 1:
            contradictions.append({"claims": ids, "note": entry["note"]})
    is_open = any(entry["based_on"] == OPEN for entry in questions.values())
    result = dossier | {
        "claims": claims,
        "questions": list(questions.values()),
        "missing": [angle for number, angle in gaps.items() if number not in covered],
        "contradictions": contradictions,
        "irrelevant": known(answer["irrelevant"], source_of),
        "points": answer["points"][: planning.MAX_POINTS] or dossier["points"],
        "stopped": no_search if is_open else "",
    }
    return {"dossier": result, "searches": answer["searches"][:limit]}


def describe(dossier: dict) -> str:
    """Says in a few lines what the research found and what is missing."""
    origins = Counter(source["from"] for source in dossier["sources"])
    reasons = Counter(page["reason"] for page in dossier["skipped"])
    known = sum(claim["origin"] == MODEL for claim in dossier["claims"])
    rows = [
        f"Sources read: {len(dossier['sources'])} "
        f"({origins['feed']} from own feeds, {origins['open']} from open feeds, {origins['search']} from web search)",
        f"Claims noted: {len(dossier['claims']) - known} from sources, {known} from the AI's own knowledge, "
        f"contradictions: {len(dossier['contradictions'])}",
        f"Extra research rounds: {dossier['rounds']}",
        f"Skipped: {reasons[optout.OPTED_OUT]} opted out or on our list of unused sites, "
        f"{reasons[optout.UNCLEAR]} opt-out could not be checked, {reasons[optout.UNREADABLE]} not readable",
    ]
    if dossier["excluded_entries"]:
        sites = ", ".join(f"{site} ({count})" for site, count in sorted(dossier["excluded_entries"].items()))
        rows.append(f"Found, but closed to us, on our list of unused sites or with too long an address: {sites}")
    if dossier["excluded_sites"]:
        sites = ", ".join(dossier["excluded_sites"])
        rows.append(f"Left out of the search, because they opt out, cannot be checked or are on our list: {sites}")
    rows += [f"Search failed: {search['terms']} ({search['detail']})" for search in dossier["failed_searches"]]
    rows += [f"Feed not usable: {feed['url']} ({feed['detail']})" for feed in dossier["failed_feeds"]]
    rows += [f"No good page found for: {angle}" for angle in dossier["missing"]]
    rows += [f"Still open: {entry['question']}" for entry in dossier["questions"] if entry["based_on"] == OPEN]
    if dossier["stopped"]:
        rows.append(f"No further search: {dossier['stopped']}")
    return "\n".join(rows)


def _plan(order: dict, dossier: dict) -> str:
    return (
        f"{wish(order)}\n<kind>{planning.KIND_NAMES[dossier['kind']]}</kind>\n"
        f"<question>{dossier['question']}</question>\n<points>\n{bullets(dossier['points'])}\n</points>"
    )


def origin(claim: dict, publishers: dict[str, str]) -> str:
    """Where a claim comes from, as the AI sees it."""
    if claim["origin"] == MODEL:
        return f"own knowledge, {'sure' if claim['sure'] else 'not sure'}"
    return f"source {claim['source']}, {publishers[claim['source']]}, {claim['published'] or 'no date'}"


def known(numbers: list[str], existing: Container[str]) -> list[str]:
    """The numbers without repetitions and without made-up ones."""
    return [number for number in dict.fromkeys(number.strip("[] ") for number in numbers) if number in existing]
