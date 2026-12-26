import pytest
from fakes import TODAY, FakeClaude, dossier, order, question, scripted, section

from podcast import material, script
from podcast.ai import AnswerError

ORDER = order(format="dialogue", tone="relaxed", language_style="everyday language")


def filled(**fields):
    """A dossier with two sources, one claim of the AI and one irrelevant claim."""
    result = dossier()
    for number in (1, 2):
        source = {"id": f"s{number}", "url": f"https://s{number}.org", "title": f"T{number}", "publisher": "P"}
        result["sources"].append(source | {"published": None})
        text = f"Aussage {number}"
        material.add_claim(result["claims"], text, "t", "development", origin="source", source=f"s{number}")
    material.add_claim(result["claims"], "Gewusst", "t", "basic", origin="model", sure=False)
    material.add_claim(result["claims"], "Nebensache", "t", "basic", origin="source", source="s2")
    return result | {"irrelevant": ["c4"]} | fields


def write(answer=None, given=None, claude=None, **wish):
    claude = claude or FakeClaude(write=answer or scripted())
    order = ORDER | wish
    target = round(order["length_minutes"] * 1100)
    return script.write(order, given or filled(), "<storyboard>Plan</storyboard>", claude, "writer", TODAY, target)


def test_the_writer_gets_the_material_with_its_origin():
    claude = FakeClaude(write=scripted())
    given = filled(
        questions=[
            {"id": "q1"} | question("material", "Darum.", ["c1"], "Warum das?"),
            {"id": "q2"} | question("open", text="Wie teuer?"),
        ],
        contradictions=[{"claims": ["c1", "c2"], "note": "Passt nicht"}],
        missing=["Kosten im Altbau"],
    )
    write(given=given, claude=claude)
    prompt = claude.calls[0][3]
    for part in (
        "[c1] (source s1, P, no date) Aussage 1", "[c3] (own knowledge, not sure) Gewusst", "- Warum das? Darum. (c1)",
        "c1, c2: Passt nicht", "- Wie teuer?\n- Kosten im Altbau", "<question>Lohnt sich das?</question>",
        "<storyboard>Plan</storyboard>",
    ):  # fmt: skip
        assert part in prompt
    assert "Nebensache" not in prompt


def test_a_claim_that_answers_a_question_is_never_left_out():
    claude = FakeClaude(write=scripted())
    write(given=filled(questions=[{"id": "q1"} | question("material", "Darum.", ["c4"])]), claude=claude)
    assert "[c4]" in claude.calls[0][3]


def test_the_writer_knows_the_listener_and_the_wanted_length():
    claude = FakeClaude(write=scripted())
    write(claude=claude, prior_knowledge="Beginner", about="Carpenter", interests=["cooking"], length_minutes=10)
    _, _, system, prompt, _ = claude.calls[0]
    for part in ("prior knowledge: Beginner", "about: Carpenter", "interests: cooking", "relaxed", "dialogue"):
        assert part in prompt
    assert "about 11,000 characters" in system and "Carpenter" not in system


def test_sections_record_key_points_and_claims_but_no_made_up_ones():
    sections = [section(key_points=(2, 9, 2, 0), claims=("[c2]", "c99", "c4")), *scripted()["sections"]]
    result = write(scripted(sections=sections))
    assert result["sections"][0]["key_points"] == ["k2"]
    assert result["sections"][0]["claims"] == ["c2"]
    assert result["key_points"][0] == {"id": "k1", "text": "Punkt 1", "claims": ["c1"]}


def test_only_the_used_sources_are_listed_and_own_knowledge_is_not_one():
    result = write(scripted(sections=[section(claims=("c1", "c3"))]))
    assert [source["id"] for source in result["sources"]] == ["s1"]
    assert result["own_knowledge"] == ["c3"]
    text = script.readable(result)
    assert "[T1](https://s1.org), ohne Datum" in text and "T2" not in text
    assert "Eigenes Wissen der KI, nicht durch eine Quelle belegt: c3" in text


def test_the_readable_script_shows_who_speaks_and_what_it_is_based_on():
    text = script.readable(write())
    assert "1. Punkt 1\n2. Punkt 2" in text
    assert "**A:** xxx" in text and "**B:** xxx" in text and "\n\n(Pause)\n\n" in text
    assert "_explanation: k1, k2, c1_" in text


def test_a_complete_script_has_no_gaps():
    assert write()["gaps"] == []


@pytest.mark.parametrize(
    "answer, gap",
    [
        (scripted(11_000), "10,998 characters instead of 16,500"),
        (scripted(21_000), "21,000 characters instead of 16,500"),
        (scripted(key_points=[{"text": "Nur einer", "claims": ["c1"]}]), "fewer than 2 key points"),
        (scripted(key_points=[{"text": "P", "claims": ["c1"]}] * 3), "no section covers key point k3"),
        (scripted(key_points=[{"text": "P", "claims": ["c99"]}] * 2), "key point k1 names no claim"),
        (scripted(sections=scripted()["sections"][:2]), "no closing question with a pause to think"),
        (scripted(sections=[section(form="closing")]), "no closing question with a pause to think"),
        (scripted(sections=[section(claims=())]), "section 1 names no claim"),
        (scripted(sections=[section(key_points=(), claims=["c99"])]), "section 1 names no claim"),
        (scripted(sections=[section(form="closing", claims=())]), "section 1 names no claim"),
        (scripted(sections=[section("x" * 16_500, speakers="a")]), "1 speaker(s) in a dialogue"),
    ],
)
def test_what_is_visibly_wrong_is_named(answer, gap):
    result = write(answer)
    assert gap in result["gaps"]
    assert gap in script.describe(result) and gap in script.readable(result)


@pytest.mark.parametrize("characters, off", [(11_550, False), (11_544, True), (18_150, False), (18_156, True)])
def test_a_script_may_end_early_but_not_run_long(characters, off):
    assert script.length_is_off(write(scripted(characters))) == off


@pytest.mark.parametrize("broken", [{"key_points": []}, {"sections": []}, {"sections": [section(" ")]}])
def test_a_script_without_the_essentials_is_refused(broken):
    with pytest.raises(AnswerError):
        write(scripted(**broken))


def repair(written, *sections, key_points=(), marked=("[2.1] unsupported: Zahl. Steht nirgends",)):
    claude = FakeClaude(revise={"key_points": list(key_points), "sections": list(sections)})
    result = script.repair(
        ORDER, filled(), "<storyboard>Plan</storyboard>", written, list(marked), claude, "writer", TODAY
    )
    return *result, claude.calls[0][3]


def test_only_the_repaired_sections_are_replaced():
    written = write(scripted(9_000))
    longer = section("y" * 5_250, key_points=(1, 2), claims=("c2", "c99"))
    result, changed, prompt = repair(
        written,
        {"number": 2} | longer,
        {"number": 9} | longer,
        {"number": 1} | section(""),
        marked=script.findings(written),
    )
    assert "9,000 characters instead of 16,500" in prompt and "at least 2,550 characters longer" in prompt
    assert '<section number="2" form="explanation" characters="3000" key_points="k1, k2" claims="c1">' in prompt
    assert "[3.2] (pause)" in prompt and "[1.1] a: xxx" in prompt
    assert [result["sections"][n] == written["sections"][n] for n in (0, 1, 2)] == [True, False, True]
    assert (result["characters"], result["gaps"], changed) == (16_500, [], [2])
    assert [source["id"] for source in result["sources"]] == ["s1", "s2"]


def test_the_writer_is_told_what_was_marked_and_to_mend_the_joins():
    prompt = repair(write())[2]
    assert "- [2.1] unsupported: Zahl. Steht nirgends" in prompt and "the conversation still joins" in prompt


def test_a_marked_key_point_can_be_reworded():
    new = [{"number": 2, "text": "Neu", "claims": ["c2", "c99"]}, {"number": 7, "text": "Zu viel", "claims": []}]
    result, changed, _ = repair(write(), key_points=new)
    assert result["key_points"][1] == {"id": "k2", "text": "Neu", "claims": ["c2"]} and changed == [0]


def test_a_repair_that_breaks_something_is_dropped():
    written = write()
    without_question = section("y" * 4_000, "closing")
    assert repair(written, {"number": 3} | without_question)[:2] == (written, [])


def test_a_script_as_it_should_be_gives_the_writer_nothing_to_repair():
    assert script.findings(write()) == []


def test_a_host_who_answers_themselves_is_named_but_not_after_the_pause():
    answer = scripted(
        sections=[*scripted()["sections"][:2], section("x" * 1_833, "closing", speakers="aab", pause=True)]
    )
    assert write(answer)["gaps"] == []
    answer["sections"][1]["lines"].append({"speaker": "b", "text": "Noch was"})
    assert write(answer)["gaps"] == ["section 2: the same host speaks twice in a row"]
    assert write(answer, format="monologue")["gaps"] == ["2 speaker(s) in a monologue"]


def test_sources_on_a_list_disappear_with_everything_that_rests_on_them():
    given = filled(
        questions=[{"id": "q1"} | question("material", "A", ["c1", "c2"]), {"id": "q2"} | question("open")],
        contradictions=[{"claims": ["c1", "c2"], "note": "n"}],
    )
    result = script.without_sources(given, lambda url: "s1" in url)
    assert [claim["id"] for claim in result["claims"]] == ["c2", "c3", "c4"]
    assert [source["id"] for source in result["sources"]] == ["s2"]
    assert (result["contradictions"], [entry["id"] for entry in result["questions"]]) == ([], ["q2"])


def overview(*forms):
    sections = scripted()["sections"]
    briefs = [section("Kurz", form, key_points=()) for form in forms]
    return scripted(sections=[*sections[:2], *briefs, sections[2]])


def test_an_overview_without_short_news_is_named():
    assert "an overview without short news" in write(scripted(), given=filled(kind="overview"))["gaps"]


def test_short_news_cover_no_key_point():
    answer = overview("briefs")
    answer["sections"][2]["key_points"] = [1]
    assert "section 3 is short news and covers a key point" in write(answer, given=filled(kind="overview"))["gaps"]


def test_short_news_do_not_stand_at_the_end_or_in_an_episode_on_one_topic():
    assert "short news right before the closing" in write(overview("briefs"))["gaps"]
    assert "short news in an episode on one topic" in write(overview("briefs", "story"))["gaps"]
    fine = write(overview("briefs", "story"), given=filled(kind="overview"))["gaps"]
    assert not [gap for gap in fine if "short news" in gap]


def test_a_script_from_before_short_news_is_not_blamed_for_lacking_them():
    old = write(scripted(), given=filled(kind="overview"))
    del old["kind"]
    assert "an overview without short news" not in script.with_sections(old, old["sections"], filled())["gaps"]


def test_the_editor_sees_which_sections_are_short_news():
    assert 'form="briefs"' in script.listing(write(overview("briefs", "story"), given=filled(kind="overview")))


ALL_HABITS = list(script.HABITS)


def test_a_program_counts_habits_of_speech_but_one_of_each_is_fine():
    texts = [
        "Genau. So war es.",
        "Stimmt, das auch.",
        "Also war alles ruhig.",
        "Also nichts Neues.",
        "Stell dir das mal vor.",
    ]
    lines = [
        {"speaker": "ab"[n % 2], "text": text} for n, text in enumerate(texts + ["Der Bericht kam am Montag."] * 15)
    ]
    tics = scripted()
    tics["sections"][1] = section(key_points=(1, 2)) | {"lines": lines}
    found = script.habits(write(tics), ALL_HABITS)
    assert len(found) == 2
    assert "start by agreeing" in found[0] and found[0].endswith(": 2.1, 2.2")
    assert "start with Also" in found[1] and found[1].endswith(": 2.3, 2.4")
    assert script.habits(write(tics), ALL_HABITS, {1, 3}) == []
    assert script.habits(write(tics), ["imagine"]) == []  # a style counts only its own habits
    assert script.habits(write(scripted()), ALL_HABITS) == []


def test_an_objection_that_starts_with_ja_is_no_agreement():
    agrees = script.HABITS["agreeing"][1]
    assert agrees("Ja. Das stimmt.") and not agrees("Ja, aber wer bezahlt das?")


def test_the_writer_knows_the_day_and_whether_the_episode_is_tied_to_it():
    assert f"is made for {TODAY:%A}, {TODAY}. It is about current events" in script.briefing(ORDER, filled(), TODAY)
    timeless = filled() | {"basis": "knowledge"}
    assert "It is not tied to a day" in script.briefing(ORDER, timeless, TODAY)


@pytest.mark.parametrize(
    ("text", "nested"),
    [
        ("Kurz. Der Träger, der 1964 gebaut wurde, hat sich, so der Bericht, gesenkt.", True),
        ("Der Träger, der 1964 gebaut wurde, hat sich gesenkt.", False),  # two commas
        ("Es kostet 3.500 Euro, sagt die Stadt. Mehr nicht.", False),
        ("Am 25. Dezember, so die Stadt, kamen 3.500 Menschen, mehr als je zuvor, auf den Platz.", True),
        ("Die Preise stiegen um 2,3 Prozent, die Löhne um 1,9 Prozent, und die Mieten um 4,1 Prozent.", False),
        ("Die Brücke, gebaut 1964, wurde 2010, so die Stadt, saniert.", True),  # commas after figures count
        ("Laut dem Amt, das am Dienstag, dem 22. Dezember, tagte, sind es 3 Tote.", True),
        ("Es war 2010. Danach kam, so heißt es, nichts.", False),
        ("Er kam, sah nach. Sie ging, blieb aber, wo sie war.", False),  # commas of two sentences
    ],
)
def test_a_sentence_with_three_commas_is_nested_and_decimal_commas_do_not_count(text, nested):
    assert script.HABITS["nested"][1](text) is nested
