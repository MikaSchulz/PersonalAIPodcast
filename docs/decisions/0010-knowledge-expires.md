# 0010: Stored knowledge expires, listening history avoids repetition

- **Status:** proposed
- **Date:** 2026-12-25

## Context

News ages quickly, and new models already know much of what happened before their training ended. Keeping everything forever costs effort and risks presenting old news as current. At the same time, the podcast should not tell a listener the same thing twice.

## Options

- **Keep everything:** complete, but grows endlessly and mixes old with new.
- **Hide everything older than the model's training cutoff:** simple, but models know the months before the cutoff only thinly, and running series would lose their basis.
- **Expire by type of information:** a little more work when storing, fits how fast things change.

## Decision

Each stored claim gets a type when it is saved:

| Type | Example | Counts as current for |
| --- | --- | --- |
| Fast-moving | prices, daily news | about 2 weeks |
| Development | products, companies, laws | at most about 6 months |
| Basics | how a battery works | not stored, the model knows them |

- **Superseded:** if a newer report contradicts a claim, the old one expires at once and the new one refers to it.
- **After expiry:** expired claims are deleted. Exception: claims a running series builds on stay as long as the series runs, and are only used to look back, never as the current state.
- **Finished episodes** keep their script and source list, including sources for basics, so every episode stays verifiable.

What a listener has heard is stored separately in their profile and does not expire with the claims:

- Topics already heard are not repeated, unless there is a new development.
- The app can point out that an episode on a topic already exists.
- If the listener explicitly asks for another episode on a topic, they always get it. The history informs, it never blocks.

## Consequences

The collection stays small, so RAG (see [0008](0008-structured-knowledge-rag-later.md)) will probably be needed later or not at all. The periods are starting values in the settings and are adjusted with experience in M3.
