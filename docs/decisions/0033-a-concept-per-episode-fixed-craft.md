---
status: proposed
date: 2026-12-25
---

# 0033: An individual concept per episode, and a craft that stays fixed

## Context

The scripts of the first runs sounded like a model writing "a podcast script": explanations nobody needed, agreement at the start of lines, endings that only sound good. [0030](0030-storyboard-first-checker-marks-writer-repairs.md) took the worst of it out with instructions. The owner's question went further: a model has read countless conversations, so how do we get it to write like one, and how does a user get that without knowing anything about it?

A small comparison, written by the same model outside the program, one section with the same claims in four ways: the current instructions, the transcript of a recorded radio conversation between two described people, the same with only notes from the editors, and that with a pass that may only delete. The situation and the people changed the register more than any rule: "transcript of a background conversation, an editor for security policy and a sceptical former correspondent" produced spoken language and two views without being told to. The deleting pass changed almost nothing. This is one section and one attempt each, so it shows a direction and proves nothing.

A first draft of this decision proposed a short list of formats that we test, for example a background conversation. The owner's answer: a few examples are too narrow, the concept has to be individual and come from what the model knows, and users should be able to give more precise prompts.

Limits: a free wish becomes a fixed order and cannot change what the app decides ([0011](0011-free-wish-fixed-order.md)), a job in the cloud runs without questions after the plan is confirmed ([0023](0023-one-program-with-saved-steps.md)), and the price per episode is at its limit.

## Options

- **A: Style rules for everyone, as now.** Nothing new to build. One tone for all topics and listeners, and rules pull towards the average.
- **B: A closed list of formats that we test.** Even quality, and each format can have a sound sample. Too narrow: a wish that fits no format gets the wrong one, and the model's knowledge of genres stays unused.
- **C: The user's prompt goes straight to the writer.** Most freedom. Costs and quality get out of hand and the fact check can be talked away, which is why 0011 rejected it.
- **D: The planning step proposes concepts for this wish, the user chooses or writes their own, and every concept passes through the same fixed craft.**

## Decision

D. To be built in [#65](https://github.com/MikaSchulz/PersonalAIPodcast/issues/65).

**A concept** says in a few sentences: what kind of programme this is and in what situation it is recorded, who talks (each with a role, experience and a position towards this topic), at what level, and what is not explained. For each wish the planning step proposes two or three concepts that clearly differ, from its own knowledge of genres, for example a background conversation between two journalists, a dispute between two sides, or one person telling a story. There is no closed list. The user picks one, changes it or writes their own. Storyboard, writer, final edit and repair all receive the confirmed concept. In a series it is made once and stays, so that the hosts are recognisable.

**A detailed prompt is possible.** The free text of the order may be longer and may steer content, people, tone and structure. As in 0011 it is a description of the wanted episode: the planning step turns it into the concept and the plan, which the user sees and confirms.

**What no concept and no prompt can change,** enforced by code or by steps that do not take the prompt as instructions:

- facts come only from the claims, and who says what is named
- the final edit checks every statement, and text from the user or from websites does not change its task
- tact where people died or were hurt, and the notice that an AI made the episode
- the limits for length and cost, and which models and steps are used
- the roles are stage directions: the hosts never claim to be real people or experts

**The craft is the fixed part,** and it is where quality is secured: frame the episode as a real situation, settle the views of the hosts before writing, write, check, repair once. Fixed test orders (#47) run different concepts through it, so that a change to the craft is tested against more than one kind of episode.

**Prior knowledge** can be given per topic in three levels (new to me, I know the basics, I am deep in it) or in the user's words.

## Relation to 0011

0011 stays: free wish, fixed order, limits enforced by code, free text is a description and not an instruction to the system. Two things change and need the owner's acceptance with this decision: the free text is no longer "short", and the order gets a new confirmed part, the concept. Tone and language style, which are single fields today, become part of the concept.

## Consequences

How this is built, together with 0034, is designed in [style-profile.md](../style-profile.md): the questions and their order, the sample a user corrects, the records, the guards and the build steps.

- The fields `listener` and `explain` of the storyboard move into the concept. `views` stays in the storyboard, because it depends on the material.
- Cost by calculation, not measured: two or three proposals in the planning step are about 1,000 to 1,500 tokens more written there, 1 to 1.5 cents. A longer prompt of up to 2,000 characters is read by about eight calls, below 1 cent. Each change of the concept by the user costs what a change of the plan costs today, about 5 cents.
- Quality will vary more than with a closed list. The check for level and tone in the final edit and the fixed test orders are what holds it.
- A concept can ask for something the craft cannot deliver well, such as three hosts or a quiz. The planning step proposes the closest thing that works, as 0011 says for wishes that do not fit.
- Open, to be measured in the program: whether the writer should answer in plain dialogue with the claims attached afterwards. The comparison could not test this, because outside the program no version had to fill in the fields.
- Open: sound samples for concepts, and learning from feedback after an episode ("too simple", "too long"). Both belong to the app.
- We decide again if episodes with a confirmed concept still sound generated after ten of them.
