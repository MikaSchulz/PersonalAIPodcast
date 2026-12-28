"""Asks Claude through Claude Code, on the Claude plan of the person at this computer.

Only for that person's own tests, never for other listeners and never on Google Cloud. Calls that need
the web go elsewhere, because Claude Code cannot guarantee our rules for sites. Nothing here may cost
API credit by accident: docs/decisions/0028.
"""

import json
import os
import subprocess
import tempfile
from collections.abc import Callable

from podcast.ai import AI, AIError, Answer, AnswerError, WebTool
from podcast.costs import CostMeter, Usage

# All that Claude Code gets to see of our environment. Keys, tokens and other providers stay out.
PASSED_ON = ("PATH", "HOME", "USER", "LOGNAME", "LANG", "TMPDIR", "CLAUDE_CONFIG_DIR")
PLAN_SIGN_IN = "claude.ai"  # as `claude auth status` calls it
CLOUD_RUN = ("CLOUD_RUN_JOB", "K_SERVICE")  # set by Google in jobs and services

TIMEOUT = 15 * 60
# Tokens cannot be counted without the API. German text has more than three characters per token.
CHARS_PER_TOKEN = 2
OWN_INSTRUCTIONS = 2_000  # tokens that Claude Code adds
# The model has to hand over its answer in the wanted form as a tool call, which it can forget.
ATTEMPTS = 2
MISSED = "error_max_structured_output_retries"  # as Claude Code calls it
UNUSABLE = ("max_tokens", "refusal")
FINISHED = ("tool_use", "end_turn", *UNUSABLE)
READ = ("inputTokens", "cacheReadInputTokens", "cacheCreationInputTokens")


class FormMissed(AnswerError):
    """The answer did not come in the wanted form."""


class ClaudeCode:
    def __init__(self, meter: CostMeter, web: Callable[[], AI]):
        """`web` connects to the AI for calls with web tools. It is only called when one is needed."""
        if any(name in os.environ for name in CLOUD_RUN):
            raise AIError("A Claude plan is only for tests on your own computer, not for Google Cloud.")
        self._meter = meter
        self._connect_web = web
        self._web: AI | None = None
        self._version = f"Claude Code {_run(['--version']).stdout.split(' ')[0].strip()}"
        _check_sign_in()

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
        if tools:
            self._web = self._web or self._connect_web()
            return self._web.ask(step, model, system, prompt, max_written, tools, schema)
        for attempt in range(1, ATTEMPTS + 1):
            try:
                data = self._send(step, model, system, prompt, max_written, schema)
                break
            except FormMissed:
                if attempt == ATTEMPTS:
                    raise
        if schema:
            return Answer(json.dumps(data, ensure_ascii=False), data)
        if not data.strip():
            raise AnswerError("Claude's answer is empty.")
        return Answer(data.strip())

    def _send(
        self, step: str, model: str, system: str, prompt: str, max_written: int, schema: dict | None
    ) -> dict | str:
        """Makes exactly one request, records what it would have cost and returns the answer.

        Plain text is asked for as plain text. Asked for in a form, a model that was told to answer with
        nothing but its text often leaves the form out, and the answer is lost.
        """
        _check_sign_in()  # it can expire during a run
        form = json.dumps(schema) if schema else ""
        read = (len(system) + len(prompt) + len(form)) // CHARS_PER_TOKEN + OWN_INSTRUCTIONS
        number = self._meter.reserve(step, model, Usage(read, max_written), plan=self._version)
        arguments = [
            "-p",
            "--safe-mode",  # no CLAUDE.md, hooks, skills, plugins and MCP servers
            *("--setting-sources", ""),  # settings could bring in an API key
            "--strict-mcp-config",
            *("--tools", ""),
            "--no-session-persistence",
            *("--model", model),
            *("--effort", "medium"),  # the default of our models on the API
            *("--system-prompt", system),
            *(("--json-schema", form) if schema else ()),
            *("--output-format", "json"),
        ]
        limits = {
            "CLAUDE_CODE_MAX_OUTPUT_TOKENS": str(max_written),
            "CLAUDE_CODE_MAX_RETRIES": "3",  # if Claude is busy
            "CLAUDE_CODE_DISABLE_ATTACHMENTS": "1",  # an @path in a web page would add that file from this computer
            "MAX_STRUCTURED_OUTPUT_RETRIES": "0",  # we repeat ourselves, so that every request is counted
        }
        done = _run(arguments, prompt, limits)
        try:
            result = json.loads(done.stdout)
            # `usage` says 0 if the answer has the wrong form, although it was used up.
            used = list(result["modelUsage"].values())
            read = sum(model_usage[kind] for model_usage in used for kind in READ)
            written = sum(model_usage["outputTokens"] for model_usage in used)
        except (ValueError, KeyError, TypeError, AttributeError) as exc:
            detail = (done.stderr or done.stdout).strip()[:300]
            raise AIError(f"The answer of Claude Code could not be read: {detail or 'it is empty'}") from exc
        if not read and not written:
            self._meter.release(number)
        elif result.get("stop_reason") in FINISHED:
            self._meter.settle(number, Usage(read, written))
        # Otherwise the answer broke off. Its usage is too low, so the highest cost stays.
        if not schema and written > max_written:
            # Claude Code goes on by itself after a cut and then returns only the last part of the text.
            raise AnswerError(f"Claude's answer is longer than {max_written} tokens, so its beginning is missing.")
        return _data(result, wants_text=not schema)


def _data(result: dict, wants_text: bool = False) -> dict | str:
    stop_reason = result.get("stop_reason")
    if stop_reason in UNUSABLE:
        raise AnswerError(f"Claude's answer is incomplete (reason: {stop_reason}).")
    if result.get("subtype") == MISSED:
        raise FormMissed("Claude's answer is not in the wanted form.")
    if result.get("is_error"):  # for example the limit of the plan is reached
        detail = result.get("result") or "; ".join(result.get("errors") or ()) or "no reason given"
        raise AIError(f"Claude Code could not answer: {detail}")
    if wants_text:
        text = result.get("result")
        return text if isinstance(text, str) else ""
    data = result.get("structured_output")
    if not isinstance(data, dict):
        raise FormMissed("Claude's answer is not in the wanted form.")
    return data


def _check_sign_in() -> None:
    """Claude Code would use other sign-ins too, and those cost credit."""
    try:
        status = json.loads(_run(["auth", "status"]).stdout)
        method, key = status["authMethod"], status.get("apiKeySource")
    except (ValueError, KeyError, TypeError) as exc:
        raise AIError("Claude Code does not say how it is signed in. Update it with `claude update`.") from exc
    if method != PLAN_SIGN_IN or key:
        raise AIError(
            f"Claude Code is not signed in with a Claude plan (found: {key or method}), so this could cost API "
            "credit. Sign in with `claude auth login` and choose your Claude account."
        )


def _run(arguments: list[str], text: str = "", limits: dict[str, str] | None = None) -> subprocess.CompletedProcess:
    """Runs Claude Code in an empty folder, without the sign-in of `ant`, which would cost credit."""
    with tempfile.TemporaryDirectory() as folder, tempfile.TemporaryDirectory() as no_sign_in:
        environment = {name: os.environ[name] for name in PASSED_ON if name in os.environ}
        environment |= {"ANTHROPIC_CONFIG_DIR": no_sign_in, **(limits or {})}
        try:
            return subprocess.run(
                ["claude", *arguments],
                input=text,
                env=environment,
                cwd=folder,
                capture_output=True,
                encoding="utf-8",
                timeout=TIMEOUT,
            )
        except FileNotFoundError as exc:
            raise AIError("Claude Code is not installed: https://code.claude.com/docs/en/setup") from exc
        except subprocess.TimeoutExpired as exc:
            raise AIError(f"Claude Code did not answer within {TIMEOUT // 60} minutes.") from exc
