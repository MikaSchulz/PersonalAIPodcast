---
status: proposed
date: 2026-12-25
---

# 0034: The style of an episode follows from properties of listener, topic and occasion

## Context

Six style comparisons and one complete run led to a way of telling the owner liked: connected blocks, the news first, short sentences, weekdays instead of dates. Each point was written into the instructions as a rule. The owner stopped that: these points fit a daily news episode for an informed listener, and they are wrong as rules for every episode. Someone new to a topic, a relaxed episode for the weekend, or a series that teaches something needs another way of telling.

[0030](0030-storyboard-first-checker-marks-writer-repairs.md) now separates the craft, which is the same for every episode, from the style, which is a file with a part for each step. Two styles exist, and a setting chooses between them. That is a switch with two positions. It does not answer how the right style for one listener and one episode is found.

The owner's idea: a kind of database of ways of speaking and kinds of podcasts. A few properties of the user, such as what they know, get a value each. The values are a point in a space, points near each other belong together, and the examples near the point lead to the prompt.

[0033](0033-a-concept-per-episode-fixed-craft.md) proposes that the planning step suggests concepts for a wish and the user chooses one. It leaves open what a concept is made of and how the app learns which one suits a listener.

Limits: the price per episode is at its limit ([costs](../costs.md)). Research is stored in a structured way and a vector search is added when it pays off ([0008](0008-structured-knowledge-rag-later.md)). Personal details stay out of this repository. Texts of broadcasters are not copied, and several of them exclude our use.

## Options

- **A: A short list of styles, chosen by a setting or a simple rule.** What exists now. Easy to test. Every listener who fits no style gets the wrong one, and each new style is written by hand as a whole.
- **B: The model invents the style for every episode** from the wish and the profile (the concept of 0033 on its own). Individual, and uses what the model knows about genres. Nothing can be compared between episodes, a good result cannot be repeated, and feedback has nothing to move.
- **C: Scales, a library of rated examples, and the nearest examples in the prompt.** Properties become values on a few scales. Every example passage in the library has values on the same scales. The prompt gets the values in words and the examples nearest to them, and the model fills what lies between.
- **D: Like C, but with embeddings and a vector search from the start.** Texts are turned into vectors by a model, and the search compares those. Finds similar things without anyone defining scales. Nobody can say why an example was chosen, the vectors cost a call each, and with a few dozen examples there is nothing to search that a loop does not find.

## Decision

C, in steps, with the search behind an interface so that D can replace it. To be planned in [#66](https://github.com/MikaSchulz/PersonalAIPodcast/issues/66). Nothing is built with this decision.

**What goes in: properties.** Only what changes how an episode should sound, and what the app knows or can ask in one tap:

| Property | Where it comes from |
| --- | --- |
| Prior knowledge of this topic: new, follows it, works in it | the profile, per topic area, corrected by feedback |
| Purpose: keep up, understand, decide something, be entertained | the order |
| Occasion: daily, weekly, once, part of a series | the order |
| Time and attention: on the way, or sitting down for it | the order, the length |
| Kind of material: events of the day, a development, a timeless subject | the plan of the episode |
| How serious the subject is | the plan of the episode |

**What comes out: values on scales.** A style is a point on about eight scales, each from 1 to 5 with a sentence per step that says what it means for the text:

- density: how many facts per minute
- explanation: how much is explained, from nothing to every term
- sentence build: from main clauses to longer spoken periods
- conversation: from one host telling in blocks to a real exchange
- assessment: from report only to hosts who take positions
- distance: from formal to personal, including whether the listener is addressed
- pace: how long the episode stays with one thing
- lightness: from none to humour where the subject allows it

Some things are no scale and follow directly from a property: days as weekdays only if the episode is tied to a day, the form with short news only for an overview.

**From properties to values** is a table in the code, readable and testable: "follows the news" sets explanation to 1 or 2, "new to it" to 4. "Daily, on the way" raises density and lowers pace. A serious subject caps lightness at 1 whatever else is set, which keeps tact a rule and not a taste. The table is our first guess and will be wrong in places. That is why the next two parts exist.

**The library.** Each entry is a passage of half a minute to a minute on an invented topic, its values on the scales, the kind of programme it comes from in a few words, and a rating. Entries are written with the model's knowledge of genres, several per region of the space, and only passages a human has read and rated go in. The two styles of 0030 become the first entries. The prompt gets the target values in words, the two or three nearest entries, and the instruction to take the way of telling from them and nothing else. Where the target lies between entries, the model fills the gap, which is what it is good at. No passage from a real programme is stored.

**Feedback moves the point.** "Too simple", "too dense", "too much talk" after an episode moves that listener's values a step, stored in their private profile. A wish in words ("more like a conversation among friends") is translated to values once and shown before it is confirmed, so the user can give a precise prompt without it reaching the writer unchecked ([0011](0011-free-wish-fixed-order.md)). A series keeps its values from episode to episode.

**How this meets 0033.** A concept becomes a point on the scales plus the situation and the people who speak. The planning step proposes two or three concepts as clearly different points near the target. The user picks one or changes it, and the app stores what was picked. So the model's knowledge of genres supplies the proposals, and the scales make them comparable and repeatable.

**The search.** With eight scales and some dozens of entries, the nearest entries are found by a weighted distance in a few lines of code: exact, free, and one can read why an entry was chosen. The library is one interface, `nearest(values, count)`. Embeddings and a vector search, for example the one in Firestore, replace what is behind it when one of these arrives: wishes in free text are matched to entries directly, the library grows to hundreds of entries, or entries are made from what users write. Then 0008 applies as for research.

**What we do not ask for.** No academic degree, age or profession as input for the style. A degree says little about what someone knows of this topic, a physician can be new to defence policy. It is personal data we do not need, and sorting people by degree is the talking down we want to avoid. Prior knowledge per topic carries what a degree was meant to say. The owner suggested the degree as an example. This point is an open question for the owner.

## Consequences

- The instructions keep only the craft. How an episode sounds becomes data that can be measured against what listeners say.
- The work moves to the library: its entries decide the quality, and each has to be read by a human. A dozen rated entries is the smallest useful start.
- Examples written by a model can carry the tone we want to leave. Rating by a human is the guard, and an entry the owner dislikes is a useful negative example to keep out of the prompt.
- Cost: two or three example passages are about 800 tokens of input in each of four steps, under one cent per episode at the current prices. Translating a wish to values is one short call. To be calculated again in the follow-up issues.
- The values of a listener are personal and stay in the private profile. The library and the table are public and contain only invented topics.
- How we know it works: blind comparisons as for the first style, with the same claims told for two different points, and the ratings after real episodes.
- Order of building, each its own issue after approval: the scales with their sentences, the two existing styles as entries, the table, the proposals of 0033 as points, feedback. The style setting of 0030 goes when the table exists.
