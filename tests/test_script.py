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
    return script.write(ORDER | wish, given or filled(), claude, "writer", TODAY, 1100)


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
        (scripted(12_000), "12,000 characters instead of 16,500"),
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


@pytest.mark.parametrize("characters, off", [(13_200, False), (13_194, True), (19_800, False), (19_806, True)])
def test_the_length_may_be_off_by_a_fifth(characters, off):
    assert script.length_is_off(write(scripted(characters))) == off


@pytest.mark.parametrize("broken", [{"key_points": []}, {"sections": []}, {"sections": [section(" ")]}])
def test_a_script_without_the_essentials_is_refused(broken):
    with pytest.raises(AnswerError):
        write(scripted(**broken))


def fit(written, *sections):
    claude = FakeClaude(fit_length={"sections": list(sections)})
    return script.fit_length(ORDER, filled(), written, claude, "writer", TODAY), claude.calls[0][3]


def test_only_the_changed_sections_are_replaced():
    written = write(scripted(9_000))
    longer = section("y" * 4_000, key_points=(1, 2), claims=("c2", "c99"))
    result, prompt = fit(written, {"number": 2} | longer, {"number": 9} | longer, {"number": 1} | section(""))
    assert "9,000 characters instead of 16,500" in prompt and "about 7,500 characters longer" in prompt
    assert '<section number="2" form="explanation" characters="3000" key_points="k1, k2" claims="c1">' in prompt
    assert "[3.2] (pause)" in prompt and "[1.1] a: xxx" in prompt
    assert [result["sections"][n] == written["sections"][n] for n in (0, 1, 2)] == [True, False, True]
    assert (result["characters"], result["gaps"]) == (14_000, [])
    assert [source["id"] for source in result["sources"]] == ["s1", "s2"]


def test_a_correction_that_makes_it_worse_is_dropped():
    written = write(scripted(9_000))
    assert fit(written, {"number": 2} | section("kurz"))[0] == written
    without_question = section("y" * 4_000, "closing")
    assert fit(written, {"number": 3} | without_question)[0] == written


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


SPLITS = [(5, "one story", 2), (15, "3 stories", 5), (60, "4 stories", 6)]


@pytest.mark.parametrize(("minutes", "stories", "briefs"), SPLITS)
def test_an_overview_has_a_few_stories_in_depth_and_short_news(minutes, stories, briefs):
    claude = FakeClaude(write=overview("briefs"))
    result = write(given=filled(kind="overview"), claude=claude, length_minutes=minutes)
    system = claude.calls[0][2]
    assert f"**Stories in depth:** {stories}," in system and f"about {briefs} other stories" in system
    assert "an overview without short news" not in result["gaps"]


def test_an_episode_on_one_topic_is_not_told_about_short_news():
    claude = FakeClaude(write=scripted())
    assert "an overview without short news" not in write(claude=claude)["gaps"]
    assert "Short news" not in claude.calls[0][2] and "{" not in claude.calls[0][2]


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


def test_a_revision_of_an_overview_gets_the_same_instructions():
    given = filled(kind="overview")
    first = write(overview("briefs"), given=given)
    claude = FakeClaude(revise={"sections": []})
    script.revise(ORDER, given, first, ["Fehlt"], claude, "writer", TODAY)
    assert "**Short news:**" in claude.calls[0][2]
