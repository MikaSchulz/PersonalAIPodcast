---
status: accepted
date: 2026-12-25
---

# 0028: Exchangeable access to the AI, with local tests on the Claude plan

## Context

Every AI step is paid with API credit, also when the owner only tries something out on their own computer. The owner's Claude plan includes Claude Code, which can be called by a program with `claude -p`. That [counts against the limits of the plan](https://support.claude.com/en/articles/15036540-use-the-claude-agent-sdk-with-your-claude-plan), not against API credit. The architecture must not suffer from it: the way to the AI should be exchangeable.

A plan is meant for [ordinary, individual use](https://code.claude.com/docs/en/legal-and-compliance). Requests of other users must not go through it.

## Options

- **Only the API, as today:** one way, nothing new to maintain. Every test costs credit.
- **Steps without web access on the plan, search and reading on the API (chosen):** saves the expensive steps and keeps the rules for sites. Two ways to maintain, and a test with research still costs some credit.
- **Everything on the plan:** saves about $0.17 more per run. But in Claude Code [the model itself fills in the blocked sites, and one search call can start up to eight searches](https://code.claude.com/docs/en/tools-reference#websearch-tool-behavior). Our rules for sites that exclude us ([0017](0017-exceptions-need-written-permission.md)) would only be a request to the model.
- **Agent SDK for Python instead of the command:** same sign-in and limits, but one more dependency. Worth it only if the command turns out to be too limited.

## Decision

**One port, two adapters.** The steps only know the port.

| Module | Role |
| --- | --- |
| `podcast/ai.py` | the port: `ask()`, its answer and its errors, free of any provider |
| `podcast/claude_api.py` | adapter for the Claude API, today's code moved |
| `podcast/claude_code.py` | adapter for Claude Code on the plan |

1. **`ask()` keeps its parameters.** Only `research.py` changes a little: it says "search without these sites" or "read this page", and the adapter turns that into Anthropic's tools.
2. **`--ai plan` on the command line chooses the plan for one run.** Without it, a new episode runs on the API. The episode remembers its way, so `continue` follows it, and going from the plan to the API takes an explicit `--ai api`. The choice is not in `config.yaml`, because the cloud uses the same file.
3. **With `--ai plan`, calls with web tools still go to the API**, all others to Claude Code.
4. **Never on Google Cloud:** the adapter refuses to start there.
5. **Never on credit by accident:** Claude Code gets only the few environment variables it needs. Before the first call, the program asks `claude auth status` in the same environment and accepts nothing but a sign-in to a plan. If that is missing or the limit of the plan is reached, the run stops and can be continued later. It never switches to the API on its own.
6. **Nothing from the computer gets in:** Claude Code runs without tools, in an empty folder, without CLAUDE.md, hooks, skills, MCP servers and settings.
7. **Costs:** a plan call is recorded with what it would have cost on the API and marked as paid by the plan. The limit of $1.00 counts both, so a test stops at about the same point as a real run. The report shows both sums. The highest possible cost before a call is estimated from the length of the text, because counting tokens needs the API sign-in. Repeated attempts inside Claude Code are limited and included.
8. **The same tests run against both adapters** with stand-ins: answer, JSON, incomplete answer, errors and recorded cost. Tests of its own cover the command, the environment and the sign-in of Claude Code.

This amends three decisions: in [0023](0023-one-program-with-saved-steps.md), Claude gets one module per way instead of one in total. [0014](0014-sign-in-without-a-stored-key.md) gets a second sign-in for tests on the owner's computer. [0003](0003-claude-api-with-fixed-steps.md) stays true for real episodes: they do not depend on a personal login.

Voice and storage get a port when a second way is really built. Moving everything into layers now would touch every file without a benefit.

## What was checked

On 25 December 2026 with Claude Code 2.1.358 against a stand-in for the API on the same computer, so without a real answer and without cost:

| Question | Result |
| --- | --- |
| Does `--safe-mode` keep out CLAUDE.md and hooks? | Yes. Without it, both reached the request |
| Is `--safe-mode` enough against an API key? | **No.** A key in the user's Claude Code settings was still used. With `--setting-sources ""` it was not |
| What if the sign-in to the plan is missing? | **Claude Code uses the sign-in of `ant` ([0014](0014-sign-in-without-a-stored-key.md)), which costs credit.** With `ANTHROPIC_CONFIG_DIR` pointing to an empty folder, it stops instead. API keys and tokens have to be removed from its environment too |
| Can a key get in that Claude Code saved itself at a sign-in to the Console? | **Yes, despite all of the above.** `claude auth status` shows it as `api_key`, so the check before the first call is necessary |
| Can the length of an answer be limited? | Yes, with `CLAUDE_CODE_MAX_OUTPUT_TOKENS`. Otherwise it is 128,000 tokens |
| Does JSON in a given form work? | Yes, but as a tool call that is repeated if it is missing. The API guarantees the form itself |
| Is the request the same as on the API? | No. Claude Code adds a sentence about itself and a section about the computer |

`--bare` is no alternative, because it [does not use the sign-in to the plan](https://code.claude.com/docs/en/headless#start-faster-with-bare-mode).

## Consequences

- In the last finished research run ([measured values](../costs.md)), $0.27 of $0.43 would have gone to the plan. The steps still to be built, about $0.35 per episode, would too. Trying the script on a saved dossier then needs no API credit.
- Tests use up the limits that the owner also needs for other work with Claude.
- If [usage credits](https://support.claude.com/en/articles/12429409-manage-usage-credits-for-paid-claude-plans) are switched on in the Claude account, Claude Code goes on for money when the limit is reached. The program cannot rule that out, so they have to be off.
- Results can differ a little from the API. Before a change goes to the cloud, it needs one run on the API.
- **Not tested yet:** a real call on the plan, and what `claude auth status` reports for it on a Mac. That is the first step on the owner's computer. If the sign-in does not work with these settings, we decide again.
- An update of Claude Code can change its behaviour. The program records the version it used.
- We decide again if Anthropic changes how `claude -p` counts, or if Claude Code can block sites reliably.

## Added while building it, on 25 December 2026

The decision above stays as it was accepted. This is what building and the first real call showed:

| Question | Result |
| --- | --- |
| Does a real call on the plan work with these settings? | Yes. One small call on the owner's Mac with Claude Code 2.1.358 gave JSON in the wanted form. `claude auth status` reports `claude.ai` as sign-in and no API key. Longer answers and a reached limit have not been tried |
| Can text from the web bring in files from the computer? | **Yes, against point 6.** `@~/file.txt` in the text added that file, even without tools and with `--safe-mode`. `CLAUDE_CODE_DISABLE_ATTACHMENTS=1` stops it, so the program always sets it |
| Does anything personal still get in? | **Yes, one exception to point 6.** Claude Code adds the email address of the signed-in account to every call, with the note to keep it private. We found no documented way to switch it off. It goes to Anthropic, which knows it from the account. It is not saved with the episode, unless the model repeated it in an answer |
| What does an answer cost that broke off? | Unknown, so it counts with the highest possible cost |
