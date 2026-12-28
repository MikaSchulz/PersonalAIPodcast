import pytest
from fakes import dossier

from podcast import script, styles

PARTS = "# storyboard\n\nPlan it so.\n\n# write\n\nWrite it so.\n\n# final_edit\n\nWeak is this.\n"


@pytest.fixture
def folder(tmp_path, monkeypatch):
    monkeypatch.setattr(styles, "FOLDER", tmp_path / "styles")
    (tmp_path / "styles").mkdir()
    return tmp_path / "styles"


def put(folder, name, head="title: T\n", parts=PARTS):
    (folder / f"{name}.md").write_text(f"---\n{head}---\n{parts}", encoding="utf-8")


def test_the_repository_holds_no_styles_and_ignores_the_folder_they_are_read_from():
    repo = styles.Path(styles.__file__).parent.parent
    assert not (repo / "podcast" / "styles").exists()
    assert styles.FOLDER.parts[0] == "private" and "/private/" in (repo / ".gitignore").read_text()


def test_without_the_folder_every_episode_is_told_plainly(tmp_path, monkeypatch):
    monkeypatch.setattr(styles, "FOLDER", tmp_path / "missing")
    assert styles.names() == ["plain"]
    assert styles.pick("auto", dossier()) == styles.pick("", dossier()) == styles.pick("plain", dossier()) == "plain"
    plain = styles.of({})
    assert all("No particular style" in plain[part] for part in styles.PARTS) and plain["habits"] == ["imagine"]


def test_a_style_the_settings_name_and_that_has_no_file_is_refused_with_the_folder(tmp_path, monkeypatch):
    monkeypatch.setattr(styles, "FOLDER", tmp_path / "missing")
    with pytest.raises(ValueError, match=r"style 'radio'. There are: auto, plain. A style is a file in .*missing/"):
        styles.pick("radio", dossier())
    with pytest.raises(ValueError, match="no style 'radio'"):
        styles.of({"style": "radio"})


def test_a_file_of_the_folder_is_a_style_with_a_text_for_every_step(folder):
    put(folder, "evening", "title: Evening\nhabits: [nested]\nfits: ignored\n")
    assert styles.names() == ["plain", "evening"]
    assert styles.pick("evening", dossier()) == "evening"
    style = styles.of({"style": "evening"})
    assert style["title"] == "Evening" and style["habits"] == ["nested"]
    assert (style["storyboard"], style["write"], style["final_edit"]) == (
        "Plan it so.",
        "Write it so.",
        "Weak is this.",
    )


@pytest.mark.parametrize(("basis", "style"), [("current", "news"), ("mixed", "news"), ("knowledge", "plain")])
def test_auto_takes_the_first_style_that_names_this_kind_of_episode(folder, basis, style):
    put(folder, "news", "title: N\nbasis: [current, mixed]\n")
    put(folder, "other", "title: O\n")
    assert styles.pick("auto", dossier(basis=basis)) == style


def test_braces_in_a_style_do_not_break_the_prompt_it_is_put_into(folder):
    put(folder, "odd", parts=PARTS.replace("Write it so.", "Write {it} so."))
    assert styles.of({"style": "odd"})["write"] == "Write (it) so."


def test_the_habits_a_style_may_name_are_those_a_program_counts():
    assert set(styles.HABITS) == set(script.HABITS)


@pytest.mark.parametrize(
    ("head", "parts", "problem"),
    [
        ("title: T\nhabits: [humming]\n", PARTS, "habits no program counts: humming"),
        ("title: T\nbasis: [weekly]\n", PARTS, "cannot be for 'weekly' episodes"),
        ("hosts: two\n", PARTS, "no title"),
        ("title: T\nbasis: current\n", PARTS, "basis must be a list"),
        ("just words\n", PARTS, "half.md: it needs a head"),
        ("title: T\n", "# write\n\nText\n", "half.md: no part for storyboard; no part for final_edit"),
    ],
)
def test_a_broken_style_file_is_refused_before_anything_is_paid(folder, head, parts, problem):
    put(folder, "half", head, parts)
    with pytest.raises(ValueError, match=problem):
        styles.check("auto")


def test_a_file_without_a_head_is_refused_with_its_name(folder):
    (folder / "bare.md").write_text("just text")
    with pytest.raises(ValueError, match="bare.md: it needs a head"):
        styles.check("auto")
