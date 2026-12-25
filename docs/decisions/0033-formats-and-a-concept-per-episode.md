---
status: proposed
date: 2026-12-25
---

# 0033: A few tested formats, and a concept per episode

## Context

The scripts of the first runs sounded like a model writing "a podcast script": explanations nobody needed, agreement at the start of lines, endings that only sound good. [0030](0030-storyboard-first-checker-marks-writer-repairs.md) took the worst of it out with instructions. The owner's question went further: a model has read countless conversations, so how do we get it to write like one, and how does a user get that without knowing anything about it?

A small comparison, written by the same model outside the program, one section with the same claims in four ways: the current instructions, the transcript of a recorded radio conversation between two described people, the same with only notes from the editors, and that with a pass that may only delete. The situation and the people changed the register more than any rule: "transcript of a background conversation, an editor for security policy and a sceptical former correspondent" produced spoken language and two views without being told to. The deleting pass changed almost nothing. This is one section and one attempt each, so it shows a direction and proves nothing.

Limits: users must not prompt freely ([0011](0011-free-wish-fixed-order.md)), a job in the cloud runs without questions after the plan is confirmed ([0023](0023-one-program-with-saved-steps.md)), and the price per episode is at its limit.

## Options

- **A: Style rules for everyone, as now.** Nothing new to build. One tone for all topics and listeners, and rules pull towards the average.
- **B: The user describes the style freely.** Most freedom. Quality varies, nobody can test it, and it contradicts 0011.
- **C: The model invents situation and hosts anew for each episode.** No choice needed. Quality varies from episode to episode, and hosts of a series would change.
- **D: A few fixed formats that we test, and a short concept per episode that the model writes and the user confirms.**

## Decision

D. To be built in [#65](https://github.com/MikaSchulz/PersonalAIPodcast/issues/65).

**A format** is a fixed part of the instructions, a file of its own: the situation the conversation is recorded in, what kind of people talk and how they treat each other, the tone, and what the format never does. We test a format with real runs before users can choose it. The first is the background conversation, as on public radio. More follow when this one works.

**A concept** is made per episode by the planning step that exists already, from the topic, the format and the prior knowledge: the two hosts with a role, experience and a position towards this topic, the level of the conversation, and what is not explained. The user sees two sentences of it with the plan and confirms or changes them. Storyboard, writer, final edit and repair all receive it. In a series the concept is made once and stays, so that the hosts are recognisable.

**Prior knowledge** is asked per topic in three levels: new to me, I know the basics, I am deep in it. A free text stays possible.

**The roles are stage directions.** The hosts never say what they are and claim no expertise. The episode still says that an AI made it.

What stays from 0030: the storyboard still decides the angle, the key points, the order and where the hosts differ in this material, and facts still come only from the claims and are checked.

## Consequences

- The fields `listener` and `explain` of the storyboard move into the concept. `views` stays in the storyboard, because it depends on the material.
- Cost: a few hundred tokens more in the planning step, below 1 cent by calculation. Not measured.
- A new format is a new file and a test run, no new code.
- Open, to be measured in the program: whether the writer should answer in plain dialogue with the claims attached afterwards. The comparison could not test this, because outside the program no version had to fill in the fields.
- Open: an example from a real conversation instead of ours. The owner may name podcasts whose way of talking we describe without copying text.
- We decide again if a format that tested well still sounds generated after ten episodes.
