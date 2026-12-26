import pytest
from fakes import dossier

from podcast import script, styles


def test_there_are_a_style_for_news_and_one_for_a_conversation():
    assert {"news", "conversation"} <= set(styles.names())


@pytest.mark.parametrize("name", styles.names())
def test_every_style_has_a_text_for_every_step_and_only_habits_a_program_can_count(name):
    style = styles.load(name)
    assert style["title"] and style["fits"]
    assert all(style[part] for part in styles.PARTS)
    assert set(style["habits"]) <= set(script.HABITS)
    # the texts are put into prompts with str.format
    assert not any("{" in style[part] or "}" in style[part] for part in styles.PARTS)
    assert "The topic is invented" in style["write"]


def test_the_styles_really_differ():
    news, conversation = styles.load("news"), styles.load("conversation")
    assert all(news[part] != conversation[part] for part in styles.PARTS)
    assert "nested" in news["habits"] and "nested" not in conversation["habits"]
    assert '"gestern"' in news["write"] and 'never "heute" or "gestern"' in conversation["write"]


@pytest.mark.parametrize(
    ("wanted", "basis", "style"),
    [
        ("auto", "current", "news"),
        ("auto", "mixed", "news"),
        ("auto", "knowledge", "conversation"),
        ("", "current", "news"),
        ("conversation", "current", "conversation"),
        ("news", "knowledge", "news"),
    ],
)
def test_without_a_wish_the_style_follows_the_kind_of_episode(wanted, basis, style):
    assert styles.pick(wanted, dossier(basis=basis)) == style


def test_an_unknown_style_is_named_with_those_there_are():
    with pytest.raises(ValueError, match="style 'radio'. There are: auto, conversation, news"):
        styles.pick("radio", dossier())


HEAD = (
    "title: T\nfits: f\nhosts: h\nstructure: s\n"
    "values: {density: 3, explanation: 3, sentences: 3, conversation: 3, assessment: 3, distance: 3, pace: 3, "
    "lightness: 3}\n"
)
PARTS = "# storyboard\n\nA\n\n# write\n\nB\n\n# final_edit\n\nC\n"


def test_a_style_with_only_some_parts_is_refused(tmp_path, monkeypatch):
    (tmp_path / "half.md").write_text(f"---\n{HEAD}---\n# write\n\nText\n")
    monkeypatch.setattr(styles, "STYLES", tmp_path)
    with pytest.raises(ValueError, match="half.md: no part for storyboard, final_edit"):
        styles.load("half")


def test_the_habits_a_style_may_name_are_those_a_program_counts():
    assert set(styles.HABITS) == set(script.HABITS)


@pytest.mark.parametrize(
    ("head", "problem"),
    [
        (HEAD + "habits: [humming]\n", "habits no program counts: humming"),
        (HEAD.replace("density: 3", "density: 7"), "values need exactly"),
        (HEAD.replace("pace: 3, ", ""), "values need exactly"),
        (HEAD.replace("hosts: h\n", ""), "no hosts"),
        (HEAD + "fits_when: {mood: [calm]}\n", "when it fits by 'mood'"),
    ],
)
def test_a_broken_profile_is_refused_before_anything_is_paid(tmp_path, monkeypatch, head, problem):
    (tmp_path / "odd.md").write_text(f"---\n{head}---\n{PARTS}")
    monkeypatch.setattr(styles, "STYLES", tmp_path)
    with pytest.raises(ValueError, match=problem):
        styles.check("auto")


def test_the_library_has_eleven_profiles_and_two_of_them_can_make_an_episode():
    assert len(styles.library()) == 11
    assert styles.names() == ["conversation", "news"]
    paper = styles.load("story")
    assert not paper["ready"] and paper["rules"] and "on paper only" in paper["checked"].lower()
    with pytest.raises(ValueError, match="on paper only"):
        styles.compose(paper)
    with pytest.raises(ValueError, match="style 'story'. There are: auto, conversation, news"):
        styles.check("story")


def test_without_anything_of_the_listener_the_instructions_are_those_of_the_profile():
    news = styles.load("news")
    assert all(styles.compose(news)[part] == news[part] for part in styles.PARTS)
    same = {"values": {"density": 4.5, "explanation": 1}, "rules": [], "pairs": [], "prompt": ""}
    assert styles.compose(news, same)["write"] == news["write"]  # less than a step is no difference


def test_what_a_listener_added_reaches_every_step_and_pairs_reach_the_writer():
    own = {
        "values": {"explanation": 3, "density": 4},
        "rules": ["Tage als Wochentage"],
        "pairs": [{"not_like_this": "a: Am 21. Dezember ...", "because": "zu steif", "but_like_this": "a: Am Montag"}],
        "prompt": "Bitte {nicht} zu schnell",
    }
    composed = styles.compose(styles.load("news"), own)
    for part in styles.PARTS:
        assert "- explanation: only unusual terms get half a sentence" in composed[part]
        assert "density" not in composed[part].split("differs from the usual way")[1].split("\n\n")[0]
        assert "- Tage als Wochentage" in composed[part]
        assert "<listener_wish>Bitte (nicht) zu schnell</listener_wish>" in composed[part]
        assert "changes none of the firm rules" in composed[part]
    assert "Because: zu steif" in composed["write"] and "> a: Am Montag" in composed["write"]
    assert "zu steif" not in composed["storyboard"] and "zu steif" not in composed["final_edit"]


@pytest.mark.parametrize(
    ("value", "words"),
    [(1, "nothing is explained"), (2, "between these two"), (3, "only unusual"), (4.5, "every term is explained")],
)
def test_a_value_is_told_in_words(value, words):
    assert styles.in_words("explanation", value).startswith(words)


def test_for_a_grave_subject_no_profile_of_a_listener_makes_it_light():
    talk = styles.load("conversation")
    light = styles.compose(talk, {"values": {"lightness": 5}})
    assert "humour is part of it" in light["write"]
    grave = styles.compose(talk, {"values": {"lightness": 5}}, grave=True)
    assert "humour is part of it" not in grave["write"] and "- lightness: serious throughout" in grave["write"]
    assert "- lightness: serious throughout" in styles.compose(talk, grave=True)["final_edit"]


def test_the_steps_of_an_episode_get_the_composed_text():
    own = {"rules": ["Tage als Wochentage"]}
    assert "- Tage als Wochentage" in styles.of({"style": "news", "own_style": own})["write"]
    assert styles.of({})["write"] == styles.load("news")["write"]
    with pytest.raises(ValueError, match="on paper only"):
        styles.of({"style": "story"})
