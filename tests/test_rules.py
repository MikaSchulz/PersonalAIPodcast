"""Which rules of a writing guide go into an order. Every rule here is made up; the real ones are private."""

import pytest
import yaml

from podcast import rules
from podcast.guide import GuideError

SCALES = {
    "kind": {"auswahl": {"news": {}, "story": {}}},
    "voices": {"auswahl": {"one": {}, "two": {}}},
}
RULES = [
    {
        "name": "always",
        "schritte": {"plan": "Plan so.", "write": "Write so."},
        "zusatz": {"kind": {"news": "Briefly."}},
    },
    {"name": "both", "schritte": {"write": "Only here."}, "gilt": {"kind": ["story"], "voices": ["one"]}},
    {"name": "either", "schritte": {"check": "Look."}, "gilt": {"kind": ["news", "story"]}},
]


def the_guide(given=RULES):
    text = given if isinstance(given, str) else yaml.safe_dump(given)
    return {"version": 1, "parts": {"regeln": text}, "scales": SCALES}


def test_a_rule_brings_the_wording_of_the_step_and_what_a_choice_adds():
    assert rules.lines(the_guide(), "plan", {"kind": "story"}) == "- Plan so."
    assert rules.lines(the_guide(), "write", {"kind": "news", "voices": "one"}) == "- Write so. Briefly."


def test_a_rule_holds_only_if_the_brief_fits_on_every_scale_it_names():
    assert "Only here." in rules.lines(the_guide(), "write", {"kind": "story", "voices": "one"})
    assert "Only here." not in rules.lines(the_guide(), "write", {"kind": "story", "voices": "two"})
    assert "Only here." not in rules.lines(the_guide(), "write", {"kind": "news", "voices": "one"})
    assert rules.lines(the_guide(), "check", {}) == ""


@pytest.mark.parametrize(
    ("given", "message"),
    [
        ("- [broken", "not valid YAML"),
        ("{}", "not a list"),
        ([{"name": "x"}], "not complete"),
        ([{"name": "x", "schritte": {"write": "A"}, "when": {}}], "unknown entries"),
        ([{"name": "x", "schritte": {"write": " "}}], "without wording"),
        ([{"name": "x", "schritte": {"write": "A"}, "gilt": {"kind": ["poem"]}}], "does not exist"),
        ([{"name": "x", "schritte": {"write": "A"}, "gilt": {"nobody": ["news"]}}], "does not exist"),
        ([{"name": "x", "schritte": {"write": "A"}, "gilt": {"kind": []}}], "does not exist"),
        ([{"name": "x", "schritte": {"write": "A"}, "gilt": None}], "for which choices"),
        ([{"name": "x", "schritte": {"write": "A"}, "gilt": {"kind": None}}], "for which choices"),
        ([{"name": "x", "schritte": {"write": "A"}, "zusatz": {"kind": ["news"]}}], "for which choices"),
        ([{"name": "x", "schritte": {"write": "A"}, "zusatz": {"kind": {"poem": "B"}}}], "does not exist"),
    ],
)
def test_rules_that_could_never_hold_are_refused(given, message):
    with pytest.raises(GuideError, match=message):
        rules.lines(the_guide(given), "write", {"kind": "news"})


def test_a_step_no_rule_is_for_is_refused():
    with pytest.raises(GuideError, match="no rule for the step 'wrte'"):
        rules.lines(the_guide(), "wrte", {})
