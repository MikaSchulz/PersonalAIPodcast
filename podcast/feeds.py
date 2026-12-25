"""Reads the listener's own feeds: titles, dates and links, no teasers."""

import calendar
from collections.abc import Callable
from datetime import UTC, datetime

import feedparser

from podcast import web

MAX_ENTRIES = 60
MAX_TITLE_LENGTH = 200


def read_feeds(
    addresses: list[str], fetch=web.fetch, allowed: Callable[[str], bool] = lambda url: True
) -> tuple[list[dict], list[dict]]:
    """Returns the newest entries that may be read, evenly spread, and the feeds that are of no use."""
    entries, failed = [], []
    per_feed = max(1, MAX_ENTRIES // max(1, len(addresses)))
    for address in addresses:
        try:
            answer = web.fetch_following(address, fetch)
        except web.WebError as exc:
            failed.append({"url": address, "detail": str(exc)})
            continue
        found = _entries(answer) if answer.status == 200 else []
        newest = found[:per_feed]
        usable = [entry for entry in newest if allowed(entry["url"])]
        entries += usable
        if newest and not usable:
            failed.append({"url": address, "detail": "the site opts out or its rules could not be checked"})
        elif not newest:
            detail = "no entries" if answer.status == 200 else f"status {answer.status}"
            failed.append({"url": address, "detail": detail})
    return entries, failed


def _entries(answer: web.Response) -> list[dict]:
    # Given as bytes, so that feedparser never fetches anything itself.
    parsed = feedparser.parse(answer.body, response_headers={"content-location": answer.url})
    entries = [
        {
            "url": entry.link,
            "title": " ".join(entry.get("title", "").split())[:MAX_TITLE_LENGTH],
            "published": _date(entry),
        }
        for entry in parsed.entries
        if entry.get("link", "").startswith(("http://", "https://"))
    ]
    return sorted(entries, key=lambda entry: entry["published"] or "", reverse=True)


def _date(entry) -> str | None:
    parsed = entry.get("published_parsed") or entry.get("updated_parsed")
    if not parsed:
        return None
    return datetime.fromtimestamp(calendar.timegm(parsed), UTC).date().isoformat()
