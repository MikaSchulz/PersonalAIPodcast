---
status: accepted
date: 2026-12-25
---

# 0026: Remove the old daily podcast now, keep the voice

## Context

The project started as a daily news podcast. It has been switched off since September 2026, and the new program shares no code with it. Its code, settings, packages and setup guide still made up a large part of the repo and described a different product. [0006](0006-episodes-in-a-private-bucket.md) wanted to keep the upload to Google Drive until the app replaces it, and the architecture page planned the removal for M2.

## Options

- **Remove it now, keep the voice (chosen):** the repo only shows what is used or planned. There is no way to make an audio episode until M2.
- **Remove it in M2, as planned:** one could switch the daily podcast on again until then. Nobody does, and every change has to work around it.
- **Move it to an archive folder:** easy to look up, but it stays in searches, packages and checks. Git keeps the history anyway.

## Decision

Workflow, headlines, script and Google Drive upload go, together with their settings, tests and packages. `podcast/tts.py` stays with its tests and settings, because M2 needs the same voice ([0004](0004-keep-current-google-voice.md)). The rest of 0006 stands.

## Consequences

- The last state with the daily podcast is [f25d9d0](https://github.com/MikaSchulz/PersonalAIPodcast/tree/f25d9d0).
- The program no longer reads a `.env` file. An API key left there can no longer win over the sign-in without notice, which [0014](0014-sign-in-without-a-stored-key.md) warned about. A key set in the terminal still wins.
- How the first audio episodes of M2 get to the phone before the app exists is decided in M2.
- Two secrets stored for the old workflow on GitHub are no longer needed: `CLAUDE_CODE_OAUTH_TOKEN` and `GOOGLE_OAUTH_TOKEN_JSON`. Only the owner can delete them. `GOOGLE_SERVICE_ACCOUNT_JSON` stays until the listening sample ([#15](https://github.com/MikaSchulz/PersonalAIPodcast/issues/15)) is done.
