"""Estimates, measures and limits what the AI steps of an episode cost.

Assumptions and sources: docs/costs.md.
"""

from dataclasses import dataclass

from podcast.episode_store import EpisodeStore

# US dollars per million tokens (read, written), looked up on 2026-12-25.
PRICES = {
    "claude-sonnet-5-6": (2.00, 10.00),
    "claude-haiku-5-5": (0.10, 0.50),
}
# Some models cost more per token once a request reads more than this many tokens.
LONG_REQUEST_TOKENS = 100_000
LONG_REQUEST_PRICES = {"claude-haiku-5-5": (0.50, 2.50)}
PRICE_PER_SEARCH = 0.01
REFERENCE_MINUTES = 15


@dataclass(frozen=True)
class StepAssumption:
    read: int
    written: int
    calls: int = 1
    searches: int = 0
    grows_with_length: bool = True


# Tokens per call for a 15-minute episode. "search" and "read" follow the first real run, the rest is assumed.
ASSUMPTIONS = {
    "plan": StepAssumption(read=3_000, written=1_000, grows_with_length=False),
    "search": StepAssumption(read=9_300, written=800, calls=5, searches=5, grows_with_length=False),
    "choose": StepAssumption(read=6_000, written=3_000, grows_with_length=False),
    "read": StepAssumption(read=14_500, written=1_600, calls=15, grows_with_length=False),
    "compare": StepAssumption(read=6_000, written=1_500, grows_with_length=False),
    "write": StepAssumption(read=15_000, written=10_000),
    "check_quality": StepAssumption(read=10_000, written=3_000),
    "revise": StepAssumption(read=18_000, written=3_000),
    "check_facts": StepAssumption(read=20_000, written=5_000),
}


def estimate(models: dict[str, str], length_minutes: float) -> dict[str, float]:
    """Returns the estimated cost in US dollars per step."""
    missing = [step for step in ASSUMPTIONS if step not in models]
    if missing:
        raise ValueError(f"config.yaml: no model set for {', '.join(missing)}")
    unknown = sorted({models[step] for step in ASSUMPTIONS} - PRICES.keys())
    if unknown:
        raise ValueError(f"No price known for {', '.join(unknown)}. Add it to podcast/costs.py.")

    costs = {}
    for step, a in ASSUMPTIONS.items():
        read_price, written_price = PRICES[models[step]]
        factor = length_minutes / REFERENCE_MINUTES if a.grows_with_length else 1
        tokens = a.calls * (a.read * read_price + a.written * written_price) / 1_000_000
        costs[step] = tokens * factor + a.searches * PRICE_PER_SEARCH
    return costs


@dataclass(frozen=True)
class Usage:
    read: int = 0
    written: int = 0
    searches: int = 0


class LimitReached(Exception):
    """The next call could cost more than what is left for this episode."""


def cost(model: str, usage: Usage) -> float:
    """Returns the cost of one call in US dollars."""
    if model not in PRICES:
        raise ValueError(f"No price known for {model}. Add it to podcast/costs.py.")
    prices = PRICES[model]
    if usage.read > LONG_REQUEST_TOKENS:
        prices = LONG_REQUEST_PRICES.get(model, prices)
    return (usage.read * prices[0] + usage.written * prices[1]) / 1_000_000 + usage.searches * PRICE_PER_SEARCH


class CostMeter:
    """Records every AI call of one episode and refuses calls that could break the limit.

    A call is recorded with its highest possible cost before it starts and corrected
    afterwards. If the program dies in between, the high value stays, so a restart
    never thinks that it has more money left than it does.
    """

    RESULT = "usage"

    def __init__(self, store: EpisodeStore, episode_id: str, limit_usd: float):
        self._store = store
        self._episode_id = episode_id
        self._limit = limit_usd
        saved = store.load(episode_id, self.RESULT) or {"calls": []}
        self._calls: list[dict] = saved["calls"]

    @property
    def spent(self) -> float:
        return sum(call["cost_usd"] for call in self._calls)

    def reserve(self, step: str, model: str, highest: Usage) -> int:
        """Records a call that is about to start and returns its number, or raises LimitReached."""
        highest_cost = cost(model, highest)
        if self.spent + highest_cost > self._limit:
            raise LimitReached(
                f"Stopped before step '{step}': ${self.spent:.2f} spent, the next call could cost up to "
                f"${highest_cost:.2f}, the limit is ${self._limit:.2f}."
            )
        self._calls.append({"step": step, "model": model, "status": "unknown", "cost_usd": highest_cost})
        self._save()
        return len(self._calls) - 1

    def settle(self, number: int, usage: Usage) -> None:
        """Replaces the highest possible cost of a call with what it really used."""
        call = self._calls[number]
        call.update(
            status="done",
            read=usage.read,
            written=usage.written,
            searches=usage.searches,
            cost_usd=cost(call["model"], usage),
        )
        self._save()

    def release(self, number: int) -> None:
        """Marks a call as refused by the provider, which costs nothing."""
        self._calls[number].update(status="refused", cost_usd=0.0)
        self._save()

    def _save(self) -> None:
        self._store.save(self._episode_id, self.RESULT, {"limit_usd": self._limit, "calls": self._calls})


def report(calls: list[dict], estimated: dict[str, float]) -> str:
    """Compares measured with estimated cost per step as a readable table."""
    rows = [f"{'Step':<15}{'Calls':>6}{'Read':>10}{'Written':>10}{'Searches':>10}{'Measured':>11}{'Estimated':>11}"]
    steps = [*estimated, *dict.fromkeys(call["step"] for call in calls if call["step"] not in estimated)]
    for step in steps:
        own = [call for call in calls if call["step"] == step]
        read, written, searches = (sum(call.get(key, 0) for call in own) for key in ("read", "written", "searches"))
        measured = f"${sum(call['cost_usd'] for call in own):.3f}" if own else "-"
        expected = f"${estimated[step]:.3f}" if step in estimated else "-"
        rows.append(f"{step:<15}{len(own):>6}{read:>10,}{written:>10,}{searches:>10}{measured:>11}{expected:>11}")
    total, expected = sum(call["cost_usd"] for call in calls), sum(estimated.values())
    rows.append(f"{'Total':<51}{f'${total:.3f}':>11}{f'${expected:.3f}':>11}")
    unknown = sum(call["status"] == "unknown" for call in calls)
    if unknown:
        rows.append(f"{unknown} interrupted call(s) are counted with their highest possible cost.")
    return "\n".join(rows)
