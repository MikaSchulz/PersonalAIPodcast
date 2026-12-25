"""What the steps of an episode expect from an AI, whoever provides it. Knows no provider.

`claude_api.py` and `claude_code.py` fulfil it (docs/decisions/0028). Steps import only this module.
"""

from dataclasses import dataclass, field
from typing import Protocol

# Longer addresses cannot be read. Claude's fetch tool refuses them (error url_too_long).
# https://platform.claude.com/docs/en/agents-and-tools/tool-use/web-fetch-tool
MAX_ADDRESS = 250


class AIError(RuntimeError):
    """The AI could not deliver a usable answer."""


class AnswerError(AIError):
    """The AI answered, but this one answer cannot be used. Other calls can still work."""


class SiteRefused(AnswerError):
    """The site shuts out the AI's own web access, although its rules for bots may let us in."""


@dataclass(frozen=True)
class WebSearch:
    """Lets the AI search the web. Pages of the sites in `without` must not appear, whatever the AI wants."""

    without: tuple[str, ...] = ()
    max_uses: int = 1


@dataclass(frozen=True)
class ReadPage:
    """Lets the AI open pages of the site of this address, and of no other."""

    url: str
    max_tokens: int  # longer pages are cut off


WebTool = WebSearch | ReadPage


@dataclass(frozen=True)
class Found:
    """A page that a web search returned."""

    url: str
    title: str
    age: str  # as the search gives it, for example "December 3, 2026", or empty


@dataclass(frozen=True)
class Answer:
    text: str
    data: dict = field(default_factory=dict)  # filled if a schema was given
    found: tuple[Found, ...] = ()
    fetched: tuple[str, ...] = ()  # addresses of pages that were really fetched
    fetch_errors: tuple[str, ...] = ()
    search_errors: tuple[str, ...] = ()


class AI(Protocol):
    def ask(
        self,
        step: str,
        model: str,
        system: str,
        prompt: str,
        max_written: int,
        tools: tuple[WebTool, ...] = (),
        schema: dict | None = None,
    ) -> Answer:
        """Returns the answer or raises AIError. `max_written` includes the model's thinking.

        With a JSON schema, the answer is delivered as `data` in that form. Every call is recorded
        in the cost meter, and LimitReached is raised before a call that could break the limit.
        """
