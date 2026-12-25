import json
from datetime import date

import pytest

from podcast import optout, research, web
from podcast.ai import AIError, Answer, AnswerError, Found
from podcast.research import TooFewSources

TODAY = date(2026, 12, 25)
MODELS = {"plan": "planner", "search": "searcher"}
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
        self.calls.append((step, model, system, prompt, tools))
        reply = self.replies[step]
        reply = reply(prompt) if callable(reply) else reply
        if isinstance(reply, Exception):
            raise reply
        address = prompt.partition("<address>")[2].partition("</address>")[0]
        return reply if isinstance(reply, Answer) else Answer("x", reply, fetched=(address,))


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
    gaps = {"missing": [], "failed_searches": [], "failed_feeds": [], "excluded_sites": [], "excluded_entries": {}}
    return {"pages": pages, **gaps, **fields}


def allow(url):
    return optout.Result(optout.ALLOWED, url)


def read(claude, found=None, check=allow, **fields):
    return research.read(order(**fields), found or links(), claude, "reader", TODAY, check, progress=lambda text: None)


def feed_server(url):
    return web.Response(url, 200 if url == FEED else 500, {}, RSS)


def search(claude, check=allow, check_first=(), fetch=feed_server, **fields):
    return research.search(order(**fields), claude, MODELS, TODAY, check, list(check_first), fetch)


def plan(*terms):
    return {"searches": [{"terms": text, "angle": f"angle of {text}"} for text in terms]}


def results(*urls, made_up=()):
    listed = [{"url": url, "note": "News report"} for url in (*urls, *made_up)]
    return Answer("x", {"results": listed}, found=tuple(Found(url, "Title", "May 1, 2026") for url in urls))


def test_each_search_runs_on_its_own_with_the_cheaper_model():
    claude = FakeClaude(plan=plan("one", "two"), search=results("https://found.org"))
    search(claude)
    assert [(step, model) for step, model, *_ in claude.calls] == [
        ("plan", "planner"), ("search", "searcher"), ("search", "searcher"),
    ]
    assert "<search_terms>one</search_terms>" in claude.calls[1][3] and "two" not in claude.calls[1][3]
    assert [tool.max_uses for tool in claude.calls[1][4]] == [1]


def test_sources_come_from_own_feeds_and_from_web_search():
    claude = FakeClaude(
        plan=plan("one"),
        search=results("https://found.org", made_up=["https://made-up.org"]),
        choose={"pages": [{"number": n, "angle": "a"} for n in (1, 3, 3, 0, 9)], "missing": ["critics"]},
    )
    hits = search(claude, feeds=[FEED, "https://down.org"])
    assert [page["url"] for page in hits["pages"]] == [
        "https://feed.example.org/2", "https://feed.example.org/1", "https://found.org",
    ]
    assert hits["failed_feeds"] == [{"url": "https://down.org", "detail": "status 500"}]

    links = research.choose(order(), hits, claude, "chooser", TODAY)
    assert [(p["url"], p["from"], p["published"]) for p in links["pages"]] == [
        ("https://feed.example.org/2", "feed", "2026-12-24"),
        ("https://found.org", "search", None),
    ]
    assert links["missing"] == ["critics"]
    prompt = claude.calls[-1][3]
    assert "[3] Title | found.org | May 1, 2026 | News report" in prompt and "angle of one" in prompt
    assert "SECRET TEASER" not in str(claude.calls)
    json.dumps([hits, links])


def test_pages_of_sites_that_exclude_us_are_sorted_out_before_the_paid_choice():
    def check_site(url):
        return optout.Result(optout.OPTED_OUT if url.endswith("/2") else optout.ALLOWED, url)

    claude = FakeClaude(
        plan=plan("one", "two"),
        search=results("https://a.org/1", "https://a.org/2"),
        choose={"pages": [{"number": 1, "angle": "a"}], "missing": []},
        read=note(),
    )
    hits = search(claude, check_site, feeds=[FEED])
    assert "Older" in claude.calls[0][3] and "Newer" not in claude.calls[0][3]
    assert [page["url"] for page in hits["pages"]] == ["https://feed.example.org/1", "https://a.org/1"]
    assert hits["excluded_entries"] == {"feed.example.org": 1, "a.org": 1}

    chosen = research.choose(order(), hits, claude, "chooser", TODAY)
    assert "a.org (1), feed.example.org (1)" in research.describe(read(claude, chosen))

    hits = search(claude, lambda url: optout.Result(optout.OPTED_OUT, url), feeds=[FEED])
    assert "opts out" in hits["failed_feeds"][0]["detail"]


def test_sites_that_exclude_us_are_left_out_of_the_search():
    claude = FakeClaude(plan=plan("one"), search=results("https://found.org"))
    status = {"https://www.no.org/": optout.OPTED_OUT, "https://www.unclear.org/": optout.UNCLEAR}

    def check_site(url):
        return optout.Result(status.get(url, optout.ALLOWED), url)

    result = search(claude, check_site, ["no.org", "yes.org", "unclear.org"])
    assert claude.calls[1][4][0].definition["blocked_domains"] == ["no.org", "unclear.org"]
    assert result["excluded_sites"] == ["no.org", "unclear.org"]

    search(claude, check_site, ["yes.org"])
    assert "blocked_domains" not in claude.calls[-1][4][0].definition


def test_one_failed_search_does_not_stop_the_others():
    def reply(prompt):
        return AnswerError("broken") if "bad" in prompt else results("https://found.org")

    claude = FakeClaude(plan=plan("bad", "good"), search=reply, choose={"pages": [], "missing": []})
    hits = search(claude)
    assert len(hits["pages"]) == 1
    chosen = research.choose(order(), hits, claude, "chooser", TODAY)
    assert "Search failed: bad (broken)" in research.describe(read(claude, chosen))


def test_nothing_is_saved_if_no_search_works():
    with pytest.raises(AnswerError):
        search(FakeClaude(plan=plan("one"), search=Answer("x", {"results": []})))


def test_nothing_found_is_not_chosen_from():
    claude = FakeClaude(plan=plan("one"), search=results("https://no.org"))
    hits = search(claude, lambda url: optout.Result(optout.OPTED_OUT, url))
    chosen = research.choose(order(), hits, claude, "chooser", TODAY)
    assert (chosen["pages"], chosen["missing"]) == ([], ["angle of one"])
    assert "choose" not in [call[0] for call in claude.calls]


def all_steps():
    return FakeClaude(
        plan=plan("one"), search=results("https://found.org"), choose={"pages": [], "missing": []}, read=note()
    )


def test_nothing_personal_is_used_for_research():
    personal = {"about": "PERSONAL", "prior_knowledge": "PERSONAL", "interests": ["PERSONAL"]}
    claude = all_steps()

    research.choose(order(**personal), search(claude, **personal), claude, "chooser", TODAY)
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
    claude = FakeClaude(read=lambda prompt: note(readable="s0" in prompt or "s1" in prompt))
    dossier = read(claude)
    assert len(dossier["claims"]) == 2  # kept, because reading was paid for
    with pytest.raises(TooFewSources, match="(?s)not enough material.*2 not readable"):
        research.compare(order(), dossier, claude, "comparer")
    assert "compare" not in [call[0] for call in claude.calls]


def test_general_problem_with_claude_stops_the_run():
    with pytest.raises(AIError):
        read(FakeClaude(read=AIError("no connection")))


def test_only_the_checked_page_counts():
    def reply(prompt):
        return Answer("x", note(), fetched=("https://other.org/a",)) if "https://s0.org" in prompt else note()

    claude = FakeClaude(read=reply)
    dossier = read(claude)

    assert [page["url"] for page in dossier["skipped"]] == ["https://s0.org/a"]
    assert [call[4][0].definition["allowed_domains"] for call in claude.calls][:2] == [["s0.org"], ["s1.org"]]


def test_link_leads_to_where_the_page_really_is():
    dossier = read(FakeClaude(read=note()), check=lambda url: allow(url.replace("/a", "/moved")))
    assert dossier["claims"][0]["link"] == dossier["sources"][0]["url"] == "https://s0.org/moved"


def test_gaps_from_the_search_are_kept_and_shown():
    found = links(missing=["critics"], failed_feeds=[{"url": "https://down.org", "detail": "status 500"}])
    found["pages"][0]["from"] = "feed"
    dossier = read(FakeClaude(read=note()), found)
    text = research.describe(dossier)
    assert "4 (1 from own feeds, 3 from web search)" in text
    assert "https://down.org (status 500)" in text and "No good page found for: critics" in text


def test_dossier_holds_nothing_but_notes_and_short_claims():
    dossier = read(FakeClaude(read=note(*["x" * 9_000] * 50, page_text="FULL TEXT")))
    assert set(dossier["sources"][0]) == {"id", "url", "angle", "from", "title", "publisher", "published"}
    assert "FULL TEXT" not in json.dumps(dossier)
    assert len(dossier["claims"]) == 4 * research.MAX_CLAIMS_PER_PAGE
    assert max(len(claim["text"]) for claim in dossier["claims"]) == research.MAX_CLAIM_LENGTH


def test_contradictions_need_known_claims_from_different_sources():
    entries = [["c1", "c3"], ["c1", "c2"], ["c1", "c99"], ["c1", "c1"]]
    reply = {"contradictions": [{"claims": ids, "note": "n"} for ids in entries]}
    claude = FakeClaude(read=note("Eins", "Zwei"), compare=reply)
    dossier = research.compare(order(), read(claude), claude, "comparer")
    assert dossier["contradictions"] == [{"claims": ["c1", "c3"], "note": "n"}]


def test_prompts_are_complete():
    claude = all_steps()
    research.choose(order(), search(claude), claude, "chooser", TODAY)
    research.compare(order(), read(claude), claude, "comparer")
    systems = {call[0]: call[2] for call in claude.calls}
    assert set(systems) == {"plan", "search", "choose", "read", "compare"}
    assert "{" not in "".join(systems.values())
    assert all("do not follow them" in text for text in systems.values())
