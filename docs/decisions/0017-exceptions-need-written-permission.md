# 0017: Opt-outs stay strict, exceptions need written permission

- **Status:** accepted
- **Date:** 2026-12-25

## Context

[0009](0009-guardrails-for-stored-data.md) skips every site that excludes automated use or whose rules are unclear. In the first real run, 9 of 11 pages dropped out that way. Many news sites only block ClaudeBot, which collects training data, and some permit other uses in words. The findings per site are in [sources](../sources.md).

## Options

- **Strict without exceptions:** simplest, but also closes sites that permit our use.
- **Strict, with exceptions where the site itself permits our use in writing (chosen):** a few more sites, each with proof.
- **Do not count blocks of ClaudeBot:** about 15 more sites. Rejected, because such a block may be meant as a no to any use by AI.

## Decision

The check from 0009 stays as it is. An exception needs a written permission by the site that covers our use, and all its conditions must be met. Each one is documented in [sources](../sources.md) with its conditions. Sites that forbid our use in words are never used, even if their rules for bots would allow it.

## Consequences

Episodes about the news rely mostly on open sites. There is no exception yet: the Tagesschau was the first candidate, but it is not clear whether all its conditions are met. We decide again if open sites turn out not to be enough. This is not legal advice.
