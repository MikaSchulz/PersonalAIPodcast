# 0005: Tasks in GitHub issues and milestones

- **Status:** proposed
- **Date:** 2026-12-25

## Context

The plan needs tasks whose status both human and AI can see at any time. The repo is public.

## Options

- **GitHub issues and milestones:** linked directly to branches and pull requests, readable for Claude, no extra tool. Tasks are publicly visible.
- **Task list in the repo:** simple, but every status change is a commit.
- **Todoist or MeisterTask:** good for everyday life, but not connected to the code.

## Decision

One GitHub milestone per milestone in the plan, one issue per task. Only the current and the next milestone are broken down. The label `human` marks tasks only the human can do.

## Consequences

Progress is visible per milestone, and a merge closes its task. Personal details do not belong in issues.
