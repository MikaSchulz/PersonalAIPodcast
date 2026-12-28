---
status: proposed
date: 2026-12-26
---

# 0037: Write an episode as short pieces, each by the listener's private writing guide

## Context

The owner's writing guide was worked out and rated on single short pieces: one story, planned, checked against the material, written, checked again. It is private ([podcast/guide.py](../../podcast/guide.py) reads it from a folder or from Firestore) and this repository is public. The script steps of [0030](0030-storyboard-first-checker-marks-writer-repairs.md) write a whole episode at once and have their own instructions, so they cannot use the guide as it was tried.

## Options

- **A: Put the guide's texts into the storyboard steps.** One way to make an episode. But the guide was never tried on a whole episode, and its wording would have to change.
- **B: Build the orders in the program, with the names of the guide's parts in the code.** Simple. But which parts and scales exist and how they are joined is itself part of the private guide, and every change to it would need a change here.
- **C: The program knows only the steps; the guide brings a recipe.** The recipe is one more part of the guide. It names, for each step, the parts, scale values and supplied fields that make up the order. The program fills it in and sends it.

## Decision

C. With a guide and a brief (`private/brief.yaml`), an episode is made of pieces: one call picks the stories and their claims, then each story goes through plan, check, correction if the check asks for one, writing, check, correction. A corrected text is checked again; how often it is corrected is in [0038](0038-fact-sheet-and-rules-per-piece.md), and what stays open is shown with the piece. Every order is put together word for word by the recipe, so a piece is made exactly the way the guide was tried. Without guide or brief the storyboard steps of 0030 stay in use.

The recipe can also tell a piece its place in the episode and which speaker begins (`number`, `count`, `begins`). The program lets the speaker begin who did not have the last word, so that one speaker can tell a whole story and the other the next.

A choice in the guide can bring starting values for scales (`startwerte`) and take others away (`entfaellt`); what the brief sets goes first. Every order is put together once before anything is paid for the pieces, so a brief that does not fit the guide is refused early.

Every finished piece is measured without AI: sentence lengths, readability, numbers, repeated sentence starts, speaking time at a stretch. The program reports, and names what is beyond the `limits` of the guide. The numbers are part of the private guide, since they come from texts its owner liked. The writer is not given the numbers: a fixed target makes texts uniform, and these values describe a text without saying whether it is good. If the guide has an order for it, only the sentences that stand out are reworded, once, and put in by the program, so the rest stays word for word. New wording is dropped if it does not help or if the check against the material finds anything in it. Rejected: rewriting the whole piece, which costs far more and changes what was fine; only reporting, which leaves the work to the owner. Left out are values that need a language model or a dictionary to be right: share of content words, names, Flesch with its syllables.

Only the story choice ([pieces.md](../../podcast/prompts/pieces.md)) and the fact sheet ([0038](0038-fact-sheet-and-rules-per-piece.md)) have their instructions here; they say nothing about how a piece is told.

## Consequences

- The guide can change without a change to the program, and nothing of it is in this repository. The tests use a made-up guide.
- A guide without a recipe, or a brief with a value the guide has no wording for, stops the run before a piece is paid.
- There are two ways to make an episode until one of them is dropped. We decide after the first episodes made of pieces have been read.
- Nothing greets the listener, leads from one piece to the next or closes the episode yet, and such a script is not voiced. That is the next step.
- One brief holds one kind of piece for the whole episode. Choosing the kind per story comes later.
- The cost estimate shown before a run still assumes the storyboard steps. The limit per episode holds for both ways. See [costs](../costs.md).
