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
        "storyboard": 0.099,
        "write": 0.193,
        "final_edit": 0.185,
        "revise": 0.143,
        "check_changes": 0.101,
    }


def test_only_script_steps_grow_with_length():
    short, long = costs.estimate(MODELS, 8), costs.estimate(MODELS, 16)

    assert long["search"] == short["search"]
    assert long["read"] == short["read"]
    assert long["write"] == pytest.approx(2 * short["write"])
    assert sum(long.values()) == pytest.approx(1.014, abs=0.005)


def test_unknown_model_is_refused_instead_of_counted_as_free():
    with pytest.raises(ValueError, match="some-new-model"):
        costs.estimate({**MODELS, "write": "some-new-model"}, 15)


def test_missing_model_is_named():
    with pytest.raises(ValueError, match="check_changes"):
        costs.estimate({step: model for step, model in MODELS.items() if step != "check_changes"}, 15)


@pytest.mark.parametrize("basis, total", [("current", 0.97), ("mixed", 0.98), ("knowledge", 0.95)])
def test_estimate_depends_on_what_the_episode_is_based_on(basis, total):
    assert round(sum(costs.estimate(MODELS, 15, basis).values()), 2) == total


def test_an_extra_round_only_fits_if_the_rest_of_the_episode_still_does():
    # Extra round $0.115, everything after the research $0.721
    assert costs.round_fits(MODELS, 15, spent=0.16, limit=1.00)
    assert not costs.round_fits(MODELS, 15, spent=0.17, limit=1.00)
    assert not costs.round_fits(MODELS, 15, spent=0.11, limit=1.00, before_check=True)
    assert not costs.round_fits(MODELS, 17, spent=0.10, limit=1.00)


@pytest.mark.parametrize("minutes, spent", [(15, 0.25), (16, 0.25)])
def test_the_final_edit_can_start_after_research_without_extra_rounds(minutes, spent):
    writing = 0.292 * minutes / 15  # storyboard and script
    assert costs.final_edit_can_start(MODELS, minutes, spent + writing, limit=1.00)


def test_a_repair_only_starts_if_its_check_still_fits():
    # Repair $0.143, highest cost of its check $0.152
    assert costs.repair_fits(MODELS, 15, spent=0.70, limit=1.00)
    assert not costs.repair_fits(MODELS, 15, spent=0.71, limit=1.00)
