"""Runs an episode on request: confirm the order, approve the plan, research in rounds, write, then check."""

import math
import os
from collections.abc import Callable
from datetime import date

import yaml

from podcast import (
    choose,
    costs,
    final_edit,
    material,
    optout,
    passages,
    planning,
    profiles,
    research,
    script,
    storyboard,
    styles,
)
from podcast.ai import AI, MAX_ADDRESS, AIError, AnswerError
from podcast.claude_api import ClaudeAPI
from podcast.claude_code import ClaudeCode
from podcast.episode_store import EpisodeStore
from podcast.optout import OptOutCheck
from podcast.order import Order, OrderError, load_order, with_profile
from podcast.steps import run_steps

DECLINED = ("", "n", "no", "nein")
ACCEPTED = ("y", "yes", "j", "ja", "ok", "passt")

# Who answers the AI calls of an episode: docs/decisions/0028
API, PLAN = "api", "plan"
WAYS = (API, PLAN)

TOO_EXPENSIVE = "the rest of the episode would no longer fit below the cost limit"


class PlanNotApproved(Exception):
    """The listener did not accept the plan, so nothing more is paid."""


def run(order_path: str, config: dict, assume_yes: bool = False, way: str = API) -> int:
    settings = config["episode"]
    try:
        order = load_order(order_path, settings["profile_path"], settings["min_minutes"], settings["max_minutes"])
        lowest, highest = costs.estimate_range(settings["models"], order.length_minutes)
        styles.check(settings.get("style", styles.AUTO))
    except OrderError as exc:
        print(f"The order cannot be used.\n{exc}")
        return 2
    except ValueError as exc:
        print(exc)
        return 2

    limit = settings["limit_usd"]
    print(summary(order, lowest, highest, limit))
    if way == PLAN:
        print("\nThis is a test on your Claude plan. Only searching and reading pages cost API credit.")
        print("Usage credits must be off in Claude (Settings > Usage), or it goes on for money at the limit.")
    if not os.path.exists(settings["profile_path"]):
        print(f"\nNo profile found at {settings['profile_path']}, so the episode is not tailored to one.")
    if highest > limit:
        print("\nThe estimate is above the limit. Choose a shorter length.")
        return 2
    if not assume_yes and not _confirmed():
        print("Nothing was started.")
        return 1

    store = EpisodeStore(settings["episodes_dir"])
    episode_id = store.create(order.topic)
    store.save(episode_id, "order", order.to_dict())
    store.save(episode_id, "ai", {"way": way})
    print(f"\nOrder saved: {store.path(episode_id)}")
    return _produce(store, episode_id, config, assume_yes)


def resume(episode_id: str, config: dict, assume_yes: bool = False, way: str | None = None) -> int:
    """Goes on with an episode after its last finished step, and with the same AI access unless `way` changes it."""
    settings = config["episode"]
    store = EpisodeStore(settings["episodes_dir"])
    if store.load(episode_id, "order") is None:
        print(f"No episode '{episode_id}' in {store.root}.")
        return 2
    draft = store.load(episode_id, "draft")
    searched = store.load(episode_id, "hits") or store.load(episode_id, "links")
    if (draft and "headlines" not in draft) or (not draft and searched):
        print("This episode was started with an older version and cannot be continued. Start a new order.")
        return 2
    written, edited = store.load(episode_id, "written"), store.load(episode_id, "edited")
    if (written and store.load(episode_id, "storyboard") is None) or (edited and "unsorted" not in edited):
        print(
            "The script of this episode was made with an older version. To have it made again from the same "
            "research, delete written.json, edited.json, revised.json and final.json in its folder."
        )
        return 2
    try:
        styles.check(settings.get("style", styles.AUTO))
    except ValueError as exc:
        print(exc)
        return 2
    if way:
        store.save(episode_id, "ai", {"way": way})
    return _produce(store, episode_id, config, assume_yes)


def _connect(store: EpisodeStore, episode_id: str, meter: costs.CostMeter) -> AI:
    """The AI for this episode. The steps do not know which one it is."""

    def api() -> AI:
        return ClaudeAPI(meter)

    way = (store.load(episode_id, "ai") or {"way": API})["way"]  # older episodes have nothing saved
    return ClaudeCode(meter, web=api) if way == PLAN else api()


def _spent(meter: costs.CostMeter) -> str:
    covered = f" (${meter.on_plan:.2f} of it covered by your Claude plan)" if meter.on_plan else ""
    return f"${meter.spent:.2f}{covered}"


def _produce(store: EpisodeStore, episode_id: str, config: dict, assume_yes: bool) -> int:
    settings, order = config["episode"], store.load(episode_id, "order")
    meter = costs.CostMeter(store, episode_id, settings["limit_usd"])
    go_on = f"Go on with: python3 main.py continue {episode_id}"
    try:
        dossier = _research(store, episode_id, order, settings, meter, assume_yes)
        print(f"\n{material.describe(dossier)}")
        finished = _write(store, episode_id, order, dossier, settings, meter, config["tts"]["chars_per_minute"])
    except PlanNotApproved:
        print(f"\nStopped before the research. Spent so far: {_spent(meter)}. The plan is saved. {go_on}")
        return 1
    except material.TooFewSources as exc:
        print(f"\n{exc}\n\nWhat was found is saved: {store.path(episode_id) / 'notes.json'}")
        print(f"Spent: {_spent(meter)}. Try a broader topic or other feeds in a new order.")
        return 1
    except (AIError, costs.LimitReached, OrderError) as exc:
        print(f"\n{exc}\n\nSpent so far: {_spent(meter)}")
        print(f"Finished steps are saved. {go_on}")
        return 1

    print(f"\n{script.describe(finished)}\n{final_edit.describe(finished)}")
    print(f"\nSpent so far: {_spent(meter)}. Details: python3 main.py costs {episode_id}")
    print(f"To read: {store.path(episode_id) / 'script.md'}")
    return 0


def _write(
    store: EpisodeStore,
    episode_id: str,
    order: dict,
    dossier: dict,
    settings: dict,
    meter: costs.CostMeter,
    chars_per_minute: int,
) -> dict:
    """Plans and writes the script, has it checked and repaired once. Returns the final script."""
    models, limit, today = settings["models"], settings["limit_usd"], date.today()
    claude = _connect(store, episode_id, meter)
    usable = script.without_sources(dossier, OptOutCheck(never_use=_never_used(settings)).on_list)
    target = round(order["length_minutes"] * chars_per_minute)

    # The style is chosen once and kept with the storyboard, so that a changed setting does not split an episode.
    planned = store.load(episode_id, "storyboard") or {}
    style = planned.get("style") or styles.pick(settings.get("style", styles.AUTO), usable)
    print(f"Style: {styles.load(style)['title']}")

    def for_writing() -> dict:
        personal = with_profile(order, settings["profile_path"], settings["min_minutes"], settings["max_minutes"])
        return personal | {"style": style}

    def plan(results: dict) -> dict:
        material.require_enough(usable)  # sources may have gone on a list since the research
        print("\nPlanning the script ...")
        board = storyboard.draw(for_writing(), usable, claude, models["storyboard"], today, target)
        print(storyboard.describe(board))
        return board | {"style": style}

    def write(results: dict) -> dict:
        material.require_enough(usable)
        print("Writing the script ...")
        board = storyboard.listing(results["storyboard"])
        return script.write(for_writing(), usable, board, claude, models["write"], today, target)

    draft = run_steps(store, episode_id, {"storyboard": plan, "written": write})["written"]
    store.save_text(episode_id, "script", script.readable(draft))  # readable even if the check is not reached

    def edit(results: dict) -> dict:
        print("Checking facts and the script as a whole ...")
        return final_edit.edit(for_writing(), usable, draft, claude, models["final_edit"], today)

    def repair(results: dict) -> dict:
        edited = results["edited"]
        marked = final_edit.marked(edited) + script.findings(edited["script"])
        if not marked:
            return {"script": edited["script"], "changed": []}
        if not costs.repair_fits(models, order["length_minutes"], meter.spent, limit):
            print("Something was marked, but repairing and checking it would no longer fit below the cost limit.")
            return {"script": edited["script"], "changed": []}
        # Habits of speech are not worth a repair alone. They are mended in sections that are repaired anyway.
        advised = {entry["section"] for entry in edited["advice"]}
        concerned = advised | {mark["section"] for mark in edited["marks"]} - {final_edit.KEY_POINTS}
        whole = final_edit.KEY_POINTS in advised or script.length_is_off(edited["script"])
        marked += script.habits(edited["script"], styles.load(style)["habits"], None if whole else concerned)
        board = storyboard.listing(results["storyboard"])
        print(f"Repairing {len(marked)} marked passage(s) ...")
        try:
            repaired, changed = script.repair(
                for_writing(), usable, board, edited["script"], marked, claude, models["revise"], today
            )
        except (AnswerError, costs.LimitReached) as exc:
            print(f"The marked passages could not be repaired: {exc}")
            return {"script": edited["script"], "changed": []}
        return {"script": repaired, "changed": changed}

    def finish(results: dict) -> dict:
        edited, repaired = results["edited"], results["revised"]
        if not repaired["changed"]:
            return final_edit.finish(edited, usable)
        print("Checking the repaired sections ...")
        try:
            return final_edit.check_changes(
                for_writing(), usable, edited, repaired["script"], repaired["changed"], claude,
                models["check_changes"], today,
            )  # fmt: skip
        except (AnswerError, costs.LimitReached) as exc:
            print(f"The repair could not be checked, so it is left out: {exc}")
            return final_edit.finish(edited, usable, unchecked=True)

    steps = {"storyboard": plan, "edited": edit, "revised": repair, "final": finish}  # the storyboard is only loaded
    final = run_steps(store, episode_id, steps)["final"]
    store.save_text(episode_id, "script", script.readable(final))
    return final


def _never_used(settings: dict) -> list[str]:
    return settings["never_use"] + settings["state_media"] + settings["summarisers"]


def _research(
    store: EpisodeStore, episode_id: str, order: dict, settings: dict, meter: costs.CostMeter, assume_yes: bool
) -> dict:
    """Plans, searches and reads, then goes back for what is missing, within fixed ends. Returns the dossier."""
    models, limit, today = settings["models"], settings["limit_usd"], date.today()
    never_use = _never_used(settings)
    sites = OptOutCheck(never_use=never_use, max_address=MAX_ADDRESS)
    known_sites = never_use + settings["check_first"]
    claude = _connect(store, episode_id, meter)

    def for_planning() -> dict:
        limits = settings["min_minutes"], settings["max_minutes"]
        return with_profile(order, settings["profile_path"], *limits, fields=("prior_knowledge",))

    def draft(results: dict) -> dict:
        print("\nPlanning ...")

        def may_read(url: str) -> bool:
            return sites.check_site(url).status == optout.ALLOWED

        return planning.draft(for_planning(), settings["open_feeds"], claude, models["plan"], today, may_read)

    def approve(results: dict) -> dict:
        def change(plan: dict, wanted: str) -> dict:
            changed = planning.change(for_planning(), plan, wanted, claude, models["plan"], today)
            store.save(episode_id, "draft", changed)  # paid for, so it must survive an interruption
            return changed

        def expected(plan: dict) -> float:
            left = costs.estimate(models, order["length_minutes"], plan["basis"])
            return meter.spent + sum(left.values()) - left["plan"]

        return _approved(results["draft"], change, expected, assume_yes)

    plan = run_steps(store, episode_id, {"draft": draft, "plan": approve})["plan"]

    def know(results: dict) -> dict:
        dossier = material.start(plan, today)
        if plan["basis"] == planning.CURRENT:
            return dossier
        print("\nWriting down what the AI knows ...")
        return material.know(order, dossier, claude, models["knowledge"])

    def round_fits(before_check: bool) -> bool:
        return costs.round_fits(models, order["length_minutes"], meter.spent, limit, before_check)

    def one_round(dossier: dict, searches: list[dict], entries: list[dict], max_read: int, suffix: str) -> dict:
        """Searches, reads and checks. Every step is saved under its own name."""

        def search(results: dict) -> dict:
            print("\nLooking for sources ...")
            known = research.looked_at(dossier)
            hits = research.search(
                order, searches, claude, models["search"], sites.check_site, known_sites, entries, known
            )
            if material.sources_needed(dossier) and not hits["pages"] and len(hits["failed_searches"]) == len(searches):
                raise AIError("No search worked, and there are no usable feed entries.")  # so it is tried again
            return hits

        def choose(results: dict) -> dict:
            return research.choose(order, results["hits" + suffix], claude, models["choose"], today, max_read)

        def read(results: dict) -> dict:
            print("Reading the pages one by one ...")
            links = results["links" + suffix]
            so_far = store.load(episode_id, "reading" + suffix)

            def save(so_far: dict) -> None:
                store.save(episode_id, "reading" + suffix, so_far)

            return research.read(
                order, links, dossier, claude, models["read"], today, sites.check, max_read, so_far, save
            )

        def check(results: dict) -> dict:
            print("Checking what was found ...")
            no_search = ""
            if dossier["rounds"] == costs.MAX_ROUNDS:
                no_search = "there has been an extra round already"
            elif not round_fits(before_check=True):
                no_search = TOO_EXPENSIVE
            return material.check(order, results["notes" + suffix], claude, models["check"], today, no_search)

        steps = {"hits": search, "links": choose, "notes": read, "checked": check}
        return run_steps(store, episode_id, {name + suffix: step for name, step in steps.items()})["checked" + suffix]

    known = run_steps(store, episode_id, {"known": know})["known"]
    checked = one_round(known, plan["searches"], plan["entries"], costs.RESEARCH[plan["basis"]].pages, "")
    while checked["searches"]:
        number = checked["dossier"]["rounds"] + 1
        # The check may have cost more than expected. A round that was already started is finished.
        if store.load(episode_id, f"hits_{number}") is None and not round_fits(before_check=False):
            checked = {"dossier": checked["dossier"] | {"stopped": TOO_EXPENSIVE}, "searches": []}
            break
        print(f"\nSomething is missing, extra round {number} searches for:")
        print("\n".join(f"  - {search['terms']}" for search in checked["searches"]))
        dossier = checked["dossier"] | {"rounds": number}
        checked = one_round(dossier, checked["searches"], [], costs.ROUND.pages, f"_{number}")
    return run_steps(store, episode_id, {"dossier": lambda results: checked["dossier"]})["dossier"]


def _approved(
    plan: dict, change: Callable[[dict, str], dict], expected: Callable[[dict], float], assume_yes: bool
) -> dict:
    """Shows the plan until the listener accepts it, changing it as they wish."""
    while True:
        print(f"\n{planning.describe(plan)}\n\nExpected cost of the whole episode: about ${expected(plan):.2f}")
        if assume_yes:
            return plan
        can_change = plan["changes"] < planning.MAX_CHANGES
        answer = _ask(f"\nResearch with this plan? [y/N{', or write what to change' if can_change else ''}] ")
        if answer.lower() in ACCEPTED:
            return plan
        if answer.lower() in DECLINED or not can_change:
            raise PlanNotApproved
        plan = change(plan, answer)


def show_costs(episode_id: str, config: dict) -> int:
    settings = config["episode"]
    store = EpisodeStore(settings["episodes_dir"])
    order = store.load(episode_id, "order")
    if order is None:
        print(f"No episode '{episode_id}' in {store.root}.")
        return 2
    usage = store.load(episode_id, costs.CostMeter.RESULT) or {"calls": []}
    basis = (store.load(episode_id, "plan") or {}).get("basis", costs.CURRENT)
    rounds = sum(store.load(episode_id, f"hits_{number}") is not None for number in range(1, costs.MAX_ROUNDS + 1))
    estimated = costs.estimate(settings["models"], order["length_minutes"], basis, rounds)
    print(costs.report(usage["calls"], estimated))
    return 0


def choose_style(wish: str | None, wishes_path: str | None, config: dict, way: str = API) -> int:
    """Says which way of telling a wish gets and why. With a file of wishes, also how many were chosen right.

    Nothing is produced. Every run is kept with its cost in the folder of the profiles, under `trials`.
    """
    settings = config["profiles"]
    try:
        styles.check(styles.AUTO)
        entries = _wishes(wishes_path) if wishes_path else [{"wish": wish, "listener": None, "profiles": []}]
        own = profiles.FileProfiles(settings["dir"]).listener()
    except (OSError, ValueError, yaml.YAMLError) as exc:
        print(exc)
        return 2
    store = EpisodeStore(str(profiles.FileProfiles(settings["dir"]).root / "trials"))
    trial = store.create("style choice")
    store.save(trial, "ai", {"way": way})
    meter = costs.CostMeter(store, trial, settings["trial_limit_usd"])
    claude, results = _connect(store, trial, meter), []
    try:
        for entry in entries:
            listener = (
                own
                if entry["listener"] is None
                else profiles.new_listener() | {"background": profiles.new_listener()["background"] | entry["listener"]}
            )
            chosen = choose.choose(entry["wish"], profiles.check_listener(listener), claude, settings["model"])
            results.append({"wish": entry["wish"], "right": entry["profiles"]} | chosen)
            store.save(trial, "choices", {"choices": results})
            print(_choice(results[-1]))
    except (AIError, costs.LimitReached) as exc:
        print(f"\nStopped: {exc}")
        return 1
    finally:
        print(f"\nCost: {_spent(meter)}. Kept in {store.path(trial)}")
    judged = [result for result in results if result["right"]]
    if judged:
        hits = sum(result["profile"] in result["right"] for result in judged)
        best = sum(result["profile"] == result["right"][0] for result in judged)
        offered = sum(
            result["offer_choice"] and result["others"][0] in result["right"]
            for result in judged
            if result["profile"] not in result["right"]
        )
        bar = math.ceil(len(judged) * settings["right_of_twenty"] / 20)
        print(
            f"Chosen right: {hits} of {len(judged)}, the first-named profile {best} times. "
            f"Missed, but offered as the second choice: {offered}. "
            f"The bar for going on is {bar} of {len(judged)}: {'reached' if hits >= bar else 'not reached'}."
        )
    return 0


def make_passages(names: list[str], config: dict, way: str = API) -> int:
    """Writes sample passages for profiles of the library and keeps them for a human to choose from.

    No episode is made. Every run is kept with its cost in the folder of the profiles, under `trials`.
    """
    settings = config["profiles"]
    unknown = [name for name in names if name not in styles.library()]
    if unknown or not names:
        print(f"No such profile: {', '.join(unknown) or 'none given'}. There are: {', '.join(styles.library())}")
        return 2
    store = EpisodeStore(str(profiles.FileProfiles(settings["dir"]).root / "trials"))
    trial = store.create("passages")
    store.save(trial, "ai", {"way": way})
    meter = costs.CostMeter(store, trial, settings["trial_limit_usd"])
    claude, results = _connect(store, trial, meter), []
    try:
        for name in names:
            results.append(
                passages.make(
                    name, claude, settings["model"], keep=lambda w: store.save(trial, f"written_{w['profile']}", w)
                )
            )
            store.save(trial, "passages", {"passages": results})
            store.save_text(trial, "a_or_b", passages.readable(results))
            print(f"{results[-1]['title']}: two passages to choose from")
    except (AIError, ValueError, costs.LimitReached) as exc:
        print(f"\nStopped: {exc}")
        return 1
    finally:
        print(f"\nCost: {_spent(meter)}. Kept in {store.path(trial)}")
    print(f"To read: {store.path(trial) / 'a_or_b.md'}")
    return 0


def _wishes(path: str) -> list[dict]:
    with open(path, encoding="utf-8") as f:
        entries = yaml.safe_load(f)
    known, fields = set(styles.library()), set(profiles.new_listener()["background"])
    for entry in entries:
        if not isinstance(entry, dict) or not {"wish", "listener", "profiles"} <= set(entry):
            raise ValueError(f"{path}: every entry needs a wish, a listener and the profiles that would be right")
        if set(entry["listener"]) - fields:
            raise ValueError(f"{path}: '{entry['wish']}' has a listener with more than {', '.join(sorted(fields))}")
        unknown = set(entry["profiles"]) - known
        if unknown:
            raise ValueError(f"{path}: '{entry['wish']}' names profiles there are none of: {', '.join(unknown)}")
    return entries


def _choice(result: dict) -> str:
    mark = ""
    if result["right"]:
        mark = "right  " if result["profile"] in result["right"] else f"MISSED (right: {', '.join(result['right'])})  "
    paper = "" if result["ready"] else " (on paper only)"
    lines = [
        f"\n{mark}{result['wish']}",
        f"  -> {result['title']}{paper}",
        f"     because: {result['why']}",
        f"     read as: {result['properties']['reason']}",
        f"     also near: {', '.join(result['others'])}"
        + (" (close, offer the choice)" if result["offer_choice"] else ""),
    ]
    if result["properties"]["style_wishes"]:
        lines.append(f"     the wish itself says: {'; '.join(result['properties']['style_wishes'])}")
    return "\n".join(lines)


def summary(order: Order, lowest: float, highest: float, limit: float) -> str:
    rows = [
        ("Topic", order.topic),
        ("Type", order.type),
        ("Format", order.format),
        ("Length", f"{order.length_minutes:g} minutes"),
        ("Tone", order.tone),
        ("Language style", order.language_style),
        ("About you", order.about or "not given"),
        ("Prior knowledge", order.prior_knowledge or "not given"),
        ("Interests", ", ".join(order.interests) or "not given"),
        ("Own feeds", str(len(order.feeds)) if order.feeds else "none"),
        ("Note", order.note or "none"),
        ("Estimated cost", f"about ${lowest:.2f} to ${highest:.2f}, could be twice that. Stops at ${limit:.2f}"),
    ]
    return "\n".join(f"{name + ':':<17}{value}" for name, value in rows)


def _confirmed() -> bool:
    return _ask("\nPlan this episode? Planning costs about $0.05, then you see the plan. [y/N] ").lower() in ACCEPTED


def _ask(question: str) -> str:
    try:
        return input(question).strip()
    except EOFError:
        return ""
