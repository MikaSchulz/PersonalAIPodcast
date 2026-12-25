"""Estimates what the AI steps of an episode cost. Assumptions and sources: docs/costs.md."""

from dataclasses import dataclass

# US dollars per million tokens (read, written), looked up on 2026-12-25.
PRICES = {
    "claude-sonnet-5-6": (2.00, 10.00),
    "claude-haiku-5-5": (0.10, 0.50),
}
PRICE_PER_SEARCH = 0.01
REFERENCE_MINUTES = 15


@dataclass(frozen=True)
class StepAssumption:
    read: int
    written: int
    calls: int = 1
    searches: int = 0
    grows_with_length: bool = True


# Assumed tokens per call for a 15-minute episode.
ASSUMPTIONS = {
    "find": StepAssumption(read=40_000, written=2_000, searches=5, grows_with_length=False),
    "read": StepAssumption(read=8_000, written=1_500, calls=15, grows_with_length=False),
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
