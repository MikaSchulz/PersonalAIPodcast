"""Puts words and speakers together to passages, and measures how an episode is spoken.

Everything here is plain calculation, so the same transcript always gives the same numbers.
"""

import re
from dataclasses import dataclass, replace
from math import sqrt
from statistics import mean, median

LONG_PAUSE = 2.0  # seconds without a word after which a new passage begins
MOSTLY = 0.75  # a sentence goes to one speaker as a whole if this share of its words is theirs
SAME_VOICE = 0.65  # measured on one real episode: the same voice 0.70 and more, different ones 0.58 and less
TOO_SHORT = 2.0  # seconds of speech below which a voice cannot be told apart reliably
MAIN_SHARE = 0.2  # a host has at least this share of the talk time
STATION_SHARE = 0.05  # a station voice has at most this one
THROUGHOUT = 0.5  # hosts and station voice are heard over at least this part of the episode
INTERJECTION = 4  # up to this many words, such as "Ja, genau.", do not interrupt the other speaker


@dataclass(frozen=True)
class Word:
    text: str
    start: float
    end: float


@dataclass(frozen=True)
class Turn:
    start: float
    end: float
    speaker: int


@dataclass(frozen=True)
class Passage:
    start: float
    end: float
    speaker: int | str  # a number as recognised, or a name given by the owner
    text: str


def passages(words: list[Word], turns: list[Turn]) -> list[Passage]:
    """What one speaker says in one go. Speakers are numbered in the order in which they begin."""
    speakers = [_speaker(word, turns) for word in words]
    for first, last in _sentences(words):
        # The recognised change of speaker is a little off at times, but rarely falls into a sentence.
        inside = speakers[first:last]
        most = max(dict.fromkeys(inside), key=inside.count)
        if inside.count(most) >= MOSTLY * len(inside):
            speakers[first:last] = [most] * len(inside)
    numbers = {speaker: number for number, speaker in enumerate(dict.fromkeys(speakers), 1)}
    groups: list[list[int]] = []
    for index, word in enumerate(words):
        before = index - 1
        if groups and speakers[before] == speakers[index] and word.start - words[before].end < LONG_PAUSE:
            groups[-1].append(index)
        else:
            groups.append([index])
    return [
        Passage(
            round(words[group[0]].start, 2),
            round(words[group[-1]].end, 2),
            numbers[speakers[group[0]]],
            " ".join(words[index].text for index in group),
        )
        for group in groups
    ]


def label(speaker: int | str) -> str:
    return speaker if isinstance(speaker, str) else f"Speaker {speaker}"


def rename(spoken: list[Passage], names: dict[int, str | int]) -> list[Passage]:
    """Gives speakers their names. Two with the same name become one, and so does "5: 1" with speaker 1."""

    def name(speaker: int | str) -> str:
        seen = set()
        while isinstance(names.get(speaker), int) and speaker not in seen:
            seen.add(speaker)
            speaker = names[speaker]
        found = names.get(speaker)
        return found.strip() if isinstance(found, str) and found.strip() else label(speaker)

    merged: list[Passage] = []
    for passage in spoken:
        passage = replace(passage, speaker=name(passage.speaker))
        before = merged[-1] if merged else None
        if before and before.speaker == passage.speaker and passage.start - before.end < LONG_PAUSE:
            merged[-1] = replace(before, end=passage.end, text=f"{before.text} {passage.text}")
        else:
            merged.append(passage)
    return merged


def join_voices(voices: dict[int, list[float]]) -> dict[int, int]:
    """Which speakers are one voice, as the lowest number of each group.

    A voice is the sum of what the voice model returns for its passages, each weighted by its length.
    The two most similar ones are joined first, and what they have in common is compared again.
    """
    groups = {number: ([number], list(vector)) for number, vector in voices.items()}
    while len(groups) > 1:
        pairs = [(first, second) for first in groups for second in groups if first < second]
        first, second = max(pairs, key=lambda pair: _similarity(groups[pair[0]][1], groups[pair[1]][1]))
        if _similarity(groups[first][1], groups[second][1]) < SAME_VOICE:
            break
        numbers, vector = groups.pop(second)
        groups[first] = (groups[first][0] + numbers, [a + b for a, b in zip(groups[first][1], vector)])
    return {number: group for group, (numbers, _) in groups.items() for number in numbers}


def _similarity(first: list[float], second: list[float]) -> float:
    lengths = sqrt(sum(a * a for a in first) * sum(b * b for b in second))
    return sum(a * b for a, b in zip(first, second)) / lengths if lengths else 0.0


def guess_names(spoken: list[Passage], groups: dict[int, int]) -> dict[int, str]:
    """Names for speakers by how long and where they are heard, not by what they say.

    Hosts talk a lot and throughout, a station voice little but throughout. Everybody else is a guest,
    which can also be a clip. A voice heard only for a moment stays unclear instead of becoming a guest.
    """
    if not spoken:
        return {}
    start, end = spoken[0].start, spoken[-1].end
    talk = sum(passage.end - passage.start for passage in spoken)
    names, used = {}, {"Host": 0, "Station voice": 0, "Guest": 0}
    for group in dict.fromkeys(groups.get(passage.speaker, passage.speaker) for passage in spoken):
        own = [passage for passage in spoken if groups.get(passage.speaker, passage.speaker) == group]
        seconds = sum(passage.end - passage.start for passage in own)
        share = seconds / talk if talk else 1
        throughout = own[-1].end - own[0].start >= THROUGHOUT * (end - start)
        if share >= MAIN_SHARE and throughout:
            role = "Host"
        elif share <= STATION_SHARE and throughout and len(own) > 1:
            role = "Station voice"
        elif seconds < TOO_SHORT:
            names |= {passage.speaker: "Unclear" for passage in own}
            continue
        else:
            role = "Guest"
        number = used[role]
        used[role] += 1
        if role == "Host":
            name = f"Host {chr(ord('A') + number)}"  # at most five can have a fifth of the talk time
        else:
            name = role if role == "Station voice" and not number else f"{role} {number + 1}"
        names |= {passage.speaker: name for passage in own}
    return names


def _speaker(word: Word, turns: list[Turn]) -> int:
    if not turns:
        return 0

    def distance(turn: Turn) -> tuple[float, float]:
        overlap = min(word.end, turn.end) - max(word.start, turn.start)
        return -overlap, turn.start  # without overlap this is the gap between the two

    return min(turns, key=distance).speaker


def _sentences(words: list[Word]) -> list[tuple[int, int]]:
    """First and last position of each sentence, the last one excluded."""
    borders = [0]
    for index, word in enumerate(words[:-1]):
        if _ends_sentence(word.text, words[index + 1].text):
            borders.append(index + 1)
    return list(zip(borders, [*borders[1:], len(words)])) if words else []


def _ends_sentence(word: str, following: str) -> bool:
    if not re.search(r"[.!?…][\"'“”»«)]*$", word):
        return False
    if re.fullmatch(r"\W*(\d+|\w|z\.B|u\.a|d\.h|Dr|Prof|St|Nr|ca|bzw|usw)\.", word):  # "23. Dezember", "Dr. Meier"
        return False
    return not following[:1].islower()


def measure(spoken: list[Passage], seconds: float) -> dict:
    """How the episode is spoken, in numbers. Talk times are in seconds."""
    every_turn = _merge(spoken)
    turns = _without_interjections(every_turn)
    talk = sum(passage.end - passage.start for passage in spoken)
    words = [word for passage in spoken for word in passage.text.split()]
    sentences = [length for turn in every_turn for length in _sentence_lengths(turn["words"])]
    speakers = {}
    for speaker in dict.fromkeys(passage.speaker for passage in spoken):
        own = [passage for passage in spoken if passage.speaker == speaker]
        own_talk = sum(passage.end - passage.start for passage in own)
        own_turns = [turn for turn in turns if turn["speaker"] == speaker]
        speakers[label(speaker)] = {
            "first_at": own[0].start,
            "share_of_talk": round(own_talk / talk, 3) if talk else 0,
            "words": sum(len(passage.text.split()) for passage in own),
            "seconds_per_turn": _spread([turn["end"] - turn["start"] for turn in own_turns]),
            "words_per_turn": _spread([len(turn["words"]) for turn in own_turns]),
        }
    changes = list(zip(turns, turns[1:]))
    return {
        "length_seconds": round(seconds, 1),
        "first_word_at": spoken[0].start if spoken else None,
        "words": len(words),
        "words_per_minute": round(len(words) / talk * 60) if talk else 0,
        "speakers": speakers,
        "handovers": len(changes),
        "interjections": _count_interjections(every_turn),
        "seconds_per_turn": _spread([turn["end"] - turn["start"] for turn in turns]),
        "words_per_turn": _spread([len(turn["words"]) for turn in turns]),
        "pause_at_handover": _spread([max(0.0, after["start"] - before["end"]) for before, after in changes]),
        "words_per_sentence": _spread(sentences),
    }


def _is_interjection(turns: list[dict], index: int) -> bool:
    """A few words from someone else while one speaker goes on before and after."""
    if not 0 < index < len(turns) - 1 or len(turns[index]["words"]) > INTERJECTION:
        return False
    return turns[index - 1]["speaker"] == turns[index + 1]["speaker"]


def _count_interjections(turns: list[dict]) -> int:
    return sum(_is_interjection(turns, index) for index in range(len(turns)))


def _without_interjections(turns: list[dict]) -> list[dict]:
    kept: list[dict] = []
    for index, turn in enumerate(turns):
        if _is_interjection(turns, index):
            continue
        if kept and kept[-1]["speaker"] == turn["speaker"]:
            kept[-1] = kept[-1] | {"end": turn["end"], "words": kept[-1]["words"] + turn["words"]}
        else:
            kept.append(turn)
    return kept


def _merge(spoken: list[Passage]) -> list[dict]:
    """Passages of the same speaker in a row are one turn, even with a pause in between."""
    turns = []
    for passage in spoken:
        if turns and turns[-1]["speaker"] == passage.speaker:
            turns[-1]["end"] = passage.end
            turns[-1]["words"] += passage.text.split()
        else:
            turns.append(
                {
                    "speaker": passage.speaker,
                    "start": passage.start,
                    "end": passage.end,
                    "words": passage.text.split(),
                }
            )
    return turns


def _sentence_lengths(words: list[str]) -> list[int]:
    return [last - first for first, last in _sentences([Word(word, 0, 0) for word in words])]


def _spread(values: list[float]) -> dict | None:
    if not values:
        return None
    return {
        "typical": round(median(values), 1),
        "average": round(mean(values), 1),
        "shortest": round(min(values), 1),
        "longest": round(max(values), 1),
    }


def clock(seconds: float) -> str:
    return f"{int(seconds) // 60:02}:{int(seconds) % 60:02}"


def readable(title: str, spoken: list[Passage]) -> str:
    lines = [f"# {title}", ""]
    for passage in spoken:
        lines += [f"**{clock(passage.start)} {label(passage.speaker)}:** {passage.text}", ""]
    return "\n".join(lines)
