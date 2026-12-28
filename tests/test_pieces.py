"""An episode made of pieces. Every text of the guide here is made up; the real ones are private."""

from datetime import date

import pytest
import yaml
from fakes import FakeClaude

from podcast import guide, material, measure, pieces
from podcast.ai import AIError, Answer
from podcast.guide import GuideError

TODAY = date(2026, 12, 26)
RECIPE = """
brief: |
  <who>
  Title: [[field title]]
  [[field listener]]
  Tone: [[value calm]], [[value address]]
  [[part via kind.build]]
  [[field extra ?]]
  Length: [[field length]]
  </who>
plan: |
  [[part editor]]

  [[field brief]]

  <facts>
  [[field material]]
  </facts>
check: |
  [[part checker]]

  <text>
  [[field text]]
  </text>

  [[field material]]
correct: |
  [[part fixer]]

  [[field text]]

  <found>
  [[field findings]]
  </found>
write: |
  [[part writer]]

  [[field brief]]

  [[field plan]]

  [[part via kind.sound ?]]

  [[part via kind.shape]]
plan_ends_at: Left out
plan_check_drops: ["Why:"]
nothing_to_change: "Change: nothing"
today_mark: "{today}"
"""
PARTS = {
    "editor": "Plan it. Today is {today}.",
    "checker": "Check it.",
    "fixer": "Fix it.",
    "writer": "Write it.",
    "build_news": "Build: news.",
    "shape_two": "Two voices.",
    "ablauf": RECIPE,
}
SCALES = {
    "calm": {"stufen": [{"von": 1, "bis": 5, "text": "lively"}, {"von": 6, "bis": 10, "text": "calm"}]},
    "address": {"auswahl": {"du": {"text": "says du"}}},
    "kind": {"auswahl": {"news": {"text": "News", "build": "build_news", "shape": "shape_two"}}},
}
BRIEF = {"listener": "Reads the news.\n", "values": {"calm": 7, "address": "du", "kind": "news"}, "length": "short"}
WHO = "<who>\nTitle: Strike\nReads the news.\nTone: calm, says du\nBuild: news.\nLength: short\n</who>"


SHEET = {"facts": [], "contradictions": [], "who": [], "missing": []}


def the_guide(**parts):
    return {"version": 4, "parts": PARTS | parts, "scales": SCALES}


def asked(brief=BRIEF, **parts):
    return pieces.orders(the_guide(**parts), {"extra": "", "pieces": 3} | brief, "Strike", "A fact (P)", TODAY)


def test_the_plan_order_is_put_together_as_the_recipe_says():
    wanted = f"Plan it. Today is Samstag, der 26. Dezember 2026.\n\n{WHO}\n\n<facts>\nA fact (P)\n</facts>\n"
    assert asked().plan("A fact (P)") == wanted


FORMS = {
    "alone": {"rules": "build_news", "entfaellt": ["gap"]},
    "pair": {"rules": "build_news", "starts": "First speaks", "startwerte": {"gap": 2}},
    "planned": {},
}
GAP = {"stufen": [{"von": 1, "bis": 5, "text": "know the same"}, {"von": 6, "bis": 10, "text": "expert"}]}


def with_form(form, **values):
    lines = "  Gap: [[value gap ?]]\n  [[value form.starts ?]] [[field begins]].\n  [[part via form.rules]]\n  Title:"
    given = the_guide(ablauf=RECIPE.replace("  Title:", lines))
    given["scales"] = SCALES | {"gap": GAP, "form": {"auswahl": FORMS}}
    return given, {"extra": "", "pieces": 3} | BRIEF | {"values": BRIEF["values"] | {"form": form} | values}


def test_a_choice_brings_starting_values_that_the_brief_can_change():
    assert "Gap: know the same\nFirst speaks a.\n" in pieces.orders(*with_form("pair"), "T", "F", TODAY).plan("F")
    assert "Gap: expert\n" in pieces.orders(*with_form("pair", gap=9), "T", "F", TODAY).plan("F")


def test_what_a_choice_takes_away_leaves_no_line_even_if_the_brief_sets_it():
    order = pieces.orders(*with_form("alone", gap=9), "T", "F", TODAY).plan("F")
    assert "Gap" not in order and " a.\n" not in order and "<who>\nBuild: news.\nTitle: T" in order


def test_a_choice_that_is_only_planned_is_refused():
    with pytest.raises(GuideError, match="nothing for it"):
        pieces.check(*with_form("planned"), TODAY)


def test_the_next_piece_begins_with_the_speaker_who_did_not_have_the_last_word():
    assert pieces.place(1, 3) == {"number": "1", "count": "3", "begins": "a"}
    assert pieces.place(2, 3, "a: One\na: Two\n")["begins"] == "b"
    assert pieces.place(2, 3, "a: One\nb: Two")["begins"] == "a"


def test_the_recipe_can_say_where_the_piece_stands_in_the_episode():
    recipe = RECIPE.replace(
        "  Title:", "  Story [[field number]] of [[field count]], [[field begins]] begins\n  Title:"
    )
    guide_with_place = the_guide(ablauf=recipe)
    brief = {"extra": "", "pieces": 3} | BRIEF
    order = pieces.orders(guide_with_place, brief, "Strike", "A fact (P)", TODAY, pieces.place(2, 3, "a: One"))
    assert "Story 2 of 3, b begins" in order.plan("F") and "Story 2 of 3, b begins" in order.write("Plan")


def test_an_extra_line_of_the_brief_is_added_and_an_empty_one_leaves_no_gap():
    assert "\nBuild: news.\nOnly once.\nLength: short\n" in asked(BRIEF | {"extra": "Only once."}).plan("F")
    assert "\nBuild: news.\nLength: short\n" in asked().plan("A fact (P)")


def test_the_writing_order_takes_the_parts_the_kind_of_piece_names_and_skips_a_missing_optional_one():
    assert asked().write("1. First") == f"Write it.\n\n{WHO}\n\n1. First\n\nTwo voices.\n"


def test_the_check_of_a_plan_leaves_out_the_lines_the_recipe_names():
    order = asked().check_plan("1. Step\nWhy: because\nFacts: one")
    assert order == "Check it.\n\n<text>\n1. Step\nFacts: one\n</text>\n\nA fact (P)\n"


def test_a_plan_loses_its_emphasis_and_what_was_left_out():
    assert asked().plan_of("**Aim:** one\n\nLeft out: two") == "Aim: one"


def test_the_correction_gets_the_text_and_the_findings():
    assert asked().correct("Text", " Change: line 2 \n") == "Fix it.\n\nText\n\n<found>\nChange: line 2\n</found>\n"


@pytest.mark.parametrize(
    ("change", "message"),
    [
        ({"parts": {"ablauf": "plan: x"}}, "lacks: check, correct, write, brief"),
        ({"parts": {"ablauf": "- [broken"}}, "not valid YAML"),
        ({"parts": {"ablauf": RECIPE.replace('today_mark: "{today}"', 'today_mark: ""')}}, "nothing for: today_mark"),
        ({"parts": {"ablauf": RECIPE.replace("[[part editor]]", "[[field nothing]]")}}, "nothing for it"),
        ({"parts": {"ablauf": RECIPE.replace("[[part editor]]", "[[part nobody]]")}}, "no part 'nobody'"),
        ({"values": {"calm": 11}}, "value 11 of the scale 'calm'"),
        ({"values": {"address": "Sie"}}, "'Sie' is no choice of the scale 'address'"),
        ({"values": {"kind": None}}, "'None' is no choice"),
    ],
)
def test_a_recipe_or_a_brief_that_does_not_fit_the_guide_is_refused(change, message):
    brief = BRIEF | {"values": BRIEF["values"] | change.get("values", {})}
    with pytest.raises(GuideError, match=message):
        asked(brief, **change.get("parts", {})).plan("A fact (P)")


def test_a_guide_without_recipe_is_refused():
    with pytest.raises(GuideError, match="no part 'ablauf'"):
        pieces.recipe({"version": 4, "parts": {}, "scales": {}})


def test_the_brief_is_read_from_the_private_files_and_must_be_complete(tmp_path, monkeypatch):
    monkeypatch.chdir(tmp_path)
    assert pieces.load_brief("private/brief.yaml") is None
    (tmp_path / "private").mkdir()
    (tmp_path / "private/brief.yaml").write_text(yaml.safe_dump(BRIEF | {"pieces": 2}), encoding="utf-8")
    assert pieces.load_brief("private/brief.yaml") == BRIEF | {"pieces": 2, "extra": ""}
    (tmp_path / "private/brief.yaml").write_text("listener: someone", encoding="utf-8")
    with pytest.raises(GuideError, match="lacks: values, length"):
        pieces.load_brief("private/brief.yaml")
    for wrong in ("'3'", "0", "2.0"):
        (tmp_path / "private/brief.yaml").write_text(yaml.safe_dump(BRIEF) + f"pieces: {wrong}", encoding="utf-8")
        with pytest.raises(GuideError, match="pieces must be a whole number"):
            pieces.load_brief("private/brief.yaml")


def dossier():
    claims = [
        {"id": "c1", "text": "Eins", "origin": "source", "source": "s1", "published": "2026-12-24", "topic": "t"},
        {"id": "c2", "text": "Zwei", "origin": material.MODEL, "source": None, "published": "", "sure": True},
        {"id": "c3", "text": "Drei", "origin": "source", "source": "s1", "published": "", "topic": "t"},
    ]
    sources = [{"id": "s1", "publisher": "Blatt"}]
    return {"question": "Was?", "claims": claims, "sources": sources, "contradictions": [], "irrelevant": []}


def test_the_material_of_a_story_is_its_claims_with_where_they_come_from():
    facts = pieces.material_of({"title": "T", "claims": ["c1", "c2"]}, dossier())
    assert facts == "Eins (Blatt, 2026-12-24)\nZwei (Allgemeinwissen)"


def test_stories_keep_only_known_claims_and_no_more_than_asked(monkeypatch):
    monkeypatch.setattr(pieces.script, "usable_claims", lambda given: given["claims"])
    stories = [
        {"title": "A", "claims": ["c1", "c9"]},
        {"title": "B", "claims": ["c8"]},
        {"title": "C", "claims": ["c3"]},
    ]
    claude = FakeClaude(pieces={"stories": stories})
    chosen = pieces.choose({"topic": "Thema"}, dossier(), 2, claude, "model")
    assert chosen == [{"title": "A", "claims": ["c1"]}]
    assert "[c1] " in claude.prompts("pieces")[0]


def test_unsure_own_knowledge_is_not_offered_and_no_story_at_all_stops_the_run(monkeypatch):
    unsure = dossier()
    unsure["claims"][1]["sure"] = False
    monkeypatch.setattr(pieces.script, "usable_claims", lambda given: given["claims"])
    claude = FakeClaude(pieces={"stories": [{"title": "A", "claims": ["c2"]}]})
    with pytest.raises(AIError, match="no story with claims"):
        pieces.choose({"topic": "Thema"}, unsure, 2, claude, "model")
    assert "[c2] " not in claude.prompts("pieces")[0]


def test_only_the_last_line_of_a_check_says_that_nothing_is_to_change():
    assert asked().is_fine("Line 1 fits.\n\n**Change: nothing**\n")
    assert not asked().is_fine("Line 1: Change: nothing\nLine 2: Change: drop the figure")
    assert not asked().is_fine("")


def make(parts=None, /, **replies):
    given = {"piece_plan": "**Plan**\nLeft out: x", "piece_check": "Change: nothing", "piece_write": "a: Text"}
    given["piece_facts"] = SHEET
    claude = FakeClaude(**{step: answer(reply) for step, reply in (given | replies).items()})
    models = {"check": "m0", "storyboard": "m1", "final_edit": "m2", "revise": "m3", "write": "m4"}
    story = {"title": "Strike", "claims": ["c1"]}
    piece = pieces.make(
        story, dossier(), the_guide(**parts or {}), {"extra": "", "pieces": 3} | BRIEF, claude, models, TODAY
    )
    return piece, claude


def answer(reply):
    if callable(reply):
        return lambda prompt: Answer(reply(prompt), None)
    return Answer(reply, None) if isinstance(reply, str) else reply


def test_a_piece_that_passes_both_checks_is_planned_written_and_never_corrected():
    piece, claude = make()
    assert claude.steps() == ["piece_facts", "piece_plan", "piece_check", "piece_write", "piece_check"]
    assert [call[1] for call in claude.calls] == ["m0", "m1", "m2", "m4", "m2"]
    assert piece["plan"] == "Plan" and piece["text"] == "a: Text" and not piece["corrected"]
    assert "Plan" in claude.prompts("piece_write")[0] and "Left out" not in claude.prompts("piece_write")[0]


def test_what_the_checks_find_is_corrected_in_the_plan_and_in_the_text():
    piece, claude = make(
        piece_check="Change: line 1",
        piece_correct=lambda prompt: "a: Better" if "a: " in prompt else "Better plan",
    )
    assert claude.steps() == [
        *("piece_facts", "piece_plan", "piece_check"),
        *("piece_correct", "piece_check") * pieces.MAX_CORRECTIONS,
        *("piece_write", "piece_check"),
        *("piece_correct", "piece_check") * pieces.MAX_CORRECTIONS,
    ]
    assert piece["still_open"] == piece["plan_still_open"] == "Change: line 1"
    shown = pieces.readable({"topic": "T", "guide": 4, "pieces": [piece]})
    assert "Im Plan nach der Berichtigung noch offen" in shown
    assert "**Nach der Berichtigung noch offen" in shown and "Befund der Belegprüfung" in shown
    assert "Better plan" in claude.prompts("piece_write")[0]
    assert piece["written"] == "a: Text" and piece["text"] == "a: Better" and piece["corrected"]
    assert "<found>\nChange: line 1\n</found>" in claude.prompts("piece_correct")[1]


def test_a_correction_that_passes_its_own_check_leaves_nothing_open():
    piece, _ = make(
        piece_check=lambda prompt: "Change: line 1" if "a: Text" in prompt else "Change: nothing",
        piece_correct="a: Better",
    )
    assert piece["corrected"] and piece["still_open"] == ""


def test_what_only_the_check_after_a_correction_finds_is_corrected_too():
    found = {"Plan\n": "Change: line 1", "Better plan\n": "Change: line 2", "Best plan\n": "Change: nothing"}

    def checked(prompt):
        return next((reply for plan, reply in found.items() if f"<text>\n{plan}" in prompt), "Change: nothing")

    piece, claude = make(
        piece_check=checked,
        piece_correct=lambda prompt: "Best plan" if "Change: line 2" in prompt else "Better plan",
    )
    assert piece["plan"] == "Best plan" and piece["plan_still_open"] == ""
    assert "Best plan" in claude.prompts("piece_write")[0]


def test_the_check_of_the_text_is_told_what_was_objected_to_in_the_plan():
    recipe = RECIPE.replace("  [[part checker]]\n", "  [[part checker]]\n  Not in the text: [[field objected ?]]\n")
    replies = {
        "piece_check": lambda prompt: "Change: line 1" if "\nPlan\n" in prompt else "Change: nothing",
        "piece_correct": "Better plan",
    }
    _, claude = make({"ablauf": recipe}, **replies)
    *of_the_plan, of_the_text = claude.prompts("piece_check")
    assert "Not in the text: Change: line 1" in of_the_text
    assert not any("Not in the text" in prompt for prompt in of_the_plan)
    _, claude = make({"ablauf": recipe})
    assert not any("Not in the text" in prompt for prompt in claude.prompts("piece_check"))


def test_the_pieces_can_be_read_one_after_the_other():
    piece, _ = make(piece_write="a: Text 5")
    piece["measured"] = measure.measure(piece["text"], {"numbers_per_100_words": 1})
    done = {"topic": "Thema", "guide": 4, "pieces": [piece]}
    assert "- Auffällig: Viele Zahlen: 50 je 100 Wörter (Grenze 1)" in pieces.readable(done)
    assert "1 outliers in what was measured\n  Strike: Viele Zahlen" in pieces.describe(done)
    assert pieces.readable(done).startswith("# Thema\n\n")
    assert "## Strike\n\na: Text 5\n\n" in pieces.readable(done)
    assert "Pieces: 1, written with version 4" in pieces.describe(done)


def test_the_real_guide_format_carries_a_recipe(tmp_path):
    """The recipe travels like every other part, so the folder and the database need nothing new."""
    root = tmp_path / guide.FOLDER
    files = {
        "fassungen/1.yaml": yaml.safe_dump(
            {"nummer": 1, "stand": "gilt", "bausteine": {"ablauf": 1}, "eigenschaften": {}}
        )
    }
    for name, text in (files | {"bausteine/ablauf/1.txt": RECIPE}).items():
        (root / name).parent.mkdir(parents=True, exist_ok=True)
        (root / name).write_text(text, encoding="utf-8")
    assert pieces.recipe(guide._from_folder(root))["nothing_to_change"] == "Change: nothing"


def with_limits(recipe_limits, choice_limits=None):
    given = the_guide(ablauf=RECIPE + yaml.safe_dump({"limits": recipe_limits}))
    news = SCALES["kind"]["auswahl"]["news"] | ({"limits": choice_limits} if choice_limits else {})
    given["scales"] = SCALES | {"kind": {"auswahl": {"news": news}}}
    return given, {"extra": "", "pieces": 3} | BRIEF


def test_the_guide_brings_the_limits_and_a_choice_can_change_them():
    assert pieces.limits(*with_limits({"sentence_words": 20}, {"turn_seconds": 60})) == {
        "sentence_words": 20,
        "turn_seconds": 60,
    }
    assert pieces.limits(*with_limits({"turn_seconds": 60}, {"turn_seconds": 300})) == {"turn_seconds": 300}
    assert pieces.limits(the_guide(), {"extra": "", "pieces": 3} | BRIEF) == {}


@pytest.mark.parametrize("wrong", [{"sentence_length": 20}, {"sentence_words": "many"}, {"average_words": 12}, [1]])
def test_limits_that_do_not_work_are_refused_before_anything_is_paid(wrong):
    with pytest.raises(GuideError, match="limits in the writing guide do not work"):
        pieces.check(*with_limits(wrong), TODAY)


RESHAPE = """
reshape: |
  [[part smoother]]

  [[field text]]

  <marked>
  [[field marked]]
  </marked>
limits:
  sentence_words: 5
"""
LONG = "Eins zwei drei vier fünf sechs."


def reshaped(text=f"a: Kurz ist gut.\nb: {LONG} Ende.", recipe=RECIPE + RESHAPE, **replies):
    given = {"piece_plan": "Plan", "piece_check": "Change: nothing", "piece_write": text}
    given["piece_facts"] = SHEET
    claude = FakeClaude(**{step: answer(reply) for step, reply in (given | replies).items()})
    models = {"check": "m0", "storyboard": "m1", "final_edit": "m2", "revise": "m3", "write": "m4"}
    written_by = the_guide(ablauf=recipe, smoother="Smooth it.")
    brief = {"extra": "", "pieces": 3} | BRIEF
    return pieces.make(
        {"title": "Strike", "claims": ["c1"]}, dossier(), written_by, brief, claude, models, TODAY
    ), claude


def test_only_the_sentence_that_stands_out_is_reworded_and_only_it_is_checked():
    piece, claude = reshaped(piece_reshape="1: Eins zwei drei. Vier fünf sechs.")
    assert piece["text"] == "a: Kurz ist gut.\nb: Eins zwei drei. Vier fünf sechs. Ende."
    assert piece["reshaped"]["used"] and not piece["corrected"]
    assert f"1: {LONG}\n   (Satz mit 6 Wörtern (Grenze 5))" in claude.prompts("piece_reshape")[0]
    assert "<text>\nEins zwei drei. Vier fünf sechs.\n</text>" in claude.prompts("piece_check")[-1]
    assert claude.steps().count("piece_reshape") == 1


@pytest.mark.parametrize("reply", [f"1: {LONG}", "no idea", "7: Etwas.", f"1: {LONG[:-1]} sieben."])
def test_new_wording_that_does_not_help_is_not_used_and_not_checked(reply):
    piece, claude = reshaped(piece_reshape=reply)
    assert LONG in piece["text"] and not piece["reshaped"]["used"]
    assert claude.steps().count("piece_check") == 2


def test_new_wording_the_material_does_not_back_is_not_used():
    piece, _ = reshaped(
        piece_reshape="1: Neun Tote.", piece_check=lambda p: "Change: line 1" if "Neun" in p else "Change: nothing"
    )
    assert LONG in piece["text"] and piece["reshaped"]["findings"] == "Change: line 1"
    shown = pieces.readable({"topic": "T", "guide": 4, "pieces": [piece]})
    assert "Neu formuliert, aber nicht übernommen:" in shown


def test_nothing_is_asked_when_nothing_stands_out_or_the_guide_has_no_order_for_it():
    assert "piece_reshape" not in reshaped(text="a: Kurz ist gut.")[1].steps()
    piece, claude = reshaped(recipe=RECIPE + "limits:\n  sentence_words: 5\n")
    assert "piece_reshape" not in claude.steps() and piece["reshaped"] is None


def test_a_corrected_plan_is_checked_again_and_a_good_one_leaves_nothing_open():
    piece, claude = make(
        piece_check=lambda prompt: "Change: nothing" if "Better" in prompt or "a: Text" in prompt else "Change: line 1",
        piece_correct="Better plan",
    )
    assert piece["plan"] == "Better plan" and piece["plan_still_open"] == ""
    assert "Better plan" in claude.prompts("piece_check")[1] and not piece["corrected"]


def test_the_plan_is_made_from_the_fact_sheet_and_every_check_compares_with_the_claims():
    joined = SHEET | {"facts": [{"text": "Eins, neu gesagt", "claims": ["c1"], "origin": ""}], "missing": ["Der Grund"]}
    piece, claude = make(piece_facts=joined)
    assert "Eins, neu gesagt (Blatt, 2026-12-24)" in claude.prompts("piece_plan")[0]
    assert all("Eins (Blatt, 2026-12-24)" in prompt for prompt in claude.prompts("piece_check"))
    assert not any("neu gesagt" in prompt for prompt in claude.prompts("piece_check"))
    assert "- Nicht im Material: Der Grund" in pieces.readable({"topic": "T", "guide": 4, "pieces": [piece]})


def test_a_plan_can_have_a_check_of_its_own():
    order = asked(ablauf=RECIPE + "check_plan: |\n  Plan check\n  [[field text]]\n")
    assert order.check_plan("One") == "Plan check\nOne\n"
    assert order.check_text("One").startswith("Check it.")


def test_the_recipe_puts_in_the_rules_for_the_step_and_leaves_no_line_without_one():
    given = "- {name: one, schritte: {writing: Say it by {today}.}, gilt: {kind: [news]}}"
    given = given.replace("Say it by {today}.", '"Say it by {today}."')
    recipe = RECIPE.replace("[[part writer]]", "[[part writer]]\n  [[rules writing]]")
    assert "Write it.\n- Say it by Samstag, der 26." in asked(ablauf=recipe, regeln=given).write("Plan")
    with pytest.raises(GuideError, match="no part 'regeln'"):
        asked(ablauf=recipe).write("Plan")


def test_a_broken_check_of_the_plan_is_refused_before_anything_is_paid():
    with pytest.raises(GuideError, match="no part 'nobody'"):
        pieces.check(
            the_guide(ablauf=RECIPE + "check_plan: '[[part nobody]]'"), {"extra": "", "pieces": 3} | BRIEF, TODAY
        )
