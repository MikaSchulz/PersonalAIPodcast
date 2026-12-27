"""The fact sheet of one story: every fact once, with all its sources, and what the sources disagree on.

The AI only says which claims belong together. Where a fact comes from is looked up by the program, and a fact
that loses a claim or changes a figure is replaced by the claims themselves: docs/decisions/0038.
"""

import re

from podcast import material
from podcast.ai import AI
from podcast.prompting import TEXT, list_of, object_of, system_prompt

MAX_WRITTEN = 8_000
MAX_MISSING = 4
NUMBER = re.compile(r"\d+(?:[.,:]\d+)*")
IDS = list_of(TEXT)
SCHEMA = object_of(
    facts=list_of(object_of(text=TEXT, claims=IDS, origin=TEXT)),
    contradictions=list_of(object_of(claims=IDS, note=TEXT)),
    who=list_of(object_of(name=TEXT, what=TEXT, claims=IDS)),
    missing=list_of(TEXT),
)


def sheet(story: dict, dossier: dict, claude: AI, model: str) -> dict:
    """Asks once which claims of the story say the same, and keeps of the answer only what the claims bear out."""
    claims = {claim["id"]: claim for claim in dossier["claims"] if claim["id"] in story["claims"]}
    publishers = _publishers(dossier)
    listing = "\n".join(
        f"[{number}] ({material.origin(one, publishers)}) {one['text']}" for number, one in claims.items()
    )
    known = [entry for entry in dossier["contradictions"] if len(material.known(entry["claims"], claims)) > 1]
    listed = "\n".join(f"- {', '.join(entry['claims'])}: {entry['note']}" for entry in known) or "none"
    prompt = (
        f"<story>{story['title']}</story>\n\n<claims>\n{listing}\n</claims>\n\n"
        f"<known_contradictions>\n{listed}\n</known_contradictions>"
    )
    answer = claude.ask("piece_facts", model, system_prompt("facts"), prompt, MAX_WRITTEN, schema=SCHEMA).data
    contradictions = [
        {"claims": ids, "note": entry["note"]}
        for entry in answer["contradictions"]
        if len(ids := material.known(entry["claims"], claims)) > 1
    ]
    # What the research already found is not dropped quietly if this answer leaves it out.
    contradictions += [
        {"claims": material.known(entry["claims"], claims), "note": entry["note"]}
        for entry in known
        if not any(set(material.known(entry["claims"], claims)) <= set(found["claims"]) for found in contradictions)
    ]
    who = [entry | {"claims": material.known(entry["claims"], claims)} for entry in answer["who"]]
    return {
        "facts": _merged(answer["facts"], claims, contradictions),
        "contradictions": contradictions,
        "who": [entry for entry in who if entry["claims"] and entry["what"].strip()],
        "unexplained": [entry["name"] for entry in who if not entry["claims"] or not entry["what"].strip()],
        "missing": answer["missing"][:MAX_MISSING],
    }


def _merged(given: list[dict], claims: dict[str, dict], contradictions: list[dict]) -> list[dict]:
    """The facts, with every claim in exactly one of them. What was not joined cleanly stays as single claims."""
    result, placed = [], set()
    for fact in given:
        ids = [number for number in material.known(fact["claims"], claims) if number not in placed]
        if not ids:
            continue
        placed |= set(ids)
        disagree = any(len(set(ids) & set(entry["claims"])) > 1 for entry in contradictions)
        same_figures = _figures(fact["text"]) == _figures(" ".join(claims[number]["text"] for number in ids))
        if disagree or not same_figures or not fact["text"].strip():
            result += [_alone(claims[number]) for number in ids]
        else:
            result.append({"text": fact["text"].strip(), "claims": ids, "origin": fact["origin"].strip()})
    return result + [_alone(claim) for number, claim in claims.items() if number not in placed]


def _alone(claim: dict) -> dict:
    return {"text": claim["text"], "claims": [claim["id"]], "origin": ""}


def _figures(text: str) -> set[str]:
    return set(NUMBER.findall(text))


def as_text(sheet: dict, dossier: dict) -> str:
    """The sheet as the editor of a piece gets it, in German like the rest of the orders."""
    claims, publishers = {claim["id"]: claim for claim in dossier["claims"]}, _publishers(dossier)

    def sources(ids: list[str], origin: str = "") -> str:
        named = list(dict.fromkeys(source_of(claims[number], publishers) for number in ids))
        return "; ".join([*named, f"alle nach {origin}"] if origin and len(named) > 1 else named)

    blocks = {
        "Fakten": [f"{one['text']} ({sources(one['claims'], one['origin'])})" for one in sheet["facts"]],
        "Wer und was": [f"{one['name']}: {one['what']} ({sources(one['claims'])})" for one in sheet["who"]],
        "Widersprüche": [
            f"{one['note']} "
            + " / ".join(f"{claims[number]['text']} ({sources([number])})" for number in one["claims"])
            for one in sheet["contradictions"]
        ],
        "Nicht im Material": [
            *(f"wer oder was {name} ist" for name in sheet["unexplained"]),
            *sheet["missing"],
        ],
    }
    return "\n\n".join(f"{name}:\n" + "\n".join(f"- {row}" for row in rows) for name, rows in blocks.items() if rows)


def source_of(claim: dict, publishers: dict[str, str]) -> str:
    """Where a claim comes from, in the words of the orders."""
    if claim["origin"] == material.MODEL:
        return "Allgemeinwissen"
    return f"{publishers[claim['source']]}{', ' + claim['published'] if claim['published'] else ''}"


def _publishers(dossier: dict) -> dict[str, str]:
    return {source["id"]: source["publisher"] for source in dossier["sources"]}
