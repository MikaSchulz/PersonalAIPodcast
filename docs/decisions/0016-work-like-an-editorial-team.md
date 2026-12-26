---
status: accepted
date: 2026-12-25
---

# 0016: Work like an editorial team, with a research loop and a final edit

## Context

The first design ran straight from research to script. The project owner wants the AI to notice what is missing, ask critical questions and go back a step if the result is not good enough. Not every topic needs news: how something works can come from what the model already knows. All of this has to stay below $1.00 per episode, see [costs](../costs.md).

## Options

- **Straight through, as approved in #17:** simplest, but gaps are only noticed in the finished script, and timeless topics pay for a full research.
- **An open loop that runs until the AI is satisfied:** most freedom, but costs and duration are unpredictable, and a model can always find another question.
- **A loop with fixed ends and a final edit (chosen):** can go back, but only a set number of times and only while the budget lasts.

## Decision

1. **Order.** As today, confirmed with its estimated cost.
2. **Plan.** Sonnet decides whether the episode is an overview of several stories or goes deep into one topic, and whether it needs current sources, the model's knowledge, or both. It writes down one driving question, three to five points and the searches for them. It does not search itself. The listener sees this short plan before anything expensive starts and can change it. So far, about 2 cents are spent.
3. **Search and read.** As decided in [0018](0018-cheaper-model-searches.md). No page is read twice.
4. **Research loop.** Sonnet checks whether the material is relevant and sufficient for the topic, the listener's wishes and the approved plan, which already fits their prior knowledge. It notes contradictions, asks critical questions and answers them from the material or its own knowledge. Only what neither can answer is searched for. The plan may change with what was found.
5. **Write.** Sonnet chooses the key points and writes the script.
6. **Final edit.** A fresh call sees only the script, the material, the order and the criteria, not how the script came about. It checks quality and every factual claim in one go, and returns weak passages to step 5 or a missing fact to step 4. Afterwards, the changed passages are checked once more. What is still unsupported is cut.

**Fixed ends** (the numbers are changed by the proposed [0030](0030-storyboard-first-checker-marks-writer-repairs.md): one extra round, one repair)**:** at most two extra research rounds per episode, including one requested by the final edit, each with up to two searches and five pages. One revision. An extra round only starts if everything still to come fits below the limit. Remaining gaps are named with the script.

**Knowledge of the model** is marked as such in the material and in the source list, never presented as a source. Figures, names, standards and anything the final edit doubts are looked up or cut. This amends [0010](0010-knowledge-expires.md): basics only need a source if they were looked up. The rule from #17 that a run needs three readable sources then applies only to episodes that need current sources.

**Rules from journalism:**

- An important or disputed fact needs two independent sources. With only one, the script says who claims it. PBS asks for [two authoritative, independent sources](https://www.pbs.org/standards/accuracy) before controversial news.
- Note who says something and what interest they have, and look for opposing views.
- Choose stories by relevance, novelty and closeness to the listener, and say what they mean for them.
- Check figures, names and quotes last.

How this compares with real editorial work, and what does not carry over to an AI, is in [editorial work](../editorial-work.md).

## Consequences

The estimate for a 15-minute episode is about $0.57 with current sources and $0.55 for a timeless topic. Each extra round adds about $0.11. A 30-minute episode costs about $0.92, so it hardly has room for an extra round. (Corrected when it was built. At approval, the estimate was $0.49 for a timeless topic and $0.09 per round, see [costs](../costs.md).)

**One model checks itself.** A fresh call helps, because [answers to checking questions are not biased by the draft](https://arxiv.org/abs/2309.11495) if they are given independently. It does not catch what the model has learned wrongly. That is why important facts are looked up and episodes say that they were made by AI and can contain mistakes. A second provider for checking is possible later, because the model is set per step.

**Search queries leave our hands.** Planning may see the wishes and prior knowledge of the listener, but queries must only contain the topic, and the listener sees them in the plan. The loop works from the approved plan and does not see the prior knowledge, because nobody approves its searches. (Narrowed when it was built. At approval, the loop was allowed to see it.) Searching gets nothing else.

This replaces the step order in [0003](0003-claude-api-with-fixed-steps.md) and in #17. We decide again after three scripts in M1, if the loop finds nothing useful or the final edit lets planted errors through.
