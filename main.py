#!/usr/bin/env python3
"""Makes podcast episodes to order. Being built, see docs/plan.md.

python3 main.py episode private/order.yaml     # start one, with questions in between
python3 main.py continue <episode>             # go on after an interruption
python3 main.py costs <episode>                # what it has cost

Where nobody can be asked, such as on Google Cloud, an episode takes two runs:

python3 main.py plan private/order.yaml        # only make the plan
python3 main.py change <episode> "..."         # change the plan, if needed
python3 main.py continue <episode> --yes       # accept the plan and make the episode
python3 main.py check                          # is everything set up? Costs nothing
"""

import argparse
import logging
import signal
import sys

import yaml

from podcast import episode, setup_check
from podcast.storage import StorageError

logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s [%(levelname)s] %(name)s: %(message)s",
)


def load_config(path: str = "config.yaml") -> dict:
    with open(path, "r", encoding="utf-8") as f:
        return yaml.safe_load(f)


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(description="Makes podcast episodes to order")
    parser.add_argument("--config", default="config.yaml", help="Path to config file (default: config.yaml)")
    commands = parser.add_subparsers(dest="command", required=True)
    episode_parser = commands.add_parser("episode", help="Start one episode from an order file")
    episode_parser.add_argument("order", help="Path to the order, see examples/order.yaml")
    ai_help = "Who answers: the API, paid with credit, or for own tests Claude Code on your Claude plan"
    episode_parser.add_argument("--ai", choices=episode.WAYS, default=episode.API, help=f"{ai_help} (default: api)")
    episode_parser.add_argument("--yes", action="store_true", help="Start and accept the plan without asking")
    continue_parser = commands.add_parser("continue", help="Go on with an episode after its last finished step")
    continue_parser.add_argument("episode", help="Name of the episode's folder")
    continue_parser.add_argument("--ai", choices=episode.WAYS, help=f"{ai_help} (default: as before)")
    continue_parser.add_argument("--yes", action="store_true", help="Accept the plan without asking")
    continue_parser.add_argument("--take-over", action="store_true", help="The last run was killed, go on anyway")
    plan_parser = commands.add_parser("plan", help="Start one episode and end with its plan, without asking")
    plan_parser.add_argument("order", help="Path to the order, see examples/order.yaml")
    plan_parser.add_argument("--ai", choices=episode.WAYS, default=episode.API, help=f"{ai_help} (default: api)")
    change_parser = commands.add_parser("change", help="Change a plan that nobody has accepted yet")
    change_parser.add_argument("episode", help="Name of the episode's folder")
    change_parser.add_argument("wanted", help="What should be different, in your own words")
    commands.add_parser("check", help="Test storage, writing guide and sign-in. Costs nothing")
    costs_parser = commands.add_parser("costs", help="Show what an episode has cost, compared with the estimate")
    costs_parser.add_argument("episode", help="Name of the episode's folder")
    return parser.parse_args()


def main() -> int:
    args = parse_args()
    signal.signal(signal.SIGTERM, _end)
    try:
        return _run(args, load_config(args.config))
    except StorageError as exc:
        print(f"\n{exc}")
        return 1


def _end(*_) -> None:
    """Google Cloud asks a run to end like this. As an exception, open work is still tidied up."""
    raise SystemExit("The run was ended from outside.")


def _run(args: argparse.Namespace, config: dict) -> int:
    if args.command == "episode":
        return episode.run(args.order, config, assume_yes=args.yes, way=args.ai)
    if args.command == "continue":
        return episode.resume(args.episode, config, assume_yes=args.yes, way=args.ai, take_over=args.take_over)
    if args.command == "plan":
        return episode.run(args.order, config, assume_yes=True, way=args.ai, only_plan=True)
    if args.command == "change":
        return episode.change_plan(args.episode, args.wanted, config)
    if args.command == "check":
        return setup_check.run(config)
    return episode.show_costs(args.episode, config)


if __name__ == "__main__":
    sys.exit(main())
