# 0014: Sign in to Claude without a stored key

- **Status:** proposed
- **Date:** 2026-12-25

## Context

The AI steps need access to the Claude API. [0013](0013-produce-on-own-computer-first.md) planned an API key in the local `.env` file. Such a key stays valid until someone deletes it, and it can end up in a commit or a chat by mistake. The project owner asked whether it works without one. Anthropic recommends a way depending on where the code runs.

## Options

- **API key:** works everywhere and with every tool. A lasting secret that has to be stored, protected and replaced.
- **Browser sign-in with Anthropic's `ant` program:** [recommended for one's own computer](https://platform.claude.com/docs/en/manage-claude/authentication). No key to create or copy, only short-lived tokens. Needs an extra program and a new sign-in every few weeks, and it does not work on a server.
- **Workload Identity Federation:** [recommended for servers and CI](https://platform.claude.com/docs/en/manage-claude/workload-identity-federation), [Google Cloud](https://platform.claude.com/docs/en/manage-claude/wif-providers/gcp) included. The server proves who it is, nothing secret is stored. Needs some setup in the Console and is not meant for a personal computer.

## Decision

- **On the owner's computer, for trying things out:** `ant auth login`.
- **On Google Cloud:** Workload Identity Federation.

On a computer, the code creates the client without a key and Anthropic's SDK finds the sign-in. On Google Cloud, a few extra lines hand over the token that Google issues to the program. They are added together with the move there. A key still works, but we do not ask for one.

## Consequences

- Usage is billed to the organization chosen at sign-in. [API credit from a subscription](https://platform.claude.com/docs/en/about-claude/api-credits-for-subscribers) belongs to exactly one organization and counts for all its workspaces, so this one has to be chosen.
- A set `ANTHROPIC_API_KEY`, also in `.env`, silently wins over the sign-in. That is why it is commented out in `.env.example`.
- If Claude Code's own sign-in expires, it can switch to this one and be billed to the Console organization. The README warns about it.
- That Workload Identity Federation works from Cloud Run is taken from the documentation and gets tested with the move there.
