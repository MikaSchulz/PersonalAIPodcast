#!/usr/bin/env python3
"""Daily news podcast generator.

Three ways to run this:

1. Full auto (needs ANTHROPIC_API_KEY):
   python3 main.py
   Fetches topics, writes the script via the Anthropic API, synthesizes
   MP3, uploads to Drive. Good for plain OS cron with no agent involved.

2. Agent-orchestrated, no Anthropic API key needed (used by the GitHub
   Actions workflow, see .github/workflows/daily-podcast.yml — Claude
   Code CLI writes the script itself instead of paying for a second API
   call):
   python3 main.py --fetch-topics-only            # prints topics as JSON
   # `claude -p` writes the German script from that JSON to a file
   python3 main.py --script-file output/script.txt  # TTS + upload only

Episodes on request (being built, see docs/plan.md):
   python3 main.py episode private/order.yaml     # start one
   python3 main.py continue <episode>             # go on after an interruption
   python3 main.py costs <episode>                # what it has cost

See README.md before wiring either mode up to cron / a workflow.
"""

import argparse
import json
import logging
import os
import sys
from dataclasses import asdict
from datetime import date

import yaml
from dotenv import load_dotenv

from podcast import drive_uploader, episode, news_fetcher, script_writer, tts

logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s [%(levelname)s] %(name)s: %(message)s",
)
logger = logging.getLogger("podcast")


def load_config(path: str = "config.yaml") -> dict:
    with open(path, "r", encoding="utf-8") as f:
        return yaml.safe_load(f)


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(description="Daily news podcast generator")
    parser.add_argument("--config", default="config.yaml", help="Path to config file (default: config.yaml)")
    parser.add_argument("--minutes", type=float, help="Override podcast_length_minutes for this run")
    parser.add_argument(
        "--num-topics", type=int, help="Override the topic-count safety ceiling (num_topics) for this run"
    )
    parser.add_argument(
        "--categories",
        help='Override category weights for this run, e.g. "politik:2,tech:1,wirtschaft:1"',
    )
    parser.add_argument(
        "--fetch-topics-only",
        action="store_true",
        help="Only fetch and print topics as JSON, then exit (no script, no TTS, no upload).",
    )
    parser.add_argument(
        "--script-file",
        help="Skip fetching/writing and synthesize+upload this pre-written script file instead ('-' for stdin).",
    )
    commands = parser.add_subparsers(dest="command", title="episodes on request")
    episode_parser = commands.add_parser("episode", help="Start one episode from an order file")
    episode_parser.add_argument("order", help="Path to the order, see examples/order.yaml")
    episode_parser.add_argument("--yes", action="store_true", help="Start and accept the plan without asking")
    continue_parser = commands.add_parser("continue", help="Go on with an episode after its last finished step")
    continue_parser.add_argument("episode", help="Name of the episode's folder")
    continue_parser.add_argument("--yes", action="store_true", help="Accept the plan without asking")
    costs_parser = commands.add_parser("costs", help="Show what an episode has cost, compared with the estimate")
    costs_parser.add_argument("episode", help="Name of the episode's folder")
    args = parser.parse_args()
    old_options = (args.minutes, args.num_topics, args.categories, args.fetch_topics_only, args.script_file)
    if args.command and any(option not in (None, False) for option in old_options):
        parser.error(f"options before '{args.command}' only apply to the daily podcast. Set the length in the order.")
    return args


def apply_overrides(config: dict, args: argparse.Namespace) -> dict:
    if args.minutes is not None:
        config["podcast_length_minutes"] = args.minutes
    if args.num_topics is not None:
        config["num_topics"] = args.num_topics
    if args.categories:
        weights = {}
        for part in args.categories.split(","):
            name, _, weight = part.partition(":")
            weights[name.strip()] = float(weight) if weight else 1.0
        config["categories"] = weights
    config["target_chars"] = round(config["podcast_length_minutes"] * config.get("chars_per_minute", 570))
    return config


def run_fetch_topics_only(config: dict) -> int:
    try:
        topics = news_fetcher.fetch_topics(config)
    except Exception as exc:
        logger.error("News fetch failed: %s", exc)
        return 1
    print(json.dumps([asdict(t) for t in topics], ensure_ascii=False, indent=2))
    return 0


def run_from_script_file(script_path: str, config: dict) -> int:
    try:
        script = sys.stdin.read() if script_path == "-" else open(script_path, encoding="utf-8").read()
        script = script.strip()
        if not script:
            raise RuntimeError("Script is empty.")
    except Exception as exc:
        logger.error("Could not read script: %s", exc)
        return 1
    return synthesize_and_upload(script, config)


def synthesize_and_upload(script: str, config: dict) -> int:
    try:
        logger.info("Synthesizing audio...")
        os.makedirs(config["output_dir"], exist_ok=True)
        output_path = os.path.join(config["output_dir"], f"podcast_{date.today().isoformat()}.mp3")
        tts.synthesize(script, config, output_path)
    except Exception as exc:
        logger.error("Text-to-speech failed: %s", exc)
        return 1

    try:
        logger.info("Uploading to Google Drive...")
        drive_uploader.upload_file(output_path, config)
    except Exception as exc:
        logger.error("Drive upload failed: %s", exc)
        logger.error("Audio file was still generated locally at: %s", output_path)
        return 1

    logger.info("Done. Podcast published: %s", output_path)
    return 0


def run_full_auto(config: dict) -> int:
    try:
        logger.info(
            "Fetching topics (%d topics, %.0f min target, categories=%s)...",
            config["num_topics"],
            config["podcast_length_minutes"],
            config["categories"],
        )
        topics = news_fetcher.fetch_topics(config)
        logger.info("Picked %d topics: %s", len(topics), [t.title for t in topics])
    except Exception as exc:
        logger.error("News fetch failed: %s", exc)
        return 1

    try:
        logger.info("Writing script (target ~%d chars)...", config["target_chars"])
        script = script_writer.write_script(topics, config)
    except Exception as exc:
        logger.error("Script writing failed: %s", exc)
        return 1

    return synthesize_and_upload(script, config)


def main() -> int:
    load_dotenv()
    args = parse_args()
    config = load_config(args.config)
    if args.command == "episode":
        return episode.run(args.order, config, assume_yes=args.yes)
    if args.command == "continue":
        return episode.resume(args.episode, config, assume_yes=args.yes)
    if args.command == "costs":
        return episode.show_costs(args.episode, config)
    config = apply_overrides(config, args)

    if args.fetch_topics_only:
        return run_fetch_topics_only(config)
    if args.script_file:
        return run_from_script_file(args.script_file, config)
    return run_full_auto(config)


if __name__ == "__main__":
    sys.exit(main())
