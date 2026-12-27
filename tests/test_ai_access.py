"""The same expectations for every way to the AI, and what is special about Claude Code."""

import json
import os
import subprocess
from types import SimpleNamespace

import pytest
from test_claude_api import FakeSDK, status_error
from test_claude_api import answer as sdk_answer

from podcast import claude_code
from podcast.ai import AIError, AnswerError, WebSearch
from podcast.claude_api import ClaudeAPI
from podcast.claude_code import ClaudeCode
from podcast.costs import CostMeter, LimitReached
from podcast.episode_store import EpisodeStore

SONNET = "claude-sonnet-5-6"
SCHEMA = {"type": "object", "properties": {"x": {"type": "integer"}}, "required": ["x"], "additionalProperties": False}
PLAN = {"loggedIn": True, "authMethod": "claude.ai"}


class FakeProgram:
    """Stands in for the `claude` command. The form of its results was taken from version 2.1.358."""

    def __init__(self, *results, status=PLAN):
        self.results = list(results)
        self.status = status
        self.calls = []  # requests to the model only
        self.environments = []

    def __call__(self, command, *, input, env, cwd, **options):
        assert command[0] == "claude" and os.listdir(cwd) == []
        self.environments.append(env)
        if command[1:] == ["--version"]:
            return SimpleNamespace(stdout="2.1.358 (Claude Code)\n", stderr="")
        if command[1:] == ["auth", "status"]:
            return SimpleNamespace(stdout=json.dumps(self.status), stderr="")
        self.calls.append((command, input))
        result = self.results.pop(0)
        if isinstance(result, Exception):
            raise result
        return SimpleNamespace(stdout=result if isinstance(result, str) else json.dumps(result), stderr="")


def result(data=None, read=1_000, written=500, **fields):
    usage = {"inputTokens": read, "outputTokens": written, "cacheReadInputTokens": 0, "cacheCreationInputTokens": 0}
    return {
        "is_error": False,
        "subtype": "success",
        "stop_reason": "tool_use",
        "structured_output": data,
        "modelUsage": {SONNET: usage} if read or written else {},
    } | fields


def missed(stop_reason):
    """The answer is text ("end_turn"), does not match the schema ("tool_use") or broke off (None)."""
    no_usage = {"input_tokens": 0, "output_tokens": 0}  # what Claude Code says for "tool_use"
    return result(is_error=True, subtype="error_max_structured_output_retries", stop_reason=stop_reason, usage=no_usage)


@pytest.fixture
def meter(tmp_path):
    store = EpisodeStore(str(tmp_path / "episodes"))
    return CostMeter(store, store.create("x"), limit_usd=1)


@pytest.fixture
def program(monkeypatch):
    def install(*results, status=PLAN):
        fake = FakeProgram(*results, status=status)
        monkeypatch.setattr(subprocess, "run", fake)
        return fake

    return install


def no_web():
    raise AssertionError("not needed")


# The same for every way


@pytest.fixture(params=["api", "plan"])
def ai(request, meter, program, monkeypatch):
    """Connects to an AI that answers in the given way: with data, text or a problem."""
    monkeypatch.setattr("podcast.claude_api.time.sleep", lambda seconds: None)

    def connect(data=None, text="", problem=""):
        if request.param == "api":
            replies = {
                "cut off": sdk_answer("{", stop_reason="max_tokens"),
                "refused": sdk_answer("no", stop_reason="refusal"),
                "busy": status_error(529),
            }
            reply = replies[problem] if problem else sdk_answer(json.dumps(data) if data else text)
            return ClaudeAPI(meter, FakeSDK(*[reply] * 4))
        failed = {"is_error": True, "result": "API Error"}
        results = {
            "cut off": result(**failed, stop_reason="max_tokens"),
            "refused": result(**failed, stop_reason="refusal"),
            "busy": result(**failed, read=0, written=0, stop_reason="stop_sequence", api_error_status=529),
        }
        plain = result(stop_reason="end_turn", result=text)
        program(results[problem] if problem else result(data) if data else plain)
        return ClaudeCode(meter, no_web)

    return connect


def ask(ai, schema=None, max_written=2_000):
    return ai.ask("write", SONNET, "system", "prompt", max_written, schema=schema)


def test_text_is_returned_and_measured(ai, meter):
    assert ask(ai(text=" Hello \n")).text == "Hello"
    assert meter.spent == pytest.approx(0.007)


def test_data_is_returned_in_the_wanted_form(ai):
    answer = ask(ai(data={"x": 1}), SCHEMA)
    assert answer.data == {"x": 1} == json.loads(answer.text)


@pytest.mark.parametrize("problem", ["cut off", "refused"])
def test_an_unusable_answer_only_concerns_this_call_but_counts(ai, meter, problem):
    with pytest.raises(AnswerError):
        ask(ai(problem=problem), SCHEMA)
    assert meter.spent == pytest.approx(0.007)


def test_an_empty_answer_is_an_error(ai):
    with pytest.raises(AnswerError):
        ask(ai(text=" "))


def test_a_busy_ai_is_a_general_problem_and_costs_nothing(ai, meter):
    with pytest.raises(AIError) as caught:
        ask(ai(problem="busy"))
    assert not isinstance(caught.value, AnswerError)
    assert meter.spent == 0


def test_a_call_that_could_break_the_limit_is_not_made(ai, meter):
    with pytest.raises(LimitReached):
        ask(ai(text="Hello"), max_written=100_000)
    assert meter.spent == 0


# Only Claude Code


def test_what_the_plan_covers_is_recorded(meter, program):
    program(result({"x": 1}))
    ask(ClaudeCode(meter, no_web), SCHEMA)
    assert meter.on_plan == meter.spent == pytest.approx(0.007)
    assert meter._calls[0]["plan"] == "Claude Code 2.1.358"


def test_plain_text_is_asked_for_without_a_form_so_that_no_answer_is_lost_for_missing_it(meter, program):
    fake = program(result(stop_reason="end_turn", result="a: Text"))
    assert ask(ClaudeCode(meter, no_web)).text == "a: Text"
    assert "--json-schema" not in fake.calls[0][0]


def test_a_plain_text_that_claude_code_continued_is_refused_because_its_beginning_is_missing(meter, program):
    limit = 100
    program(result(stop_reason="end_turn", result="the last part", written=limit + 1))
    with pytest.raises(AnswerError, match="beginning is missing"):
        ClaudeCode(meter, no_web).ask("x", SONNET, "s", "p", limit)
    assert meter.spent > 0


def test_nothing_from_this_computer_reaches_the_call(meter, program, monkeypatch):
    dangerous = {
        "ANTHROPIC_API_KEY": "k",
        "ANTHROPIC_AUTH_TOKEN": "t",
        "ANTHROPIC_PROFILE": "p",
        "ANTHROPIC_BASE_URL": "u",
        "CLAUDE_CODE_USE_VERTEX": "1",
        "ANTHROPIC_FEDERATION_RULE_ID": "r",
    }
    for name, value in dangerous.items():
        monkeypatch.setenv(name, value)
    fake = program(result({"x": 1}))

    ask(ClaudeCode(meter, no_web), SCHEMA)

    ((command, text),) = fake.calls
    options = " ".join(command)
    assert "--safe-mode --setting-sources  --strict-mcp-config --tools  --no-session" in options
    assert "--bare" not in command
    assert text == "prompt"
    for environment in fake.environments:
        assert not dangerous.keys() & environment.keys()
        assert environment["ANTHROPIC_CONFIG_DIR"] != os.environ["ANTHROPIC_CONFIG_DIR"]
    assert fake.environments[-1]["CLAUDE_CODE_MAX_OUTPUT_TOKENS"] == "2000"
    assert fake.environments[-1]["CLAUDE_CODE_DISABLE_ATTACHMENTS"] == "1"  # or @path adds a file


@pytest.mark.parametrize(
    "status",
    [
        {"loggedIn": False, "authMethod": "none"},
        {"loggedIn": True, "authMethod": "oauth_token"},  # the sign-in of ant
        {"loggedIn": True, "authMethod": "api_key", "apiKeySource": "/login managed key"},
        {"loggedIn": True, "authMethod": "claude.ai", "apiKeySource": "ANTHROPIC_API_KEY"},
        {},
        [],
    ],
)
def test_only_a_sign_in_to_a_plan_is_accepted(meter, program, status):
    fake = program(status=status)
    with pytest.raises(AIError, match="Claude Code"):
        ClaudeCode(meter, no_web)
    assert fake.calls == [] and meter.spent == 0


def test_a_sign_in_that_ends_during_the_run_stops_it(meter, program):
    fake = program(result({"x": 1}))
    ai = ClaudeCode(meter, no_web)
    fake.status = {"loggedIn": True, "authMethod": "oauth_token"}
    with pytest.raises(AIError, match="claude auth login"):
        ask(ai)
    assert fake.calls == []


@pytest.mark.parametrize("name", ["CLOUD_RUN_JOB", "K_SERVICE"])
def test_the_plan_is_refused_on_google_cloud(meter, program, monkeypatch, name):
    monkeypatch.setenv(name, "podcast")
    program()
    with pytest.raises(AIError, match="Google Cloud"):
        ClaudeCode(meter, no_web)


def test_calls_with_web_tools_go_elsewhere(meter, program):
    fake = program()
    connected = []

    class Web:
        def ask(self, *arguments):
            return arguments

    def connect():
        connected.append(True)
        return Web()

    ai = ClaudeCode(meter, connect)
    assert connected == []
    tools = (WebSearch(("no.org",)),)
    call = ("search", SONNET, "s", "p", 100, tools, SCHEMA)
    for _ in range(2):
        assert ai.ask(*call) == call
    assert connected == [True] and fake.calls == []


@pytest.mark.parametrize("stop_reason", ["end_turn", "tool_use"])
def test_a_missed_form_is_tried_once_more_and_both_count(meter, program, stop_reason):
    program(missed(stop_reason), result({"x": 1}))
    assert ask(ClaudeCode(meter, no_web), SCHEMA).data == {"x": 1}
    assert meter.spent == pytest.approx(0.014)


def test_a_form_that_is_missed_twice_is_an_error(meter, program):
    program(missed("end_turn"), missed("tool_use"))
    with pytest.raises(AnswerError, match="wanted form"):
        ask(ClaudeCode(meter, no_web), SCHEMA)


def test_the_limit_of_the_plan_is_explained_and_nothing_else_is_tried(meter, program):
    fake = program(result(is_error=True, result="You've hit your session limit", read=0, written=0))
    with pytest.raises(AIError, match="session limit"):
        ask(ClaudeCode(meter, no_web))
    assert len(fake.calls) == 1 and meter.spent == 0


@pytest.mark.parametrize("problem", ["", "no JSON", "[]", subprocess.TimeoutExpired("claude", 1)])
def test_an_unclear_end_counts_with_the_highest_cost(meter, program, problem):
    program(problem)
    with pytest.raises(AIError):
        ask(ClaudeCode(meter, no_web))
    assert meter.spent > 0.02


def test_an_answer_that_broke_off_counts_with_the_highest_cost(meter, program):
    closed = result(is_error=True, result="Connection closed", written=1, stop_reason="stop_sequence")
    program(missed(None), closed)
    with pytest.raises(AIError, match="Connection closed"):
        ask(ClaudeCode(meter, no_web))
    assert meter.spent > 0.04


def test_missing_program_is_explained(meter, monkeypatch):
    def missing(*args, **options):
        raise FileNotFoundError

    monkeypatch.setattr(claude_code.subprocess, "run", missing)
    with pytest.raises(AIError, match="not installed"):
        ClaudeCode(meter, no_web)
