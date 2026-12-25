from pathlib import Path

import pytest
import yaml

from podcast import costs

REPO = Path(__file__).resolve().parent.parent
MODELS = yaml.safe_load((REPO / "config.yaml").read_text(encoding="utf-8"))["episode"]["models"]


def test_estimate_matches_the_documented_calculation():
    result = costs.estimate(MODELS, 15)

    assert {step: round(cost, 3) for step, cost in result.items()} == {
        "plan": 0.049,
        "search": 0.057,
        "choose": 0.042,
        "read": 0.034,
        "check": 0.064,
        "write": 0.134,
        "final_edit": 0.114,
        "revise": 0.066,
        "check_changes": 0.039,
    }


def test_only_script_steps_grow_with_length():
    short, long = costs.estimate(MODELS, 15), costs.estimate(MODELS, 30)

    assert long["search"] == short["search"]
    assert long["read"] == short["read"]
    assert long["write"] == pytest.approx(2 * short["write"])
    assert sum(long.values()) == pytest.approx(0.95, abs=0.005)


def test_unknown_model_is_refused_instead_of_counted_as_free():
    with pytest.raises(ValueError, match="some-new-model"):
        costs.estimate({**MODELS, "write": "some-new-model"}, 15)


def test_missing_model_is_named():
    with pytest.raises(ValueError, match="check_changes"):
        costs.estimate({step: model for step, model in MODELS.items() if step != "check_changes"}, 15)


@pytest.mark.parametrize("basis, total", [("current", 0.60), ("mixed", 0.61), ("knowledge", 0.58)])
def test_estimate_depends_on_what_the_episode_is_based_on(basis, total):
    assert round(sum(costs.estimate(MODELS, 15, basis).values()), 2) == total


def test_an_extra_round_only_fits_if_the_rest_of_the_episode_still_does():
    # Extra round $0.114, writing as measured $0.188, highest cost of the final edit $0.302
    assert costs.round_fits(MODELS, 15, spent=0.39, limit=1.00)
    assert not costs.round_fits(MODELS, 15, spent=0.39, limit=1.00, before_check=True)
    assert not costs.round_fits(MODELS, 30, spent=0.20, limit=1.00)
    assert not costs.round_fits(MODELS, 15, spent=0.40, limit=1.00)


def test_the_length_is_only_corrected_if_the_final_edit_still_fits():
    # Correction $0.10, highest cost of the final edit $0.302
    assert costs.length_fix_fits(MODELS, 15, spent=0.59, limit=1.00)
    assert not costs.length_fix_fits(MODELS, 15, spent=0.60, limit=1.00)
    assert not costs.length_fix_fits(MODELS, 30, spent=0.40, limit=1.00)


@pytest.mark.parametrize("minutes, spent", [(15, 0.25), (30, 0.21)])
def test_the_final_edit_can_start_after_research_without_extra_rounds(minutes, spent):
    writing = 0.188 * minutes / 15
    assert costs.final_edit_can_start(MODELS, minutes, spent + writing, limit=1.00)
