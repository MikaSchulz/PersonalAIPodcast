#!/usr/bin/env python3
"""Makes podcast episodes to order. Being built, see docs/plan.md.

python3 main.py episode private/order.yaml     # start one
python3 main.py continue <episode>             # go on after an interruption
python3 main.py costs <episode>                # what it has cost
python3 main.py transcribe <Spotify link>      # keep a real episode as a style reference
python3 main.py speakers                       # apply the names you gave its speakers in about.yaml
"""

import argparse
import logging
import sys

import yaml

from podcast import episode
from references import library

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
    transcribe_parser = commands.add_parser("transcribe", help="Keep a real episode as a style reference")
    transcribe_parser.add_argument("source", help="Link to an episode on Spotify, or an audio file")
    transcribe_parser.add_argument("--show", help="Name of the show, if its episode is not found by the title alone")
    transcribe_parser.add_argument(
        "--speakers", type=int, choices=range(1, 11), metavar="1-10",
        help="Number of all voices, only if you know it exactly",
    )
    transcribe_parser.add_argument("--again", action="store_true", help="Transcribe it even if it is there already")
    speakers_parser = commands.add_parser("speakers", help="Apply the names of speakers from an about.yaml")
    speakers_parser.add_argument("example", nargs="?", help="Folder of the example (default: the one changed last)")
    return parser.parse_args()


def main() -> int:
    args = parse_args()
    config = load_config(args.config)
    if args.command == "episode":
        return episode.run(args.order, config, assume_yes=args.yes, way=args.ai)
    if args.command == "continue":
        return episode.resume(args.episode, config, assume_yes=args.yes, way=args.ai)
    if args.command == "transcribe":
        return library.run(args.source, config, show=args.show, speakers=args.speakers, again=args.again)
    if args.command == "speakers":
        return library.name_speakers(args.example, config)
    return episode.show_costs(args.episode, config)


if __name__ == "__main__":
    sys.exit(main())
