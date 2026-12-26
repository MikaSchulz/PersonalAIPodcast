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

C, in steps, with the search behind an interface so that D can replace it. To be planned in [#66](https://github.com/MikaSchulz/PersonalAIPodcast/issues/66). The owner approved building the first four steps of [the design](../style-profile.md#5-build-steps) before accepting this decision, to see whether the selection works. Two things came out differently in the build: a profile also says when it fits (material, occasion, knowledge, purpose, the shape someone asks for), because a story, a course and a dispute differ in their build more than on the scales, and not fitting costs more than a distance on the scales. And the AI only describes the wish, code picks the profile.

**What goes in: properties.** Only what changes how an episode should sound, and what the app knows or can ask in one tap:

| Property | Where it comes from |
| --- | --- |
| Prior knowledge of this topic: new, follows it, works in it | the profile, per topic area, corrected by feedback |
| Purpose: keep up, understand, decide something, get something done, be entertained | the order |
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

**No collection of real podcasts.** The owner's hypothesis, which we share: the model has read more spoken programmes than we could ever collect, so the style is in it already, and the task is to steer it there. A bulk import would add cost, questions of licence and nothing the model lacks. What steers: naming the kind of programme, a short passage in the target style, and above all a pair "not like this, because ..., but like this" on the same content. An entry of the library is therefore such a pair with its reason, not only a good example. The style for news has the first one. Text from a real programme goes in only with a licence that allows it. Otherwise we note its traits: sentence length, how long one host speaks, how a piece is built.

**No training of our own.** Nothing is trained and no model is fitted. The writer is a large model that takes a style from a few examples in its prompt. In a study on imitating personal writing styles, fewer than ten examples per author in the prompt did better than a smaller model fine-tuned for it ([study](https://arxiv.org/pdf/2502.08972), as summarised for us, not read in full). What we "train" is the library and the table: which examples are in, with which values, and how properties lead to values. Classic machine learning would need thousands of rated texts to learn that, and we will have dozens.

**How the library learns with little reading.** The owner can rate some texts, not hundreds.

- The model writes the variants and estimates their values on the scales. A human does not label anything.
- The human only ever sees a pair on the same claims and says which one is better, or neither. Models that judge text are unreliable at scoring personal style and better at comparing two texts ([Apple, Evaluating evaluators](https://machinelearning.apple.com/research/evaluating-evaluators-llm-judges)). The same holds for people: "A or B" takes seconds, a score on eight scales does not.
- Pairs are only shown where the choice is uncertain, that is where two regions of the space both fit the properties. Our estimate is 10 to 15 pairs per kind of episode over time, not at once.
- After that the feedback from normal listening carries it: one tap after an episode moves the values.
- The comparisons already made are the first data: six versions of one section, with what was said about each. They contain the owner's taste and stay private.
- The blind comparison of the fixed test orders ([#47](https://github.com/MikaSchulz/PersonalAIPodcast/issues/47)) is the same mechanism and is built once for both.

**The search.** With eight scales and some dozens of entries, the nearest entries are found by a weighted distance in a few lines of code: exact, free, and one can read why an entry was chosen. The library is one interface, `nearest(values, count)`. Embeddings and a vector search replace what is behind it when one of these arrives: wishes in free text are matched to entries directly, the library grows to hundreds of entries, or entries are made from what users write. Then 0008 applies as for research.

Cost is no argument either way. The vector search of Firestore bills one read per 100 index entries looked at plus the documents returned, within the 50,000 free reads a day ([pricing](https://firebase.google.com/docs/firestore/pricing)), and turning a text into a vector costs a fraction of a cent. The argument is what it finds: embeddings of a text mostly capture what it is about, less how it is told, which is our judgement and not measured. Two passages on the same bridge in opposite styles lie close together, and for us they should lie far apart. Scales we define ourselves measure the thing we care about.

**What it brings, honestly.** The largest step is already taken with the style files: an episode no longer gets one tone for everyone. Scales and a library add that a listener between two styles gets something in between, that feedback has something to move, and that a good result can be repeated. How much better episodes get by that is not known and can only be shown by comparisons. That is why it is built in steps, each with a comparison before the next.

**Effort.** The scales with their sentences, the table and the distance are a few hundred lines and their tests. The real work is the library, and it is reading, not programming.

**A degree counts a little.** The owner's point: someone with an academic education will, as a rule, follow a complex subject faster. So the profile may have an optional field for education. It has a small weight and moves only two scales: pace and how abstract the telling may be. What is assumed as known never comes from it, that is prior knowledge per topic: a physician can be new to defence policy. The field can stay empty, is never asked for in the order, and stays in the private profile. The owner later added work, field of study and an age group as further optional fields of a short profile at the first opening, each with a small or medium weight below knowledge of the topic: [style-profile.md](../style-profile.md#the-first-opening-a-short-profile-of-the-user).

## Consequences

How this is built, together with 0033, is designed in [style-profile.md](../style-profile.md): the questions and their order, the sample a user corrects, the records, the guards and the build steps.

- The instructions keep only the craft. How an episode sounds becomes data that can be measured against what listeners say.
- The work moves to the library: its entries decide the quality, and each has to be read by a human. A dozen rated entries is the smallest useful start.
- Examples written by a model can carry the tone we want to leave. Rating by a human is the guard, and an entry the owner dislikes is a useful negative example to keep out of the prompt.
- Cost: two or three example passages are about 800 tokens of input in each of four steps, under one cent per episode at the current prices. Translating a wish to values is one short call. To be calculated again in the follow-up issues.
- The values of a listener are personal and stay in the private profile. The library and the table are public and contain only invented topics.
- How we know it works: blind comparisons as for the first style, with the same claims told for two different points, and the ratings after real episodes.
- Order of building, each its own issue after approval: the scales with their sentences, the two existing styles as entries, the table, the proposals of 0033 as points, feedback. The style setting of 0030 goes when the table exists.
