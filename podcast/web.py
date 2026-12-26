"""Fetches files from the web: feeds and what the opt-out check needs. Articles are read by Claude.

Addresses come from strangers (feeds, search results), so only public web servers are contacted.
"""

import ipaddress
import socket
import time
from collections.abc import Callable, Iterator
from contextlib import contextmanager
from dataclasses import dataclass
from pathlib import Path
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


def fetch(url: str, max_bytes: int = MAX_BYTES, max_seconds: float = MAX_SECONDS) -> Response:
    """Fetches one address and does not follow redirects."""
    with _open(url) as response:
        body, complete = bytearray(), True
        for chunk in _chunks(response, max_seconds):
            body += chunk
            if len(body) > max_bytes:
                complete = False
                break
        return Response(url, response.status_code, _headers(response), bytes(body[:max_bytes]), complete)


def download(
    url: str,
    target: Path,
    max_bytes: int,
    max_seconds: float,
    max_redirects: int = 10,
    progress: Callable[[int, int | None], object] = lambda done, total: None,
    refuse: Callable[[str], bool] = lambda url: False,
) -> None:
    """Saves a large file, completely or not at all. Follows redirects and checks every stop.

    `progress` is told how many bytes are there and how many are expected, if the server says so.
    An address for which `refuse` is true is never opened, not even after a redirect.
    """
    for _ in range(max_redirects + 1):
        if refuse(url):
            raise WebError("leads to a server that must not be used")
        with _open(url) as response:
            stop = Response(url, response.status_code, _headers(response), b"")
            if stop.redirect:
                url = stop.redirect
                continue
            if stop.status != 200:
                raise WebError(f"status {stop.status}")
            length = stop.headers.get("content-length", "")
            expected = int(length) if length.isdecimal() else None
            try:
                with target.open("wb") as f:
                    for chunk in _chunks(response, max_seconds):
                        f.write(chunk)
                        if f.tell() > max_bytes:
                            raise WebError("file is too large")
                        progress(f.tell(), expected)
            except BaseException:
                target.unlink(missing_ok=True)
                raise
            return
    raise WebError("too many redirects")


def fetch_following(url: str, fetch=fetch, max_redirects: int = MAX_REDIRECTS) -> Response:
    """Fetches one address and follows redirects."""
    for _ in range(max_redirects + 1):
        response = fetch(url)
        if not response.redirect:
            return response
        url = response.redirect
    raise WebError("too many redirects")


@contextmanager
def _open(url: str) -> Iterator[requests.Response]:
    _require_public(url)
    try:
        with requests.get(
            url, headers={"User-Agent": USER_AGENT}, timeout=TIMEOUT_SECONDS, stream=True, allow_redirects=False
        ) as response:
            yield response
    except (requests.RequestException, ValueError) as exc:
        raise WebError(type(exc).__name__) from exc


def _chunks(response: requests.Response, max_seconds: float) -> Iterator[bytes]:
    deadline = time.monotonic() + max_seconds
    for chunk in response.iter_content(65_536):
        yield chunk
        if time.monotonic() > deadline:
            raise WebError("took too long")


def _headers(response: requests.Response) -> dict[str, str]:
    return {name.lower(): value for name, value in response.headers.items()}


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
