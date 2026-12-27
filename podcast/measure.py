"""Measures how a written piece will sound: its sentences, its numbers and how long one speaker talks.

It only counts. It asks no AI and changes no text. What counts as too long is the listener's own business and
comes from the private writing guide; without limits only the values are shown.
"""

import re
import statistics

LIMITS = (
    "words_per_minute", "average_words", "sentence_words", "turn_seconds", "least_spread", "lix",
    "numbers_per_100_words", "same_starts",
)  # fmt: skip
FEW = 5  # below this many sentences an average or a spread says nothing
SPEAKER = re.compile(r"^\s*([ab]):\s*")
# A full stop after one or two digits is an ordinal ("27. Dezember"), after a letter an abbreviation ("z. B.").
NO_END = re.compile(r"(?:\b\d{1,2}|\b\w|\b(?:Dr|Prof|Nr|St|Mio|Mrd|ca|bzw|usw|vgl|Abs|Art))\.$")
WORD = re.compile(r"\w[\w.,:/-]*")
NUMBER = re.compile(r"\d[\d.,:]*")


def problem(limits: object) -> str | None:
    """What is wrong with the limits of a guide, or nothing."""
    if not isinstance(limits, dict):
        return "limits must name values, for example sentence_words: 20"
    for name, value in limits.items():
        if name not in LIMITS:
            return f"there is no limit '{name}', only {', '.join(LIMITS)}"
        given = value if name == "average_words" and isinstance(value, list) else [value]
        if len(given) != (2 if name == "average_words" else 1) or not all(_positive(number) for number in given):
            return f"{name} must be " + ("two numbers, from and to" if name == "average_words" else "a positive number")
    return None


def _positive(value: object) -> bool:
    return isinstance(value, int | float) and not isinstance(value, bool) and value > 0


def sentences(text: str) -> list[str]:
    found, current = [], ""
    for part in re.split(r"(?<=[.!?…])(?=\s)|(?<=[.!?…][\"“”»«’'])(?=\s)", text):
        current += part
        if not NO_END.search(current):
            found.append(current.strip())
            current = ""
    return [sentence for sentence in [*found, current.strip()] if words(sentence)]


def words(text: str) -> int:
    return len(WORD.findall(text))


def lix(said: list[str]) -> float:
    """The readability index of Björnsson: words per sentence plus the percentage of words over six letters."""
    every = [word for sentence in said for word in WORD.findall(sentence)]
    return len(every) / len(said) + 100 * sum(len(word.strip(".,:/-")) > 6 for word in every) / len(every)


def same_starts(said: list[str]) -> list[str]:
    """The longest row of sentences that begin with the same word."""
    rows: list[list[str]] = []
    for sentence in said:
        if rows and _first(rows[-1][-1]) == _first(sentence):
            rows[-1].append(sentence)
        else:
            rows.append([sentence])
    return max(rows, key=len)


def _first(sentence: str) -> str:
    return WORD.findall(sentence)[0].casefold()


def most_alike(said: list[str]) -> list[str]:
    """The three sentences in a row that differ least in length."""
    rows = [said[at : at + 3] for at in range(len(said) - 2)]
    return min(rows, key=lambda row: max(map(words, row)) - min(map(words, row)))


def turns(text: str) -> list[tuple[str, str]]:
    """Who says what at a stretch. Lines of one speaker that follow each other are one stretch."""
    found: list[tuple[str, str]] = []
    for line in text.split("\n"):
        marked = SPEAKER.match(line)
        spoken = SPEAKER.sub("", line).strip()
        if not spoken:
            continue
        speaker = marked.group(1) if marked else (found[-1][0] if found else "a")
        if found and found[-1][0] == speaker:
            found[-1] = (speaker, f"{found[-1][1]}\n{spoken}")
        else:
            found.append((speaker, spoken))
    return found


def measure(text: str, limits: dict) -> dict:
    """The values of a text, and as `outliers` what is beyond the limits.

    Each outlier has a `reason` in German and, where single sentences cause it, those `sentences`.
    """
    stretches = turns(text)
    said = [sentence for _, spoken in stretches for line in spoken.split("\n") for sentence in sentences(line)]
    if not said:
        return {"sentences": 0, "outliers": []}
    lengths = [words(sentence) for sentence in said]
    speaker, stretch = max(stretches, key=lambda turn: words(turn[1]))
    values = {
        "sentences": len(said),
        "average_words": round(statistics.mean(lengths), 1),
        "spread": round(statistics.pstdev(lengths), 1),
        "longest_words": max(lengths),
        "lix": round(lix(said)),
        "numbers_per_100_words": round(100 * len(NUMBER.findall(" ".join(said))) / sum(lengths), 1),
        "same_starts": len(same_starts(said)),
        "turns": len(stretches),
        "longest_turn_words": words(stretch),
    }
    if "words_per_minute" in limits:
        values["longest_turn_seconds"] = round(words(stretch) * 60 / limits["words_per_minute"])
    return values | {"outliers": _outliers(values, said, speaker, limits)}


def _outliers(values: dict, said: list[str], speaker: str, limits: dict) -> list[dict]:
    found: list[dict] = []

    def name(reason: str, sentences: list[str] | None = None) -> None:
        found.append({"reason": reason, "sentences": sentences or []})

    def over(limit: str, value: str) -> bool:
        return limit in limits and value in values and values[value] > limits[limit]

    def number(value: str) -> str:
        return _number(values[value])

    for sentence in said:
        if words(sentence) > limits.get("sentence_words", float("inf")):
            name(f"Satz mit {words(sentence)} Wörtern (Grenze {_number(limits['sentence_words'])})", [sentence])
    if len(said) >= FEW:
        low, high = limits.get("average_words", (0, float("inf")))
        if not low <= values["average_words"] <= high:
            name(f"Im Schnitt {number('average_words')} Wörter pro Satz (üblich {_number(low)} bis {_number(high)})")
        if values["spread"] < limits.get("least_spread", 0):
            least = _number(limits["least_spread"])
            name(f"Sätze fast gleich lang: Streuung {number('spread')} (sonst ab {least})", most_alike(said))
        if over("lix", "lix"):
            # Often it is the subject that brings the long words, such as titles. No single sentence is to blame.
            name(f"Schwer verständlich: LIX {number('lix')} (Grenze {_number(limits['lix'])})")
    if over("numbers_per_100_words", "numbers_per_100_words"):
        most = _number(limits["numbers_per_100_words"])
        name(f"Viele Zahlen: {number('numbers_per_100_words')} je 100 Wörter (Grenze {most})")
    if over("same_starts", "same_starts"):
        name(f"{values['same_starts']} Sätze hintereinander beginnen mit demselben Wort", same_starts(said))
    if over("turn_seconds", "longest_turn_seconds"):
        most = _number(limits["turn_seconds"])
        name(f"Sprecher {speaker} redet etwa {values['longest_turn_seconds']} Sekunden am Stück (Grenze {most})")
    return found


def summary(measured: dict) -> str:
    """One line for the reader, for example under a piece."""
    if not measured["sentences"]:
        return "Nichts zu messen."
    line = (
        f"Im Schnitt {_number(measured['average_words'])} Wörter pro Satz, der längste hat "
        f"{measured['longest_words']}. Am Stück höchstens {measured['longest_turn_words']} Wörter"
    )
    seconds = measured.get("longest_turn_seconds")
    return line + (f", etwa {seconds} Sekunden." if seconds is not None else ".")


def _number(value: float) -> str:
    return f"{value:g}".replace(".", ",")
