import pytest
from fakes import TODAY, FakeClaude, order, planned

from podcast import planning, web
from podcast.ai import AnswerError

FEED = "https://feed.example.org/rss"
RSS = b"""<?xml version="1.0"?><rss version="2.0"><channel>
<item><title>Older</title><link>https://feed.example.org/1</link><pubDate>Mon, 21 Dec 2026 08:00:00 GMT</pubDate></item>
<item><title>Newer</title><link>https://feed.example.org/2</link><description>SECRET TEASER</description>
<pubDate>Thu, 24 Dec 2026 08:00:00 GMT</pubDate></item>
</channel></rss>"""


def feed_server(url):
    return web.Response(url, 200 if url.startswith(FEED) else 500, {}, RSS)


def draft(claude, may_read=lambda url: True, open_feeds=(), **fields):
    groups = {"science": list(open_feeds)}
    return planning.draft(order(**fields), groups, claude, "planner", TODAY, may_read, feed_server)


def test_plan_is_based_on_titles_of_the_own_feeds():
    claude = FakeClaude(plan=planned(entries=[2, 1, 2, 0, 9]))
    plan = draft(claude, feeds=[FEED, "https://down.org"])
    assert "[1] Newer | feed.example.org | 2026-12-24 | own feed" in claude.calls[0][3]
    assert "SECRET TEASER" not in str(claude.calls)
    assert [entry["title"] for entry in plan["entries"]] == ["Older", "Newer"]
    assert plan["failed_feeds"] == [{"url": "https://down.org", "detail": "status 500"}]


def test_open_feeds_are_offered_in_addition():
    claude = FakeClaude(plan=planned(searches=[], entries=[1]))
    plan = draft(claude, open_feeds=[FEED, "https://down.org"])
    assert "[1] Newer | feed.example.org | 2026-12-24\n" in claude.calls[0][3]
    assert [entry["from"] for entry in plan["entries"]] == ["open"]
    assert plan["failed_feeds"] == [{"url": "https://down.org", "detail": "status 500"}]


def test_open_feed_entries_that_may_not_be_read_are_not_planned_with():
    plan = draft(FakeClaude(plan=planned()), lambda url: not url.endswith("/2"), [FEED])
    assert [entry["title"] for entry in plan["headlines"]] == ["Older"]


def test_no_more_entries_are_picked_than_can_be_used(monkeypatch):
    monkeypatch.setattr(planning, "MAX_PICKED", 1)
    assert len(draft(FakeClaude(plan=planned(entries=[1, 2])), open_feeds=[FEED])["entries"]) == 1


def test_an_article_in_own_and_open_feeds_is_listed_once():
    plan = draft(FakeClaude(plan=planned()), feeds=[FEED], open_feeds=[f"{FEED}?all"])
    assert [entry["from"] for entry in plan["headlines"]] == ["feed", "feed"]


def test_own_and_open_feeds_with_different_entries_are_both_offered():
    def fetch(url):
        body = RSS.replace(b"feed.example.org", b"open.example.org") if "open" in url else RSS
        return web.Response(url, 200, {}, body)

    own, others = order(feeds=[FEED]), {"science": ["https://open.example.org/rss"]}
    plan = planning.draft(own, others, FakeClaude(plan=planned()), "planner", TODAY, lambda url: True, fetch)
    assert [entry["from"] for entry in plan["headlines"]] == ["feed", "feed", "open", "open"]


def test_a_feed_that_is_both_own_and_open_is_the_listeners_and_listed_once():
    plan = draft(FakeClaude(plan=planned()), feeds=[FEED], open_feeds=[FEED])
    assert [entry["from"] for entry in plan["headlines"]] == ["feed", "feed"]


def test_many_open_feeds_still_give_several_entries_each():
    many = [f"https://feed.example.org/{number}" for number in range(40)]

    def fetch(url):
        items = "".join(f"<item><title>T</title><link>{url}/{n}</link></item>" for n in range(9))
        return web.Response(url, 200, {}, f'<rss version="2.0"><channel>{items}</channel></rss>'.encode())

    claude = FakeClaude(plan=planned())
    plan = planning.draft(order(), {"science": many}, claude, "planner", TODAY, lambda url: True, fetch)
    assert len(plan["headlines"]) == 40 * planning.MAX_PER_OPEN_FEED


def test_general_news_feeds_give_more_titles_than_the_others():
    def fetch(url):
        items = "".join(f"<item><title>T</title><link>{url}/{n}</link></item>" for n in range(40))
        return web.Response(url, 200, {}, f'<rss version="2.0"><channel>{items}</channel></rss>'.encode())

    groups = {"science": ["https://science.org"], "news": ["https://news.org", "https://news2.org"]}
    plan = planning.draft(order(), groups, FakeClaude(plan=planned()), "planner", TODAY, lambda url: True, fetch)
    given = [entry["url"].split("/")[2] for entry in plan["headlines"]]
    assert [given.count(host) for host in ("news.org", "news2.org", "science.org")] == [15, 15, 4]


def test_an_open_feed_gives_only_its_newest_entries(monkeypatch):
    monkeypatch.setattr(planning, "MAX_PER_OPEN_FEED", 1)
    plan = draft(FakeClaude(plan=planned()), open_feeds=[FEED])
    assert [entry["title"] for entry in plan["headlines"]] == ["Newer"]


def test_feed_entries_that_may_not_be_read_are_not_planned_with():
    claude = FakeClaude(plan=planned())
    plan = draft(claude, lambda url: not url.endswith("/2"), feeds=[FEED])
    assert "Older" in claude.calls[0][3] and "Newer" not in claude.calls[0][3]
    assert plan["excluded_entries"] == {"feed.example.org": 1}


def test_planning_knows_prior_knowledge_but_not_who_the_listener_is():
    claude = FakeClaude(plan=planned())
    draft(claude, prior_knowledge="I know the basics", about="PERSONAL", interests=["PERSONAL"])
    assert "I know the basics" in claude.calls[0][3]
    assert "PERSONAL" not in str(claude.calls)


@pytest.mark.parametrize("basis, searches", [("current", 5), ("mixed", 3), ("knowledge", 2)])
def test_number_of_searches_depends_on_the_basis(basis, searches):
    plan = draft(FakeClaude(plan=planned(*"abcdefg", basis=basis, points=list("1234567"))))
    assert (len(plan["searches"]), len(plan["points"])) == (searches, planning.MAX_POINTS)


@pytest.mark.parametrize("broken", [{"question": " "}, {"points": []}, {"searches": []}])
def test_a_plan_without_the_essentials_is_refused(broken):
    with pytest.raises(AnswerError):
        draft(FakeClaude(plan=planned(**broken)))


def test_own_knowledge_needs_no_search():
    plan = draft(FakeClaude(plan=planned(basis="knowledge", searches=[])))
    assert "none" in planning.describe(plan)


def test_a_change_keeps_the_feeds_and_is_counted():
    first = draft(FakeClaude(plan=planned(entries=[1])), feeds=[FEED])
    claude = FakeClaude(plan=planned(points=["Nur Kosten"], entries=[2]))
    second = planning.change(order(), first, "only costs please", claude, "planner", TODAY)
    prompt = claude.calls[0][3]
    assert "<wanted_change>only costs please</wanted_change>" in prompt and "Technik" in prompt and "Newer" in prompt
    assert (second["points"], second["changes"]) == (["Nur Kosten"], 1)
    assert ([entry["title"] for entry in second["entries"]], second["headlines"]) == (["Older"], first["headlines"])


def test_the_listener_sees_everything_that_matters():
    text = planning.describe(draft(FakeClaude(plan=planned("heat pump cost 2026", kind="overview", basis="mixed"))))
    for part in ("Lohnt sich das?", "overview", "what the AI already knows", "2. Kosten", "heat pump cost 2026"):
        assert part in text
