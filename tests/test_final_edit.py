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


def texts(result, number=2):
    return [line["text"] for line in result["sections"][number - 1]["lines"]]


def test_the_editor_sees_script_and_material(given):
    _, prompt = edit(given, written(given, "Hallo", "Ja"), edited())
    for part in ("[2.1] a: Hallo", "[2.2] b: Ja", "Die Anlage kostet 3.500 Euro.", "own knowledge, not sure"):
        assert part in prompt
    assert "<compare_facts_in_sections>1, 2, 3</compare_facts_in_sections>" in prompt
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
    first, _ = edit(given, written(given, "Erfunden", "Aha"), edited(fact))
    assert texts(first["script"]) == ["Erfunden", "Aha"]
    assert final_edit.to_check(first, []) == [2]

    final, _ = check(given, first, first["script"], [2], edited(fact))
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
    assert first["quality"]["variety"]["status"] == "met"
    assert final_edit.weaknesses(first) == []


def test_a_criterion_that_was_not_judged_is_named(given):
    answer = edited()
    answer["criteria"] = answer["criteria"][1:]
    first, _ = edit(given, written(given), answer)
    [gap] = final_edit.finish(first, given)["gaps"]
    assert "open question" in gap and "did not name a passage" in gap


def test_after_a_revision_everything_it_may_have_broken_is_judged_again(given):
    draft = written(given, "Der Beweis", "Ja")
    answer = edited(missing=["examples"])
    for entry in answer["criteria"]:
        entry["quote"] = "Der Beweis" if entry["name"] == "audience" else "xxx"
    first, _ = edit(given, draft, answer)
    revised = written(given, "Ganz anders", "Ja")
    final, prompt = check(given, first, revised, [2], edited(compared("2.1"), compared("1.1", "unsupported", ())))
    judged = prompt.partition("<judge_criteria>")[2].partition("</judge_criteria>")[0]
    assert judged == "examples, no_filler, variety, audience"
    assert final["quality"]["examples"]["status"] == "met"
    assert texts(final, 1) == texts(draft, 1)  # only the changed sections can be corrected
    assert [fact["section"] for fact in final["facts"]] == [1, 3, 2]


def test_a_correction_alone_does_not_have_the_quality_judged_again(given):
    first, _ = edit(given, written(given), edited(corrections=[corrected("2.1", "Neu")]))
    _, prompt = check(given, first, first["script"], [2], edited(compared("2.2")))
    assert "<judge_criteria>none</judge_criteria>" in prompt
