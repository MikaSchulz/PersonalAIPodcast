---
status: accepted
date: 2026-12-26
---

# 0035: Real episodes as private style references

## Context

We guess how a good podcast sounds and correct the guess in rounds. Real episodes that the owner likes would give the writer measured values and a clear structure to follow. That needs transcripts, but [0009](0009-guardrails-for-stored-data.md) keeps only our own words and skips sources that opt out of text and data mining.

## Options

- **Delete each transcript after measuring:** closest to 0009, but every new question to an example means transcribing it again.
- **Keep transcripts and give all of them to the AI:** learns the most, but ignores shows that exclude AI.
- **Keep transcripts on the owner's computer, and respect opt-outs for the AI (chosen).**

## Decision

1. **Only episodes the owner picks by hand,** one at a time. They come from the public feed of the show. Nothing but the title is loaded from Spotify, whose audio is copy-protected. The audio is deleted after transcribing.
2. **Transcripts stay on the owner's computer,** in `private/`. They never go to GitHub, to the cloud or into the knowledge of the app.
3. **An AI may only read a transcript if nothing stands against it.** The program checks the show's website and feed as in 0009. If a show opts out, forbids it or its rules are unclear, only the measurements and the owner's own notes are used from it.
4. **What goes into the repo** is a description of a style (structure, opening, handovers, sentence length, pace, keywords) and examples newly written on our own topics. Slightly reworded passages do not count as new, because they stay too close to the original. Neither the transcripts nor the list of shows go in.
5. **"Training" means** that the AI gets the description and the examples as a model when it writes. No AI model is changed.

6. **Who is who is worked out locally,** from the sound of the voices and from how long and where they are heard. What the voice model returns for a voice is only used for comparing within one episode and never saved.

Transcribing runs on the owner's computer with sherpa-onnx and costs nothing. Whisper turbo made about as many mistakes in our test, but took five times as long, see [costs](../costs.md). Newer tools for Apple's own processors do not run on the owner's Intel Mac.

This is an exception to points 1 and 2 of 0009, only for these examples. Everything else in 0009 stays.

## Consequences

- The code is in its own folder, `references/`, and its packages in their own list. Episodes do not depend on it.
- Shows that exist only on Spotify cannot be used.
- The check reads the rules for bots, not the terms in words. Before a transcript is given to an AI, somebody has to look at the terms of the show.
- German law allows single copies for private use ([Section 53 UrhG](https://www.gesetze-im-internet.de/urhg/__53.html)). Whether that covers this use is our reading, not legal advice. Before anyone else uses the app, it is looked at again.
