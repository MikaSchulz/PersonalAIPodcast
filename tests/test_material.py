import json

import pytest
from fakes import TODAY, FakeClaude, checked, dossier, order, question

from podcast import material


def filled(sources=3, **fields):
    """A dossier with one claim from each source."""
    result = dossier(**fields)
    for number in range(1, sources + 1):
        name = f"s{number}"
        result["sources"].append({"id": name, "url": f"https://{name}.org", "publisher": "P", "from": "search"})
        material.add_claim(result["claims"], f"Aussage {number}", "t", "development", origin="source", source=name)
    return result


def check(claude, given=None, no_search=""):
    return material.check(order(), given or filled(), claude, "checker", TODAY, no_search)


def test_own_knowledge_is_marked_and_never_looks_like_a_source():
    claims = [{"text": f"Fakt {n}", "topic": "t", "sure": n == 0} for n in range(40)]
    result = material.know(order(), dossier(basis="knowledge"), FakeClaude(knowledge={"claims": claims}), "knower")
    assert len(result["claims"]) == material.MAX_KNOWN and result["sources"] == []
    assert result["claims"][1] == {
        "id": "c2", "text": "Fakt 1", "topic": "t", "type": "basic", "origin": "model", "sure": False,
        "published": None, "source": None, "link": None,
    }  # fmt: skip


def test_the_check_sees_where_each_claim_comes_from():
    given = filled()
    material.add_claim(given["claims"], "Gewusst", "t", "basic", origin="model", sure=False)
    claude = FakeClaude(check=checked())
    check(claude, given)
    prompt = claude.calls[0][3]
    assert "[c1] (source s1, P, no date) Aussage 1" in prompt
    assert "[c4] (own knowledge, not sure) Gewusst" in prompt
    assert "Lohnt sich das?" in prompt


def test_too_few_sources_stop_the_run_with_reasons():
    claude = FakeClaude(check=checked())
    with pytest.raises(material.TooFewSources, match="(?s)not enough material.*Sources read: 2"):
        check(claude, filled(2))
    assert claude.calls == []


def test_timeless_topics_need_no_sources_but_claims():
    given = dossier(basis="knowledge")
    with pytest.raises(material.TooFewSources):
        check(FakeClaude(check=checked()), given)
    material.add_claim(given["claims"], "Gewusst", "t", "basic", origin="model", sure=True)
    check(FakeClaude(check=checked()), given)


def test_contradictions_need_known_claims_from_different_origins():
    given = filled()
    given["claims"][1]["source"] = "s1"
    material.add_claim(given["claims"], "Gewusst", "t", "basic", origin="model", sure=True)
    entries = [["c1", "c3"], ["c1", "c2"], ["c1", "c99"], ["c1", "c1"], ["c1", "c4"]]
    reply = checked(contradictions=[{"claims": ids, "note": "n"} for ids in entries], irrelevant=["c2", "c99"])
    result = check(FakeClaude(check=reply), given)["dossier"]
    assert [entry["claims"] for entry in result["contradictions"]] == [["c1", "c3"], ["c1", "c4"]]
    assert result["irrelevant"] == ["c2"]


def test_answers_say_what_they_are_based_on():
    questions = [
        question("material", "Steht da", ["c1"]),
        question("model", "Weiß ich"),
        question("material", "Ohne Beleg", ["c99"]),
        question("open", "Geraten"),
        question("model", " "),
    ]
    result = check(FakeClaude(check=checked(questions=questions)))["dossier"]
    assert [(q["based_on"], q["answer"], q["claims"]) for q in result["questions"]] == [
        ("material", "Steht da", ["c1"]),
        ("model", "Weiß ich", ["c4"]),
        ("model", "Ohne Beleg", ["c5"]),
        ("open", "", []),
        ("open", "", []),
    ]
    assert [(c["text"], c["origin"], c["sure"]) for c in result["claims"][3:]] == [
        ("Weiß ich", "model", False),
        ("Ohne Beleg", "model", False),
    ]
    json.dumps(result)


def test_open_questions_are_asked_again_and_replaced():
    first = check(
        FakeClaude(check=checked(questions=[question("open", text="Und jetzt?")]))
    )["dossier"]
    claude = FakeClaude(check=checked(questions=[question("material", "So", ["c1"], text="Anders", earlier="q1")]))
    second = check(claude, first)["dossier"]
    assert "- [q1] Und jetzt?" in claude.calls[0][3]
    assert [(entry["question"], entry["based_on"]) for entry in second["questions"]] == [("Und jetzt?", "material")]


def test_answered_questions_are_shown_so_that_they_are_not_asked_again():
    questions = [question("material", "So", ["c1"], text="Wie viel?"), question("open", text="Und jetzt?")]
    first = check(FakeClaude(check=checked(questions=questions)))["dossier"]
    again = [question("open", earlier="q1"), question("model", "Nein", earlier="q1")]
    claude = FakeClaude(check=checked(questions=again))
    second = check(claude, first)["dossier"]
    still_open, answered = claude.calls[0][3].split("<answered_questions>")
    assert "- [q1] Wie viel? So" in answered and "Und jetzt?" not in answered
    assert "- [q2] Und jetzt?" in still_open and "Wie viel?" not in still_open
    # The answer with a source is not lost, and nothing is noted for the other one.
    assert (second["questions"], second["claims"]) == (first["questions"], first["claims"])


def test_gaps_that_the_check_does_not_mention_are_kept():
    given = filled() | {"missing": ["critics", "prices"]}
    reply = checked(questions=[question("open", text="Eins?"), question("open", text="Zwei?")])
    first = check(FakeClaude(check=reply), given)["dossier"]
    reply = checked(covered=["[a2]"], questions=[question("material", "So", ["[c1]"], earlier="[q2]")])
    text = material.describe(check(FakeClaude(check=reply), first)["dossier"])
    assert "Still open: Eins?" in text and "Zwei?" not in text
    assert "No good page found for: critics" in text and "prices" not in text


def test_searches_are_limited_and_impossible_ones_are_explained():
    reply = checked("a", "b", "c", questions=[question("open", text="Was fehlt?")])
    assert len(check(FakeClaude(check=reply))["searches"]) == 2

    result = check(FakeClaude(check=reply), no_search="no money left")
    assert result["searches"] == []
    text = material.describe(result["dossier"])
    assert "Still open: Was fehlt?" in text and "No further search: no money left" in text

    assert check(FakeClaude(check=checked()), no_search="no money left")["dossier"]["stopped"] == ""


def test_the_points_follow_what_was_found():
    assert check(FakeClaude(check=checked(points=["Neu"])))["dossier"]["points"] == ["Neu"]
    assert check(FakeClaude(check=checked()))["dossier"]["points"] == ["Technik", "Kosten", "Kritik"]
