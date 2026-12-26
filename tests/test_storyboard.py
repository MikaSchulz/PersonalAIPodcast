import pytest
from fakes import TODAY, FakeClaude, boarded, dossier, order

from podcast import material, script, storyboard
from podcast.ai import AnswerError

ORDER = order(format="dialogue", tone="relaxed", language_style="everyday language")


def filled(**fields):
    result = dossier(**fields)
    source = {"id": "s1", "url": "https://s1.org", "title": "T", "publisher": "P", "published": None}
    result["sources"].append(source)
    material.add_claim(result["claims"], "Aussage", "t", "development", origin="source", source="s1")
    return result


def draw(answer=None, given=None, claude=None, **wish):
    claude = claude or FakeClaude(storyboard=answer or boarded())
    order = ORDER | wish
    target = round(order["length_minutes"] * 1100)
    return storyboard.draw(order, given or filled(), claude, "planner", TODAY, target)


def test_the_planner_gets_the_material_the_listener_and_the_length():
    claude = FakeClaude(storyboard=boarded())
    draw(claude=claude, prior_knowledge="Beginner", length_minutes=10)
    _, _, system, prompt, _ = claude.calls[0]
    assert "[c1] (source s1, P, no date) Aussage" in prompt and "prior knowledge: Beginner" in prompt
    assert "about 11,000 characters" in system and "about 7 of them" in system and "{" not in system


def test_the_lengths_of_the_sections_add_up_to_what_was_ordered():
    sections = boarded()["sections"]
    sections[1]["characters"] = 1_000
    board = draw(boarded(sections=[*sections, sections[0] | {"characters": 0}]))
    assert [section["characters"] for section in board["sections"]] == [7_560, 1_380, 7_560]


def test_made_up_claims_and_key_points_are_taken_out():
    answer = boarded()
    answer["sections"][0] |= {"claims": ["[c1]", "c99"], "key_points": [2, 2, 5, 0]}
    answer["key_points"][1]["claims"] = ["c99"]
    board = draw(answer)
    assert (board["sections"][0]["claims"], board["sections"][0]["key_points"]) == (["c1"], [2])
    assert board["key_points"][1] == {"text": "Punkt 2", "claims": []}


@pytest.mark.parametrize("broken", [{"key_points": []}, {"sections": boarded()["sections"][:1]}])
def test_a_storyboard_without_the_essentials_is_refused(broken):
    with pytest.raises(AnswerError):
        draw(boarded(**broken))


SPLITS = [(5, "one story", 2), (15, "3 stories", 5), (60, "4 stories", 6)]


@pytest.mark.parametrize(("minutes", "stories", "briefs"), SPLITS)
def test_an_overview_has_a_few_stories_in_depth_and_short_news(minutes, stories, briefs):
    claude = FakeClaude(storyboard=boarded())
    draw(given=filled(kind="overview"), claude=claude, length_minutes=minutes)
    system = claude.calls[0][2]
    assert f"**Stories in depth:** {stories}," in system and f"about {briefs} other stories" in system


def test_an_episode_on_one_topic_is_not_planned_with_short_news():
    claude = FakeClaude(storyboard=boarded())
    draw(claude=claude)
    assert "Short news" not in claude.calls[0][2]


def test_the_writer_gets_the_storyboard_as_a_plan_for_every_section():
    text = storyboard.listing(draw())
    assert "<angle>Dreh</angle>" in text and "1. Punkt 1 (c1)" in text and "- Nebensache" in text
    assert '<section number="2" form="explanation" delivery="blocks" characters="5,500" key_points="1, 2" ' in text
    assert "idea: Gedanke\nscene: Szene" in text


def test_the_writer_is_told_how_each_section_is_delivered():
    board = boarded()
    board["sections"][1]["delivery"] = "conversation"
    told = storyboard.listing(board)
    assert 'number="1" form="opening" delivery="blocks"' in told
    assert 'number="2" form="explanation" delivery="conversation"' in told


def test_the_writer_is_told_who_listens_and_what_alone_needs_explaining():
    told = storyboard.listing(boarded())
    assert "<listener>Kennt die Nachrichten</listener>" in told
    assert "<explain_only>\n- Vorlauftemperatur\n</explain_only>" in told


def test_a_listener_without_details_is_an_informed_adult_and_not_someone_who_knows_nothing():
    assert "prior knowledge: not given. Assume an informed adult" in script.briefing(ORDER, filled(), TODAY)
    told = script.briefing(ORDER | {"prior_knowledge": "Ingenieurin"}, filled(), TODAY)
    assert "prior knowledge: Ingenieurin" in told


def test_the_plan_can_only_say_blocks_or_conversation_for_a_section():
    delivery = storyboard.SCHEMA["properties"]["sections"]["items"]["properties"]["delivery"]
    assert delivery["enum"] == ["blocks", "conversation"]
