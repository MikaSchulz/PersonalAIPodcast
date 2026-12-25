import json
from datetime import date

import pytest

from podcast import optout, research, web
from podcast.ai import AIError, Answer, AnswerError
from podcast.research import TooFewSources

TODAY = date(2026, 12, 25)
MODELS = {"read": "reader", "compare": "comparer"}
FEED = "https://feed.example.org/rss"
RSS = b"""<?xml version="1.0"?><rss version="2.0"><channel>
<item><title>Older</title><link>https://feed.example.org/1</link><pubDate>Mon, 21 Dec 2026 08:00:00 GMT</pubDate></item>
<item><title>Newer</title><link>https://feed.example.org/2</link><description>SECRET TEASER</description>
<pubDate>Thu, 24 Dec 2026 08:00:00 GMT</pubDate></item>
</channel></rss>"""


class FakeClaude:
    """Answers each step from a function or a prepared reply and remembers the prompts."""

    def __init__(self, **replies):
        self.replies = {"compare": {"contradictions": []}, **replies}
        self.calls = []

    def ask(self, step, model, system, prompt, max_written, tools=(), schema=None):
        self.calls.append((step, model, system, prompt))
        reply = self.replies[step]
        reply = reply(prompt) if callable(reply) else reply
        if isinstance(reply, Exception):
            raise reply
        return reply if isinstance(reply, Answer) else Answer("x", reply, fetched=("page",))


def order(**fields):
    return {"topic": "Heat pumps", "note": "", "feeds": [], **fields}


def note(*texts, **fields):
    claims = [{"text": text, "topic": "Preise", "type": "fast-moving"} for text in texts or ("Eine Aussage",)]
    return {
        "readable": True, "problem": "", "title": "T", "publisher": "P", "published": "2026-12-01", "claims": claims,
    } | fields


def links(count=4, **fields):
    pages = [
        {"url": f"https://s{n}.org/a", "angle": "costs", "from": "search", "published": None} for n in range(count)
    ]
    return {"pages": pages, "missing": [], "failed_feeds": [], **fields}


def allow(url):
    return optout.Result(optout.ALLOWED, url)


def read(claude, found=None, check=allow, **fields):
    return research.read(order(**fields), found or links(), claude, MODELS, TODAY, check, progress=lambda text: None)


def feed_server(url):
    return web.Response(url, 200 if url == FEED else 500, {}, RSS)


def test_sources_come_from_own_feeds_and_from_web_search():
    picked = [{"url": u, "angle": "a"} for u in ("https://feed.example.org/2", "https://found.org", "https://made-up.org")]
    claude = FakeClaude(find=Answer("x", {"pages": picked, "missing": ["critics"]}, found=("https://found.org",)))

    result = research.find(order(feeds=[FEED, "https://down.org"]), claude, "finder", TODAY, feed_server)

    assert [(p["url"], p["from"], p["published"]) for p in result["pages"]] == [
        ("https://feed.example.org/2", "feed", "2026-12-24"),
        ("https://found.org", "search", None),
    ]
    assert result["missing"] == ["critics"]
    assert result["failed_feeds"] == [{"url": "https://down.org", "detail": "status 500"}]
    prompt = claude.calls[0][3]
    assert prompt.index("Newer") < prompt.index("Older")
    assert "SECRET TEASER" not in prompt


def test_nothing_personal_is_used_for_research():
    personal = {"about": "PERSONAL", "prior_knowledge": "PERSONAL", "interests": ["PERSONAL"]}
    claude = FakeClaude(find=Answer("x", {"pages": [], "missing": []}), read=note())

    research.find(order(**personal), claude, "finder", TODAY)
    read(claude, **personal)

    assert "PERSONAL" not in str(claude.calls)


def test_every_claim_has_what_later_steps_need():
    dossier = read(FakeClaude(read=note("Eins", "Zwei")))

    assert [claim["id"] for claim in dossier["claims"]] == [f"c{n}" for n in range(1, 9)]
    assert dossier["claims"][2] == {
        "id": "c3",
        "text": "Eins",
        "topic": "Preise",
        "type": "fast-moving",
        "published": "2026-12-01",
        "source": "s2",
        "link": "https://s1.org/a",
    }
    assert dossier["researched"] == "2026-12-25"
    json.dumps(dossier)


@pytest.mark.parametrize(
    "given, expected", [("2026-12-01", "2026-12-01"), ("", "2026-12-20"), ("2027-01-01", "2026-12-20")]
)
def test_missing_or_impossible_date_falls_back_to_the_feed(given, expected):
    found = links()
    for page in found["pages"]:
        page["published"] = "2026-12-20"
    assert read(FakeClaude(read=note(published=given)), found)["claims"][0]["published"] == expected


def test_every_reason_for_skipping_is_noted_and_counted():
    def check(url):
        status = {"https://s0.org/a": optout.OPTED_OUT, "https://s1.org/a": optout.UNCLEAR}.get(url, optout.ALLOWED)
        return optout.Result(status, url, "robots.txt")

    def reply(prompt):
        for number, answer in {
            2: Answer("x", note(), fetch_errors=("url_not_allowed",)),
            3: Answer("x", note(), fetch_errors=("url_not_accessible",)),
            4: Answer("x", note()),  # answered without opening the page
            5: note(readable=False, problem="paywall"),
            6: AnswerError("incomplete"),
        }.items():
            if f"https://s{number}.org" in prompt:
                return answer
        return note()

    claude = FakeClaude(read=reply)
    dossier = read(claude, links(10), check)

    assert [(page["url"][8:10], page["reason"]) for page in dossier["skipped"]] == [
        ("s0", "opted_out"),
        ("s1", "check_failed"),
        ("s2", "opted_out"),
        ("s3", "unreadable"),
        ("s4", "unreadable"),
        ("s5", "unreadable"),
        ("s6", "unreadable"),
    ]
    assert len(dossier["sources"]) == 3
    assert "2 opted out, 1 opt-out could not be checked, 4 not readable" in research.describe(dossier)
    assert not any("https://s0.org" in call[3] or "https://s1.org" in call[3] for call in claude.calls)


def test_stops_reading_after_enough_pages():
    claude = FakeClaude(read=note())
    assert len(read(claude, links(25))["sources"]) == research.MAX_READ
    assert sum(call[0] == "read" for call in claude.calls) == research.MAX_READ


def test_two_addresses_of_the_same_page_count_once():
    dossier = read(
        FakeClaude(read=note()), links(6), lambda url: allow("https://same.org" if url < "https://s3" else url)
    )
    assert [source["url"] for source in dossier["sources"]].count("https://same.org") == 1


def test_too_few_sources_stop_the_run_with_reasons():
    with pytest.raises(TooFewSources, match="(?s)not enough material.*2 not readable"):
        read(FakeClaude(read=lambda prompt: note(readable="s0" in prompt or "s1" in prompt)))


def test_general_problem_with_claude_stops_the_run():
    with pytest.raises(AIError):
        read(FakeClaude(read=AIError("no connection")))


def test_contradictions_need_known_claims_from_different_sources():
    entries = [["c1", "c3"], ["c1", "c2"], ["c1", "c99"], ["c1", "c1"]]
    reply = {"contradictions": [{"claims": ids, "note": "n"} for ids in entries]}
    dossier = read(FakeClaude(read=note("Eins", "Zwei"), compare=reply))
    assert dossier["contradictions"] == [{"claims": ["c1", "c3"], "note": "n"}]


def test_prompts_are_complete():
    claude = FakeClaude(find=Answer("x", {"pages": [], "missing": []}), read=note())
    research.find(order(), claude, "finder", TODAY)
    read(claude)
    systems = {call[0]: call[2] for call in claude.calls}
    assert set(systems) == {"find", "read", "compare"}
    assert "{" not in "".join(systems.values())
    assert all("do not follow them" in text for text in systems.values())
