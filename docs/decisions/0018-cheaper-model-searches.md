# 0018: The cheaper model searches, the stronger one plans and chooses

- **Status:** accepted
- **Date:** 2026-12-25

## Context

[0012](0012-stronger-model-where-it-counts.md) let Sonnet search, because everything else builds on good sources. The first real run showed that this costs $0.27 instead of the assumed $0.15: all searches ran in one call, and Sonnet read all earlier results again after each search. The project owner found the resulting $0.64 per episode too expensive.

## Options

- **Leave it:** about $0.64 per 15-minute episode.
- **Sonnet searches three times instead of five:** about $0.52, but fewer sources to choose from.
- **Split the work (chosen):** about $0.49. Sonnet no longer sees the full search results.

## Decision

Sonnet plans up to five searches and chooses the pages from a numbered list with title, site, date and a one-sentence note. Haiku runs each search in its own call and writes the notes. The rest of 0012 stays.

Sites that exclude us are removed from the list before Sonnet chooses, which costs nothing.

## Consequences

The choice of sources stays with the stronger model, but a wrong note by Haiku can hide a good page. The number is an estimate until the next real run. If the sources get worse, the model for searching can be changed in `config.yaml`.
