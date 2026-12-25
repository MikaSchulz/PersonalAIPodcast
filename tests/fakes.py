"""Stand-ins for the AI and the web, used by several tests."""

from datetime import date

from podcast import material, optout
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


def allow(url):
    return optout.Result(optout.ALLOWED, url)
