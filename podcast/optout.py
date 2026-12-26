"""Checks whether a page may be used: no exclusion of automated use or text and data mining
(docs/decisions/0009), and not one of the sites we leave out ourselves (docs/decisions/0020 and 0027).

Two signals count: robots.txt and the TDM reservation protocol (TDMRep). If a check fails
or its result is unclear, the page must not be read.
https://w3c.github.io/cg-reports/tdmrep/CG-FINAL-tdmrep-20240510/
"""

import json
import re
from dataclasses import dataclass
from html.parser import HTMLParser
from urllib.parse import urlsplit

from protego import Protego

from podcast import web

# The general rules, today's bots of Anthropic and two older names that sites still list.
# https://support.claude.com/en/articles/8896518
BOTS = ("*", "ClaudeBot", "Claude-User", "Claude-SearchBot", "anthropic-ai", "Claude-Web")

ALLOWED = "allowed"
OPTED_OUT = "opted_out"
UNCLEAR = "check_failed"
UNREADABLE = "unreadable"
NOT_A_WEB_PAGE = "not a web page"  # the detail for a file that reserves nothing, but may do so inside


@dataclass(frozen=True)
class Result:
    status: str
    url: str  # where the page really is, after redirects
    detail: str = ""


class OptOutCheck:
    """Remembers the rules of each site, so they are fetched once per run.

    Addresses longer than `max_address` cannot be opened later, so they are of no use either.
    """

    def __init__(self, fetch=web.fetch, never_use: list[str] = (), max_address: int | None = None):
        self._fetch = fetch
        self._never_use = tuple(never_use)
        self._max_address = max_address
        self._files: dict[str, web.Response | web.WebError] = {}

    def check(self, url: str) -> Result:
        try:
            for _ in range(web.MAX_REDIRECTS + 1):
                # A redirect can lead to another site, so every stop is checked.
                if refused := self._refused(url):
                    return refused
                reserved = self._reserved_by_file(url)
                page = self._fetch(url)
                if not page.redirect:
                    return _check_page(page, reserved)
                url = page.redirect
            return Result(UNREADABLE, url, "too many redirects")
        except web.WebError as exc:
            return Result(UNCLEAR, url, str(exc))

    def check_site(self, url: str) -> Result:
        """Only looks at the rule files, not at the page. Quick, for sorting out many addresses."""
        try:
            if refused := self._refused(url):
                return refused
            self._reserved_by_file(url)  # not final, the page itself can still say otherwise
            return Result(ALLOWED, url)
        except web.WebError as exc:
            return Result(UNCLEAR, url, str(exc))

    def on_list(self, url: str) -> bool:
        """Whether the site is on our list of sites that are not used. Needs no network."""
        host = (urlsplit(url).hostname or "").rstrip(".")
        return any(host == domain or host.endswith(f".{domain}") for domain in self._never_use)

    def _refused(self, url: str) -> Result | None:
        """Why the page cannot be used, as far as its address and the rules for bots show it."""
        if self.on_list(url):
            return Result(OPTED_OUT, url, "on our list of sites that are not used")
        if self._max_address and len(url) > self._max_address:
            return Result(UNREADABLE, url, "address too long to be opened")
        return None if self._site_allows(url) else Result(OPTED_OUT, url, "robots.txt")

    def _site_allows(self, url: str) -> bool:
        text = self._site_file(url, "/robots.txt")
        if text is None or _is_web_page(text):
            return True
        try:
            rules = Protego.parse(text)
            return all(rules.can_fetch(url, bot) for bot in BOTS)
        except Exception as exc:  # the parser does not document its errors
            raise web.WebError("robots.txt cannot be understood") from exc

    def _reserved_by_file(self, url: str) -> bool | None:
        text = self._site_file(url, "/.well-known/tdmrep.json")
        if text is None or _is_web_page(text):
            return None
        try:
            rules = json.loads(text.lstrip("\ufeff"))
            parts = urlsplit(url)
            path = (parts.path or "/") + (f"?{parts.query}" if parts.query else "")
            for rule in rules:
                if _matches(rule["location"], path):
                    return _reservation(rule["tdm-reservation"])
        except (ValueError, TypeError, KeyError) as exc:
            raise web.WebError("tdmrep.json cannot be understood") from exc
        return None

    def _site_file(self, url: str, path: str) -> str | None:
        """Returns the text of a file, or None if the site does not have it."""
        parts = urlsplit(url)
        address = f"{parts.scheme}://{parts.netloc}{path}"
        if address not in self._files:
            try:
                self._files[address] = web.fetch_following(address, self._fetch)
            except web.WebError as exc:
                self._files[address] = web.WebError(f"{path}: {exc}")
        answer = self._files[address]
        if isinstance(answer, web.WebError):
            raise answer
        if answer.status in (404, 410):
            return None
        if answer.status != 200:
            raise web.WebError(f"{path}: status {answer.status}")
        if not answer.complete:
            raise web.WebError(f"{path}: too long")
        return answer.body.decode("utf-8", errors="replace")


def _check_page(page: web.Response, reserved: bool | None) -> Result:
    if page.status in (404, 410):
        return Result(UNREADABLE, page.url, f"status {page.status}")
    if page.status != 200:
        return Result(UNCLEAR, page.url, f"status {page.status}")

    # The later signal wins, as the protocol defines. One without a value changes nothing.
    in_header = _reservation(page.headers.get("tdm-reservation"))
    reserved = reserved if in_header is None else in_header
    is_html = "html" in page.headers.get("content-type", "").lower()
    if is_html:
        head = _Head()
        head.feed(page.body.decode("utf-8", errors="replace"))
        if head.reserved is None and not page.complete and not head.finished:
            return Result(UNCLEAR, page.url, "page too long to check")
        reserved = reserved if head.reserved is None else head.reserved
    if reserved:
        return Result(OPTED_OUT, page.url, "text and data mining reserved")
    if not is_html:
        # PDFs can carry an opt-out inside, which is not checked.
        return Result(UNREADABLE, page.url, NOT_A_WEB_PAGE)
    return Result(ALLOWED, page.url)


class _Head(HTMLParser):
    """Finds <meta name="tdm-reservation" content="1">."""

    def __init__(self):
        super().__init__()
        self.reserved: bool | None = None
        self.finished = False

    def handle_starttag(self, tag, attrs):
        self.finished = self.finished or tag == "body"
        values = {name: value or "" for name, value in attrs}
        if tag == "meta" and values.get("name", "").strip().lower() == "tdm-reservation":
            self.reserved = _reservation(values.get("content"))


def _is_web_page(text: str) -> bool:
    """Many sites answer with a normal web page when a file does not exist."""
    return text.lstrip("\ufeff \t\r\n").startswith("<")


def _reservation(value) -> bool | None:
    """Other values than 0 and 1 count as not set, as the protocol defines."""
    values = {part.strip() for part in str(value).split(",")}  # a header sent twice arrives as "1, 1"
    return True if "1" in values else False if "0" in values else None


def _matches(pattern: str, path: str) -> bool:
    ends = pattern.endswith("$")
    expression = ".*".join(re.escape(part) for part in pattern.removesuffix("$").split("*"))
    return re.match(expression + ("$" if ends else ""), path) is not None
