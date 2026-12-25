"""Plans an episode before anything expensive starts: kind, basis, driving question, points, searches.

The listener sees the plan and can change it. Planning is the only step of the research that learns
the listener's prior knowledge. The searches are part of the plan, so the listener sees them before
they leave our hands. Searches of extra rounds are shown, but not asked about. Rules: docs/decisions/0016.
"""

from collections.abc import Callable
from datetime import date

from podcast import costs, web
from podcast.ai import AnswerError, Claude
from podcast.feeds import read_feeds
from podcast.prompting import SEARCHES, TEXT, bullets, list_of, object_of, one_of, system_prompt, wish

OVERVIEW, DEEP = "overview", "deep"
CURRENT, MIXED, KNOWLEDGE = costs.CURRENT, costs.MIXED, costs.KNOWLEDGE

MAX_POINTS = 5
MAX_CHANGES = 3
MAX_CHANGE_LENGTH = 500

PLAN_SCHEMA = object_of(
    kind=one_of(OVERVIEW, DEEP),
    basis=one_of(CURRENT, MIXED, KNOWLEDGE),
    question=TEXT,
    points=list_of(TEXT),
    searches=SEARCHES,
)

KIND_NAMES = {OVERVIEW: "overview of several stories", DEEP: "one topic in depth"}
BASIS_NAMES = {
    CURRENT: "current sources",
    MIXED: "current sources and what the AI already knows",
    KNOWLEDGE: "mostly what the AI already knows, checked with a few sources",
}


def draft(order: dict, claude: Claude, model: str, today: date, may_read: Callable, fetch=web.fetch) -> dict:
    """Returns a first plan, together with the feed entries it is based on."""
    entries, failed_feeds, left_out = read_feeds(order["feeds"], fetch, allowed=may_read)
    feeds = {"entries": entries, "failed_feeds": failed_feeds, "excluded_entries": left_out}
    return _ask(order, feeds, claude, model, today) | feeds | {"changes": 0}


def change(order: dict, plan: dict, wanted: str, claude: Claude, model: str, today: date) -> dict:
    """Returns the plan with the listener's change."""
    searches = [f"{search['terms']} ({search['angle']})" for search in plan["searches"]]
    current = (
        f"<current_plan>\nkind: {plan['kind']}\nbasis: {plan['basis']}\nquestion: {plan['question']}\n"
        f"points:\n{bullets(plan['points'])}\nsearches:\n{bullets(searches)}\n</current_plan>\n\n"
        f"<wanted_change>{wanted[:MAX_CHANGE_LENGTH]}</wanted_change>"
    )
    return plan | _ask(order, plan, claude, model, today, current) | {"changes": plan["changes"] + 1}


def _ask(order: dict, feeds: dict, claude: Claude, model: str, today: date, current: str = "") -> dict:
    listed = bullets([f"{entry['title']} ({entry['published'] or 'no date'})" for entry in feeds["entries"]])
    prompt = (
        f"Today is {today}.\n\n{wish(order)}\n"
        f"<prior_knowledge>{order.get('prior_knowledge') or 'not given'}</prior_knowledge>\n"
        f"<length>{order['length_minutes']:g} minutes</length>\n\n"
        f"<feed_entries>\n{listed}\n</feed_entries>"
    )
    limits = {f"{basis}_searches": size.searches for basis, size in costs.RESEARCH.items()}
    system = system_prompt("plan", max_points=MAX_POINTS, **limits)
    answer = claude.ask(
        "plan", model, system, "\n\n".join(filter(None, (prompt, current))), 5_000, schema=PLAN_SCHEMA
    ).data
    searches = answer["searches"][: costs.RESEARCH[answer["basis"]].searches]
    if not answer["question"].strip() or not answer["points"]:
        raise AnswerError("The plan has no driving question or no points.")
    if not searches and answer["basis"] != KNOWLEDGE:
        raise AnswerError("The plan needs current sources, but has no searches.")
    return answer | {"points": answer["points"][:MAX_POINTS], "searches": searches}


def describe(plan: dict) -> str:
    """The plan as the listener sees it."""
    return "\n".join(
        [
            f"Question: {plan['question']}",
            f"Kind:     {KIND_NAMES[plan['kind']]}",
            f"Based on: {BASIS_NAMES[plan['basis']]}",
            "Points:",
            *(f"  {number}. {point}" for number, point in enumerate(plan["points"], 1)),
            "Searches, sent to a search engine as they are:",
            *(f"  - {search['terms']}" for search in plan["searches"]),
        ]
        + ([] if plan["searches"] else ["  none"])
    )
