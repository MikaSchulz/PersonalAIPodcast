---
status: accepted
date: 2026-12-25
---

# 0023: One program that runs saved steps in order

## Context

This describes what has been built in M1 so far. [0003](0003-claude-api-with-fixed-steps.md) chose fixed steps, but not how they are held together. That was settled while building and never written down. An episode has many steps that cost money, and a run can stop at any of them: the limit is reached, a connection breaks, or the listener does not like the plan.

## Options

- **One program, steps in order, every result saved as a file (chosen):** easy to follow and to test. After a stop it goes on with the next step. Steps wait for each other.
- **A framework for AI agents or workflows:** brings repeating, saving and monitoring. Another large dependency that changes quickly, for a few steps in a fixed order.
- **Separate services with a queue:** steps run independently. More to operate, and errors are harder to trace.

## Decision

1. One Python program. `podcast/steps.py` runs the steps, `podcast/episode_store.py` saves each result under its own name. A step whose result exists is not repeated.
2. Steps get the earlier results and return their own. They do not know where files are kept.
3. Provider code stays in one module each: Claude in `podcast/ai.py`, web requests in `podcast/web.py`, storage in `podcast/episode_store.py`. The voice follows in M2.
4. Every AI call goes through the cost meter, so the limit holds for all steps.

## Consequences

- The same program runs on the computer and on Google Cloud ([0022](0022-episodes-as-cloud-run-jobs.md)).
- What a step saves is an interface: if its form changes, episodes started before may not be continued. The program says so instead of guessing.
- Waiting for one step after the other takes a few minutes. Only searches for opt-outs and feeds run side by side.
- We decide again if steps have to run on different machines or if several people work on one episode at once.
