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


# What an episode is based on, and how much is searched and read for it.
CURRENT, MIXED, KNOWLEDGE = "current", "mixed", "knowledge"


@dataclass(frozen=True)
class Research:
    searches: int
    pages: int


RESEARCH = {CURRENT: Research(5, 15), MIXED: Research(3, 10), KNOWLEDGE: Research(2, 5)}
ROUND = Research(2, 5)  # an extra round, if something is missing
MAX_ROUNDS = 2


@dataclass(frozen=True)
class StepAssumption:
    read: int
    written: int
    grows_with_length: bool = False


# Tokens per call for a 15-minute episode. "search" and "read" follow the first real run, the rest is assumed.
# "choose" is counted per search, because every search adds pages to choose from.
ASSUMPTIONS = {
    "plan": StepAssumption(read=17_000, written=1_500),
    "knowledge": StepAssumption(read=1_000, written=6_000),
    "search": StepAssumption(read=9_300, written=800),
    "choose": StepAssumption(read=1_200, written=600),
    "read": StepAssumption(read=14_500, written=1_600),
    "check": StepAssumption(read=12_000, written=4_000),
    "write": StepAssumption(read=17_000, written=10_000, grows_with_length=True),
    "final_edit": StepAssumption(read=22_000, written=7_000, grows_with_length=True),
    "revise": StepAssumption(read=18_000, written=3_000, grows_with_length=True),
    "check_changes": StepAssumption(read=12_000, written=1_500, grows_with_length=True),
}
AFTER_RESEARCH = ("write", "final_edit", "revise", "check_changes")
# Only paid if the script missed the wanted length, so it is not part of the estimate.
FIT_LENGTH = StepAssumption(read=25_000, written=5_000, grows_with_length=True)


# Measured once, for 15 minutes. The estimate still uses the lower assumption above, see docs/costs.md.
WRITE_MEASURED = StepAssumption(read=15_200, written=15_800, grows_with_length=True)


def final_edit_room(length_minutes: float) -> int:
    """The most tokens the final edit may write. All of it has to be left below the limit before it starts."""
    return round(17_500 + 500 * length_minutes)


def estimate(models: dict[str, str], length_minutes: float, basis: str = CURRENT, rounds: int = 0) -> dict[str, float]:
    """Returns the estimated cost in US dollars per step."""
    missing = [step for step in ASSUMPTIONS if step not in models]
    if missing:
        raise ValueError(f"config.yaml: no model set for {', '.join(missing)}")
    unknown = sorted({models[step] for step in ASSUMPTIONS} - PRICES.keys())
    if unknown:
        raise ValueError(f"No price known for {', '.join(unknown)}. Add it to podcast/costs.py.")

    searches = RESEARCH[basis].searches + rounds * ROUND.searches
    pages = RESEARCH[basis].pages + rounds * ROUND.pages
    knows = 0 if basis == CURRENT else 1
    calls = {"knowledge": knows, "search": searches, "choose": searches, "read": pages, "check": 1 + rounds}
    costs = {}
    for step, a in ASSUMPTIONS.items():
        times = calls.get(step, 1)
        if times == 0:
            continue
        read_price, written_price = PRICES[models[step]]
        factor = length_minutes / REFERENCE_MINUTES if a.grows_with_length else 1
        tokens = (a.read * read_price + a.written * written_price) / 1_000_000
        costs[step] = times * (tokens * factor + (PRICE_PER_SEARCH if step == "search" else 0))
    return costs


def estimate_range(models: dict[str, str], length_minutes: float) -> tuple[float, float]:
    """The lowest and highest estimate, as long as nobody knows what the episode will be based on."""
    totals = [sum(estimate(models, length_minutes, basis).values()) for basis in RESEARCH]
    return min(totals), max(totals)


def round_fits(
    models: dict[str, str], length_minutes: float, spent: float, limit: float, before_check: bool = False
) -> bool:
    """Says whether an extra round and everything after it are likely to stay below the limit.

    `before_check` means that the check that would ask for the round still has to be paid.
    """
    without, with_round = (estimate(models, length_minutes, rounds=rounds) for rounds in (0, 1))
    extra = sum(with_round.values()) - sum(without.values())
    check = without["check"] if before_check else 0
    if spent + check + extra + sum(without[step] for step in AFTER_RESEARCH) > limit:
        return False
    usage = Usage(WRITE_MEASURED.read, WRITE_MEASURED.written)
    writing = cost(models["write"], usage) * length_minutes / REFERENCE_MINUTES
    return final_edit_can_start(models, length_minutes, spent + check + extra + writing, limit)


def final_edit_can_start(models: dict[str, str], length_minutes: float, spent: float, limit: float) -> bool:
    """Without the final edit, everything paid before ends in an unchecked script."""
    read = round(17_000 + 600 * length_minutes)  # 24,700 were measured for 15 minutes
    return spent + cost(models["final_edit"], Usage(read, final_edit_room(length_minutes))) <= limit


def length_fix_fits(models: dict[str, str], length_minutes: float, spent: float, limit: float) -> bool:
    """Says whether correcting the length and everything after the script are likely to stay below the limit."""
    steps = estimate(models, length_minutes)
    usage = Usage(FIT_LENGTH.read, FIT_LENGTH.written)
    fix = cost(models["write"], usage) * length_minutes / REFERENCE_MINUTES
    if spent + fix + sum(steps[step] for step in AFTER_RESEARCH if step != "write") > limit:
        return False
    return final_edit_can_start(models, length_minutes, spent + fix, limit)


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

    @property
    def on_plan(self) -> float:
        """The part of `spent` that a Claude plan covers, so it was not paid."""
        return sum(call["cost_usd"] for call in self._calls if "plan" in call)

    def reserve(self, step: str, model: str, highest: Usage, plan: str = "") -> int:
        """Records a call that is about to start and returns its number, or raises LimitReached.

        `plan` names the program that makes the call on a Claude plan. Such a call counts with what it
        would cost on the API, so that a test stops at about the same point as a real run.
        """
        highest_cost = cost(model, highest)
        if self.spent + highest_cost > self._limit:
            raise LimitReached(
                f"Stopped before step '{step}': ${self.spent:.2f} spent, the next call could cost up to "
                f"${highest_cost:.2f}, the limit is ${self._limit:.2f}."
            )
        call = {"step": step, "model": model, "status": "unknown", "cost_usd": highest_cost}
        self._calls.append(call | ({"plan": plan} if plan else {}))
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
    on_plan = sum(call["cost_usd"] for call in calls if "plan" in call)
    if on_plan:
        rows.append(f"{'Covered by the Claude plan':<51}{f'${on_plan:.3f}':>11}")
        rows.append(f"{'Paid with API credit':<51}{f'${total - on_plan:.3f}':>11}")
    unknown = sum(call["status"] == "unknown" for call in calls)
    if unknown:
        rows.append(f"{unknown} interrupted call(s) are counted with their highest possible cost.")
    return "\n".join(rows)
