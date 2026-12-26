import socket

import pytest
import requests

from podcast import web
from podcast.web import WebError


def resolve_to(monkeypatch, *addresses):
    found = [(socket.AF_INET, socket.SOCK_STREAM, 6, "", (address, 443)) for address in addresses]
    monkeypatch.setattr(socket, "getaddrinfo", lambda *args, **kwargs: found)


class FakeReply:
    def __init__(self, chunks, status=200, headers=None):
        self.chunks, self.status_code, self.headers = chunks, status, headers or {}

    def __enter__(self):
        return self

    def __exit__(self, *args):
        return False

    def iter_content(self, size):
        yield from self.chunks


@pytest.mark.parametrize("address", ["127.0.0.1", "192.168.1.1", "10.0.0.5", "169.254.169.254", "::1"])
def test_private_servers_are_never_contacted(monkeypatch, address):
    resolve_to(monkeypatch, "93.184.216.34", address)
    monkeypatch.setattr(requests, "get", lambda *args, **kwargs: pytest.fail("contacted"))
    with pytest.raises(WebError, match="not a public server"):
        web.fetch("https://example.org/")


@pytest.mark.parametrize("url", ["file:///etc/passwd", "ftp://example.org", "https://", "http://[bad", "https://a:b"])
def test_only_web_addresses_are_accepted(url):
    with pytest.raises(WebError):
        web.fetch(url)


def test_long_files_are_cut_off(monkeypatch):
    resolve_to(monkeypatch, "93.184.216.34")
    monkeypatch.setattr(requests, "get", lambda *args, **kwargs: FakeReply([b"x" * 600_000] * 9, headers={"TDM": "1"}))

    response = web.fetch("https://example.org/")

    assert (len(response.body), response.complete, response.headers) == (web.MAX_BYTES, False, {"tdm": "1"})


def test_connection_problems_become_web_errors(monkeypatch):
    resolve_to(monkeypatch, "93.184.216.34")

    def fail(*args, **kwargs):
        raise requests.ConnectTimeout()

    monkeypatch.setattr(requests, "get", fail)
    with pytest.raises(WebError, match="ConnectTimeout"):
        web.fetch("https://example.org/")


def test_redirects_are_followed_but_not_forever():
    def fetch(url):
        if url.endswith("/old"):
            return web.Response(url, 301, {"location": "/new"}, b"")
        return web.Response(url, 200, {}, b"ok")

    assert web.fetch_following("https://example.org/old", fetch).url == "https://example.org/new"
    with pytest.raises(WebError, match="too many"):
        web.fetch_following("https://example.org", lambda url: web.Response(url, 302, {"location": url}, b""))


class Stream:
    """An answer of a server, given out in pieces."""

    def __init__(self, status=200, headers=None, pieces=()):
        self.status_code, self.headers, self.pieces = status, headers or {}, pieces

    def __enter__(self):
        return self

    def __exit__(self, *_):
        return False

    def iter_content(self, _):
        yield from self.pieces


def test_download_follows_redirects_and_checks_every_stop(monkeypatch, tmp_path):
    answers = {
        "https://example.org/a": Stream(302, {"Location": "https://cdn.example.org/a.mp3"}),
        "https://cdn.example.org/a.mp3": Stream(headers={"Content-Length": "4"}, pieces=[b"ab", b"cd"]),
    }
    checked, seen = [], []
    monkeypatch.setattr(web, "_require_public", checked.append)
    monkeypatch.setattr(web.requests, "get", lambda url, **_: answers[url])
    report = {"progress": lambda *numbers: seen.append(numbers)}
    web.download("https://example.org/a", tmp_path / "a", max_bytes=10, max_seconds=5, **report)
    assert seen == [(2, 4), (4, 4)]
    assert (tmp_path / "a").read_bytes() == b"abcd"
    assert checked == list(answers)


@pytest.mark.parametrize("answer", [Stream(404), Stream(pieces=[b"far too", b" long"])])
def test_download_leaves_no_half_file(monkeypatch, tmp_path, answer):
    monkeypatch.setattr(web, "_require_public", lambda url: None)
    monkeypatch.setattr(web.requests, "get", lambda url, **_: answer)
    with pytest.raises(WebError):
        web.download("https://example.org/a", tmp_path / "a", max_bytes=8, max_seconds=5)
    assert not (tmp_path / "a").exists()


def test_download_never_opens_a_refused_server(monkeypatch, tmp_path):
    opened = []
    monkeypatch.setattr(web, "_require_public", lambda url: None)
    answer = Stream(302, {"Location": "https://no.example.org/a"})
    monkeypatch.setattr(web.requests, "get", lambda url, **_: opened.append(url) or answer)
    with pytest.raises(WebError, match="must not be used"):
        web.download("https://example.org/a", tmp_path / "a", 8, 5, refuse=lambda url: "no." in url)
    assert opened == ["https://example.org/a"]
