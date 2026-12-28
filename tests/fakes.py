"""Stand-ins for the AI and the web, used by several tests."""

from datetime import date

from google.api_core.exceptions import NotFound, PreconditionFailed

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
        "readable": True,
        "problem": "",
        "title": "T",
        "publisher": "P",
        "published": "2026-12-01",
        "claims": claims,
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


def boarded(characters=16_500, **fields):
    """An answer of the storyboard step that fits `scripted`."""
    part = {
        "delivery": "blocks",
        "idea": "Gedanke",
        "scene": "Szene",
        "key_points": [1, 2],
        "claims": ["c1"],
        "characters": characters // 3,
    }
    sections = [{"title": "Titel", "form": form} | part for form in ("opening", "explanation", "closing")]
    key_points = [{"text": f"Punkt {number}", "claims": ["c1"]} for number in (1, 2)]
    board = {
        "listener": "Kennt die Nachrichten",
        "explain": ["Vorlauftemperatur"],
        "angle": "Dreh",
        "views": "a hält es für nötig, b für zu spät",
    }
    return board | {"key_points": key_points, "sections": sections, "left_out": ["Nebensache"]} | fields


def compared(line="2.1", verdict="supported", claims=("c1",), statement="Aussage", reason="Grund"):
    return {"line": line, "statement": statement, "claims": list(claims), "verdict": verdict, "reason": reason}


def edited(*facts, background=(), advice=(), not_met=(), key_points=True, plain=("k2", "1.2", "2.2", "3.3")):
    """An answer of the final edit to `scripted`. Without anything else, every section is fine."""
    facts = facts or [compared(f"{number}.1") for number in (1, 2, 3)]
    facts = [compared("k1"), *facts] if key_points else facts
    sorted_already = {fact["line"] for fact in facts} | set(background)
    return {
        "supported": [
            {"line": fact["line"], "claims": fact["claims"]} for fact in facts if fact["verdict"] == "supported"
        ],
        "background": list(background),
        "no_statement": [line for line in plain if line not in sorted_already],
        "problems": [fact for fact in facts if fact["verdict"] != "supported"],
        "advice": [{"section": number, "text": text} for number, text in advice],
        "criteria_met": [name for name in final_edit.CRITERIA if name not in not_met],
    }


def allow(url):
    return optout.Result(optout.ALLOWED, url)


class FakeGoogleStorage:
    """Stands in for Google's storage client, with the rules that our code relies on."""

    def __init__(self):
        self.stored = {}

    def bucket(self, name):
        return self

    def blob(self, name):
        return FakeBlob(self.stored, name)

    def list_blobs(self, bucket, prefix):
        return [self.blob(name) for name in self.stored if name.startswith(prefix)]


class FakeBlob:
    def __init__(self, stored, name):
        self.stored, self.name = stored, name

    def upload_from_string(self, data, content_type, if_generation_match=None, retry=None):
        if if_generation_match == 0 and self.name in self.stored:
            raise PreconditionFailed("exists")
        self.stored[self.name] = data

    def download_as_bytes(self):
        if self.name not in self.stored:
            raise NotFound("No such object")
        return self.stored[self.name]

    def delete(self, retry=None):
        if self.stored.pop(self.name, None) is None:
            raise NotFound("No such object")
