"""Fetches small files from the web: feeds and what the opt-out check needs. Articles are read by Claude.

Addresses come from strangers (feeds, search results), so only public web servers are contacted.
"""

import ipaddress
import socket
import time
from dataclasses import dataclass
from urllib.parse import urljoin, urlsplit

import requests

USER_AGENT = "PersonalAIPodcast/1.0"
TIMEOUT_SECONDS = 10
MAX_SECONDS = 20
MAX_BYTES = 1_000_000
MAX_REDIRECTS = 5


class WebError(Exception):
    """An address could not be fetched."""


@dataclass(frozen=True)
class Response:
    url: str
    status: int
    headers: dict[str, str]  # names in lower case
    body: bytes
    complete: bool = True  # False if the file is longer than MAX_BYTES

    @property
    def redirect(self) -> str | None:
        target = self.headers.get("location")
        if self.status not in (301, 302, 303, 307, 308) or not target:
            return None
        try:
            return urljoin(self.url, target)
        except ValueError as exc:
            raise WebError(f"redirects to an invalid address: {exc}") from exc


def fetch(url: str) -> Response:
    """Fetches one address and does not follow redirects."""
    _require_public(url)
    deadline = time.monotonic() + MAX_SECONDS
    try:
        with requests.get(
            url, headers={"User-Agent": USER_AGENT}, timeout=TIMEOUT_SECONDS, stream=True, allow_redirects=False
        ) as response:
            body, complete = bytearray(), True
            for chunk in response.iter_content(65_536):
                body += chunk
                if time.monotonic() > deadline:
                    raise WebError("took too long")
                if len(body) > MAX_BYTES:
                    complete = False
                    break
            headers = {name.lower(): value for name, value in response.headers.items()}
            return Response(url, response.status_code, headers, bytes(body[:MAX_BYTES]), complete)
    except (requests.RequestException, ValueError) as exc:
        raise WebError(type(exc).__name__) from exc


def fetch_following(url: str, fetch=fetch) -> Response:
    """Fetches one address and follows redirects."""
    for _ in range(MAX_REDIRECTS + 1):
        response = fetch(url)
        if not response.redirect:
            return response
        url = response.redirect
    raise WebError("too many redirects")


def _require_public(url: str) -> None:
    try:
        parts = urlsplit(url)
        host, port = parts.hostname, parts.port
    except ValueError as exc:
        raise WebError("invalid address") from exc
    if parts.scheme not in ("http", "https") or not host:
        raise WebError("not a web address")
    try:
        found = socket.getaddrinfo(host, port or 443, type=socket.SOCK_STREAM)
    except (OSError, UnicodeError) as exc:
        raise WebError("unknown server") from exc
    if not all(ipaddress.ip_address(entry[4][0].split("%")[0]).is_global for entry in found):
        raise WebError("not a public server")
