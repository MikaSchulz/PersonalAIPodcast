from pathlib import Path

import pytest
import yaml

from podcast import costs

REPO = Path(__file__).resolve().parent.parent
MODELS = yaml.safe_load((REPO / "config.yaml").read_text(encoding="utf-8"))["episode"]["models"]


def test_estimate_matches_the_documented_calculation():
    result = costs.estimate(MODELS, 15)

    assert {step: round(cost, 3) for step, cost in result.items()} == {
        "plan": 0.016,
        "search": 0.057,
        "choose": 0.042,
        "read": 0.034,
        "compare": 0.001,
        "write": 0.130,
        "check_quality": 0.050,
        "revise": 0.066,
        "check_facts": 0.090,
    }


def test_only_script_steps_grow_with_length():
    short, long = costs.estimate(MODELS, 15), costs.estimate(MODELS, 30)

    assert long["search"] == short["search"]
    assert long["read"] == short["read"]
    assert long["write"] == pytest.approx(2 * short["write"])
    assert sum(long.values()) == pytest.approx(0.82, abs=0.005)


def test_unknown_model_is_refused_instead_of_counted_as_free():
    with pytest.raises(ValueError, match="some-new-model"):
        costs.estimate({**MODELS, "write": "some-new-model"}, 15)


def test_missing_model_is_named():
    with pytest.raises(ValueError, match="check_facts"):
        costs.estimate({step: model for step, model in MODELS.items() if step != "check_facts"}, 15)
