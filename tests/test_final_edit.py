import pytest
from fakes import TODAY, FakeClaude, compared, dossier, edited, order, scripted, section

from podcast import final_edit, material, script

ORDER = order(format="dialogue", tone="relaxed", language_style="everyday language")


@pytest.fixture
def given():
    """A dossier with one claim from a source and one of the AI."""
    result = dossier()
    source = {"id": "s1", "url": "https://s1.org", "title": "T", "publisher": "P", "published": None}
    result["sources"].append(source)
    text = "Die Anlage kostet 3.500 Euro."
    material.add_claim(result["claims"], text, "t", "development", origin="source", source="s1")
    material.add_claim(result["claims"], "Es sind 40 Grad.", "t", "basic", origin="model", sure=False)
    return result


def written(given, *texts):
    """A script whose second section has these lines."""
    answer = scripted()
    if texts:
        lines = [{"speaker": "ab"[n % 2], "text": text} for n, text in enumerate(texts)]
        answer["sections"][1] = section(key_points=(1, 2)) | {"lines": lines}
    return script.write(ORDER, given, "<storyboard/>", FakeClaude(write=answer), "writer", TODAY, 16_500)


def edit(given, draft, answer):
    claude = FakeClaude(final_edit=answer)
    return final_edit.edit(ORDER, given, draft, claude, "editor", TODAY), claude.calls[0][3]


def check(given, first, repaired, sections, answer):
    claude = FakeClaude(check_changes=answer)
    result = final_edit.check_changes(ORDER, given, first, repaired, sections, claude, "editor", TODAY)
    return result, claude.calls[0][3]


def texts(result, number=2):
    return [line["text"] for line in result["sections"][number - 1]["lines"]]


WRONG = compared("2.1", "contradicts", ["c1"], "Preis", "Laut Quelle 3.500 Euro")


def test_the_editor_sees_script_and_material(given):
    _, prompt = edit(given, written(given, "Hallo", "Ja"), edited())
    for part in ("[2.1] a: Hallo", "[2.2] b: Ja", "Die Anlage kostet 3.500 Euro.", "own knowledge, not sure"):
        assert part in prompt
    assert "<compare_facts_in_sections>key points, 1, 2, 3</compare_facts_in_sections>" in prompt
    assert "<judge_the_whole>yes</judge_the_whole>" in prompt


def test_figures_that_no_claim_contains_are_pointed_out(given):
    _, prompt = edit(given, written(given, "Es kostet 3500 Euro, nicht 5.300 Euro.", "Und 12,5 Prozent."), edited())
    listed = prompt.partition("<figures_not_in_the_claims>")[2]
    assert "[2.1] 5300" in listed and "[2.2] 12,5" in listed and "3500" not in listed


def test_the_editor_marks_and_changes_nothing(given):
    draft = written(given, "Es kostet 5.300 Euro.", "Aha")
    first, _ = edit(given, draft, edited(WRONG))
    assert first["script"]["sections"] == draft["sections"]
    assert first["marks"] == [
        {"section": 2, "line": "2.1", "text": "Es kostet 5.300 Euro.", "verdict": "contradicts"}
        | {"statement": "Preis", "reason": "Laut Quelle 3.500 Euro"}
    ]
    assert final_edit.marked(first) == ["[2.1] contradicts: Preis. Laut Quelle 3.500 Euro"]


def test_marks_outside_the_checked_lines_count_for_nothing(given):
    first, _ = edit(given, written(given, "Hallo"), edited(compared("9.9", "unsupported"), compared("[2.1]")))
    assert first["marks"] == [] and [fact["line"] for fact in first["facts"]] == ["k1", "2.1"]


def test_supported_without_a_real_claim_is_a_mark(given):
    first, _ = edit(given, written(given, "Es kostet 5.300 Euro."), edited(compared("2.1", "supported", ["c99"])))
    assert [mark["verdict"] for mark in first["marks"]] == ["unsupported"]


def test_a_line_that_is_listed_as_fine_and_as_wrong_is_wrong(given):
    answer = edited(WRONG)
    answer["supported"].append({"line": "2.1", "claims": ["c1"]})
    answer["background"].append("2.1")
    first, _ = edit(given, written(given, "Es kostet 5.300 Euro."), answer)
    assert len(first["marks"]) == 1 and len([fact for fact in first["facts"] if fact["line"] == "2.1"]) == 1


def test_timeless_background_may_stand_without_a_claim(given):
    draft = written(given, "Eine Wärmepumpe holt Wärme aus der Luft.", "Aha")
    first, _ = edit(given, draft, edited(compared("1.1"), compared("3.1"), background=["2.1"]))
    final = final_edit.finish(first, given)
    assert first["marks"] == [] and texts(final) == texts(draft)
    assert not [gap for gap in final["gaps"] if "compare" in gap]


def test_a_marked_line_that_nobody_repaired_is_cut(given):
    first, _ = edit(given, written(given, "Es kostet 5.300 Euro.", "Aha"), edited(WRONG))
    final = final_edit.finish(first, given)
    assert texts(final) == ["Aha"]
    assert final["corrections"] == [
        {"section": 2, "before": "Es kostet 5.300 Euro.", "after": "", "rewritten": False}
        | {"reason": "Laut Quelle 3.500 Euro"}
    ]
    assert "gestrichen. Grund: Laut Quelle 3.500 Euro" in script.readable(final)


def test_claims_that_back_a_statement_are_added_to_the_section(given):
    draft = written(given, "Es sind 40 Grad.")
    first, _ = edit(given, draft, edited(compared("2.1", claims=["c2", "c99"])))
    assert first["script"]["sections"][1]["claims"] == ["c1", "c2"] and first["script"]["own_knowledge"] == ["c2"]


def test_a_section_whose_facts_were_not_compared_is_named(given):
    first, _ = edit(given, written(given), edited(compared("1.1"), compared("2.1")))
    assert "section 3: the check did not compare any fact" in final_edit.finish(first, given)["gaps"]


def test_a_section_without_text_left_is_named(given):
    first, _ = edit(given, written(given, "Falsch"), edited(compared("2.1", "unsupported", ())))
    assert "section 2 has no text left" in final_edit.finish(first, given)["gaps"]


def test_at_most_three_pieces_of_advice_reach_the_writer(given):
    advice = [(2, "Nur Fakten"), (0, "Zu lang"), (99, "Unklar"), (1, " "), (3, "Zu viel")]
    first, _ = edit(given, written(given), edited(advice=advice))
    assert final_edit.marked(first) == [
        "section 2: Nur Fakten",
        "the whole script: Zu lang",
        "the whole script: Unklar",
    ]
    final = final_edit.finish(first, given)
    assert len(final["advice"]) == 3 and "Abschnitt 2: Nur Fakten" in script.readable(final)


def test_criteria_are_reported_and_lead_to_no_repair(given):
    first, _ = edit(given, written(given), edited(not_met=["examples"]))
    final = final_edit.finish(first, given)
    assert final_edit.marked(first) == [] and final["quality"]["examples"] is False and final["quality"]["tact"]
    assert "the check did not see: key points made concrete at the level of the listener" in final["gaps"]
    assert "10 of 11 quality criteria seen as met" in final_edit.describe(final)


def test_only_the_repaired_sections_are_compared_again(given):
    draft = written(given, "Es kostet 5.300 Euro.", "Aha")
    first, _ = edit(given, draft, edited(compared("1.1"), WRONG, compared("3.1"), advice=[(1, "Rat")]))
    repaired = written(given, "Es kostet 3.500 Euro.", "Aha")
    final, prompt = check(given, first, repaired, [2], edited(compared("2.1"), advice=[(2, "Rat")], key_points=False))
    assert "<compare_facts_in_sections>2</compare_facts_in_sections>" in prompt
    assert "<judge_the_whole>no</judge_the_whole>" in prompt
    assert texts(final) == ["Es kostet 3.500 Euro.", "Aha"] and final["advice"] == [{"section": 1, "text": "Rat"}]
    assert [entry["rewritten"] for entry in final["corrections"]] == [True]
    assert "neu geschrieben. Grund: Laut Quelle 3.500 Euro" in script.readable(final)
    assert sorted({fact["section"] for fact in final["facts"]}) == [0, 1, 2, 3]
    assert "1 rewritten and 0 cut after a mark" in final_edit.describe(final)
    assert not [gap for gap in final["gaps"] if "check" in gap]


def test_what_is_still_wrong_after_the_repair_is_cut(given):
    first, _ = edit(given, written(given, "Es kostet 5.300 Euro.", "Aha"), edited(WRONG))
    repaired = written(given, "Es kostet 4.000 Euro.", "Aha", "Es kostet 5.300 Euro.")
    final, _ = check(given, first, repaired, [2], edited(WRONG | {"reason": "Immer noch falsch"}, key_points=False))
    assert texts(final) == ["Aha"]
    assert sorted(entry["before"] for entry in final["corrections"]) == [
        "Es kostet 4.000 Euro.",
        "Es kostet 5.300 Euro.",
    ]


def test_a_mark_in_a_section_the_writer_left_alone_is_cut(given):
    first, _ = edit(given, written(given, "Es kostet 5.300 Euro.", "Aha"), edited(WRONG))
    final, _ = check(given, first, first["script"], [3], edited(compared("3.1"), key_points=False))
    assert texts(final) == ["Aha"]


def with_wrong_key_point(given):
    draft = written(given)
    draft["key_points"][0]["text"] = "Die Anlage kostet 5.300 Euro."
    return draft


def test_a_wrong_key_point_is_marked_like_a_line(given):
    answer = edited(compared("k1", "contradicts", ["c1"], "Preis"), compared("2.1"), key_points=False)
    first, _ = edit(given, with_wrong_key_point(given), answer)
    assert (first["marks"][0]["section"], first["marks"][0]["text"]) == (0, "Die Anlage kostet 5.300 Euro.")
    final = final_edit.finish(first, given)
    assert [point["id"] for point in final["key_points"]] == ["k2"]
    assert final["sections"][1]["key_points"] == ["k2"] and "fewer than 2 key points" in final["gaps"]
    assert "Kernpunkte: „Die Anlage kostet 5.300 Euro.“" in script.readable(final)


def test_a_repaired_key_point_is_compared_again(given):
    answer = edited(compared("k1", "contradicts", ["c1"], "Preis"), compared("2.1"), key_points=False)
    first, _ = edit(given, with_wrong_key_point(given), answer)
    final, prompt = check(given, first, written(given), [0], edited())
    assert "<compare_facts_in_sections>key points</compare_facts_in_sections>" in prompt
    assert len(final["key_points"]) == 2 and final["corrections"][0]["rewritten"]


def test_key_points_that_were_not_compared_are_named(given):
    first, _ = edit(given, written(given), edited(key_points=False))
    assert "the check did not compare the key points" in final_edit.finish(first, given)["gaps"]


def test_a_repair_that_could_not_be_checked_is_left_out(given):
    first, _ = edit(given, written(given, "Es kostet 5.300 Euro.", "Aha"), edited(WRONG))
    final = final_edit.finish(first, given, unchecked=True)
    assert texts(final) == ["Aha"] and "the repair could not be checked and was left out" in final["gaps"]


def test_the_editor_has_room_for_a_long_answer(given):
    """The first real run was cut off at 17,000 tokens, for a script of 15 minutes."""
    given_room = []

    class Recorder(FakeClaude):
        def ask(self, step, model, system, prompt, max_written, tools=(), schema=None):
            given_room.append(max_written)
            return super().ask(step, model, system, prompt, max_written, tools, schema)

    claude = Recorder(final_edit=edited(), check_changes=edited())
    first = final_edit.edit(ORDER, given, written(given), claude, "editor", TODAY)
    final_edit.check_changes(ORDER, given, first, first["script"], [2], claude, "editor", TODAY)
    assert given_room == [25_000, 10_000]


def test_a_repaired_line_that_the_last_check_leaves_out_is_cut(given):
    first, _ = edit(given, written(given, "Es kostet 5.300 Euro.", "Aha"), edited(WRONG))
    repaired = written(given, "Es kostet 3.500 Euro.", "Aha", "Und 9.000 Euro Zuschuss.", "Na dann")
    answer = edited(compared("2.1"), key_points=False, plain=["2.4"])
    final, _ = check(given, first, repaired, [2], answer)
    # the same host would speak twice after the cut, so both lines become one
    assert texts(final) == ["Es kostet 3.500 Euro.", "Aha Na dann"]
    assert "von der Prüfung nicht eingeordnet" in script.readable(final)


def test_lines_the_first_check_leaves_out_are_named(given):
    first, _ = edit(given, written(given, "Hallo", "Ja"), edited(plain=["k2", "1.2", "3.3"]))
    assert "the check did not sort these lines: section 2: Ja" in final_edit.finish(first, given)["gaps"]


def test_a_figure_or_date_is_never_background(given):
    draft = written(given, "Im Jahr 2025 waren es 40 Grad.", "Aha")
    first, _ = edit(given, draft, edited(compared("1.1"), compared("3.1"), background=["2.1"]))
    assert [(mark["line"], mark["verdict"]) for mark in first["marks"]] == [("2.1", "unsupported")]


def test_a_line_nobody_sorted_is_still_named_after_a_repair(given):
    first, _ = edit(
        given,
        written(given, "Es kostet 5.300 Euro.", "Aha", "Der Chef trat zurück."),
        edited(WRONG, plain=["k2", "1.2", "2.2", "3.3"]),
    )
    repaired = written(given, "Es kostet 3.500 Euro.", "Aha", "Der Chef trat zurück.")
    final, _ = check(given, first, repaired, [2], edited(compared("2.1"), key_points=False, plain=["2.2"]))
    assert any("section 2: Der Chef trat zurück." in gap for gap in final["gaps"])


@pytest.mark.parametrize("name", ["Zeile 2.1", "2.1.", "(2.1)", "2.1-2.2"])
def test_a_problem_is_found_however_the_checker_writes_the_line(given, name):
    first, _ = edit(given, written(given, "Es kostet 5.300 Euro.", "Aha"), edited(WRONG | {"line": name}))
    assert first["marks"][0]["line"] == "2.1"


def test_a_problem_in_a_line_that_does_not_exist_is_named(given):
    first, _ = edit(given, written(given, "Hallo", "Aha"), edited(compared("2.1"), WRONG | {"line": "9.9"}))
    assert "the check named problems in lines that do not exist: 9.9" in final_edit.finish(first, given)["gaps"]


def test_a_line_in_two_lists_counts_for_the_stricter_one(given):
    draft = written(given, "Im Jahr 2025 waren es 40 Grad.", "Aha")
    answer = edited(compared("1.1"), compared("3.1"), background=["2.1"], plain=["2.1", "2.2"])
    first, _ = edit(given, draft, answer)
    assert [mark["line"] for mark in first["marks"]] == ["2.1"]


@pytest.mark.parametrize("text", ["Das waren zwei Millionen Menschen.", "Das war im November.", "Etwa zehn Prozent."])
def test_figures_in_words_and_months_are_no_background(given, text):
    first, _ = edit(given, written(given, text, "Aha"), edited(compared("1.1"), compared("3.1"), background=["2.1"]))
    assert [mark["line"] for mark in first["marks"]] == ["2.1"]


def test_a_figure_from_the_claims_may_be_explained_as_background(given):
    figure = final_edit._figures(given["claims"][0]["text"])[0]
    draft = written(given, f"Das heißt {figure}, nicht mehr.", "Aha")
    first, _ = edit(given, draft, edited(compared("1.1"), compared("3.1"), background=["2.1"]))
    assert first["marks"] == []


def test_a_line_nobody_sorted_is_named_even_if_it_was_joined_with_another_after_a_cut(given):
    draft = written(given, "Erste Zeile.", "Es kostet 5.300 Euro.", "Dritte Zeile mit 1999.")
    answer = edited(compared("1.1"), compared("3.1"), WRONG | {"line": "2.2"}, plain=["k2", "1.2", "3.3"])
    first, _ = edit(given, draft, answer)
    final = final_edit.finish(first, given)
    assert texts(final) == ["Erste Zeile. Dritte Zeile mit 1999."]
    assert any("Dritte Zeile mit 1999." in gap for gap in final["gaps"])


def test_after_a_cut_only_a_dialogue_joins_two_lines_of_the_same_host():
    lines = [{"speaker": "a", "text": "Eins."}, {"speaker": "b", "text": "Falsch."}, {"speaker": "a", "text": "Zwei."}]
    left = {(2, "Falsch."): "Grund"}
    assert final_edit._cut(lines, 2, left, dialogue=True) == [{"speaker": "a", "text": "Eins. Zwei."}]
    assert final_edit._cut(lines, 2, left, dialogue=False) == [lines[0], lines[2]]
    assert final_edit._cut(lines, 1, left, dialogue=True) == lines  # nothing cut, nothing joined
