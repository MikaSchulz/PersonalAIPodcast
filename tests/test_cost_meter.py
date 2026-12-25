import pytest

from podcast import costs
from podcast.costs import CostMeter, LimitReached, Usage
from podcast.episode_store import EpisodeStore
from podcast.steps import run_steps

SONNET, HAIKU = "claude-sonnet-5-6", "claude-haiku-5-5"
TEN_CENTS = Usage(written=10_000)  # with Sonnet


@pytest.fixture
def store(tmp_path):
    return EpisodeStore(str(tmp_path / "episodes"))


@pytest.fixture
def episode_id(store):
    return store.create("x")


def test_cost_counts_text_and_searches():
    assert costs.cost(SONNET, Usage(read=1_000_000, written=100_000, searches=5)) == pytest.approx(2 + 1 + 0.05)


def test_long_haiku_requests_use_the_higher_price():
    assert costs.cost(HAIKU, Usage(read=100_000)) == pytest.approx(0.01)
    assert costs.cost(HAIKU, Usage(read=100_001)) == pytest.approx(0.05, abs=1e-5)
    assert costs.cost(SONNET, Usage(read=100_001)) == pytest.approx(0.2, abs=1e-5)


def test_real_usage_replaces_the_highest_possible_cost(store, episode_id):
    meter = CostMeter(store, episode_id, limit_usd=1)
    number = meter.reserve("write", SONNET, TEN_CENTS)
    assert meter.spent == pytest.approx(0.10)

    meter.settle(number, Usage(read=1_000, written=2_000))

    assert meter.spent == pytest.approx(0.022)


def test_call_that_could_break_the_limit_is_refused_and_not_recorded(store, episode_id):
    meter = CostMeter(store, episode_id, limit_usd=0.25)
    meter.reserve("write", SONNET, TEN_CENTS)
    meter.reserve("write", SONNET, TEN_CENTS)

    with pytest.raises(LimitReached, match=r"'revise'.*\$0.20 spent.*limit is \$0.25"):
        meter.reserve("revise", SONNET, TEN_CENTS)

    assert meter.spent == pytest.approx(0.20)


def test_restart_remembers_spending_including_an_interrupted_call(store, episode_id):
    before = CostMeter(store, episode_id, limit_usd=1)
    before.settle(before.reserve("write", SONNET, TEN_CENTS), Usage(written=5_000))
    before.reserve("revise", SONNET, TEN_CENTS)  # the program dies here

    after = CostMeter(store, episode_id, limit_usd=1)

    assert after.spent == pytest.approx(0.05 + 0.10)


def test_refused_call_costs_nothing(store, episode_id):
    meter = CostMeter(store, episode_id, limit_usd=1)
    meter.release(meter.reserve("write", SONNET, TEN_CENTS))

    assert meter.spent == 0


def test_run_stops_at_the_limit_keeps_results_and_continues_without_paying_twice(store, episode_id):
    done = []

    def step(name, meter):
        def run(results):
            number = meter.reserve(name, SONNET, TEN_CENTS)
            meter.settle(number, TEN_CENTS)
            done.append(name)
            return {"made_from": list(results)}

        return run

    def run(limit):
        meter = CostMeter(store, episode_id, limit)
        return run_steps(store, episode_id, {name: step(name, meter) for name in ("find", "write", "check")})

    with pytest.raises(LimitReached):
        run(limit=0.25)
    assert done == ["find", "write"]
    assert store.load(episode_id, "write") == {"made_from": ["find"]}
    assert store.load(episode_id, "check") is None

    results = run(limit=0.35)
    assert done == ["find", "write", "check"]
    assert results["check"] == {"made_from": ["find", "write"]}


def test_report_compares_measured_and_estimated_cost(store, episode_id):
    meter = CostMeter(store, episode_id, limit_usd=1)
    meter.settle(meter.reserve("write", SONNET, TEN_CENTS), Usage(read=1_000, written=2_000))
    meter.reserve("write", SONNET, TEN_CENTS)

    text = costs.report(store.load(episode_id, "usage")["calls"], {"write": 0.13, "revise": 0.066})

    rows = {line.split()[0]: line.split()[1:] for line in text.splitlines()}
    assert rows["write"] == ["2", "1,000", "2,000", "0", "$0.122", "$0.130"]
    assert rows["revise"] == ["0", "0", "0", "0", "-", "$0.066"]
    assert rows["Total"] == ["$0.122", "$0.196"]
    assert "1 interrupted call(s)" in text


def test_calls_on_a_plan_count_for_the_limit_and_are_shown_apart(store, episode_id):
    meter = CostMeter(store, episode_id, limit_usd=0.25)
    meter.reserve("search", SONNET, TEN_CENTS)
    meter.reserve("write", SONNET, TEN_CENTS, plan="Claude Code 1")
    assert (meter.spent, meter.on_plan) == (pytest.approx(0.20), pytest.approx(0.10))
    with pytest.raises(LimitReached):
        meter.reserve("revise", SONNET, TEN_CENTS, plan="Claude Code 1")

    lines = costs.report(store.load(episode_id, "usage")["calls"], {}).splitlines()

    assert [line.split("  ")[0] for line in lines[-3:-1]] == ["Covered by the Claude plan", "Paid with API credit"]
    assert [line.split()[-1] for line in lines[-3:-1]] == ["$0.100", "$0.100"]


def test_report_without_a_plan_does_not_mention_it(store, episode_id):
    CostMeter(store, episode_id, limit_usd=1).reserve("write", SONNET, TEN_CENTS)
    assert "plan" not in costs.report(store.load(episode_id, "usage")["calls"], {})
