# 0012: Use the stronger model only where it counts

- **Status:** proposed
- **Date:** 2026-12-25

## Context

The first detailed estimate came to about $0.56 per 15-minute episode, more than the $0.40 in [0003](0003-claude-api-with-fixed-steps.md). Half of it is text written by Sonnet. All numbers are in [costs](../costs.md).

## Options

- **Sonnet for everything except reading, whole script revised, about $0.56:** safest quality, most expensive.
- **The same, but only weak passages are revised, about $0.51:** saves where the listener is least likely to notice.
- **Haiku also finds the pages, about $0.41:** cheaper, but the choice of sources may get weaker, and everything else builds on it.
- **Haiku also checks, about $0.28:** cheap, but missed errors would reach the episode.
- **Haiku does everything:** cheapest, but saves on the script itself, and M1 is about whether the script is good.

## Decision

The second option: Sonnet finds pages, writes and checks. Haiku only reads the pages. The project owner prefers good sources to the $0.10 saved by using Haiku to find them.

The proposed limit is $1.00 per episode. It is an emergency stop, not the expected price, and is lowered once we have measured values.

In M1, Haiku also checks the test scripts with planted errors. The human then decides, with the results at hand, whether it takes over the checks.

## Consequences

M1 makes the model configurable per step, so every choice can be undone. Finding pages with Haiku stays an option if costs turn out too high.
