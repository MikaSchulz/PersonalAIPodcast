---
status: accepted
date: 2026-12-25
---

# 0024: Structurizr as the one source for the architecture

## Context

The architecture should be shown in C4 diagrams in which you can jump from element to element, to the code and to the decisions. This has to work on the owner's computer too. The Mac and the cloud must not drift apart in the diagrams, and nothing should be maintained twice.

## Options

- **Structurizr (chosen):** made by the inventor of C4. One text file describes the podcast once, and all diagrams are drawn from it. It shows our decisions next to the diagrams. Free to use locally. Needs Docker or Java, and GitHub shows only the text, not the diagrams.
- **Mermaid in Markdown:** GitHub draws it without any tool. But each diagram is written separately, so they can contradict each other, and clicking in diagrams does [not work for everyone on GitHub](https://github.com/orgs/community/discussions/46096).
- **Mermaid plus a web page of our own:** clicking works, but we would have to maintain the page.

## Decision

[docs/workspace.dsl](../workspace.dsl) is the only source for the diagrams. The Mac and the cloud are two places where the same parts run, not two separate drawings. [architecture.md](../architecture.md) explains how to open it and holds what does not fit into a diagram.

Decisions start with `status` and `date` in a header block, so that Structurizr can read them. This changes only the form of the older decisions, not their content.

The Docker version of Structurizr is pinned. The Java file is always the newest one.

## Consequences

- The tests compare the model with the code: a missing module, a wrong connection or a dead link inside the repo fails. Links to other sites are not checked, because the tests need no network. Every pull request also checks that Structurizr can read the file.
- Without Docker or Java there are no diagrams. If that becomes a nuisance, Structurizr can export a web page that runs without it.
- The file is plain text and can be exported to Mermaid and other formats, so leaving is easy.
- We decide again if the local version is no longer free or no longer maintained.
