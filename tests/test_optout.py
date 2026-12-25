import json

import pytest

from podcast import optout, web
from podcast.optout import OptOutCheck

PAGE = "https://example.org/news/article"


def site(files=None, headers=None, body="<html><head></head><body>Text</body></html>", content_type="text/html"):
    """A pretend web server. Files that are not listed do not exist, and the article always does."""
    files = files or {}
    asked = []

    def fetch(url):
        asked.append(url)
        if url == PAGE and url not in files:
            return web.Response(url, 200, {"content-type": content_type, **(headers or {})}, body.encode())
        answer = files.get(url, files.get(url.removeprefix("https://example.org"), 404))
        if isinstance(answer, Exception):
            raise answer
        if isinstance(answer, web.Response):
            return answer
        if isinstance(answer, int):
            return web.Response(url, answer, {}, b"")
        return web.Response(url, 200, {}, answer.encode())

    fetch.asked = asked
    return fetch


def status(**options):
    return OptOutCheck(site(**options)).check(PAGE).status


def test_site_without_rules_may_be_read():
    assert status() == optout.ALLOWED


@pytest.mark.parametrize("bot", ["*", "ClaudeBot", "Claude-User", "Claude-SearchBot", "anthropic-ai"])
def test_robots_rule_for_everyone_or_for_anthropic_excludes_us(bot):
    assert status(files={"/robots.txt": f"User-agent: {bot}\nDisallow: /news/"}) == optout.OPTED_OUT


@pytest.mark.parametrize("rules", ["User-agent: GPTBot\nDisallow: /", "User-agent: *\nDisallow: /shop/", ""])
def test_robots_rule_for_others_does_not(rules):
    assert status(files={"/robots.txt": rules}) == optout.ALLOWED


@pytest.mark.parametrize("answer", [403, 429, 500, web.WebError("ConnectTimeout")])
@pytest.mark.parametrize("path", ["/robots.txt", "/.well-known/tdmrep.json", PAGE])
def test_failed_check_means_do_not_read(path, answer):
    assert status(files={path: answer}) == optout.UNCLEAR


def tdmrep(*rules):
    return {"/.well-known/tdmrep.json": json.dumps([{"location": p, "tdm-reservation": v} for p, v in rules])}


@pytest.mark.parametrize(
    "rules, expected",
    [
        ([("/", 1)], optout.OPTED_OUT),
        ([("/news/*", 1)], optout.OPTED_OUT),
        ([("/*article$", 1)], optout.OPTED_OUT),
        ([("/news$", 1)], optout.ALLOWED),
        ([("/shop/", 1)], optout.ALLOWED),
        ([("/news/", 0), ("/", 1)], optout.ALLOWED),  # the first match counts
        ([("/", 7)], optout.ALLOWED),  # not a valid value, counts as not set
    ],
)
def test_tdmrep_file(rules, expected):
    assert status(files=tdmrep(*rules)) == expected


@pytest.mark.parametrize("content", ["{", "[1]", '[{"location": "/"}]', "null"])
def test_damaged_tdmrep_file_means_do_not_read(content):
    assert status(files={"/.well-known/tdmrep.json": content}) == optout.UNCLEAR


@pytest.mark.parametrize("path", ["/robots.txt", "/.well-known/tdmrep.json"])
def test_web_page_instead_of_a_file_counts_as_missing(path):
    assert status(files={path: "\n<!doctype html><p>Not found"}) == optout.ALLOWED


def meta(value):
    return f'<html><head><META name="TDM-Reservation" content="{value}"></head><body></body></html>'


def test_header_and_meta_tag():
    assert status(headers={"tdm-reservation": "1"}) == optout.OPTED_OUT
    assert status(headers={"tdm-reservation": "1, 1"}) == optout.OPTED_OUT
    assert status(body=meta(1)) == optout.OPTED_OUT


def test_later_signal_wins_but_a_missing_one_changes_nothing():
    assert status(files=tdmrep(("/", 1)), headers={"tdm-reservation": "0"}) == optout.ALLOWED
    assert status(headers={"tdm-reservation": "0"}, body=meta(1)) == optout.OPTED_OUT
    assert status(files=tdmrep(("/", 1)), body=meta("?")) == optout.OPTED_OUT


def test_redirect_to_a_site_that_excludes_us():
    moved = web.Response(PAGE, 301, {"location": "https://other.org/x"}, b"")
    files = {PAGE: moved, "https://other.org/robots.txt": "User-agent: *\nDisallow: /"}

    result = OptOutCheck(site(files)).check(PAGE)

    assert (result.status, result.url) == (optout.OPTED_OUT, "https://other.org/x")


def test_missing_page_and_other_files_are_unreadable():
    assert status(files={PAGE: 404}) == optout.UNREADABLE
    assert status(content_type="application/pdf") == optout.UNREADABLE


def test_page_too_long_to_check():
    page = web.Response(PAGE, 200, {"content-type": "text/html"}, b"<html><head><script>", complete=False)
    assert status(files={PAGE: page}) == optout.UNCLEAR


def test_excluded_page_is_not_even_opened_and_rules_are_fetched_once():
    fetch = site({"/robots.txt": "User-agent: *\nDisallow: /"})
    check = OptOutCheck(fetch)
    check.check(PAGE)
    check.check(PAGE + "2")
    assert fetch.asked == ["https://example.org/robots.txt"]


def test_quick_check_reads_only_the_rule_files():
    fetch = site()
    assert OptOutCheck(fetch).check_site(PAGE).status == optout.ALLOWED
    assert PAGE not in fetch.asked
    blocked = site({"/robots.txt": "User-agent: ClaudeBot\nDisallow: /"})
    assert OptOutCheck(blocked).check_site(PAGE).status == optout.OPTED_OUT
    for file in ("/robots.txt", "/.well-known/tdmrep.json"):
        assert OptOutCheck(site({file: 500})).check_site(PAGE).status == optout.UNCLEAR


def test_sites_that_exclude_us_in_words_are_never_used():
    fetch = site()
    check = OptOutCheck(fetch, never_use=["example.org"])
    assert check.check(PAGE).status == optout.OPTED_OUT
    assert check.check_site("https://feeds.example.org/rss").status == optout.OPTED_OUT
    assert fetch.asked == []
    assert OptOutCheck(site(), never_use=["ample.org"]).check(PAGE).status == optout.ALLOWED


def test_addresses_that_cannot_be_opened_later_are_sorted_out_without_asking_the_site():
    fetch, long = site(), PAGE + "x" * 100
    check = OptOutCheck(fetch, max_address=len(long) - 1)
    assert check.check_site(long).status == check.check(long).status == optout.UNREADABLE
    assert fetch.asked == []
    assert OptOutCheck(site(), max_address=len(PAGE)).check_site(PAGE).status == optout.ALLOWED


def test_a_redirect_to_such_a_site_is_not_followed():
    fetch = site({PAGE: web.Response(PAGE, 302, {"location": "https://no.org/a"}, b"")})
    assert OptOutCheck(fetch, never_use=["no.org"]).check(PAGE).status == optout.OPTED_OUT
    assert "https://no.org/a" not in fetch.asked
