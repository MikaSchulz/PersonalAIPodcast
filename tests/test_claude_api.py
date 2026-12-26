from types import SimpleNamespace

import anthropic
import httpx2
import pytest

from podcast import claude_api
from podcast.ai import AIError, AnswerError, Found, ReadPage, SiteRefused, WebSearch
from podcast.claude_api import ClaudeAPI, ServerTool
from podcast.costs import CostMeter, LimitReached
from podcast.episode_store import EpisodeStore

SONNET = "claude-sonnet-5-6"
REQUEST = httpx2.Request("POST", "https://api.anthropic.com/v1/messages")


def answer(text="Hello", stop_reason="end_turn", read=1_000, written=500, searches=None, stored=0, reused=0):
    return SimpleNamespace(
        content=[SimpleNamespace(type="thinking"), SimpleNamespace(type="text", text=text)],
        stop_reason=stop_reason,
        usage=SimpleNamespace(
            input_tokens=read,
            output_tokens=written,
            cache_creation_input_tokens=stored,
            cache_read_input_tokens=reused,
            server_tool_use=searches and SimpleNamespace(web_search_requests=searches),
        ),
    )


def status_error(status):
    return anthropic.APIStatusError("problem", response=httpx2.Response(status, request=REQUEST), body=None)


class FakeSDK:
    """Stands in for the Anthropic client and answers with prepared messages or errors."""

    def __init__(self, *replies):
        self.replies = list(replies)
        self.requests = []
        self.messages = self

    def count_tokens(self, **request):
        if "tools" in request:  # like the real API, for tools that run at Anthropic
            raise status_error(400)
        return SimpleNamespace(input_tokens=1_000)

    def stream(self, **request):
        self.requests.append(request)
        return self

    def __enter__(self):
        return self

    def __exit__(self, *args):
        return False

    def get_final_message(self):
        reply = self.replies.pop(0)
        if isinstance(reply, Exception):
            raise reply
        return reply


@pytest.fixture
def meter(tmp_path):
    store = EpisodeStore(str(tmp_path))
    return CostMeter(store, store.create("x"), limit_usd=1)


@pytest.fixture(autouse=True)
def waits(monkeypatch):
    waited = []
    monkeypatch.setattr(claude_api.time, "sleep", waited.append)
    return waited


def ask(meter, sdk, max_written=2_000, tools=(), schema=None):
    return ClaudeAPI(meter, sdk).ask("write", SONNET, "system", "prompt", max_written, tools, schema)


def test_answer_is_returned_and_measured(meter):
    assert ask(meter, FakeSDK(answer(" Hello \n", searches=2))).text == "Hello"
    assert meter.spent == pytest.approx(0.002 + 0.005 + 0.02)


def test_cached_text_is_not_counted_as_free(meter):
    ask(meter, FakeSDK(answer(read=0, written=0, stored=1_000, reused=1_000)))
    assert meter.spent == pytest.approx(2_250 * 2 / 1_000_000)


def test_call_that_could_break_the_limit_never_reaches_claude(meter):
    sdk = FakeSDK(answer())
    with pytest.raises(LimitReached):
        ask(meter, sdk, max_written=100_000)
    assert sdk.requests == []


def test_busy_provider_is_tried_again_without_extra_cost(meter, waits):
    ask(meter, FakeSDK(status_error(529), status_error(429), answer()))

    assert waits == [2, 10]
    assert meter.spent == pytest.approx(0.007)


def test_gives_up_after_the_last_retry(meter, waits):
    with pytest.raises(AIError, match="refused"):
        ask(meter, FakeSDK(*[status_error(529)] * 4))
    assert len(waits) == 3
    assert meter.spent == 0


def test_faulty_request_is_not_repeated(meter, waits):
    with pytest.raises(AIError, match="refused"):
        ask(meter, FakeSDK(status_error(400)))
    assert waits == [] and meter.spent == 0


@pytest.mark.parametrize(
    "error",
    [anthropic.APITimeoutError(request=REQUEST), status_error(200), AssertionError(), answer(stop_reason=None)],
)
def test_interrupted_answer_is_counted_with_its_highest_cost_and_not_repeated(meter, waits, error):
    with pytest.raises(AIError):
        ask(meter, FakeSDK(error))
    assert waits == []
    assert meter.spent == pytest.approx((1_050 * 2 + 2_000 * 10) / 1_000_000)


@pytest.mark.parametrize("reply", [answer(stop_reason="max_tokens"), answer(stop_reason="refusal"), answer(text=" ")])
def test_unusable_answer_is_an_error_but_still_paid_for(meter, reply):
    with pytest.raises(AIError):
        ask(meter, FakeSDK(reply))
    assert meter.spent == pytest.approx(0.007)


def test_highest_usage_counts_repeated_reading_and_searches():
    search = ServerTool({"type": "x", "name": "web_search"}, max_uses=2, max_tokens_per_use=10_000, is_search=True)

    highest = claude_api.highest_usage(1_000, 500, (search,))

    # Three rounds: 1,000, then 11,500, then 22,000 tokens.
    assert (highest.read, highest.written, highest.searches) == (34_500, 500, 2)


def test_rules_for_sites_reach_the_tools_that_run_at_anthropic(meter):
    sdk = FakeSDK(answer())
    ask(meter, sdk, tools=(WebSearch(("no.org",), max_uses=3), WebSearch(), ReadPage("https://a.org/x?y", 500)))
    assert sdk.requests[0]["tools"] == [
        {"type": "web_search_20250305", "name": "web_search", "blocked_domains": ["no.org"], "max_uses": 3},
        {"type": "web_search_20250305", "name": "web_search", "max_uses": 1},
        {
            "type": "web_fetch_20250910",
            "name": "web_fetch",
            "max_content_tokens": 500,
            "allowed_domains": ["a.org"],
            "max_uses": 1,
        },
    ]


def test_missing_sign_in_is_explained(meter, monkeypatch):
    monkeypatch.delenv("ANTHROPIC_CONFIG_DIR")
    monkeypatch.setenv("HOME", "/nowhere")
    with pytest.raises(AIError, match="ant auth login"):
        ask(meter, anthropic.Anthropic(max_retries=0))
    assert meter.spent == 0


def test_broken_sign_in_is_explained(meter, monkeypatch):
    monkeypatch.setenv("ANTHROPIC_PROFILE", "missing")
    with pytest.raises(AIError, match="ant auth login"):
        ClaudeAPI(meter)


def refused(text):
    return anthropic.APIStatusError(text, response=httpx2.Response(400, request=REQUEST), body=None)


def test_a_site_that_shuts_out_claude_is_told_apart(meter):
    problem = refused("The following domains are not accessible to our user agent: ['x.org']. Read more: https://...")
    with pytest.raises(SiteRefused):
        ClaudeAPI(meter, FakeSDK(problem)).ask("read", SONNET, "s", "p", 1_000)
    assert meter.spent == 0


def test_other_refusals_are_general_problems(meter):
    with pytest.raises(AIError) as caught:
        ClaudeAPI(meter, FakeSDK(refused("tools.0: unknown field"))).ask("read", SONNET, "s", "p", 1_000)
    assert not isinstance(caught.value, AnswerError)


@pytest.mark.parametrize("key, help_text", [(None, "ant auth login` creates one"), ("sk-ant-...", "Remove it")])
def test_refused_sign_in_is_explained(meter, monkeypatch, key, help_text):
    if key:  # wins over any sign-in, even an outdated one
        monkeypatch.setenv("ANTHROPIC_API_KEY", key)
    sdk = FakeSDK()
    refused = anthropic.AuthenticationError("expired", response=httpx2.Response(401, request=REQUEST), body=None)

    def count_tokens(**request):
        raise refused

    sdk.count_tokens = count_tokens
    with pytest.raises(AIError, match=help_text):
        ask(meter, sdk)


def test_sign_in_on_this_computer_is_used_without_a_key(meter, monkeypatch, tmp_path):
    (tmp_path / "ant/configs").mkdir(parents=True)
    (tmp_path / "ant/configs/default.json").write_text('{"authentication": {"type": "user_oauth"}}')
    monkeypatch.setenv("ANTHROPIC_CONFIG_DIR", str(tmp_path / "ant"))

    # The SDK found the profile, which has no token here.
    with pytest.raises(AIError, match="(?s)ant auth login.*profile 'default'"):
        ask(meter, anthropic.Anthropic(max_retries=0))


SCHEMA = {"type": "object", "properties": {"x": {"type": "integer"}}, "required": ["x"], "additionalProperties": False}
SEARCH = WebSearch(max_uses=3)


def block(type_, **values):
    return SimpleNamespace(type=type_, **values)


def test_data_comes_from_the_last_text(meter):
    reply = answer('{"x": 1}')
    reply.content.insert(1, block("text", text="I will search first."))
    sdk = FakeSDK(reply)

    assert ask(meter, sdk, schema=SCHEMA).data == {"x": 1}
    assert sdk.requests[0]["output_config"] == {"format": {"type": "json_schema", "schema": SCHEMA}}


@pytest.mark.parametrize("reply", [answer("no JSON"), answer("{}", stop_reason="schema_enforcement_failed")])
def test_answer_in_the_wrong_form_is_an_error_but_still_paid_for(meter, reply):
    with pytest.raises(AnswerError):
        ask(meter, FakeSDK(reply), schema=SCHEMA)
    assert meter.spent == pytest.approx(0.007)


def hit(url, age=None):
    return SimpleNamespace(url=url, title="T", page_age=age)


def test_addresses_and_errors_of_web_tools_are_returned(meter):
    reply = answer()
    reply.content += [
        block("web_search_tool_result", content=[hit("https://a.org", "May 1, 2026"), hit("https://b.org")]),
        block("web_search_tool_result", content=block("web_search_tool_result_error", error_code="unavailable")),
        block("web_fetch_tool_result", content=block("web_fetch_result", url="https://a.org")),
        block("web_fetch_tool_result", content=block("web_fetch_tool_result_error", error_code="url_not_allowed")),
    ]
    result = ask(meter, FakeSDK(reply))
    assert result.found == (Found("https://a.org", "T", "May 1, 2026"), Found("https://b.org", "T", ""))
    assert result.fetched == ("https://a.org",)
    assert result.fetch_errors == ("url_not_allowed",)
    assert result.search_errors == ("unavailable",)


def paused():
    reply = answer(stop_reason="pause_turn", searches=1)
    reply.content = [
        block("server_tool_use", name="web_search"),
        block("web_search_tool_result", content=[hit("https://a.org")]),
    ]
    return reply


def test_paused_answer_is_continued_and_every_part_is_paid_for(meter):
    sdk = FakeSDK(paused(), answer())
    result = ask(meter, sdk, tools=(SEARCH,))

    assert (result.text, result.found) == ("Hello", (Found("https://a.org", "T", ""),))
    assert [m["role"] for m in sdk.requests[1]["messages"]] == ["user", "assistant"]
    assert sdk.requests[1]["messages"][1]["content"] == paused().content
    assert [request["tools"][0]["max_uses"] for request in sdk.requests] == [3, 3]
    assert meter.spent == pytest.approx(0.017 + 0.007)


def test_answer_that_never_ends_is_given_up(meter):
    with pytest.raises(AnswerError, match="too often"):
        ask(meter, FakeSDK(paused(), paused(), paused()), tools=(SEARCH,))


def test_sdk_does_not_retry_on_its_own(meter, monkeypatch):
    monkeypatch.setenv("ANTHROPIC_API_KEY", "not-a-real-key")
    assert ClaudeAPI(meter)._client.max_retries == 0


def test_on_google_cloud_the_job_signs_in_with_its_identity(monkeypatch):
    asked = []
    monkeypatch.setattr(claude_api.id_token, "fetch_id_token", lambda request, audience: asked.append(audience) or "t")
    monkeypatch.setattr(claude_api, "WorkloadIdentityCredentials", SimpleNamespace)
    assert claude_api._google_identity() is None  # elsewhere the SDK finds the sign-in

    monkeypatch.setenv("ANTHROPIC_FEDERATION_RULE_ID", "fdrl_1")
    monkeypatch.setenv("ANTHROPIC_ORGANIZATION_ID", "org")
    monkeypatch.setenv("ANTHROPIC_SERVICE_ACCOUNT_ID", "svac_1")
    identity = claude_api._google_identity()
    assert (identity.federation_rule_id, identity.organization_id, identity.service_account_id) == (
        "fdrl_1", "org", "svac_1",
    )  # fmt: skip
    assert identity.identity_token_provider() == "t" and asked == ["https://api.anthropic.com"]


def test_episodes_and_the_check_sign_in_the_same_way(monkeypatch, meter):
    given = []
    monkeypatch.setattr(claude_api, "_google_identity", lambda: "identity")
    monkeypatch.setattr(claude_api.anthropic, "Anthropic", lambda **options: given.append(options) or FakeSDK())
    ClaudeAPI(meter)
    monkeypatch.setattr(FakeSDK, "count_tokens", lambda self, **request: None)
    claude_api.signed_in(SONNET)
    assert given == [{"max_retries": 0, "credentials": "identity"}] * 2


def test_a_missing_sign_in_is_found_without_paying():
    with pytest.raises(AIError, match="ant auth login"):
        claude_api.signed_in(SONNET)
