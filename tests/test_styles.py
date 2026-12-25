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


def test_a_style_without_a_part_is_refused(tmp_path, monkeypatch):
    (tmp_path / "half.md").write_text("---\ntitle: Half\nfits: nothing\nhabits: []\n---\n# write\n\nText\n")
    monkeypatch.setattr(styles, "STYLES", tmp_path)
    with pytest.raises(ValueError, match="half.md has no part for storyboard, final_edit"):
        styles.load("half")


def test_the_habits_a_style_may_name_are_those_a_program_counts():
    assert set(styles.HABITS) == set(script.HABITS)


def test_a_style_with_an_unknown_habit_is_refused_before_anything_is_paid(tmp_path, monkeypatch):
    text = "---\ntitle: T\nfits: f\nhabits: [humming]\n---\n# storyboard\n\nA\n\n# write\n\nB\n\n# final_edit\n\nC\n"
    (tmp_path / "odd.md").write_text(text)
    monkeypatch.setattr(styles, "STYLES", tmp_path)
    with pytest.raises(ValueError, match="names habits no program counts: humming"):
        styles.check("auto")
