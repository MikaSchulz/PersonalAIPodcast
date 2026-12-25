# 0011: Free wish, fixed order

- **Status:** proposed
- **Date:** 2026-12-25

## Context

The app should follow each user's wishes: one daily episode, three short ones a day on different topics, or a series that goes deeper. If users could prompt the AI without limits, costs and quality would get out of hand. A long settings page would be safe but complicated.

## Options

- **Free prompt straight to the AI:** most freedom, but unpredictable costs and results, and users could bypass the fact check.
- **Settings only:** predictable, but many options to understand, and wishes that fit no field are lost.
- **Free wish, translated into a fixed order:** easy to use and still bounded. Needs one more AI step.

## Decision

1. The user describes the wish in their own words, typed or spoken.
2. The app turns it into an order with a few fields: topic, prior knowledge, length, tone, rhythm and sources.
3. The app shows the order with its estimated cost. The user adjusts fields or confirms. Nothing is produced before that.

| The user decides | The app decides |
| --- | --- |
| topic, prior knowledge, tone, sources | steps, AI model, fact check, data guardrails |
| length and rhythm, within the limits | upper limits for length, number of episodes and budget |

The wish is treated as a description, not as instructions to the system, so its wording cannot change the right-hand column. The limits are enforced by ordinary code, not by the AI. If a wish does not fit, the app says so and suggests the closest order that does.

A confirmed rhythm keeps running without asking again, until the user changes it or a limit is reached.

## Consequences

M1 starts with the fields on the command line. The free wish and the confirmation come with the app in M4, the rhythm in M5. The actual limits are set once M1 has measured real costs.
