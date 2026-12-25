"""Runs an episode on request: read the order, show it with its estimated cost, ask, do the steps."""

import os
from datetime import date

from podcast import costs, research
from podcast.ai import AIError, Claude
from podcast.episode_store import EpisodeStore
from podcast.optout import OptOutCheck
from podcast.order import Order, OrderError, load_order
from podcast.steps import run_steps


def run(order_path: str, config: dict, assume_yes: bool = False) -> int:
    settings = config["episode"]
    try:
        order = load_order(order_path, settings["profile_path"], settings["min_minutes"], settings["max_minutes"])
        estimated = sum(costs.estimate(settings["models"], order.length_minutes).values())
    except OrderError as exc:
        print(f"The order cannot be used.\n{exc}")
        return 2
    except ValueError as exc:
        print(exc)
        return 2

    limit = settings["limit_usd"]
    print(summary(order, estimated, limit))
    if not os.path.exists(settings["profile_path"]):
        print(f"\nNo profile found at {settings['profile_path']}, so the episode is not tailored to one.")
    if estimated > limit:
        print("\nThe estimate is above the limit. Choose a shorter length.")
        return 2
    if not assume_yes and not _confirmed():
        print("Nothing was started.")
        return 1

    store = EpisodeStore(settings["episodes_dir"])
    episode_id = store.create(order.topic)
    store.save(episode_id, "order", order.to_dict())
    print(f"\nOrder saved: {store.path(episode_id)}")
    return _produce(store, episode_id, settings)


def resume(episode_id: str, config: dict) -> int:
    """Goes on with an episode after its last finished step."""
    settings = config["episode"]
    store = EpisodeStore(settings["episodes_dir"])
    if store.load(episode_id, "order") is None:
        print(f"No episode '{episode_id}' in {store.root}.")
        return 2
    return _produce(store, episode_id, settings)


def _produce(store: EpisodeStore, episode_id: str, settings: dict) -> int:
    order, models, today = store.load(episode_id, "order"), settings["models"], date.today()
    meter = costs.CostMeter(store, episode_id, settings["limit_usd"])
    check = OptOutCheck(never_use=settings["never_use"])
    try:
        claude = Claude(meter)

        def search(results: dict) -> dict:
            print("\nLooking for sources ...")
            known_sites = settings["never_use"] + settings["check_first"]
            return research.search(order, claude, models, today, check.check_site, known_sites)

        def choose(results: dict) -> dict:
            return research.choose(order, results["hits"], claude, models["choose"], today)

        def read(results: dict) -> dict:
            print("Reading the pages one by one ...")
            return research.read(order, results["links"], claude, models["read"], today, check.check)

        def compare(results: dict) -> dict:
            return research.compare(order, results["notes"], claude, models["compare"])

        results = run_steps(store, episode_id, {"hits": search, "links": choose, "notes": read, "dossier": compare})
    except research.TooFewSources as exc:
        print(f"\n{exc}\n\nWhat was found is saved: {store.path(episode_id) / 'notes.json'}")
        print(f"Spent: ${meter.spent:.2f}. Try a broader topic or other feeds in a new order.")
        return 1
    except (AIError, costs.LimitReached) as exc:
        print(f"\n{exc}\n\nSpent so far: ${meter.spent:.2f}")
        print(f"Finished steps are saved. Go on with: python3 main.py continue {episode_id}")
        return 1

    print(f"\n{research.describe(results['dossier'])}")
    print(f"\nSpent so far: ${meter.spent:.2f}. Details: python3 main.py costs {episode_id}")
    print(f"Dossier: {store.path(episode_id) / 'dossier.json'}")
    print("Writing the script is not built yet.")
    return 0


def show_costs(episode_id: str, config: dict) -> int:
    settings = config["episode"]
    store = EpisodeStore(settings["episodes_dir"])
    order = store.load(episode_id, "order")
    if order is None:
        print(f"No episode '{episode_id}' in {store.root}.")
        return 2
    usage = store.load(episode_id, costs.CostMeter.RESULT) or {"calls": []}
    print(costs.report(usage["calls"], costs.estimate(settings["models"], order["length_minutes"])))
    return 0


def summary(order: Order, estimated: float, limit: float) -> str:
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
        ("Estimated cost", f"about ${estimated:.2f}, could be twice that. Stops at ${limit:.2f}"),
    ]
    return "\n".join(f"{name + ':':<17}{value}" for name, value in rows)


def _confirmed() -> bool:
    try:
        return input("\nStart this episode? [y/N] ").strip().lower() in ("y", "yes", "j", "ja")
    except EOFError:
        return False
