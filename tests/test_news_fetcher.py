import json
import time
from email.utils import formatdate
from xml.sax.saxutils import escape

import feedparser
import pytest

from podcast import news_fetcher

real_parse = feedparser.parse


def entry(title, summary="A summary of the story.", age_hours=1.0):
    published = None if age_hours is None else formatdate(time.time() - age_hours * 3600)
    return title, summary, published


def rss(entries):
    items = ""
    for title, summary, published in entries:
        date = f"<pubDate>{published}</pubDate>" if published else ""
        items += (
            f"<item><title>{escape(title)}</title><description>{escape(summary)}</description>"
            f"<link>https://example.org/a</link>{date}</item>"
        )
    return f'<?xml version="1.0"?><rss version="2.0"><channel><title>Feed</title>{items}</channel></rss>'


@pytest.fixture
def feeds(monkeypatch):
    """Maps feed URLs to entries, or to an exception. Real feedparser, no network."""
    content = {}

    def parse(url):
        if isinstance(content[url], Exception):
            raise content[url]
        return real_parse(rss(content[url]))

    monkeypatch.setattr(news_fetcher.feedparser, "parse", parse)
    return content


def make_config(feeds_by_category, **overrides):
    return {
        "categories": {category: 1 for category in feeds_by_category},
        "feeds": feeds_by_category,
        "num_topics": 40,
        "target_chars": 10_000,
        "history_path": "history.json",
        **overrides,
    }


def titles(topics):
    return [topic.title for topic in topics]


def test_skips_old_entries_and_ads_but_keeps_undated_ones(feeds):
    feeds["https://a.example/rss"] = [
        entry("Bridge closed after storm"),
        entry("Museum reopens downtown", age_hours=48),
        entry("Anzeige: Buy this laptop"),
        entry("heise+ | Paywalled deep dive"),
        entry("Undated budget report", age_hours=None),
    ]

    topics = news_fetcher.fetch_topics(make_config({"welt": ["https://a.example/rss"]}))

    assert titles(topics) == ["Bridge closed after storm", "Undated budget report"]


def test_strips_html_from_summaries(feeds):
    feeds["https://a.example/rss"] = [entry("Bridge closed", "<p>Closed <b>today</b></p>")]

    topics = news_fetcher.fetch_topics(make_config({"welt": ["https://a.example/rss"]}))

    assert topics[0].summary == "Closed today"


def test_same_story_from_two_outlets_is_merged_and_ranked_first(feeds):
    feeds["https://www.a.example/rss"] = [
        entry("Zoo welcomes a baby panda"),
        entry("Parliament passes new climate law"),
    ]
    feeds["https://b.example/rss"] = [entry("Parliament passes new climate law today")]

    topics = news_fetcher.fetch_topics(
        make_config({"welt": ["https://www.a.example/rss", "https://b.example/rss"]})
    )

    assert len(topics) == 2
    assert "climate law" in topics[0].title
    assert topics[0].source_count == 2
    assert topics[1].source_count == 1


def test_merged_story_keeps_the_best_ranked_version_and_feed_order_decides_ties(feeds):
    feeds["https://a.example/rss"] = [
        entry("Zoo welcomes a baby panda"),
        entry("Volcano erupts overnight"),
        entry("Parliament passes new climate law"),
    ]
    feeds["https://b.example/rss"] = [
        entry("Museum reopens downtown"),
        entry("Parliament passes new climate law today"),
    ]

    topics = news_fetcher.fetch_topics(make_config({"welt": ["https://a.example/rss", "https://b.example/rss"]}))

    assert titles(topics) == [
        "Parliament passes new climate law today",
        "Zoo welcomes a baby panda",
        "Museum reopens downtown",
        "Volcano erupts overnight",
    ]


def test_similar_wording_about_different_stories_is_not_merged(feeds):
    feeds["https://a.example/rss"] = [entry("Parliament passes climate law"), entry("Government plans new tax law")]

    assert len(news_fetcher.fetch_topics(make_config({"welt": ["https://a.example/rss"]}))) == 2


def test_same_outlet_twice_counts_as_one_source(feeds):
    feeds["https://a.example/rss"] = [
        entry("Parliament passes new climate law"),
        entry("Parliament passes new climate law today"),
    ]

    topics = news_fetcher.fetch_topics(make_config({"welt": ["https://a.example/rss"]}))

    assert [topic.source_count for topic in topics] == [1]


def test_covered_topics_do_not_repeat_on_the_next_run(feeds):
    config = make_config({"welt": ["https://a.example/rss"]})
    feeds["https://a.example/rss"] = [entry("Parliament passes new climate law")]
    news_fetcher.fetch_topics(config)

    feeds["https://a.example/rss"] = [
        entry("Parliament passes new climate law today"),
        entry("Zoo welcomes a baby panda"),
    ]

    assert titles(news_fetcher.fetch_topics(config)) == ["Zoo welcomes a baby panda"]


def test_recent_history_survives_later_runs(feeds):
    config = make_config({"welt": ["https://a.example/rss"]})
    for title in ["Parliament passes new climate law", "Zoo welcomes a baby panda"]:
        feeds["https://a.example/rss"] = [entry(title)]
        news_fetcher.fetch_topics(config)

    feeds["https://a.example/rss"] = [entry("Parliament passes new climate law"), entry("Bridge closed after storm")]

    assert titles(news_fetcher.fetch_topics(config)) == ["Bridge closed after storm"]


def test_topic_can_return_after_the_retention_window(feeds, tmp_path):
    title = "Parliament passes new climate law"
    covered_at = time.time() - 73 * 3600
    (tmp_path / "history.json").write_text(json.dumps([{"title": title, "covered_at": covered_at}]))
    feeds["https://a.example/rss"] = [entry(title)]
    config = make_config({"welt": ["https://a.example/rss"]}, history_retention_hours=72)

    assert titles(news_fetcher.fetch_topics(config)) == [title]

    saved = json.loads((tmp_path / "history.json").read_text())
    assert len(saved) == 1
    assert saved[0]["covered_at"] > covered_at


def test_unreadable_history_does_not_stop_the_run(feeds, tmp_path):
    (tmp_path / "history.json").write_text("not json")
    feeds["https://a.example/rss"] = [entry("Bridge closed after storm")]

    topics = news_fetcher.fetch_topics(make_config({"welt": ["https://a.example/rss"]}))

    assert titles(topics) == ["Bridge closed after storm"]


DISTINCT_TITLES = [
    "Bridge closed",
    "Zoo panda born",
    "Election results",
    "Museum fire",
    "Volcano erupts",
    "Jazz festival",
]


def test_character_budget_limits_the_number_of_topics(feeds):
    # Each 100-character summary is estimated at 600 script characters.
    feeds["https://a.example/rss"] = [entry(title, "x" * 100) for title in DISTINCT_TITLES]

    topics = news_fetcher.fetch_topics(make_config({"welt": ["https://a.example/rss"]}, target_chars=1200))

    assert titles(topics) == DISTINCT_TITLES[:2]


def test_num_topics_is_a_hard_ceiling(feeds):
    feeds["https://a.example/rss"] = [entry(title) for title in DISTINCT_TITLES]

    topics = news_fetcher.fetch_topics(make_config({"welt": ["https://a.example/rss"]}, num_topics=3))

    assert len(topics) == 3


def test_category_weights_split_the_budget_and_zero_excludes(feeds):
    feeds["https://a.example/rss"] = [entry(title, "x" * 100) for title in DISTINCT_TITLES]
    feeds["https://b.example/rss"] = [
        entry(title, "x" * 100) for title in ["Chip shortage ends", "Browser update", "Quantum record"]
    ]
    feeds["https://c.example/rss"] = [entry("Cup final tonight")]
    config = make_config(
        {"welt": ["https://a.example/rss"], "tech": ["https://b.example/rss"], "sport": ["https://c.example/rss"]},
        categories={"welt": 3, "tech": 1, "sport": 0},
        target_chars=2400,
    )

    categories = [topic.category for topic in news_fetcher.fetch_topics(config)]

    assert categories == ["welt", "welt", "welt", "tech"]


def test_unused_budget_moves_to_other_categories(feeds):
    feeds["https://a.example/rss"] = []
    feeds["https://b.example/rss"] = [entry(title, "x" * 100) for title in DISTINCT_TITLES]
    config = make_config({"welt": ["https://a.example/rss"], "tech": ["https://b.example/rss"]}, target_chars=2400)

    assert len(news_fetcher.fetch_topics(config)) == 4


def test_longer_summaries_get_more_script_space(feeds):
    feeds["https://a.example/rss"] = [entry("Bridge closed", "x" * 300), entry("Zoo panda born", "x" * 100)]

    topics = news_fetcher.fetch_topics(make_config({"welt": ["https://a.example/rss"]}, target_chars=4000))

    assert [topic.target_length for topic in topics] == [3000, 1000]


def test_one_broken_feed_does_not_stop_the_others(feeds):
    feeds["https://a.example/rss"] = OSError("unreachable")
    feeds["https://b.example/rss"] = [entry("Bridge closed after storm")]

    topics = news_fetcher.fetch_topics(make_config({"welt": ["https://a.example/rss", "https://b.example/rss"]}))

    assert titles(topics) == ["Bridge closed after storm"]


def test_no_topics_at_all_is_an_error(feeds):
    feeds["https://a.example/rss"] = []

    with pytest.raises(RuntimeError, match="No topics"):
        news_fetcher.fetch_topics(make_config({"welt": ["https://a.example/rss"]}))
