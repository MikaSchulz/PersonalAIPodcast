# 0008: Store research in a structured way, add RAG when it pays off

- **Status:** proposed
- **Date:** 2026-12-25

## Context

Research for one episode can be useful for later ones, and one day for other listeners with similar topics. Retrieval-augmented generation (RAG) would find the matching pieces in a growing collection and hand them to the model. It should be possible to add this later without rebuilding the app.

## Options

- **Store finished episodes only:** simplest, but the research behind them is lost and would have to be repeated.
- **Store structured research now, search later:** little extra work, because the fact check needs the same data. No semantic search at first.
- **Build RAG right away:** ready for many users, but adds an embedding model, an index and quality tests before there is enough data to search.

## Decision

From M1 on, every dossier is stored as structured data. Each claim is its own entry with a stable ID, topic, type, publication date, source link and the episode it was used in. Three rules keep RAG easy to add:

1. Steps ask one interface for earlier knowledge. At first it returns the dossiers of the same series; later it can search everything.
2. General knowledge and personal details such as knowledge level and interests are stored separately, so the former could be shared one day.
3. We keep claims in our own words with a link to the source, not full articles. Article texts are only held while an episode is being created. The full rules are in [0009](0009-guardrails-for-stored-data.md).

## Consequences

An index can be built at any time from the stored claims. How long claims are kept is set in [0010](0010-knowledge-expires.md).

We decide again when one of these happens:

- Earlier dossiers no longer fit into a prompt at reasonable cost. As a reference, Anthropic [considers RAG unnecessary](https://www.anthropic.com/engineering/contextual-retrieval) below about 200,000 tokens, roughly 500 pages.
- Episodes should draw on knowledge from other series.
- Several users have similar topics. Copyright then needs a proper legal check, also for sharing episodes.
