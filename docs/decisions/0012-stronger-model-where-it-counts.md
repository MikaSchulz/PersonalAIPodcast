# 0012: Use the stronger model only where it counts

- **Status:** proposed
- **Date:** 2026-12-25

## Context

The first detailed estimate came to about $0.56 per 15-minute episode, more than the $0.40 in [0003](0003-claude-api-with-fixed-steps.md). Half of it is text written by Sonnet. All numbers are in [costs](../costs.md).

## Options

- **Sonnet for everything except reading, about $0.56:** safest quality, most expensive.
- **Haiku finds and reads, Sonnet writes and checks, revision only of weak passages, about $0.41:** saves where the listener is least likely to notice.
- **Haiku also checks, about $0.28:** cheap, but missed errors would reach the episode.
- **Haiku does everything:** cheapest, but saves on the script itself, and M1 is about whether the script is good.

## Decision

The second option. The limit is $1.00 per episode at first and is lowered once we have measured values.

In M1, Haiku also checks the test scripts with planted errors. If it finds as many as Sonnet, it takes over the checks.

## Consequences

M1 makes the model configurable per step, so every choice can be undone. If the sources turn out weak, finding goes back to Sonnet for about $0.10 more.
