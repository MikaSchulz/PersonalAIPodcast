#!/usr/bin/env python3
"""Makes podcast episodes to order. Being built, see docs/plan.md.

python3 main.py episode private/order.yaml     # start one
python3 main.py continue <episode>             # go on after an interruption
python3 main.py costs <episode>                # what it has cost
python3 main.py choose "Was ist heute passiert?" # which way of telling a wish gets, nothing is produced
python3 main.py passages how_to                # sample passages for a profile, to choose from
"""

import argparse
import logging
import sys

import yaml

from podcast import episode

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
    costs_parser = commands.add_parser("costs", help="Show what an episode has cost, compared with the estimate")
    costs_parser.add_argument("episode", help="Name of the episode's folder")
    choose_parser = commands.add_parser("choose", help="Say which way of telling a wish gets. Produces nothing")
    choose_parser.add_argument("wish", nargs="?", help="The wish in your own words")
    choose_parser.add_argument("--wishes", help="A file of wishes with the right answers, see examples/wishes.yaml")
    choose_parser.add_argument("--ai", choices=episode.WAYS, default=episode.API, help=f"{ai_help} (default: api)")
    passages_parser = commands.add_parser("passages", help="Write sample passages for profiles of the library")
    passages_parser.add_argument("profiles", nargs="+", help="Names of profiles, as in podcast/styles")
    passages_parser.add_argument("--ai", choices=episode.WAYS, default=episode.API, help=f"{ai_help} (default: api)")
    return parser.parse_args()


def main() -> int:
    args = parse_args()
    config = load_config(args.config)
    if args.command == "episode":
        return episode.run(args.order, config, assume_yes=args.yes, way=args.ai)
    if args.command == "continue":
        return episode.resume(args.episode, config, assume_yes=args.yes, way=args.ai)
    if args.command == "choose":
        if bool(args.wish) == bool(args.wishes):
            print("Give either one wish or --wishes with a file.")
            return 2
        return episode.choose_style(args.wish, args.wishes, config, way=args.ai)
    if args.command == "passages":
        return episode.make_passages(args.profiles, config, way=args.ai)
    return episode.show_costs(args.episode, config)


if __name__ == "__main__":
    sys.exit(main())
