from pathlib import Path

import pytest
import yaml
from fakes import FakeClaude

from podcast import choose, profiles, styles

REPO = Path(__file__).resolve().parent.parent
WISHES = yaml.safe_load((REPO / "examples" / "wishes.yaml").read_text(encoding="utf-8"))
REST = {"topic": "Thema", "style_wishes": [], "reason": "weil", "knowledge_said_in_wish": False}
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


def test_the_typical_wishes_cover_every_profile_of_the_library():
    assert len(WISHES) == 21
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


def test_a_profile_follows_a_listener_it_was_not_made_for_in_how_much_is_explained_and_nothing_else():
    newcomer = NEWS | {"knowledge": "new", "shape": "dispute", "purpose": "decide"}
    profile = styles.load("deep_dive")  # made for people in the field
    values = choose.adapted(profile, choose.target(newcomer), newcomer)
    assert values["explanation"] == profile["values"]["explanation"] + 1
    assert {scale for scale in values if values[scale] != profile["values"][scale]} == {"explanation", "density"}


def test_a_profile_made_for_this_listener_stays_as_it_is():
    newcomer = NEWS | {"knowledge": "new", "material": "timeless", "purpose": "understand"}
    profile = styles.load("from_the_start")
    assert choose.adapted(profile, choose.target(newcomer), newcomer) == profile["values"]


@pytest.mark.parametrize("material", choose.MATERIAL)
@pytest.mark.parametrize("purpose", choose.PURPOSE)
@pytest.mark.parametrize("knowledge", profiles.LEVELS)
def test_whatever_profile_a_grave_subject_gets_it_is_told_seriously(material, purpose, knowledge):
    grave = NEWS | {"material": material, "purpose": purpose, "knowledge": knowledge, "gravity": "grave"}
    chosen = choose.decide(grave | REST)
    assert chosen["values"]["lightness"] == 1
    if styles.load(chosen["profile"])["ready"]:
        composed = styles.compose(styles.load(chosen["profile"]), {"values": chosen["values"]}, grave=True)
        usual = styles.load(chosen["profile"])["values"]["lightness"]
        assert (usual == 1) or "- lightness: serious throughout, no humour" in composed["write"]


def test_between_two_profiles_a_grave_subject_takes_the_more_serious_one():
    light = styles.load("conversation") | {"values": styles.load("conversation")["values"] | {"lightness": 5}}
    sober = styles.load("conversation") | {"values": styles.load("conversation")["values"] | {"lightness": 1}}
    grave = NEWS | {"material": "timeless", "gravity": "grave"}
    wanted = choose.target(grave)
    assert choose.distance(light, grave, wanted) - choose.distance(sober, grave, wanted) > 3
    calm = grave | {"gravity": "normal"}
    assert (
        abs(choose.distance(light, calm, choose.target(calm)) - choose.distance(sober, calm, choose.target(calm))) < 1
    )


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


@pytest.mark.parametrize(
    ("source", "said_in_wish", "level"),
    [
        ("set by user", False, "works_in_it"),
        ("feedback", False, "works_in_it"),
        ("derived", False, "new"),  # a guess of ours does not outweigh a new guess
        ("set by user", True, "new"),  # the wish itself comes first
    ],
)
def test_the_wish_counts_first_then_what_the_listener_said_then_the_guess(source, said_in_wish, level):
    claude = FakeClaude(style=NEWS | REST | {"knowledge": "new", "knowledge_said_in_wish": said_in_wish})
    known = listener() | {"knowledge": {"politics": {"level": "works_in_it", "source": source}}}
    assert choose.describe("Was ist heute passiert?", known, claude, "m")["knowledge"] == level


def test_a_very_long_wish_is_cut_before_it_is_sent():
    claude = FakeClaude(style=NEWS | REST)
    choose.describe("x" * 10_000, listener(), claude, "m")
    assert len(claude.calls[0][3]) < 5_000


def test_interest_and_knowledge_of_topics_reach_the_ai_apart():
    claude = FakeClaude(style=NEWS | REST)
    known = listener() | {
        "about": "Ich fahre viel Rad.",
        "topics": {
            "sport/cycling": {"interest": True, "knowledge": "follows", "source": "set by user"},
            "culture/film": {"interest": True, "source": "set by user"},
        },
    }
    choose.describe("Was war bei der Tour los?", profiles.check_listener(known), claude, "m")
    prompt = claude.calls[0][3]
    assert "<interested_in>sport/cycling, culture/film</interested_in>" in prompt
    assert "<said_about_topics>sport/cycling: follows</said_about_topics>" in prompt
    assert "<about_themselves>Ich fahre viel Rad.</about_themselves>" in prompt
    assert "Being interested in something does not mean knowing it" in claude.calls[0][2]


def test_someone_from_the_field_who_only_wants_to_keep_up_still_gets_the_dense_profile():
    read = NEWS | {"occasion": "once", "knowledge": "works_in_it", "knowledge_said_in_wish": True}
    assert choose.decide(REST | read)["profile"] == "deep_dive"
    assert choose.decide(REST | read | {"purpose": "decide"})["profile"] == "deep_dive"


def test_a_decision_gets_both_sides_even_when_the_wish_names_no_dispute():
    read = NEWS | {"material": "development", "occasion": "once", "knowledge": "new", "purpose": "decide"}
    assert choose.decide(REST | read)["profile"] == "for_and_against"


@pytest.mark.parametrize("purpose", ["understand", "learn", "keep_up"])
@pytest.mark.parametrize("knowledge", ["new", "follows"])
def test_without_a_decision_or_a_dispute_nobody_gets_two_hosts_taking_sides(purpose, knowledge):
    read = NEWS | {"material": "timeless", "occasion": "once", "knowledge": knowledge, "purpose": purpose}
    for gravity in ("normal", "grave"):
        assert choose.decide(REST | read | {"gravity": gravity})["profile"] != "for_and_against"


def test_the_instructions_say_when_someone_is_new_and_that_an_either_or_is_two_sides():
    text = (REPO / "podcast" / "prompts" / "style.md").read_text(encoding="utf-8")
    assert "do not keep up with it" in text and "either-or question" in text


def test_a_question_how_to_do_something_gets_practical_help_and_not_two_sides():
    read = NEWS | {"material": "timeless", "occasion": "once", "purpose": "do"}
    for knowledge in ("new", "follows"):
        assert choose.decide(REST | read | {"knowledge": knowledge})["profile"] == "how_to"


def test_the_state_of_one_ongoing_matter_asked_once_gets_its_background_and_not_a_week():
    read = NEWS | {"material": "development", "occasion": "once"}
    assert choose.decide(REST | read)["profile"] == "background"
    assert choose.decide(REST | read | {"occasion": "weekly"})["profile"] == "week_review"


def test_the_instructions_keep_a_decision_for_a_real_choice_and_a_degree_is_not_a_job():
    text = (REPO / "podcast" / "prompts" / "style.md").read_text(encoding="utf-8")
    assert "is not a decision" in text and "A field of study alone" in text


@pytest.mark.parametrize("name", ["wishes_round2.yaml", "wishes_round3.yaml"])
def test_the_later_rounds_name_only_profiles_there_are(name):
    wishes = yaml.safe_load((REPO / "examples" / name).read_text(encoding="utf-8"))
    assert len(wishes) == 24 and sum(bool(wish["profiles"]) for wish in wishes) == 22
    assert {profile for wish in wishes for profile in wish["profiles"]} <= set(styles.library())


@pytest.mark.parametrize("purpose", [p for p in choose.PURPOSE if p != "do"])
@pytest.mark.parametrize("knowledge", choose.profiles.LEVELS)
@pytest.mark.parametrize("material", choose.MATERIAL)
@pytest.mark.parametrize("gravity", choose.GRAVITY)
def test_nobody_gets_practical_help_without_asking_how(purpose, knowledge, material, gravity):
    read = NEWS | {"material": material, "occasion": "once", "knowledge": knowledge, "purpose": purpose}
    assert choose.decide(REST | read | {"gravity": gravity})["profile"] != "how_to"


def test_someone_who_lost_track_of_one_ongoing_matter_gets_its_background_too():
    read = NEWS | {"material": "development", "occasion": "once", "knowledge": "new"}
    assert choose.decide(REST | read)["profile"] == "background"
    assert choose.decide(REST | read | {"purpose": "understand"})["profile"] == "from_the_start"


def test_the_news_of_the_day_stay_news_for_both_kinds_of_listener():
    assert choose.decide(REST | NEWS)["profile"] == "news"
    assert choose.decide(REST | NEWS | {"occasion": "series"})["profile"] == "news"
    assert choose.decide(REST | NEWS | {"knowledge": "new"})["profile"] == "news_context"
