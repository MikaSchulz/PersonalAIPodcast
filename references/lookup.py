"""Finds the episode behind a Spotify link in the public feed of its show.

Spotify only gives the title. Apple's podcast search leads from the title to the feed, and the feed
to the audio. Nothing else is loaded from Spotify, because its audio is copy-protected.
https://developer.spotify.com/documentation/embeds/reference/oembed
https://performance-partners.apple.com/search-api
"""

import calendar
import json
import re
import unicodedata
from dataclasses import dataclass, field
from datetime import UTC, datetime
from email.utils import parsedate_to_datetime
from functools import partial
from urllib.parse import urlencode, urlsplit

import feedparser

from podcast import web

SPOTIFY = "https://open.spotify.com/oembed"
APPLE = "https://itunes.apple.com"
MAX_FEED_BYTES = 40_000_000  # feeds of daily shows with all their episodes are long
MAX_FEED_SECONDS = 120
MAX_HITS = 200  # the most that Apple gives for one search


class LookupFailed(Exception):
    """The episode was not found, or not without doubt. The text says what to do."""


@dataclass(frozen=True)
class Episode:
    show: str
    title: str
    publisher: str | None = None
    published: str | None = None  # as a date, e.g. 2026-12-25
    genres: list[str] = field(default_factory=list)
    keywords: list[str] = field(default_factory=list)
    language: str | None = None
    copyright: str | None = None
    audio: str | None = None
    website: str | None = None
    feed: str | None = None


def is_link(source: str) -> bool:
    return bool(re.match(r"(https?://|spotify:)", source.strip(), re.IGNORECASE))


# Its links, and the servers that hold its files.
SPOTIFY_HOSTS = ("spotify.com", "spotify.link", "scdn.co", "spotifycdn.com")


def is_spotify(url: str) -> bool:
    host = (urlsplit(url).hostname or "").rstrip(".")
    return any(host == name or host.endswith(f".{name}") for name in SPOTIFY_HOSTS)


def outside_spotify(fetch):
    """The same `fetch`, but it opens nothing from Spotify, not even after a redirect."""

    def guarded(url: str) -> web.Response:
        if is_spotify(url):
            raise web.WebError("leads to Spotify")
        return fetch(url)

    return guarded


def spotify_id(link: str) -> str:
    """The ID of the episode in a link such as https://open.spotify.com/intl-de/episode/<ID>?si=..."""
    link = link.strip()
    if match := re.fullmatch(r"spotify:episode:([A-Za-z0-9]{22})", link):
        return match[1]
    parts = urlsplit(link)
    if parts.hostname == "open.spotify.com":
        if match := re.fullmatch(r"(?:/intl-[a-z-]+)?/episode/([A-Za-z0-9]{22})/?", parts.path):
            return match[1]
        if "/show/" in parts.path:
            raise LookupFailed("This link leads to a whole show. Copy the link of one episode.")
    raise LookupFailed("This is not a link to an episode on Spotify, such as https://open.spotify.com/episode/...")


def find(link: str, show: str | None = None, country: str = "DE", fetch=None) -> Episode:
    """Finds the episode. `show` is the name of the show, for titles that several shows use."""
    fetch = fetch or partial(web.fetch, max_bytes=MAX_FEED_BYTES, max_seconds=MAX_FEED_SECONDS)
    title = _title(spotify_id(link), fetch)
    shows = _shows_by_name(show, country, fetch) if show else _shows_by_episode(title, country, fetch)
    if not shows:
        if show:
            raise LookupFailed(f'No show called "{show}" was found. Write its name exactly as in the podcast app.')
        raise LookupFailed(
            f'"{title}" was not found in public feeds. Try again with the name of the show: --show "...". '
            "If the show exists only on Spotify, it cannot be used."
        )
    if len(shows) > 1:
        names = ", ".join(sorted(f'"{found["show"]}"' for found in shows))
        raise LookupFailed(f'"{title}" fits several shows: {names}. Say which one: --show "..."')
    if not shows[0]["feed"]:
        raise LookupFailed(f'"{shows[0]["show"]}" has no public feed, so it cannot be used.')
    return _episode(shows[0]["feed"], title, shows[0]["genres"], outside_spotify(fetch))


def _title(episode_id: str, fetch) -> str:
    page = f"https://open.spotify.com/episode/{episode_id}"
    title = _json(f"{SPOTIFY}?{urlencode({'url': page})}", fetch, "Spotify").get("title")
    if not isinstance(title, str) or not _same(title):
        raise LookupFailed("Spotify gave no title for this link. Is the episode still there?")
    return title.strip()


def _shows_by_episode(title: str, country: str, fetch) -> list[dict]:
    found = _apple(
        "search", fetch, term=title, media="podcast", entity="podcastEpisode", country=country, limit=MAX_HITS
    )
    hits = [hit for hit in found if _same(hit.get("trackName")) == _same(title)]
    if len(found) >= MAX_HITS:
        raise LookupFailed(f'Too many episodes are called something like "{title}". Say which show: --show "..."')
    return _shows(hits, country, fetch)


def _shows_by_name(name: str, country: str, fetch) -> list[dict]:
    hits = _apple("search", fetch, term=name, media="podcast", entity="podcast", country=country, limit=MAX_HITS)
    return _shows([hit for hit in hits if _same(hit.get("collectionName")) == _same(name)], country, fetch)


def _shows(hits: list[dict], country: str, fetch) -> list[dict]:
    """Each show once. One without a public feed is kept, because the link may mean exactly that one."""
    shows = {}
    for number in dict.fromkeys(hit.get("collectionId") for hit in hits):
        hit = next(hit for hit in hits if hit.get("collectionId") == number)
        if not hit.get("feedUrl") and number:
            hit = next(iter(_apple("lookup", fetch, id=number, country=country)), hit)
        feed = hit.get("feedUrl")
        shows[feed or number] = {
            "show": hit.get("collectionName") or "?",
            "feed": feed,
            "genres": _genres(hit.get("genres")),
        }
    return list(shows.values())


def _genres(found) -> list[str]:
    names = [genre.get("name") if isinstance(genre, dict) else genre for genre in found or []]
    return [name for name in names if isinstance(name, str) and name != "Podcasts"]


def _apple(path: str, fetch, **query) -> list[dict]:
    results = _json(f"{APPLE}/{path}?{urlencode(query)}", fetch, "Apple's podcast search").get("results")
    return [hit for hit in results if isinstance(hit, dict)] if isinstance(results, list) else []


def _json(url: str, fetch, who: str) -> dict:
    try:
        answer = web.fetch_following(url, fetch)
        if answer.status != 200:
            raise web.WebError(f"status {answer.status}")
        data = json.loads(answer.body)
    except (web.WebError, ValueError) as exc:
        raise LookupFailed(f"{who} did not answer as expected ({exc}). Try again later.") from exc
    return data if isinstance(data, dict) else {}


def _episode(feed: str, title: str, genres: list[str], fetch) -> Episode:
    try:
        answer = web.fetch_following(feed, fetch, max_redirects=10)
        if answer.status != 200 or not answer.complete:
            raise web.WebError(f"status {answer.status}" if answer.status != 200 else "too long")
    except web.WebError as exc:
        raise LookupFailed(f"The feed of the show could not be read ({exc}).") from exc
    # Given as bytes, so that feedparser never fetches anything itself.
    parsed = feedparser.parse(answer.body)
    show = parsed.feed
    entries = [entry for entry in parsed.entries if _same(entry.get("title", "")) == _same(title)]
    if len(entries) != 1:
        problem = "is not in" if not entries else "is there more than once in"
        raise LookupFailed(f'"{title}" {problem} the public feed of "{show.get("title", feed)}".')
    entry = entries[0]
    audio = next((link["href"] for link in entry.get("enclosures", []) if _is_audio(link)), None)
    if not audio:
        raise LookupFailed(f'The feed has no audio file for "{title}".')
    return Episode(
        show=show.get("title", ""),
        title=entry.title,
        publisher=show.get("author"),
        published=_date(entry),
        genres=genres or _tags(show),
        keywords=_tags(entry),
        language=show.get("language"),
        copyright=show.get("rights"),
        audio=audio,
        website=show.get("link"),
        feed=feed,
    )


def _date(entry) -> str | None:
    """The day where the show is made. In UTC, an episode from just after midnight would be a day early."""
    try:
        return f"{parsedate_to_datetime(entry.get('published', '')):%Y-%m-%d}"
    except ValueError:
        parsed = entry.get("published_parsed")
        return f"{datetime.fromtimestamp(calendar.timegm(parsed), UTC):%Y-%m-%d}" if parsed else None


def _is_audio(link: dict) -> bool:
    return bool(link.get("href")) and (link.get("type") or "audio/").startswith("audio/")


def _tags(part) -> list[str]:
    return [tag["term"] for tag in part.get("tags", []) if tag.get("term")]


def _same(title: str | None) -> str:
    """What has to match in two titles: the words, whatever their case and the punctuation between them."""
    text = unicodedata.normalize("NFKC", title or "").casefold()
    return " ".join(re.findall(r"[\w+#&]+", text))
