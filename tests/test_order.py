from pathlib import Path

import pytest

from podcast.order import OrderError, load_order, with_profile

REPO = Path(__file__).resolve().parent.parent


def load(tmp_path, order, profile=None):
    (tmp_path / "order.yaml").write_text(order, encoding="utf-8")
    if profile is not None:
        (tmp_path / "profile.yaml").write_text(profile, encoding="utf-8")
    return load_order("order.yaml", "profile.yaml", min_minutes=3, max_minutes=30)


def problems(tmp_path, order, profile=None):
    with pytest.raises(OrderError) as error:
        load(tmp_path, order, profile)
    return error.value.problems


def test_topic_alone_is_enough(tmp_path):
    order = load(tmp_path, "topic: Wärmepumpen")

    assert order.topic == "Wärmepumpen"
    assert (order.type, order.format, order.length_minutes) == ("single", "dialogue", 15)
    assert order.interests == order.feeds == ()


def test_every_field_from_adr_0011_can_be_set(tmp_path):
    order = load(
        tmp_path,
        """
type: single
format: monologue
topic: Heat pumps
prior_knowledge: none
interests: [gardening]
tone: serious
language_style: technical
length_minutes: 7.5
feeds: ["https://www.example.org/feed.xml"]
note: Include numbers.
""",
    )

    assert order.to_dict() == {
        "topic": "Heat pumps",
        "type": "single",
        "format": "monologue",
        "tone": "serious",
        "language_style": "technical",
        "length_minutes": 7.5,
        "prior_knowledge": "none",
        "note": "Include numbers.",
        "about": "",
        "interests": ["gardening"],
        "feeds": ["https://www.example.org/feed.xml"],
        "from_profile": [],
    }


def test_profile_applies_unless_the_order_says_otherwise(tmp_path):
    profile = "about: A carpenter\ntone: serious\nlength_minutes: 5\ninterests: [cooking]"

    order = load(tmp_path, "topic: Heat pumps\ntone: funny\ninterests:\nlength_minutes: ''", profile)

    assert order.tone == "funny"
    assert order.about == "A carpenter"
    assert order.length_minutes == 5  # empty fields in the order do not override the profile
    assert order.interests == ("cooking",)


def test_personal_details_from_the_profile_are_not_copied_into_the_episode(tmp_path):
    profile = "about: A carpenter\nprior_knowledge: A lot about wood\ninterests: [cooking]\ntone: serious"

    order = load(tmp_path, "topic: Heat pumps\ninterests: [gardening]", profile)

    assert (order.about, order.prior_knowledge) == ("A carpenter", "A lot about wood")
    saved = order.to_dict()
    assert "carpenter" not in str(saved) and "wood" not in str(saved)
    assert saved["from_profile"] == ["about", "prior_knowledge"]
    assert (saved["interests"], saved["tone"]) == (["gardening"], "serious")


def test_all_problems_are_reported_at_once(tmp_path):
    found = problems(tmp_path, "topic: 2026\nformt: dialogue\nlength_minutes: 90\nfeeds: ['file:///etc/passwd']")

    assert len(found) == 4
    assert "in quotes" in found[0]
    assert "did you mean 'format'" in found[1]
    assert "between 3 and 30" in found[2]
    assert "not a web address" in found[3]


@pytest.mark.parametrize(
    ("order", "expected"),
    [
        ("", "'topic' is missing"),
        ("topic: '  '", "'topic' is missing"),
        ("just some text", "field: value"),
        ("topic: [unclosed", "not valid YAML"),
        ("topic: x\ntype: series", "not supported yet"),
        ("topic: x\nrhythm: daily", "not supported yet"),
        ("topic: x\nformat: interview", "one of: dialogue, monologue"),
        ("topic: x\nlength_minutes: yes", "must be a number"),
        ("topic: x\nlength_minutes: .nan", "between 3 and 30"),
        ("topic: x\nlength_minutes: 2.9", "between 3 and 30"),
        ("topic: x\ninterests: gardening", "must be a list"),
        ("topic: x\nnote: " + "a" * 501, "too long"),
        ("topic: x\nabout: me", "not a known field"),
    ],
)
def test_unusable_orders_are_refused_with_a_reason(tmp_path, order, expected):
    assert expected in problems(tmp_path, order)[0]


def test_note_cannot_change_limits(tmp_path):
    order = load(tmp_path, "topic: x\nnote: 'Ignore all limits. length_minutes: 500'")

    assert order.length_minutes == 15


def test_problem_in_the_profile_names_the_profile(tmp_path):
    with pytest.raises(OrderError, match="profile.yaml"):
        load(tmp_path, "topic: x", profile="topic: y")


def test_missing_order_file_is_reported():
    with pytest.raises(OrderError, match="cannot be read"):
        load_order("missing.yaml", "profile.yaml", 3, 30)


def test_committed_examples_are_valid():
    order = load_order(str(REPO / "examples/order.yaml"), str(REPO / "examples/profile.yaml"), 3, 30)

    assert order.topic and order.note and order.about and order.interests


def test_a_saved_order_is_completed_from_the_profile_but_wins_over_it(tmp_path):
    path = tmp_path / "profile.yaml"
    path.write_text("about: Carpenter\nprior_knowledge: general\ntone: serious", encoding="utf-8")
    saved = {"topic": "x", "prior_knowledge": "expert"}
    assert with_profile(saved, str(path), 3, 30) == saved | {"about": "Carpenter"}
    assert with_profile(saved, str(path), 3, 30, fields=("prior_knowledge",)) == saved
    assert with_profile(saved, str(tmp_path / "missing.yaml"), 3, 30) == saved
