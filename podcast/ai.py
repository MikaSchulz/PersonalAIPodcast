"""Talks to Claude for episodes on request. No other step module does, so the provider can be replaced.

Every call goes through the cost meter. The old daily podcast (script_writer.py) does not use this.
"""

import logging
import time
from dataclasses import dataclass

import anthropic

from podcast.costs import CostMeter, Usage

logger = logging.getLogger(__name__)

# Waiting times in seconds before trying again when the provider is busy.
RETRY_DELAYS = (2, 10, 30)
RETRY_STATUS = (408, 409, 429)

# Counting tokens is only an estimate and does not accept tools that run at Anthropic.
COUNT_MARGIN = 1.05
TOKENS_PER_TOOL_DEFINITION = 3_000


class AIError(RuntimeError):
    """Claude could not deliver a usable answer."""


@dataclass(frozen=True)
class ServerTool:
    """A tool that runs at Anthropic, such as web search. Its results count as text read."""

    definition: dict
    max_uses: int
    max_tokens_per_use: int
    is_search: bool = False


class Claude:
    def __init__(self, meter: CostMeter, client: anthropic.Anthropic | None = None):
        # The SDK's own retries are off: after a lost connection the first attempt may have
        # been charged, and only we can count it.
        self._client = client or anthropic.Anthropic(max_retries=0)
        self._meter = meter

    def ask(
        self, step: str, model: str, system: str, prompt: str, max_written: int, tools: tuple[ServerTool, ...] = ()
    ) -> str:
        """Returns Claude's answer as text. `max_written` includes the model's thinking."""
        request = {"model": model, "system": system, "messages": [{"role": "user", "content": prompt}]}
        try:
            counted = self._client.messages.count_tokens(**request).input_tokens
        except anthropic.APIError as exc:
            raise AIError(f"Claude cannot be reached: {exc}") from exc
        except TypeError as exc:  # the SDK's way of saying that there is no API key
            raise AIError(f"Is ANTHROPIC_API_KEY set in .env? {exc}") from exc
        prompt_tokens = round(counted * COUNT_MARGIN) + TOKENS_PER_TOOL_DEFINITION * len(tools)
        highest = highest_usage(prompt_tokens, max_written, tools)
        if tools:
            request["tools"] = [{**tool.definition, "max_uses": tool.max_uses} for tool in tools]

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
                return _text(message)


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


def _text(message) -> str:
    if message.stop_reason != "end_turn":
        raise AIError(f"Claude's answer is incomplete (reason: {message.stop_reason}).")
    text = "".join(block.text for block in message.content if block.type == "text").strip()
    if not text:
        raise AIError("Claude's answer is empty.")
    return text
