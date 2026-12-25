---
status: accepted
date: 2026-12-25
---

# 0025: Show the diagrams on GitHub Pages

## Context

[0024](0024-structurizr-for-the-architecture.md) makes Structurizr the one source for the diagrams, but it has to run to see them. The owner wants to look at them without starting anything, and jumping between the boxes should keep working.

## Options

- **GitHub Pages (chosen):** free for a public repo, everything stays clickable, works on the phone, and updates itself. The page is public.
- **GitHub wiki:** close to the code, but it only takes pictures. Jumping would be lost.
- **Exported page in the repo:** always there, but generated files would have to be committed with every change and could be outdated.
- **Only local:** nothing public, but the diagrams have to be exported first.

## Decision

A script turns the model into a web page with Structurizr's own export and adds a menu and tapping on the phone. A workflow publishes the page after every change on `main`. The same script makes the page as a local file.

The page contains only what is in the public repo anyway. It asks search engines not to list it.

## Consequences

- Nobody has to start Structurizr to look at the diagrams. It is still handy while changing the model.
- The page is simpler than Structurizr: decisions open on GitHub, and there is no search.
- Every pull request builds the page, so a broken model is noticed before the merge.
- If the repo becomes private, Pages needs a paid plan or another place, and we decide again.
