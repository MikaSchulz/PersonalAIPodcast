# 0001: Record decisions as ADRs

- **Status:** accepted
- **Date:** 2026-12-25

## Context

The podcast grew through many small adjustments. Why something was built a certain way is only found in commits and comments. From now on a human and an AI take turns working on it, and an AI starts every session without memory.

## Options

- **Commits and issues only:** no extra effort, but reasons are hard to find later.
- **Wiki or external document:** easy to read, but drifts away from the code.
- **ADRs in the repo:** short files next to the code, versioned and readable for the AI.

## Decision

Key decisions are kept as numbered ADRs in `docs/decisions`.

## Consequences

Reasons stay findable, and new sessions can read them. In return, each key decision costs a few minutes of writing.
