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
    return web.Response(url, 200 if url == FEED else 500, {}, RSS)


def draft(claude, may_read=lambda url: True, **fields):
    return planning.draft(order(**fields), claude, "planner", TODAY, may_read, feed_server)


def test_plan_is_based_on_titles_of_the_own_feeds():
    claude = FakeClaude(plan=planned())
    plan = draft(claude, feeds=[FEED, "https://down.org"])
    assert "Newer (2026-12-24)" in claude.calls[0][3] and "SECRET TEASER" not in str(claude.calls)
    assert [entry["title"] for entry in plan["entries"]] == ["Newer", "Older"]
    assert plan["failed_feeds"] == [{"url": "https://down.org", "detail": "status 500"}]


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
    first = draft(FakeClaude(plan=planned()), feeds=[FEED])
    claude = FakeClaude(plan=planned(points=["Nur Kosten"]))
    second = planning.change(order(), first, "only costs please", claude, "planner", TODAY)
    prompt = claude.calls[0][3]
    assert "<wanted_change>only costs please</wanted_change>" in prompt and "Technik" in prompt and "Newer" in prompt
    assert (second["points"], second["entries"], second["changes"]) == (["Nur Kosten"], first["entries"], 1)


def test_the_listener_sees_everything_that_matters():
    text = planning.describe(draft(FakeClaude(plan=planned("heat pump cost 2026", kind="overview", basis="mixed"))))
    for part in ("Lohnt sich das?", "overview", "what the AI already knows", "2. Kosten", "heat pump cost 2026"):
        assert part in text
