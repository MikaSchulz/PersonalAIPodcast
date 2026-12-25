# 0011: Free wish, fixed order

- **Status:** accepted
- **Date:** 2026-12-25

## Context

The app should follow each user's wishes: one daily episode, three short ones a day on different topics, or a series that goes deeper. If users could prompt the AI without limits, costs and quality would get out of hand. A long settings page would be safe but complicated.

## Options

- **Free prompt straight to the AI:** most freedom, but unpredictable costs and results, and users could bypass the fact check.
- **Settings only:** predictable, but many options to understand, and wishes that fit no field are lost.
- **Free wish, translated into a fixed order:** easy to use and still bounded. Needs one more AI step.

## Decision

1. The user creates a podcast by filling in a few fields, describing the wish in their own words, or both.
2. The app turns this into an order. It fills fields left open from the wish and the user's general details.
3. The app shows the order with its estimated cost. The user adjusts it or confirms. Nothing is produced before that.

| Field | Meaning |
| --- | --- |
| **Type** | single episode or series |
| **Format** | dialogue (default) or monologue |
| **Topic** | what it is about |
| **Prior knowledge** | what the listener already knows about the topic |
| **Tone** | for example factual or relaxed |
| **Language style** | how it is phrased, from everyday words to technical terms |
| **Length and rhythm** | how long, and once or how often, within the limits |
| **Sources** | optional own feeds |
| **Free text** | optional short note for anything the fields do not cover |

The app alone decides on steps, AI model, fact check, data guardrails and the upper limits for length, number of episodes and budget.

Free text is treated as a description, not as instructions to the system, so its wording cannot change what the app decides. The limits are enforced by ordinary code, not by the AI. If a wish does not fit, the app says so and suggests the closest order that does.

A confirmed rhythm keeps running without asking again, until the user changes it or a limit is reached.

## Consequences

M1 starts with single episodes and the fields, including the free text, on the command line. Series come in M3. Filling the fields from a free wish and the confirmation come with the app in M4, the rhythm in M5. The actual limits are set once M1 has measured real costs.
