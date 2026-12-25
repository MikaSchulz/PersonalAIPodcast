"""Stand-ins for the AI and the web, used by several tests."""

from datetime import date

from podcast import final_edit, material, optout
from podcast.ai import Answer, Found

TODAY = date(2026, 12, 25)


class FakeClaude:
    """Answers each step from a function or a prepared reply and remembers the calls."""

    def __init__(self, **replies):
        self.replies = replies
        self.calls = []

    def ask(self, step, model, system, prompt, max_written, tools=(), schema=None):
        self.calls.append((step, model, system, prompt, tools))
        reply = self.replies[step]
        reply = reply(prompt) if callable(reply) else reply
        if isinstance(reply, Exception):
            raise reply
        address = prompt.partition("<address>")[2].partition("</address>")[0]
        return reply if isinstance(reply, Answer) else Answer("x", reply, fetched=(address,))

    def steps(self):
        return [call[0] for call in self.calls]

    def prompts(self, step):
        return [call[3] for call in self.calls if call[0] == step]


def order(**fields):
    return {"topic": "Heat pumps", "note": "", "feeds": [], "length_minutes": 15, **fields}


def planned(*terms, **fields):
    """An answer of the planning step."""
    return {
        "kind": "deep",
        "basis": "current",
        "question": "Lohnt sich das?",
        "points": ["Technik", "Kosten", "Kritik"],
        "searches": [{"terms": text, "angle": f"angle of {text}"} for text in terms or ("one",)],
        "entries": [],
    } | fields


def dossier(**fields):
    """An empty dossier for an approved plan."""
    return material.start(planned(**fields) | {"failed_feeds": [], "excluded_entries": {}}, TODAY)


def found(*urls, made_up=()):
    """An answer of a search."""
    listed = [{"url": url, "note": "News report"} for url in (*urls, *made_up)]
    return Answer("x", {"results": listed}, found=tuple(Found(url, "Title", "May 1, 2026") for url in urls))


def note(*texts, **fields):
    """An answer of the reading step."""
    claims = [{"text": text, "topic": "Preise", "type": "fast-moving"} for text in texts or ("Eine Aussage",)]
    return {
        "readable": True, "problem": "", "title": "T", "publisher": "P", "published": "2026-12-01", "claims": claims,
    } | fields


def checked(*search_terms, **fields):
    """An answer of the checking step."""
    searches = [{"terms": text, "angle": f"angle of {text}"} for text in search_terms]
    empty = {name: [] for name in ("contradictions", "irrelevant", "questions", "points", "covered")}
    return empty | {"searches": searches} | fields


def question(based_on, answer="", claims=(), text="Warum?", earlier=""):
    return {"earlier": earlier, "question": text, "answer": answer, "based_on": based_on, "claims": list(claims)}


def section(text="Text", form="explanation", key_points=(1,), claims=("c1",), speakers="ab", pause=False):
    """A section of a script, with the text spread over the speakers."""
    lines = [{"speaker": speaker, "text": text} for speaker in speakers]
    if pause:
        lines.insert(1, {"speaker": "pause", "text": ""})
    return {"title": "Titel", "form": form, "key_points": list(key_points), "claims": list(claims), "lines": lines}


def scripted(characters=16_500, **fields):
    """An answer of the writing step, with three sections and about this many characters."""
    text = "x" * (characters // 6)
    sections = [section(text, "opening"), section(text, key_points=(1, 2)), section(text, "closing", pause=True)]
    key_points = [{"text": f"Punkt {number}", "claims": ["c1"]} for number in (1, 2)]
    return {"title": "Folge", "key_points": key_points, "sections": sections} | fields


def compared(line="2.1", verdict="supported", claims=("c1",), statement="Aussage", note=""):
    return {"line": line, "statement": statement, "claims": list(claims), "verdict": verdict, "note": note}


def corrected(line, replacement, reason="Grund"):
    return {"line": line, "replacement": replacement, "reason": reason}


def edited(*facts, corrections=(), missing=(), quote="xxx", key_points=True):
    """An answer of the final edit. Without anything else, every section is fine."""
    criteria = [
        {"name": name, "met": name not in missing, "quote": quote, "missing": "Fehlt" if name in missing else ""}
        for name in final_edit.CRITERIA
    ]
    replaced = {entry["line"].strip("[]"): entry for entry in corrections}
    facts = facts or [compared(f"{number}.1") for number in (1, 2, 3)]
    facts = [compared("k1"), *facts] if key_points else facts
    problems = [
        {name: fact[name] for name in ("line", "statement", "claims", "verdict")}
        | {"reason": fact["note"], "replacement": ""}
        | replaced.pop(fact["line"], {})
        for fact in facts
        if fact["verdict"] != "supported"
    ]
    # A correction can stand alone in a test, then its statement does not matter
    problems += [compared(entry["line"], "unsupported") | entry for entry in replaced.values()]
    supported = [
        {"line": fact["line"], "claims": fact["claims"]} for fact in facts if fact["verdict"] == "supported"
    ]
    return {"supported": supported, "problems": problems, "criteria": criteria}


def allow(url):
    return optout.Result(optout.ALLOWED, url)
