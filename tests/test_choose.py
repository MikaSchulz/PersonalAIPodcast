from pathlib import Path

import pytest
import yaml
from fakes import FakeClaude

from podcast import choose, profiles, styles

REPO = Path(__file__).resolve().parent.parent
WISHES = yaml.safe_load((REPO / "examples" / "wishes.yaml").read_text(encoding="utf-8"))
REST = {"topic": "Thema", "style_wishes": [], "reason": "weil"}
NEWS = {
    "area": "politics",
    "material": "events_of_day",
    "occasion": "daily",
    "knowledge": "follows",
    "purpose": "keep_up",
    "shape": "none",
    "gravity": "normal",
}


def listener(**background):
    return profiles.new_listener() | {"background": profiles.new_listener()["background"] | background}


def test_there_are_twenty_wishes_and_every_profile_is_the_right_one_for_at_least_one():
    assert len(WISHES) == 20
    assert {name for wish in WISHES for name in wish["profiles"]} == set(styles.library())


@pytest.mark.parametrize("wish", WISHES, ids=[wish["wish"][:30] for wish in WISHES])
def test_read_right_every_typical_wish_gets_a_fitting_profile(wish):
    chosen = choose.decide(wish["properties"] | REST, listener(**wish["listener"]))
    assert chosen["profile"] in wish["profiles"]


def test_the_choice_says_why_and_what_else_was_near():
    chosen = choose.decide(NEWS | REST)
    assert chosen["profile"] == "news" and chosen["ready"] and chosen["title"] == "News of the day, compact"
    assert chosen["why"].startswith("events of day, daily, follows, keep up: Follows the news")
    assert len(chosen["others"]) == 2 and "news" not in chosen["others"]
    assert chosen["offer_choice"] is False


def test_two_profiles_that_fit_about_equally_are_offered_as_a_choice():
    week = NEWS | {"occasion": "weekly", "knowledge": "works_in_it", "area": "technology"}
    chosen = choose.decide(week | REST)
    assert chosen["offer_choice"] and {chosen["profile"], chosen["others"][0]} == {"deep_dive", "week_review"}


def test_the_shape_someone_asks_for_outweighs_the_rest():
    assert choose.decide(NEWS | REST | {"shape": "story"})["profile"] == "story"
    assert choose.decide(NEWS | REST | {"shape": "dispute"})["profile"] == "for_and_against"


def test_a_grave_subject_is_never_told_lightly():
    fun = NEWS | {"material": "timeless", "occasion": "once", "purpose": "entertained", "gravity": "grave"}
    chosen = choose.decide(fun | REST)
    assert choose.target(fun)["lightness"] == 1 and chosen["values"]["lightness"] == 1
    assert choose.target(fun | {"gravity": "light"})["lightness"] == 5


def test_what_the_listener_knows_moves_how_much_is_explained_and_nothing_else():
    newcomer = NEWS | {"knowledge": "new", "shape": "story"}
    profile = styles.load("story")
    values = choose.adapted(profile, choose.target(newcomer), newcomer)
    assert values["explanation"] == profile["values"]["explanation"] + 1
    changed = {scale for scale in values if values[scale] != profile["values"][scale]}
    assert changed <= {"explanation", "density"}


def test_a_field_of_study_counts_a_little_and_assumes_nothing_as_known():
    plain, studied = choose.target(NEWS), choose.target(NEWS, listener(study="Physik"))
    assert studied["pace"] - plain["pace"] <= 0.5 and studied["sentences"] - plain["sentences"] == 0.5
    assert studied["explanation"] == plain["explanation"]


def test_the_ai_only_describes_the_wish_and_sees_no_age():
    claude = FakeClaude(style=NEWS | REST)
    known = listener(areas=["politics"], work="Lehrerin", age_group="30 to 49")
    known = profiles.note(known, "asks for background", "wish", profiles.date(2026, 12, 25), said_outright=True)
    chosen = choose.choose("Was ist heute passiert?", known, claude, "model")
    assert chosen["profile"] == "news"
    step, _, system, prompt, tools = claude.calls[0]
    assert step == "style" and tools == ()
    assert "<wish>Was ist heute passiert?</wish>" in prompt and "<work>Lehrerin</work>" in prompt
    assert "asks for background" in prompt and "30 to 49" not in prompt
    assert "{" not in system and "You do not pick it" in system


def test_what_the_listener_said_about_an_area_outweighs_the_guess():
    claude = FakeClaude(style=NEWS | REST | {"knowledge": "new"})
    known = listener() | {"knowledge": {"politics": {"level": "works_in_it", "source": "set by user"}}}
    assert choose.describe("Was ist heute passiert?", known, claude, "m")["knowledge"] == "works_in_it"
    guessed = listener() | {"knowledge": {"politics": {"level": "works_in_it", "source": "derived"}}}
    assert choose.describe("Was ist heute passiert?", guessed, claude, "m")["knowledge"] == "new"


def test_a_very_long_wish_is_cut_before_it_is_sent():
    claude = FakeClaude(style=NEWS | REST)
    choose.describe("x" * 10_000, listener(), claude, "m")
    assert len(claude.calls[0][3]) < 5_000
