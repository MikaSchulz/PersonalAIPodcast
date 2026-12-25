import json
from urllib.parse import urlsplit

import pytest
from fakes import TODAY, FakeClaude, allow, dossier, found, note, order

from podcast import material, optout, research
from podcast.ai import AIError, Answer, AnswerError, SiteRefused

MAX_READ = 15


def links(count=4, **fields):
    pages = [
        {"url": f"https://s{n}.org/a", "angle": "costs", "from": "search", "published": None} for n in range(count)
    ]
    gaps = {"missing": [], "failed_searches": [], "excluded_sites": [], "excluded_entries": {}}
    return {"pages": pages, **gaps, **fields}


def read(claude, given=None, check=allow, before=None, so_far=None, save=lambda _: None):
    return research.read(
        order(),
        given or links(),
        before or dossier(),
        claude,
        "reader",
        TODAY,
        check,
        MAX_READ,
        so_far,
        save,
        progress=lambda _: None,
    )


def search(claude, *terms, check=allow, check_first=(), entries=(), known=()):
    searches = [{"terms": text, "angle": f"angle of {text}"} for text in terms or ("one",)]
    return research.search(order(), searches, claude, "searcher", check, list(check_first), list(entries), set(known))


def choose(claude, hits):
    return research.choose(order(), hits, claude, "chooser", TODAY, MAX_READ)


def entry(url, title="Feed title"):
    return {"url": url, "title": title, "published": "2026-12-24", "from": "feed"}


def test_each_search_runs_on_its_own():
    claude = FakeClaude(search=found("https://found.org"))
    search(claude, "one", "two")
    assert [(step, model) for step, model, *_ in claude.calls] == [("search", "searcher")] * 2
    assert "<search_terms>one</search_terms>" in claude.calls[0][3] and "two" not in claude.calls[0][3]
    assert [tool.max_uses for tool in claude.calls[0][4]] == [1]


def test_sources_come_from_own_feeds_and_from_web_search():
    claude = FakeClaude(
        search=found("https://found.org", made_up=["https://made-up.org"]),
        choose={"pages": [{"number": n, "angle": "a"} for n in (1, 3, 3, 0, 9)], "missing": ["critics"]},
    )
    hits = search(claude, entries=[entry("https://feed.org/2"), entry("https://feed.org/1")])
    assert [page["url"] for page in hits["pages"]] == ["https://feed.org/2", "https://feed.org/1", "https://found.org"]

    chosen = choose(claude, hits)
    assert [(p["url"], p["from"], p["published"]) for p in chosen["pages"]] == [
        ("https://feed.org/2", "feed", "2026-12-24"),
        ("https://found.org", "search", None),
    ]
    assert chosen["missing"] == ["critics"]
    prompt = claude.calls[-1][3]
    assert "[3] Title | found.org | May 1, 2026 | News report" in prompt and "angle of one" in prompt
    json.dumps([hits, chosen])


def test_pages_of_sites_that_exclude_us_are_sorted_out_before_the_paid_choice():
    def check_site(url):
        return optout.Result(optout.OPTED_OUT if url.endswith("/2") else optout.ALLOWED, url)

    claude = FakeClaude(
        search=found("https://a.org/1", "https://a.org/2"),
        choose={"pages": [{"number": 1, "angle": "a"}], "missing": []},
        read=note(),
    )
    hits = search(claude, "one", "two", check=check_site)
    assert [page["url"] for page in hits["pages"]] == ["https://a.org/1"]
    assert hits["excluded_entries"] == {"a.org": 1}

    before = dossier() | {"excluded_entries": {"feed.org": 1, "a.org": 2}}
    result = read(claude, choose(claude, hits), before=before)
    assert "a.org (3), feed.org (1)" in material.describe(result)


def test_pages_that_were_already_looked_at_are_not_found_again():
    claude = FakeClaude(search=found("https://old.org", "https://new.org"))
    assert [page["url"] for page in search(claude, known=["https://old.org"])["pages"]] == ["https://new.org"]


def test_sites_that_exclude_us_are_left_out_of_the_search():
    claude = FakeClaude(search=found("https://found.org"))
    status = {"https://www.no.org/": optout.OPTED_OUT, "https://www.unclear.org/": optout.UNCLEAR}

    def check_site(url):
        return optout.Result(status.get(url, optout.ALLOWED), url)

    result = search(claude, check=check_site, check_first=["no.org", "yes.org", "unclear.org"])
    assert claude.calls[0][4][0].without == ("no.org", "unclear.org")
    assert result["excluded_sites"] == ["no.org", "unclear.org"]

    search(claude, check=check_site, check_first=["yes.org"])
    assert claude.calls[-1][4][0].without == ()


def test_a_refused_search_names_the_reason():
    hits = search(FakeClaude(search=Answer("x", {"results": []}, search_errors=("request_too_large",))))
    assert hits["failed_searches"] == [{"terms": "one", "detail": "request_too_large"}]


def test_one_failed_search_does_not_stop_the_others():
    def reply(prompt):
        return AnswerError("broken") if "bad" in prompt else found("https://found.org")

    claude = FakeClaude(search=reply, choose={"pages": [], "missing": []})
    hits = search(claude, "bad", "good")
    assert len(hits["pages"]) == 1
    assert "Search failed: bad (broken)" in material.describe(read(claude, choose(claude, hits)))


def test_nothing_found_is_not_chosen_from():
    claude = FakeClaude(search=found("https://no.org"))
    chosen = choose(claude, search(claude, check=lambda url: optout.Result(optout.OPTED_OUT, url)))
    assert (chosen["pages"], chosen["missing"]) == ([], ["angle of one"])
    assert claude.steps() == ["search"]


def test_every_claim_has_what_later_steps_need():
    result = read(FakeClaude(read=note("Eins", "Zwei")))

    assert [claim["id"] for claim in result["claims"]] == [f"c{n}" for n in range(1, 9)]
    assert result["claims"][2] == {
        "id": "c3",
        "text": "Eins",
        "topic": "Preise",
        "type": "fast-moving",
        "origin": "source",
        "published": "2026-12-01",
        "source": "s2",
        "link": "https://s1.org/a",
    }
    assert result["researched"] == "2026-12-25"
    json.dumps(result)


@pytest.mark.parametrize(
    "date, expected", [("2026-12-01", "2026-12-01"), ("", "2026-12-20"), ("2027-01-01", "2026-12-20")]
)
def test_missing_or_impossible_date_falls_back_to_the_feed(date, expected):
    given = links()
    for page in given["pages"]:
        page["published"] = "2026-12-20"
    assert read(FakeClaude(read=note(published=date)), given)["claims"][0]["published"] == expected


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
            7: SiteRefused("not accessible"),
        }.items():
            if f"https://s{number}.org" in prompt:
                return answer
        return note()

    claude = FakeClaude(read=reply)
    result = read(claude, links(10), check)

    assert [(page["url"][8:10], page["reason"]) for page in result["skipped"]] == [
        ("s0", "opted_out"),
        ("s1", "check_failed"),
        ("s2", "opted_out"),
        ("s3", "unreadable"),
        ("s4", "unreadable"),
        ("s5", "unreadable"),
        ("s6", "unreadable"),
        ("s7", "opted_out"),
    ]
    assert len(result["sources"]) == 2
    skipped = "3 opted out or on our list of unused sites, 1 opt-out could not be checked, 4 not readable"
    assert skipped in material.describe(result)
    assert not any("https://s0.org" in call[3] or "https://s1.org" in call[3] for call in claude.calls)


def test_stops_reading_after_enough_pages():
    claude = FakeClaude(read=note())
    assert len(read(claude, links(25))["sources"]) == MAX_READ
    assert sum(call[0] == "read" for call in claude.calls) == MAX_READ


def test_two_addresses_of_the_same_page_count_once():
    result = read(
        FakeClaude(read=note()), links(6), lambda url: allow("https://same.org" if url < "https://s3" else url)
    )
    assert [source["url"] for source in result["sources"]].count("https://same.org") == 1


def test_a_second_round_adds_to_the_first_and_reads_nothing_twice():
    claude = FakeClaude(read=lambda prompt: note(readable="s1.org" not in prompt))
    first = read(claude, links(3, missing=["critics"]))
    second = read(claude, links(5, missing=["prices"]), before=first)
    assert second["missing"] == ["critics", "prices"]
    assert [source["id"] for source in second["sources"]] == ["s1", "s2", "s3", "s4"]
    assert [claim["id"] for claim in second["claims"]] == ["c1", "c2", "c3", "c4"]
    assert len(second["skipped"]) == 1 and len(claude.calls) == 5
    assert len(first["sources"]) == 2  # the saved result of the first round stays as it was


def test_reading_goes_on_after_the_last_page_that_was_saved():
    def reply(prompt):
        return AIError("no connection") if "s3.org" in prompt else note(readable="s1.org" not in prompt)

    steps, claude = [], FakeClaude(read=reply)
    with pytest.raises(AIError):
        read(claude, links(5, missing=["critics"]), save=lambda step: steps.append(json.loads(json.dumps(step))))
    assert [(len(step["sources"]), len(step["skipped"])) for step in steps] == [(1, 0), (1, 1), (2, 1)]

    claude = FakeClaude(read=note())
    result = read(claude, links(5, missing=["critics"]), so_far=steps[-1])
    assert len(claude.calls) == 2
    assert [source["id"] for source in result["sources"]] == ["s1", "s2", "s3", "s4"]
    assert result["missing"] == ["critics"]


def test_pages_read_before_an_interruption_count_towards_the_most(monkeypatch):
    monkeypatch.setattr("test_research.MAX_READ", 3)
    before = dossier()
    so_far = read(FakeClaude(read=note()), links(2), before=before)
    claude = FakeClaude(read=note())
    assert len(read(claude, links(9), before=before, so_far=so_far)["sources"]) == 3
    assert len(claude.calls) == 1


def test_general_problem_with_claude_stops_the_run():
    with pytest.raises(AIError):
        read(FakeClaude(read=AIError("no connection")))


def test_only_the_checked_page_counts():
    def reply(prompt):
        return Answer("x", note(), fetched=("https://other.org/a",)) if "https://s0.org" in prompt else note()

    claude = FakeClaude(read=reply)
    result = read(claude)

    assert [page["url"] for page in result["skipped"]] == ["https://s0.org/a"]
    assert [urlsplit(call[4][0].url).hostname for call in claude.calls][:2] == ["s0.org", "s1.org"]


def test_link_leads_to_where_the_page_really_is():
    result = read(FakeClaude(read=note()), check=lambda url: allow(url.replace("/a", "/moved")))
    assert result["claims"][0]["link"] == result["sources"][0]["url"] == "https://s0.org/moved"


def test_gaps_from_the_search_are_kept_and_shown():
    given = links(missing=["critics"])
    given["pages"][0]["from"] = "feed"
    given["pages"][1]["from"] = "open"
    result = read(FakeClaude(read=note()), given)
    text = material.describe(result)
    assert "4 (1 from own feeds, 1 from open feeds, 2 from web search)" in text
    assert "No good page found for: critics" in text


def test_dossier_holds_nothing_but_notes_and_short_claims():
    result = read(FakeClaude(read=note(*["x" * 9_000] * 50, page_text="FULL TEXT")))
    assert set(result["sources"][0]) == {"id", "url", "angle", "from", "title", "publisher", "published"}
    assert "FULL TEXT" not in json.dumps(result)
    assert len(result["claims"]) == 4 * research.MAX_CLAIMS_PER_PAGE
    assert max(len(claim["text"]) for claim in result["claims"]) == material.MAX_CLAIM_LENGTH
