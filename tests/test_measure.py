"""Counting words per sentence and how long one speaker talks. The texts are made up."""

import pytest

from podcast import measure


@pytest.mark.parametrize(
    ("text", "count"),
    [
        ("Am 27. Dezember ist zu. Am 6. und 7. Januar auch.", 2),
        ("Das gilt z. B. für Dr. Muster. Mehr nicht!", 2),
        ("Es begann im Jahr 2027. Dann war Schluss.", 2),
        ("Er sagte: „Das reicht.“ Dann ging er.", 2),
        ("Kommt sie? Ja.", 2),
        ("Ohne Punkt am Ende", 1),
        ("", 0),
    ],
)
def test_sentences_end_where_a_speaker_would_pause(text, count):
    assert len(measure.sentences(text)) == count


def test_words_are_counted_as_spoken_and_dashes_are_none():
    assert measure.words("Rund 3.500 Menschen – das sind 2,5 Prozent.") == 7


def test_lines_of_one_speaker_in_a_row_are_one_stretch():
    text = "a: Guten Abend.\n\na: Heute regnet es.\nb: Morgen auch.\nUnd dann?\na: Mal sehen."
    assert measure.turns(text) == [
        ("a", "Guten Abend.\nHeute regnet es."),
        ("b", "Morgen auch.\nUnd dann?"),
        ("a", "Mal sehen."),
    ]


def test_without_limits_only_values_are_reported():
    measured = measure.measure("a: Eins zwei drei. Eins zwei drei vier fünf.\nb: Ja.", {})
    assert measured == {
        "sentences": 3,
        "average_words": 3,
        "spread": 1.6,
        "longest_words": 5,
        "lix": 3,
        "numbers_per_100_words": 0.0,
        "same_starts": 2,
        "turns": 2,
        "longest_turn_words": 8,
        "outliers": [],
    }
    assert "Sekunden" not in measure.summary(measured)


def test_what_is_beyond_a_limit_is_named_with_the_sentence():
    limits = {"words_per_minute": 60, "sentence_words": 4, "turn_seconds": 7}
    measured = measure.measure("a: Eins zwei drei. Eins zwei drei vier fünf.\nb: Ja.", limits)
    assert measured["longest_turn_seconds"] == 8
    assert measured["outliers"] == [
        {"reason": "Satz mit 5 Wörtern (Grenze 4)", "sentences": ["Eins zwei drei vier fünf."]},
        {"reason": "Sprecher a redet etwa 8 Sekunden am Stück (Grenze 7)", "sentences": []},
    ]


def test_a_value_at_the_limit_is_fine():
    limits = {"words_per_minute": 60, "sentence_words": 5, "same_starts": 2, "turn_seconds": 8}
    assert measure.measure("a: Eins zwei drei. Eins zwei drei vier fünf.\nb: Ja.", limits)["outliers"] == []


def test_an_empty_text_is_measured_without_an_error():
    assert measure.summary(measure.measure("a:\n", {"sentence_words": 5})) == "Nichts zu messen."


SAME = "a: Die Bahn fährt 3 mal. Die Bahn steht 2 mal. Die Bahn fährt 9 mal. Wir warten hier 5 Minuten."


def test_monotony_numbers_and_long_words_are_named():
    text = SAME + " Verkehrsunternehmen entschuldigen Unannehmlichkeiten gegenüber Fahrgästen."
    limits = {"average_words": [8, 15], "least_spread": 2, "lix": 20, "numbers_per_100_words": 4, "same_starts": 2}
    outliers = measure.measure(text, limits)["outliers"]
    assert [outlier["reason"] for outlier in outliers] == [
        "Im Schnitt 5 Wörter pro Satz (üblich 8 bis 15)",
        "Sätze fast gleich lang: Streuung 0 (sonst ab 2)",
        "Schwer verständlich: LIX 29 (Grenze 20)",
        "Viele Zahlen: 16 je 100 Wörter (Grenze 4)",
        "3 Sätze hintereinander beginnen mit demselben Wort",
    ]
    same = ["Die Bahn fährt 3 mal.", "Die Bahn steht 2 mal.", "Die Bahn fährt 9 mal."]
    hardest = "Verkehrsunternehmen entschuldigen Unannehmlichkeiten gegenüber Fahrgästen."
    assert [outlier["sentences"] for outlier in outliers] == [[], same, [hardest], [], same]


def test_the_sentences_most_alike_in_length_are_found():
    said = ["Eins.", "Eins zwei drei vier fünf sechs.", "Eins zwei drei.", "Eins zwei drei vier.", "Eins zwei drei."]
    assert measure.most_alike(said) == said[2:]


def test_a_few_sentences_are_too_few_for_an_average():
    limits = {"average_words": [8, 15], "least_spread": 2, "lix": 1}
    assert measure.measure(SAME, limits)["outliers"] == []
