from types import SimpleNamespace

import anthropic
import httpx2
import pytest

from podcast import ai
from podcast.ai import AIError, Claude, ServerTool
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
    monkeypatch.setattr(ai.time, "sleep", waited.append)
    return waited


def ask(meter, sdk, max_written=2_000, tools=()):
    return Claude(meter, sdk).ask("write", SONNET, "system", "prompt", max_written, tools)


def test_answer_is_returned_and_measured(meter):
    assert ask(meter, FakeSDK(answer(" Hello \n", searches=2))) == "Hello"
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

    highest = ai.highest_usage(1_000, 500, (search,))

    # Three rounds: 1,000, then 11,500, then 22,000 tokens.
    assert (highest.read, highest.written, highest.searches) == (34_500, 500, 2)


def test_number_of_tool_uses_is_passed_on(meter):
    sdk = FakeSDK(answer())
    ask(meter, sdk, tools=(ServerTool({"type": "x", "name": "web_search"}, 3, 1_000, True),))
    assert sdk.requests[0]["tools"] == [{"type": "x", "name": "web_search", "max_uses": 3}]


def test_missing_key_is_explained(meter, monkeypatch):
    sdk = anthropic.Anthropic(max_retries=0)
    with pytest.raises(AIError, match="ANTHROPIC_API_KEY"):
        ask(meter, sdk)
    assert meter.spent == 0


def test_sdk_does_not_retry_on_its_own(meter, monkeypatch):
    monkeypatch.setenv("ANTHROPIC_API_KEY", "not-a-real-key")
    assert Claude(meter)._client.max_retries == 0
