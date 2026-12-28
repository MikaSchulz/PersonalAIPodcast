"""The fact sheet of a story: what is joined, and what the program does not leave to the AI."""

from fakes import FakeClaude

from podcast import facts, material


def claim(number, text, source, published="2026-12-24"):
    return {"id": number, "text": text, "origin": "source", "source": source, "published": published}


CLAIMS = [
    claim("c1", "Die Brücke ist seit 3 Tagen zu", "s1"),
    claim("c2", "Seit 3 Tagen ist die Brücke gesperrt", "s2"),
    claim("c3", "Die Sperrung dauert 5 Wochen", "s1"),
    claim("c4", "Die Sperrung dauert 8 Wochen", "s2"),
    {
        "id": "c5",
        "text": "Die Brücke ist alt",
        "origin": material.MODEL,
        "source": None,
        "published": None,
        "sure": True,
    },
    claim("c6", "Anderes Thema", "s1"),
]
DOSSIER = {
    "claims": CLAIMS,
    "sources": [{"id": "s1", "publisher": "Blatt"}, {"id": "s2", "publisher": "Funk"}],
    "contradictions": [
        {"claims": ["c3", "c4"], "note": "Dauer unklar"},
        {"claims": ["c1", "c6"], "note": "Gehört nur halb zu dieser Geschichte"},
    ],
}
STORY = {"title": "Brücke", "claims": ["c1", "c2", "c3", "c4", "c5"]}


def fact(text, *claims, origin=""):
    return {"text": text, "claims": list(claims), "origin": origin}


def made(**answer):
    empty = {"facts": [], "contradictions": [], "who": [], "missing": []}
    claude = FakeClaude(piece_facts=empty | answer)
    return facts.sheet(STORY, DOSSIER, claude, "m"), claude.prompts("piece_facts")[0]


def texts(sheet):
    return [one["text"] for one in sheet["facts"]]


def test_a_joined_fact_carries_all_its_sources_looked_up_by_the_program():
    sheet, _ = made(facts=[fact("Die Brücke ist seit 3 Tagen gesperrt", "c1", "[c2]", "c99", origin="der Stadt")])
    shown = facts.as_text(sheet, DOSSIER)
    assert shown.startswith(
        "Fakten:\n- Die Brücke ist seit 3 Tagen gesperrt (Blatt, 2026-12-24; Funk, 2026-12-24; alle nach der Stadt)\n"
    )
    assert "- Die Brücke ist alt (Allgemeinwissen)" in shown


def test_no_claim_of_the_story_gets_lost_or_counts_twice():
    sheet, _ = made(facts=[fact("Seit 3 Tagen zu", "c1", "c2"), fact("Alt", "c5", "c1")])
    assert sorted(number for one in sheet["facts"] for number in one["claims"]) == STORY["claims"]
    assert "Die Sperrung dauert 5 Wochen" in texts(sheet)


def test_a_fact_with_other_figures_than_its_claims_is_replaced_by_them():
    for wrong in ("Die Brücke ist seit 4 Tagen zu", "Die Brücke ist zu"):
        sheet, _ = made(facts=[fact(wrong, "c1", "c2")])
        assert wrong not in texts(sheet) and CLAIMS[0]["text"] in texts(sheet) and CLAIMS[1]["text"] in texts(sheet)


def test_claims_that_contradict_each_other_stay_apart_and_both_reach_the_plan():
    sheet, prompt = made(
        facts=[fact("Die Sperrung dauert 5 oder 8 Wochen", "c3", "c4")],
        contradictions=[{"claims": ["c3", "c4"], "note": "Die Dauer ist strittig."}],
    )
    assert "Die Sperrung dauert 5 oder 8 Wochen" not in texts(sheet)
    assert "- c3, c4: Dauer unklar" in prompt and "nur halb" not in prompt
    assert (
        "Widersprüche:\n- Die Dauer ist strittig. Die Sperrung dauert 5 Wochen (Blatt, 2026-12-24) / "
        "Die Sperrung dauert 8 Wochen (Funk, 2026-12-24)"
    ) in facts.as_text(sheet, DOSSIER)


def test_who_someone_is_counts_only_if_a_claim_says_so():
    who = [
        {"name": "Amt", "what": "die Bauaufsicht", "claims": ["c1"]},
        {"name": "XY", "what": "ein Verein", "claims": []},
    ]
    sheet, _ = made(who=who, missing=["Der Grund"] * 9)
    shown = facts.as_text(sheet, DOSSIER)
    assert "Wer und was:\n- Amt: die Bauaufsicht (Blatt, 2026-12-24)" in shown
    assert "ein Verein" not in shown and "Nicht im Material:\n- wer oder was XY ist\n- Der Grund" in shown
    assert len(sheet["missing"]) == facts.MAX_MISSING


def test_a_contradiction_the_research_found_reaches_the_plan_even_if_the_answer_forgets_it():
    sheet, _ = made(facts=[fact("5 oder 8 Wochen", "c3", "c4")])
    assert sheet["contradictions"] == [{"claims": ["c3", "c4"], "note": "Dauer unklar"}]
    assert "5 oder 8 Wochen" not in texts(sheet) and "Dauer unklar" in facts.as_text(sheet, DOSSIER)


def test_a_new_contradiction_keeps_claims_apart_too():
    sheet, _ = made(
        facts=[fact("Seit 3 Tagen zu", "c1", "c2")], contradictions=[{"claims": ["c1", "c2"], "note": "Neu"}]
    )
    assert "Seit 3 Tagen zu" not in texts(sheet) and len(sheet["contradictions"]) == 2


def test_an_empty_fact_does_not_swallow_its_claim():
    sheet, _ = made(facts=[fact(" ", "c5")])
    assert "Die Brücke ist alt" in texts(sheet)
