"""Decides the shape of an episode before anyone writes: angle, key points, order, one idea per section.

This is what an editorial team settles in its meeting. The writer follows it, so that choosing and
writing are two steps and each can be done well. Rules: docs/decisions/0029 and 0030.
"""

from datetime import date

from podcast import material, planning, script, styles
from podcast.ai import AI, AnswerError
from podcast.prompting import TEXT, bullets, list_of, object_of, one_of, system_prompt

MINUTES_PER_SECTION = 1.5
# An overview: a few stories in depth and short news in between
MINUTES_PER_DEEP_STORY, MAX_DEEP_STORIES = 5, 4
MINUTES_PER_BRIEF, MIN_BRIEFS, MAX_BRIEFS = 3, 2, 6
BRIEF_CHARACTERS = 350  # about 20 seconds
DELIVERIES = ("blocks", "conversation")

SCHEMA = object_of(
    listener=TEXT,
    explain=list_of(TEXT),
    angle=TEXT,
    views=TEXT,
    key_points=list_of(object_of(text=TEXT, claims=list_of(TEXT))),
    sections=list_of(
        object_of(
            title=TEXT,
            form=one_of(*script.FORMS),
            delivery=one_of(*DELIVERIES),
            idea=TEXT,
            scene=TEXT,
            key_points=list_of({"type": "integer"}),
            claims=list_of(TEXT),
            characters={"type": "integer"},
        )
    ),
    left_out=list_of(TEXT),
)


def draw(order: dict, dossier: dict, claude: AI, model: str, today: date, target: int) -> dict:
    """Returns the storyboard. `order` must include what the profile says about the listener."""
    minutes = order["length_minutes"]
    overview = ""
    if dossier["kind"] == planning.OVERVIEW:
        deep = max(1, min(MAX_DEEP_STORIES, round(minutes / MINUTES_PER_DEEP_STORY)))
        overview = system_prompt(
            "storyboard_overview",
            deep_stories="one story" if deep == 1 else f"{deep} stories",
            briefs=max(MIN_BRIEFS, min(MAX_BRIEFS, round(minutes / MINUTES_PER_BRIEF))),
            brief_characters=BRIEF_CHARACTERS,
        )
    system = system_prompt(
        "storyboard",
        characters=f"{target:,}",
        sections=max(4, round(minutes / MINUTES_PER_SECTION)),
        min_key_points=script.MIN_KEY_POINTS,
        max_key_points=script.MAX_KEY_POINTS,
        overview=overview,
        style=styles.of(order)["storyboard"],
    )
    answer = claude.ask(
        "storyboard", model, system, script.briefing(order, dossier, today), max_written(minutes), schema=SCHEMA
    ).data
    usable = {claim["id"] for claim in script.usable_claims(dossier)}
    points = [
        {"text": point["text"], "claims": material.known(point["claims"], usable)}
        for point in answer["key_points"][: script.MAX_KEY_POINTS]
    ]
    sections = [
        section
        | {
            "claims": material.known(section["claims"], usable),
            "key_points": [n for n in dict.fromkeys(section["key_points"]) if 1 <= n <= len(points)],
        }
        for section in answer["sections"]
        if section["characters"] > 0
    ]
    if not points or len(sections) < 2:
        raise AnswerError("The storyboard has no key points or fewer than two sections.")
    # The lengths are a share of the whole. Together they have to give the length that was ordered.
    planned = sum(section["characters"] for section in sections)
    scale = target / planned / 10
    sections = [section | {"characters": round(section["characters"] * scale) * 10} for section in sections]
    return {
        "listener": answer["listener"],
        "explain": answer["explain"],
        "angle": answer["angle"],
        "views": answer["views"],
        "key_points": points,
        "sections": sections,
        "left_out": answer["left_out"],
    }


def max_written(length_minutes: float) -> int:
    """Room for thinking and the storyboard."""
    return round(6_000 + 200 * length_minutes)


def listing(board: dict) -> str:
    """The storyboard for the writer."""
    points = "\n".join(
        f"{number}. {point['text']} ({', '.join(point['claims'])})"
        for number, point in enumerate(board["key_points"], 1)
    )
    sections = "\n".join(
        f'<section number="{number}" form="{section["form"]}" delivery="{section.get("delivery", DELIVERIES[0])}" '
        f'characters="{section["characters"]:,}" '
        f'key_points="{", ".join(map(str, section["key_points"]))}" claims="{", ".join(section["claims"])}">\n'
        f"{section['title']}\nidea: {section['idea']}\nscene: {section['scene'] or 'none'}\n</section>"
        for number, section in enumerate(board["sections"], 1)
    )
    return (
        f"<storyboard>\n<listener>{board.get('listener', '')}</listener>\n"
        f"<explain_only>\n{bullets(board.get('explain', []))}\n</explain_only>\n"
        f"<angle>{board['angle']}</angle>\n<views>{board.get('views', '')}</views>\n"
        f"<key_points>\n{points}\n</key_points>\n{sections}\n"
        f"<left_out>\n{bullets(board['left_out'])}\n</left_out>\n</storyboard>"
    )


def describe(board: dict) -> str:
    return f"Storyboard: {len(board['sections'])} sections, {len(board['key_points'])} key points"
