import pytest
from fakes import TODAY, FakeClaude, compared, corrected, dossier, edited, order, scripted, section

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
    return script.write(ORDER, given, FakeClaude(write=answer), "writer", TODAY, 1100)


def edit(given, draft, answer):
    claude = FakeClaude(final_edit=answer)
    return final_edit.edit(ORDER, given, draft, claude, "editor", TODAY), claude.calls[0][3]


def check(given, first, revised, sections, answer):
    claude = FakeClaude(check_changes=answer)
    result = final_edit.check_changes(ORDER, given, first, revised, sections, claude, "editor", TODAY)
    return result, claude.calls[0][3]


def with_wrong_key_point(given):
    draft = written(given)
    draft["key_points"][0]["text"] = "Die Anlage kostet 5.300 Euro."
    return draft


def texts(result, number=2):
    return [line["text"] for line in result["sections"][number - 1]["lines"]]


def test_the_editor_sees_script_and_material(given):
    _, prompt = edit(given, written(given, "Hallo", "Ja"), edited())
    for part in ("[2.1] a: Hallo", "[2.2] b: Ja", "Die Anlage kostet 3.500 Euro.", "own knowledge, not sure"):
        assert part in prompt
    assert "<compare_facts_in_sections>key points, 1, 2, 3</compare_facts_in_sections>" in prompt
    assert all(name in prompt for name in final_edit.CRITERIA)


def test_figures_that_no_claim_contains_are_pointed_out(given):
    _, prompt = edit(given, written(given, "Es kostet 3500 Euro, nicht 5.300 Euro.", "Und 12,5 Prozent."), edited())
    figures = prompt.partition("<figures_not_in_the_claims>")[2]
    assert "[2.1] 5300" in figures and "[2.2] 12,5" in figures and "3500" not in figures


def test_a_wrong_statement_is_corrected_with_a_reason(given):
    draft = written(given, "Es kostet 5.300 Euro.", "Aha.")
    facts = [compared("2.1", "contradicts", ["c1"], "kostet 5.300")]
    first, _ = edit(given, draft, edited(*facts, corrections=[corrected("[2.1]", "Es kostet 3.500 Euro.", "Laut c1")]))
    assert texts(first["script"]) == ["Es kostet 3.500 Euro.", "Aha."]
    assert first["corrections"] == [
        {"section": 2, "before": "Es kostet 5.300 Euro.", "after": "Es kostet 3.500 Euro.", "reason": "Laut c1"}
    ]
    assert final_edit.to_check(first, []) == [2]


def test_corrections_outside_the_checked_lines_change_nothing(given):
    draft = written(given, "Eins", "Zwei")
    corrections = [corrected("9.1", "x"), corrected("3.2", "text in the pause"), corrected("2.1", "Eins")]
    first, _ = edit(given, draft, edited(corrections=corrections))
    assert (first["script"]["sections"], first["corrections"]) == (draft["sections"], [])


@pytest.mark.parametrize("fact", [compared("2.1", "unsupported", ()), compared("2.1", "supported", ["c99"])])
def test_an_unsupported_statement_without_correction_is_cut_in_the_end(given, fact):
    unchanged = [corrected("2.1", "Erfunden", "")] if fact["verdict"] != "supported" else []
    first, _ = edit(given, written(given, "Erfunden", "Aha"), edited(fact, corrections=unchanged))
    assert texts(first["script"]) == ["Erfunden", "Aha"]
    assert final_edit.to_check(first, []) == [2]

    final, _ = check(given, first, first["script"], [2], edited(fact, corrections=unchanged))
    assert texts(final) == ["Aha"]
    assert final["corrections"] == [{"section": 2, "before": "Erfunden", "after": "", "reason": "nicht belegt"}]

    without_second_check = final_edit.finish(first, given, unchecked=True)
    assert texts(without_second_check) == ["Aha"]
    assert "the corrections were not checked again" in without_second_check["gaps"]


def test_claims_that_back_a_statement_are_added_to_the_section(given):
    first, _ = edit(given, written(given), edited(compared("2.1", claims=["c2"])))
    assert first["script"]["sections"][1]["claims"] == ["c1", "c2"]
    assert first["script"]["own_knowledge"] == ["c2"]


def test_a_section_whose_facts_were_not_compared_is_named(given):
    first, _ = edit(given, written(given), edited(compared("1.1"), compared("3.1")))
    assert final_edit.finish(first, given)["gaps"] == ["section 2: the check did not compare any fact"]


def test_a_section_without_text_left_is_named(given):
    first, _ = edit(given, written(given, "Weg"), edited(corrections=[corrected("2.1", "")]))
    assert "section 2 has no text left" in final_edit.finish(first, given)["gaps"]


def test_every_missing_criterion_reaches_the_writer(given):
    first, _ = edit(given, written(given), edited(missing=["examples", "no_filler"]))
    assert final_edit.weaknesses(first) == [
        "a concrete example for every key point: Fehlt",
        "no repetition and nothing that could be cut: Fehlt",
    ]


@pytest.mark.parametrize(
    "quote, status",
    [("ein „kleiner“ Satz", "met"), ("Hier … Satz", "met"), ("steht nirgends", "unproven"), ("", "unproven")],
)
def test_a_quote_must_be_in_the_script(given, quote, status):
    first, _ = edit(given, written(given, "Hier steht ein kleiner Satz.", "Ja"), edited(quote=quote))
    assert first["quality"]["open_question"]["status"] == status
    assert final_edit.weaknesses(first) == []


def test_a_criterion_that_was_not_judged_is_named(given):
    answer = edited()
    answer["criteria"] = answer["criteria"][1:]
    first, _ = edit(given, written(given), answer)
    [gap] = final_edit.finish(first, given)["gaps"]
    assert "open question" in gap and "not proven" in gap


def test_after_a_revision_everything_it_may_have_broken_is_judged_again(given):
    draft = written(given, "Der Beweis", "Ja")
    answer = edited(missing=["examples"])
    for entry in answer["criteria"]:
        entry["quote"] = "Der Beweis" if entry["name"] == "audience" else "xxx"
    first, _ = edit(given, draft, answer)
    revised = written(given, "Ganz anders", "Ja")
    final, prompt = check(given, first, revised, [2], edited(compared("2.1"), compared("1.1", "unsupported", ())))
    judged = prompt.partition("<judge_criteria>")[2].partition("</judge_criteria>")[0]
    assert judged == "examples, no_filler, variety, audience, by_ear, tact"
    assert final["quality"]["examples"]["status"] == "met"
    assert texts(final, 1) == texts(draft, 1)  # only the changed sections can be corrected
    assert [fact["section"] for fact in final["facts"]] == [0, 1, 3, 2]


def test_a_correction_alone_does_not_have_the_quality_judged_again(given):
    first, _ = edit(given, written(given), edited(corrections=[corrected("2.1", "Neu")]))
    _, prompt = check(given, first, first["script"], [2], edited(compared("2.2")))
    assert "<judge_criteria>none</judge_criteria>" in prompt


def test_a_wrong_key_point_is_corrected_like_a_line(given):
    facts = [compared("k1", "contradicts", ["c1"]), *(compared(f"{n}.1") for n in (1, 2, 3))]
    answer = edited(*facts, corrections=[corrected("k1", "Die Anlage kostet 3.500 Euro.")], key_points=False)
    first, prompt = edit(given, with_wrong_key_point(given), answer)
    assert "[k1] 5300" in prompt
    assert final_edit.to_check(first, []) == [final_edit.KEY_POINTS]
    final, prompt = check(given, first, first["script"], [final_edit.KEY_POINTS], edited(compared("k1")))
    assert "sections>key points</" in prompt and "<last_check>yes</last_check>" in prompt
    assert final["key_points"][0]["text"] == "Die Anlage kostet 3.500 Euro."
    assert "- Kernpunkte: „Die Anlage kostet 5.300 Euro.“" in script.readable(final)


def test_a_key_point_that_stays_unsupported_is_dropped(given):
    fact = compared("k1", "unsupported", ())
    first, _ = edit(given, with_wrong_key_point(given), edited(fact, key_points=False))
    checked, _ = check(given, first, first["script"], [final_edit.KEY_POINTS], edited(fact, key_points=False))
    for final in (checked, final_edit.finish(first, given, unchecked=True)):
        assert [point["id"] for point in final["key_points"]] == ["k2"]
        assert all("k1" not in part["key_points"] for part in final["sections"])
        assert "fewer than 2 key points" in final["gaps"]


def test_key_points_that_were_not_compared_are_named(given):
    first, _ = edit(given, written(given), edited(key_points=False))
    assert final_edit.finish(first, given)["gaps"] == ["the check did not compare the key points"]


@pytest.mark.parametrize(
    "replacement, left",
    [("Es kostet 9.999 Euro.", []), ("Es kostet viel.", ["Es kostet viel."]), ("Viel kostet es.", [])],
)
def test_the_last_check_may_only_leave_words_out(given, replacement, left):
    fact = compared("2.1", "contradicts", ["c1"])
    line = "Es kostet viel, 5.300 Euro."
    first, _ = edit(given, written(given, line, "Aha"), edited(fact, corrections=[corrected("2.1", line)]))
    answer = edited(fact, corrections=[corrected("2.1", replacement)])
    final, _ = check(given, first, first["script"], [2], answer)
    assert texts(final) == [*left, "Aha"]


def test_a_criterion_whose_proof_was_cut_is_no_longer_met(given):
    fact = compared("2.1", "unsupported", ())
    first, _ = edit(given, written(given, "Der Beweis", "Aha"), edited(fact, quote="Der Beweis"))
    assert first["quality"]["examples"]["status"] == "met"
    final, _ = check(given, first, first["script"], [2], edited(fact))
    assert final["quality"]["examples"]["status"] == "unproven"
    assert "a concrete example for every key point: not proven by a passage in the final script" in final["gaps"]


def test_a_verdict_on_the_whole_script_needs_a_reason(given):
    first, _ = edit(given, written(given), edited(quote=""))
    assert first["quality"]["variety"]["status"] == "unproven"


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
    assert given_room == [25_000, 12_000]
