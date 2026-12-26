"""Asks Claude through the API, paid with API credit. One of the ways behind `ai.py`.

Every call goes through the cost meter.
"""

import json
import logging
import os
import time
from dataclasses import dataclass, replace
from urllib.parse import urlsplit

import anthropic
from anthropic import WorkloadIdentityCredentials
from google.auth.exceptions import GoogleAuthError
from google.auth.transport.requests import Request
from google.oauth2 import id_token

from podcast.ai import AIError, Answer, AnswerError, Found, SiteRefused, WebSearch, WebTool
from podcast.costs import CostMeter, Usage

logger = logging.getLogger(__name__)

# Waiting times in seconds before trying again when the provider is busy.
RETRY_DELAYS = (2, 10, 30)
RETRY_STATUS = (408, 409, 429)

# Claude refuses the whole request if a page to fetch is on a site that shuts it out. There is no code for it.
SHUT_OUT = "not accessible to our user agent"

# The sign-in on Google Cloud: docs/decisions/0014. The IDs come from the Claude Console and are not secret.
RULE = "ANTHROPIC_FEDERATION_RULE_ID"
AUDIENCE = "https://api.anthropic.com"

# Counting tokens is only an estimate and does not accept tools that run at Anthropic.
COUNT_MARGIN = 1.05
TOKENS_PER_TOOL_DEFINITION = 3_000

# How often an answer that Claude paused during long tool use is continued.
MAX_CONTINUATIONS = 2

# Nobody knows the length of search results in advance, so this is a generous guess.
SEARCH_TOKENS = 10_000


@dataclass(frozen=True)
class ServerTool:
    """A tool that runs at Anthropic, such as web search. Its results count as text read."""

    definition: dict
    max_uses: int
    max_tokens_per_use: int
    is_search: bool = False


class ClaudeAPI:
    def __init__(self, meter: CostMeter, client: anthropic.Anthropic | None = None):
        # The SDK's own retries are off: after a lost connection the first attempt may have
        # been charged, and only we can count it.
        try:
            self._client = client or anthropic.Anthropic(max_retries=0, credentials=_google_identity())
        except anthropic.AnthropicError as exc:
            raise AIError(f"{_sign_in_help()}\n{exc}") from exc
        self._meter = meter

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
        tools = tuple(_server_tool(tool) for tool in tools)
        request = {"model": model, "system": system, "messages": [{"role": "user", "content": prompt}]}
        if schema:
            request["output_config"] = {"format": {"type": "json_schema", "schema": schema}}
        try:
            counted = self._client.messages.count_tokens(**request).input_tokens
        except (anthropic.APIConnectionError, anthropic.APIStatusError) as exc:
            if isinstance(exc, anthropic.AuthenticationError):
                raise AIError(f"{_sign_in_help()}\n{exc}") from exc
            raise AIError(f"Claude cannot be reached: {exc}") from exc
        except (anthropic.AnthropicError, TypeError) as exc:  # TypeError: the SDK found no sign-in at all
            raise AIError(f"{_sign_in_help()}\n{exc}") from exc
        prompt_tokens = round(counted * COUNT_MARGIN) + TOKENS_PER_TOOL_DEFINITION * len(tools)
        if tools:  # the limit counts for the whole answer, also when it is continued
            request["tools"] = [{**tool.definition, "max_uses": tool.max_uses} for tool in tools]

        content = []
        for _ in range(MAX_CONTINUATIONS + 1):
            left = tuple(_after_use(tool, content) for tool in tools)
            message = self._send(step, model, request, max_written, highest_usage(prompt_tokens, max_written, left))
            content += message.content
            if message.stop_reason != "pause_turn":
                return _answer(message.stop_reason, content, schema)
            # Claude goes on where it stopped when it gets its own unfinished answer back.
            request["messages"] = [request["messages"][0], {"role": "assistant", "content": list(content)}]
            used = _usage(message.usage)
            prompt_tokens = used.read + used.written + max((tool.max_tokens_per_use for tool in tools), default=0)
        raise AnswerError("Claude paused its answer too often.")

    def _send(self, step: str, model: str, request: dict, max_written: int, highest: Usage):
        """Sends one request, tries again if Claude is busy and records what it cost."""
        for delay in (*RETRY_DELAYS, None):
            number = self._meter.reserve(step, model, highest)
            try:
                with self._client.messages.stream(**request, max_tokens=max_written) as stream:
                    message = stream.get_final_message()
            except anthropic.APIStatusError as exc:
                # An error inside a started answer has status 200 and may have been charged.
                if exc.response.status_code < 400:
                    raise AIError(f"Claude's answer broke off: {exc}") from exc
                self._meter.release(number)
                if exc.response.status_code == 400 and SHUT_OUT in str(exc):
                    raise SiteRefused("the site shuts out Claude") from exc
                busy = exc.status_code in RETRY_STATUS or exc.status_code >= 500
                if not busy or delay is None:
                    raise AIError(f"Claude refused the request: {exc}") from exc
                logger.warning("Claude is busy (%s), trying again in %d seconds.", exc.status_code, delay)
                time.sleep(delay)
            except anthropic.APIError as exc:
                raise AIError(f"The connection to Claude was lost: {exc}") from exc
            except Exception as exc:  # e.g. an empty or damaged answer, may have been charged
                raise AIError(f"Claude's answer could not be read: {exc!r}") from exc
            else:
                if message.stop_reason is None:  # cut off, so the usage is not final
                    raise AIError("Claude's answer broke off.")
                self._meter.settle(number, _usage(message.usage))
                return message


def _server_tool(tool: WebTool) -> ServerTool:
    """The basic versions of both tools. The newer ones run extra code at Anthropic to filter results."""
    if isinstance(tool, WebSearch):
        definition = {"type": "web_search_20250305", "name": "web_search"}
        if tool.without:
            definition["blocked_domains"] = list(tool.without)
        return ServerTool(definition, tool.max_uses, SEARCH_TOKENS, is_search=True)
    definition = {
        "type": "web_fetch_20250910",
        "name": "web_fetch",
        "max_content_tokens": tool.max_tokens,
        "allowed_domains": [urlsplit(tool.url).hostname],
    }
    return ServerTool(definition, max_uses=1, max_tokens_per_use=tool.max_tokens)


def signed_in(model: str) -> None:
    """Raises an AIError if Claude does not accept the sign-in. Counting tokens is free."""
    try:
        client = anthropic.Anthropic(max_retries=0, credentials=_google_identity())
        client.messages.count_tokens(model=model, messages=[{"role": "user", "content": "Hello"}])
    except (anthropic.AnthropicError, GoogleAuthError, TypeError) as exc:
        raise AIError(f"{_sign_in_help()}\n{exc}") from exc


def _google_identity() -> WorkloadIdentityCredentials | None:
    """On Google Cloud, the job proves who it is with a token from Google. Nothing secret is stored: decision 0014.

    None leaves it to the SDK to find the sign-in, as on the owner's computer.
    """
    if RULE not in os.environ:
        return None
    return WorkloadIdentityCredentials(
        identity_token_provider=lambda: id_token.fetch_id_token(Request(), AUDIENCE),
        federation_rule_id=os.environ[RULE],
        organization_id=os.environ.get("ANTHROPIC_ORGANIZATION_ID", ""),
        service_account_id=os.environ.get("ANTHROPIC_SERVICE_ACCOUNT_ID"),
        workspace_id=os.environ.get("ANTHROPIC_WORKSPACE_ID"),
    )


def _sign_in_help() -> str:
    """The SDK finds a sign-in on its own, but a set key always wins, even an invalid one."""
    if "ANTHROPIC_API_KEY" in os.environ:
        return (
            "Claude does not accept the ANTHROPIC_API_KEY that is set. "
            "Remove it to use the sign-in from `ant auth login` instead."
        )
    if RULE in os.environ:
        return "Claude does not accept the identity of this Google Cloud job. Check the IDs from the Claude Console."
    return "No valid sign-in for Claude. On your own computer, `ant auth login` creates one."


def highest_usage(prompt_tokens: int, max_written: int, tools: tuple[ServerTool, ...]) -> Usage:
    """The most a call can use. After every tool use, the model reads everything so far again."""
    uses = sum(tool.max_uses for tool in tools)
    largest_result = max((tool.max_tokens_per_use for tool in tools), default=0)
    read = prompt_tokens * (uses + 1) + (largest_result + max_written) * uses * (uses + 1) // 2
    return Usage(read, max_written, searches=sum(tool.max_uses for tool in tools if tool.is_search))


def _usage(usage) -> Usage:
    # Cached text is normally cheaper to read and 25% dearer to store. Counting it a little
    # too high is fine, because we do not use the cache on purpose.
    stored, reused = usage.cache_creation_input_tokens or 0, usage.cache_read_input_tokens or 0
    searches = usage.server_tool_use.web_search_requests if usage.server_tool_use else 0
    return Usage(usage.input_tokens + reused + round(stored * 1.25), usage.output_tokens, searches)


def _after_use(tool: ServerTool, content: list) -> ServerTool:
    """The tool with the uses that are left."""
    used = sum(block.type == "server_tool_use" and block.name == tool.definition["name"] for block in content)
    return replace(tool, max_uses=max(0, tool.max_uses - used))


def _answer(stop_reason: str, content: list, schema: dict | None) -> Answer:
    if stop_reason != "end_turn":
        raise AnswerError(f"Claude's answer is incomplete (reason: {stop_reason}).")
    texts = [block.text for block in content if block.type == "text"]
    # Before using a tool, Claude may write a few words. The answer in JSON is the last text.
    text = (texts[-1] if schema and texts else "".join(texts)).strip()
    if not text:
        raise AnswerError("Claude's answer is empty.")
    data = {}
    if schema:
        try:
            data = json.loads(text)
        except ValueError as exc:
            raise AnswerError("Claude's answer is not valid JSON.") from exc

    # A failed search or fetch is part of a normal answer and has an error code instead of a result.
    searches = [block.content for block in content if block.type == "web_search_tool_result"]
    fetches = [block.content for block in content if block.type == "web_fetch_tool_result"]
    return Answer(
        text=text,
        data=data,
        found=tuple(
            Found(page.url, page.title, page.page_age or "")
            for pages in searches
            if isinstance(pages, list)
            for page in pages
        ),
        fetched=tuple(page.url for page in fetches if page.type == "web_fetch_result"),
        fetch_errors=tuple(page.error_code for page in fetches if page.type != "web_fetch_result"),
        search_errors=tuple(pages.error_code for pages in searches if not isinstance(pages, list)),
    )
