---
status: proposed
date: 2026-12-25
---

# 0030: Storyboard first, the checker only marks, the writer repairs

## Context

The first run with a complete final edit showed that the rules of [0016](0016-how-an-episode-is-made.md) and the [quality criteria](../quality.md) do not yet produce a good script. Comparing the saved steps of that run shows where it got worse:

- **The draft was livelier than the result.** The revision removed the everyday examples, the names of places and several exchanges, because the final edit asked for it. Two of the eleven criteria (tact, few names) pulled against two others (an example for every key point, saying who claims something). With eleven criteria that each lead to a rewrite when they fail, a strict editor always finds something, and the script is rewritten towards the checklist.
- **Criteria turned into phrases.** "Every story says what it means for the listener" produced the same kind of sentence at the end of each story.
- **Corrections broke the conversation.** The checker replaced or dropped single lines. Afterwards an answer was missing, the same host spoke twice in a row and a person appeared who was never introduced. In the last check only cutting is allowed, so a line the revision had just written was dropped whole.
- **Common knowledge was cut.** "Add nothing from your own knowledge" left no room for explaining a term or saying who a well-known person is.
- **The length was missed three times.** The draft had 76% of the length, a paid step brought it to 90%, the revision and the cuts took it back to 82%.
- **One call did too much.** Writing had to choose the stories, find the angle, build the structure, write the dialogue and name the claims.
- **It cost too much.** Writing to final check cost $0.84 instead of the estimated $0.35, with research $1.28 for 15 minutes. More than half of the written tokens were thinking.

## Options

- **Keep the steps, tune the rules:** least work. But the conflicts between criteria stay, and so do five expensive calls.
- **Drop the quality check, keep only the fact check:** cheapest. But nobody would look at the script as a whole before the listener does.
- **Decide the shape first, let the checker mark and the writer repair (chosen):** closer to how an editorial team works ([editorial work](../editorial-work.md)): the angle and the order are decided before writing, an editor marks, the author rewrites.

## Decision

This replaces steps 5 and 6 of 0016.

5. **Storyboard.** After the research, one short call decides what a team would decide in a meeting: the angle of the episode, for an overview which stories go deep and which are short news ([0029](0029-overviews-go-deep-on-a-few-stories.md)), the order, and for every section its one idea, its scene or example, its claims and its length. It also says what is left out.
6. **Write.** The writer follows the storyboard and has few firm rules: facts only from the claims, who claims what, the length, the form. Everything else is described as what a good episode sounds like, with a short example dialogue of our own, not as a list to tick off.
7. **Check.** A fresh call marks, and does not rewrite:
   - every statement about what happened, who said what, figures and dates needs a claim, as before
   - **timeless background** may stand without a claim: what a term means, what a well-known organisation or person is. It is cut only if the checker doubts it. Figures, dates and anything about the events of the episode are never background
   - invented examples that are recognisable as such, and opinions of the hosts that are recognisable as opinions, need no claim
   - for the script as a whole it gives at most three pieces of advice, the most important first. The criteria stay the yardstick, but they are no longer passed or failed one by one
8. **Repair.** The writer gets the marks, the advice and what a program found, sees the whole script and rewrites the affected sections once, so that the conversation still joins. This step also brings the script to its length. If nothing was marked and the length fits, it is skipped.
9. **Check of the repair.** Only the rewritten sections are compared with their claims. What is still unsupported there is cut.

**A program checks what can be counted:** the length, figures that are in no claim, the same host twice in a row, a section without claims, short news in the wrong place, a script that changed after its check. What it finds after the last step is named with the script.

**Tact** stays a firm rule for the writer, in a narrower form: no jokes where people died or were hurt, and no example that makes suffering look small. An example that shows a scale or how something works is allowed there too.

**The human judges whether it grips.** The check reports which criteria it sees met, as information for the listener, not as a reason to rewrite.

**Fixed ends:** at most one extra research round instead of two. One repair.

## Consequences

- Calculated cost for 15 minutes, from the measured token counts of the first complete run: storyboard $0.06, write $0.17, check $0.14, repair $0.14, check of the repair $0.06, together about $0.57 instead of $0.84. With research limited to one extra round ($0.32 instead of $0.43), an episode costs about $0.89 instead of $1.28. Reusing the same material from the cache on the API would save about $0.06 more. These are estimates until a run is measured ([costs](../costs.md)).
- The check lets more through: background from the model's knowledge can be wrong. It is limited to timeless explanations, and episodes say that an AI made them.
- Fewer rewrites mean that a weak draft stays weaker than before. The storyboard has to carry more.
- The storyboard is not shown to the listener. Showing the choice of stories in the plan already is [#60](https://github.com/MikaSchulz/PersonalAIPodcast/issues/60).
- We decide again after three scripts the owner has read: if they are dull, the storyboard or the example dialogue is the place to change, not more criteria.
