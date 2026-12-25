---
status: proposed
date: 2026-12-25
---

# 0029: Overviews tell a few stories in depth and the rest as short news

## Context

The first real script was an overview of the news of one day. It told many stories in 15 minutes, all in the same way. Each got about two minutes: too little to explain anything, too much for a mere mention. The passages between them sounded like a news bulletin, and the question of the episode got lost in the second half. Nobody remembers that many stories the next day, which is what [a good episode](../quality.md) is measured by.

The episode plan knows two kinds of episodes since [0016](0016-work-like-an-editorial-team.md): one topic in depth, and an overview of several stories. This decision is about the second kind only.

## Options

- **Many stories of equal length:** the listener hears of everything. But nothing is explained and little sticks. This is what the first script did.
- **Only three or four stories:** room to explain. But a daily overview that leaves out most of the day feels incomplete, and the listener cannot tell whether nothing else happened.
- **A few stories in depth, short news in between (chosen):** the owner's wish. Depth where it pays off, and the rest is at least mentioned, as radio and newspapers do it.

## Decision

An overview has two kinds of parts:

- **Stories in depth:** one per five minutes of the episode, at most four. They get almost all of the length, all key points come from them, and the question of the episode carries them.
- **Short news:** one per three minutes, between two and six, each in two or three plain sentences of about 20 seconds. They stand in one or two sections of their own, with the form `briefs`, between the stories in depth.

The storyboard ([0030](0030-storyboard-first-checker-marks-writer-repairs.md)) chooses which story goes where, by how much it matters to the listener and how much the research found. A story with too little material becomes short news or is left out. The final edit knows the form: short news need no example, no question and no key point, and their facts are checked like all others. A program sees whether an overview has short news, whether they stand right before the closing and whether they claim a key point, and names it with the script.

Episodes on one topic keep their structure.

## Consequences

- The research still treats all points of the plan alike. Deciding in the plan already which stories go deep would let it spend its searches there and show the listener the choice before anything is paid for ([#60](https://github.com/MikaSchulz/PersonalAIPodcast/issues/60)).
- The numbers are assumptions. They are checked against the first scripts the owner has read or heard, and changed in `podcast/storyboard.py` if the mix feels wrong.
- Whether the mix works is for the human to judge. The AI can only see that both kinds of parts are there.
