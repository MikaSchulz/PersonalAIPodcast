# 0003: Claude API with fixed steps instead of an agent in a sandbox

- **Status:** proposed
- **Date:** 2026-12-25

## Context

For an episode, the AI has to search the web, read full articles, write a script and check facts. This should be cheap, have a hard limit and not depend on a personal Claude login.

## Options

- **Claude API with fixed steps:** web search and page fetching run at Anthropic. Each step can use its own model. Less freedom than an agent.
- **Claude Managed Agents:** agent and sandbox, run by Anthropic. Still in beta, [$0.08 per hour of runtime](https://platform.claude.com/docs/en/about-claude/pricing) on top, usage harder to predict.
- **Claude Agent SDK on Cloud Run:** the technology behind Claude Code, but we operate and secure it ourselves.
- **Vertex AI:** everything on one Google bill. Claude cannot fetch web pages there, and Anthropic API credit does not apply.

## Decision

Claude API with fixed steps: research, write, check quality, check facts. Ordinary code fetches feeds, removes duplicates and assembles the audio. A sandbox is needed when the AI runs programs itself, which does not happen here. We start with Haiku 5.5 for reading and Sonnet 5.6 for writing and checking.

## Consequences

Estimated AI cost is $0.40 per 15-minute episode, and it could be twice that. The quality check with one revision comes on top, probably less than $0.10. M1 measures both. Each step can be tested on its own.

We decide again if research with fixed steps stays too shallow, or if the AI should run its own analyses.
