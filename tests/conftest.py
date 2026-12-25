"""Shared fixtures. No test may reach the network or use real credentials."""

import socket

import pytest

CREDENTIAL_VARS = (
    "ANTHROPIC_API_KEY",
    "ANTHROPIC_AUTH_TOKEN",
    "ANTHROPIC_PROFILE",
    "GOOGLE_APPLICATION_CREDENTIALS",
    "GOOGLE_OAUTH_CLIENT_SECRET",
    "GOOGLE_OAUTH_TOKEN",
)


@pytest.fixture(autouse=True)
def isolated(monkeypatch, tmp_path):
    def refuse(*args, **kwargs):
        raise AssertionError("Tests must not use the network")

    monkeypatch.setattr(socket.socket, "connect", refuse)
    monkeypatch.setattr(socket, "getaddrinfo", refuse)
    for name in CREDENTIAL_VARS:
        monkeypatch.delenv(name, raising=False)
    # Otherwise the SDK would find a real sign-in on the developer's computer.
    monkeypatch.setenv("ANTHROPIC_CONFIG_DIR", str(tmp_path / "no-sign-in"))
    monkeypatch.chdir(tmp_path)
