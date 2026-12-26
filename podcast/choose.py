"""From a wish to a way of telling. The AI describes the wish with a few properties, code picks the profile.

Most people write one line and expect a good episode at once. So nothing is asked: the nearest profile of the
library is taken and moved a little towards this listener. Because code decides, one can read why a profile
was chosen, and the choice can be tested without an AI. Design: docs/style-profile.md.
"""

from podcast import profiles, styles
from podcast.ai import AI
from podcast.prompting import TEXT, list_of, object_of, one_of, system_prompt

MATERIAL = ("events_of_day", "development", "timeless")
OCCASION = ("daily", "weekly", "once", "series")
PURPOSE = ("keep_up", "understand", "decide", "do", "entertained", "learn")
SHAPE = ("none", "story", "dispute", "lessons")
GRAVITY = ("light", "normal", "grave")
SCHEMA = object_of(
    topic=TEXT,
    area=one_of(*profiles.AREAS),
    material=one_of(*MATERIAL),
    occasion=one_of(*OCCASION),
    knowledge=one_of(*profiles.LEVELS),
    purpose=one_of(*PURPOSE),
    shape=one_of(*SHAPE),
    gravity=one_of(*GRAVITY),
    knowledge_said_in_wish={"type": "boolean"},
    style_wishes=list_of(TEXT),
    reason=TEXT,
)
MAX_WRITTEN = 2_000
MAX_WISH = 4_000  # characters. A wish may be long, and it is still one call

# How much it costs a profile not to fit a property. The shape someone asks for outweighs everything else.
MISFIT = {"shape": 7.0, "material": 3.0, "knowledge": 3.0, "purpose": 2.0, "occasion": 1.0}
PER_STEP_ON_A_SCALE = 0.2
TOO_CLOSE_TO_CALL = 1.0  # below this distance between the two best, the listener is given the choice
FROM_THE_LISTENER = ("set by user", "feedback")
PER_STEP_OF_LIGHTNESS_WHEN_GRAVE = 1.0
SMALL = 0.5  # the weight of education in general: half a step on two scales


def describe(wish: str, listener: dict, claude: AI, model: str) -> dict:
    """The properties of a wish. What the listener said themselves about an area outweighs the guess."""
    background = listener.get("background") or {}
    known = {area: entry["level"] for area, entry in (listener.get("knowledge") or {}).items() if entry.get("level")}
    topics = listener.get("topics") or {}
    liked = [path for path, topic in topics.items() if topic.get("interest")]
    said = [f"{path}: {topic['knowledge']}" for path, topic in topics.items() if topic.get("knowledge")]
    prompt = (
        f"<wish>{wish[:MAX_WISH]}</wish>\n"
        f"<listener>\n<knows_well>{', '.join(background.get('areas') or []) or 'not given'}</knows_well>\n"
        f"<work>{background.get('work') or 'not given'}</work>\n"
        f"<study>{background.get('study') or 'not given'}</study>\n"
        f"<about_themselves>{listener.get('about') or 'not given'}</about_themselves>\n"
        f"<interested_in>{', '.join(liked) or 'not given'}</interested_in>\n"
        f"<said_about_topics>{', '.join(said) or 'nothing'}</said_about_topics>\n"
        f"<said_about_areas>{', '.join(f'{area}: {level}' for area, level in known.items()) or 'nothing'}"
        f"</said_about_areas>\n"
        f"<notes>{'; '.join(profiles.notes_that_count(listener)) or 'none'}</notes>\n</listener>"
    )
    found = dict(claude.ask("style", model, system_prompt("style"), prompt, MAX_WRITTEN, schema=SCHEMA).data)
    said = (listener.get("knowledge") or {}).get(found["area"], {})
    if said.get("source") in FROM_THE_LISTENER and not found["knowledge_said_in_wish"]:
        found["knowledge"] = said["level"]  # the wish itself comes first, then what they said before, then a guess
    return found


def target(properties: dict, listener: dict | None = None) -> dict[str, float]:
    """Where on the scales an episode for these properties should lie. A first guess, kept readable."""
    values = dict.fromkeys(styles.SCALES, 3.0)
    by_knowledge = {
        "new": {"explanation": 4, "density": 2, "sentences": 2},
        "follows": {"explanation": 2},
        "works_in_it": {"explanation": 1, "density": 4, "sentences": 4},
    }
    by_material = {
        "events_of_day": {"conversation": 2, "pace": 4, "sentences": 2},
        "development": {"assessment": 4, "pace": 2},
        "timeless": {"conversation": 4, "pace": 2},
    }
    by_purpose = {
        "keep_up": {"assessment": 2, "density": 4},
        "understand": {"assessment": 3},
        "decide": {"assessment": 5, "conversation": 5},
        "entertained": {"lightness": 4, "distance": 4, "density": 2},
        "do": {"explanation": 3, "distance": 4, "pace": 3},
        "learn": {"explanation": 4, "distance": 4, "assessment": 1},
    }
    tables = (
        by_material[properties["material"]],
        by_purpose[properties["purpose"]],
        by_knowledge[properties["knowledge"]],  # last, so that what the listener knows wins
    )
    for table in tables:
        values.update({scale: float(value) for scale, value in table.items()})
    if properties["occasion"] == "daily":
        values["pace"] = max(values["pace"], 4.0)
    if ((listener or {}).get("background") or {}).get("study"):
        for scale in ("pace", "sentences"):  # a little faster and more abstract, and nothing assumed as known
            values[scale] = min(styles.HIGHEST, values[scale] + SMALL)
    if properties["gravity"] == "grave":
        values["lightness"] = 1.0  # tact is a rule, not a taste
    elif properties["gravity"] == "light":
        values["lightness"] = min(styles.HIGHEST, values["lightness"] + 1)
    return values


def distance(profile: dict, properties: dict, wanted: dict[str, float]) -> float:
    """How far a library profile is from a wish. 0 is a perfect fit."""
    misfit = sum(
        weight
        for key, weight in MISFIT.items()
        if key in profile["fits_when"] and properties[key] not in profile["fits_when"][key]
    )
    if profile["fits_when"].get("purpose") == ["do"] and properties["purpose"] != "do":
        misfit += MISFIT["shape"]  # steps to follow are a shape of their own: never for a wish that does not ask how
    if properties["gravity"] == "grave":  # a profile that is light by its nature is the wrong start
        misfit += PER_STEP_OF_LIGHTNESS_WHEN_GRAVE * (profile["values"]["lightness"] - styles.LOWEST)
    return misfit + PER_STEP_ON_A_SCALE * sum(abs(wanted[scale] - profile["values"][scale]) for scale in wanted)


def nearest(properties: dict, wanted: dict[str, float], count: int = 3) -> list[tuple[str, float]]:
    """The library profiles nearest to a wish, nearest first, each with its distance."""
    ranked = sorted((distance(styles.load(name), properties, wanted), name) for name in styles.library())
    return [(name, round(far, 2)) for far, name in ranked[:count]]


def adapted(profile: dict, wanted: dict[str, float], properties: dict) -> dict[str, float]:
    """The values of a profile, moved towards this listener where they differ by a step or more.

    Only how much is explained and how dense it is follow the listener, and only if the profile was not made
    for someone who knows as much as they do. The rest is what makes the profile.
    """
    values = {scale: float(value) for scale, value in profile["values"].items()}
    made_for_them = properties["knowledge"] in profile["fits_when"].get("knowledge", [])
    for scale in () if made_for_them else ("explanation", "density"):
        if abs(wanted[scale] - values[scale]) >= 1:
            values[scale] += 1 if wanted[scale] > values[scale] else -1
    if properties["gravity"] == "grave":
        values["lightness"] = 1.0
    return values


def choose(wish: str, listener: dict, claude: AI, model: str) -> dict:
    """The way of telling for a wish: the profile, why, what else was near, and whether to offer a choice."""
    properties = describe(wish, listener, claude, model)
    return decide(properties, listener)


def decide(properties: dict, listener: dict | None = None) -> dict:
    """The part of the choice that needs no AI."""
    if properties["purpose"] == "decide" and properties["shape"] == "none" and properties["knowledge"] != "works_in_it":
        # Someone who has to decide needs both sides, whether or not the wish names a dispute. Someone from
        # the field decides on the dense account instead.
        properties = properties | {"shape": "dispute"}
    wanted = target(properties, listener)
    (first, first_far), (second, second_far), *rest = nearest(properties, wanted)
    profile = styles.load(first)
    facts = [properties[key].replace("_", " ") for key in ("material", "occasion", "knowledge", "purpose")]
    if properties["shape"] != "none":
        facts.append(f"asked for as {properties['shape']}")
    return {
        "properties": properties,
        "profile": first,
        "title": profile["title"],
        "ready": profile["ready"],
        "why": f"{', '.join(facts)}: {profile['fits']}",
        "distance": first_far,
        "others": [second, *(name for name, _ in rest)],
        "offer_choice": second_far - first_far < TOO_CLOSE_TO_CALL,
        "values": adapted(profile, wanted, properties),
    }
