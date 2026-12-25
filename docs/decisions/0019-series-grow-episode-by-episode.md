# 0019: Series grow episode by episode

- **Status:** proposed
- **Date:** 2026-12-25

## Context

A series should share its research, so that each episode costs a little less, and the project owner suggested about 20%. Nobody should pay for ten episodes and throw nine of them away. This is built in M3. It is decided now, because M1 stores the research it builds on.

## Options

- **Research and produce the whole series up front:** one consistent arc, but everything is paid before the listener has heard anything, and news gets old.
- **Research everything up front, produce episodes one by one:** cheaper per episode only if most of them are made.
- **Overview first, then grow (proposed):** research grows with each approved episode. The arc is less certain at the start.

## Decision

1. **The listener names a topic** and chooses a single episode or a series.
2. **A series starts with an overview episode.** With it comes a rough plan: three to six further episodes, each with a driving question and its estimated cost.
3. **The listener adjusts the plan** and approves the next episode. Nothing else is produced.
4. **Each further episode starts from the stored research.** The program checks what is missing or expired and looks up only that. The new claims join the shared research.
5. **Each episode ends with two or three directions for the next**, taken from questions the research left open. The plan is updated with them.

News episodes are complete in themselves, with fresh research and their own budget. If the listener comes back to a series later, it continues with the same research, as far as it is still current.

**Expiry stays as in [0010](0010-knowledge-expires.md).** Expired claims are only used to look back and are looked up again before they count as current. A series is finished six months after its last episode, then its claims expire normally.

**Sharing research between series** starts simply: claims already have a topic, so matching ones can be offered to another series of the same listener. Searching everything by meaning (RAG) follows the conditions in [0008](0008-structured-knowledge-rag-later.md).

## Consequences

By estimate, a further episode costs about $0.46 instead of $0.57, which is 20% less. The overview costs about 5 cents more because of the plan. From the second episode on, a series is cheaper than single episodes, see [costs](../costs.md). Much more than 20% is not possible, because writing and checking make up over 60% of the cost and cannot be shared.

The limit of $1.00 still applies to each episode. The app also shows what a series has cost so far.
