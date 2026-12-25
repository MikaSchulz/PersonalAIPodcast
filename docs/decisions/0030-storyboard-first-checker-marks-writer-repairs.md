---
status: proposed
date: 2026-12-25
---

# 0030: Storyboard first, the checker only marks, the writer repairs

## Context

The first run with a complete final edit showed that the rules of [0016](0016-work-like-an-editorial-team.md) and the [quality criteria](../quality.md) do not yet produce a good script. Comparing the saved steps of that run shows where it got worse:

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
7. **Check** (in the code still called the final edit). A fresh call marks, and does not rewrite:
   - every statement about what happened, who said what, figures and dates needs a claim, as before
   - **timeless background** may stand without a claim: what a term means, what a well-known organisation or person is. It is cut only if the checker doubts it. Figures, dates and anything about the events of the episode are never background
   - invented examples that are recognisable as such, and opinions of the hosts that are recognisable as opinions, need no claim
   - for the script as a whole it gives at most three pieces of advice, the most important first. The criteria stay the yardstick, but they are no longer passed or failed one by one
8. **Repair.** The writer gets the marks, the advice and what a program found, sees the whole script and rewrites the affected sections once, so that the conversation still joins. This step also brings the script to its length. If nothing was marked and the length fits, it is skipped.
9. **Check of the repair.** Only the rewritten sections are compared with their claims. What is still unsupported there is cut, and so is every new line that this check did not sort, because nobody looks after it.

The checker sorts every line into one of four lists: supported, background, problems, or no statement. A program then counts: a line called background that contains a digit, a large number in words or a month is treated as unsupported, a line in two lists counts for the stricter one, and lines of the first check that are in no list and still stand at the end are named with the script. Whether they should be cut instead is open until a real run shows how completely the checker sorts.

The repair only starts if its check still fits below the limit, because a repair that cannot be checked is thrown away.

**A program checks what can be counted:** the length, the same host twice in a row, a section without claims, short news in the wrong place, a section whose facts nobody compared. It also points the checker to figures that are in no claim. What it finds before the repair goes to the writer, what it finds after the last step is named with the script.

**Tact** stays a firm rule for the writer, in a narrower form: no jokes where people died or were hurt, and no example that makes suffering look small. An example that shows a scale or how something works is allowed there too.

**The human judges whether it grips.** The check reports which criteria it sees met, as information for the listener, not as a reason to rewrite.

**Fixed ends:** at most one extra research round instead of two. One repair.

## Added after the first run: the listener comes first

The first script of these steps was livelier, and the owner's verdict was that it had forgotten who listens: it explained a common news term as if to a child, and it joked in an episode about a war. The causes were in our instructions: the storyboard asked for a scene, example or comparison in every section, the example dialogue showed a host who plays ignorant, the default style was "technical terms explained", and a listener without details was passed on as "not given", which was read as "knows nothing".

- The storyboard starts with the listener: what they know and at what level the hosts talk, and the few things that need explaining. The writer explains only those.
- Without details, the listener is an informed adult who follows the news.
- A scene is what carries a section: a moment, a tension, a consequence, a disagreement. Examples and comparisons are for what is hard to grasp, and not every section has one.
- Both hosts are well informed. The second objects and weighs up, and never plays the one who does not know.
- The defaults of an order are a serious, calm tone and clear standard language in which only unusual terms are explained. The order can ask for something else.
- The final edit asks first whether level and tone fit the listener.

Rejected: a fixed rule such as "never explain a term". What needs explaining depends on the listener, so the storyboard decides it per episode.

## Added: ask for no effect

The owner's question after the same run: a model that is asked to be charismatic sounds bad, as with song lyrics, so how do we avoid that here? Counted in that script: about one line in eight began by agreeing, a host summed up what was just said five times, and several sections ended on a line that only sounded good.

- The instructions name no effect any more (gripping, vivid, losing track of time). They say what the hosts do: say the concrete thing, say what is at stake, take a position, leave open what is open, speak plainly.
- The storyboard decides how each host reads the material and where they differ, from the claims. Without that, a dialogue is one text split over two voices.
- A program counts habits of speech: lines that begin by agreeing, lines that begin with "Also", requests to imagine something. If they come too often, the writer gets the lines in the sections that are repaired anyway, and deletes or simplifies. Alone they start no repair and no section is rewritten for them, so this adds no call. The writer is not given the list beforehand, because a list of bans tends to bring in what it bans.
- The final edit can name hosts without views and section endings that only sound good in its advice.

Not built, each needs a decision and a real run:

- **An example from a real conversation.** Our example dialogue was written by a model and teaches its tone. Better: describe how a podcast the owner likes works (length of lines, how people disagree, how sections end), without copying text from it.
- **Two openings to choose from**, written in the same call and chosen by the final edit: about 1 cent per episode by calculation.
- **A stronger model for writing only**: Opus 5.6 at $4 and $20 per million tokens doubles the writing step from about $0.19 to about $0.39, which puts 15 minutes at about $1.16, above the limit. For the storyboard only it adds about $0.10.
- **Lines the owner marks as bad** become our own collection of examples over time.

## Added: news is told in blocks

The owner read four versions of one section and liked none: still as if talking to someone slow, and the speakers change after every sentence or two, which does not suit serious subjects. The model named was a short television news bulletin. Two more versions in that style followed, and the one with connected blocks and a single exchange was chosen, with five faults still to mend: it said things more than once, the actual news came late behind details, every sentence had the same build, every sentence named its source, and it ended on a list.

- Every section has a delivery, decided in the storyboard by the subject. In `blocks`, one host tells a connected part and the other takes over with the next, for example the assessment. Nobody reacts to a fact. At most one exchange, where a question is really open, with an answer that adds something. In `conversation`, the hosts talk with each other and hold their views. News and everything serious is told in blocks.
- The craft for both: the news first, one thought per sentence in mostly main clauses without nesting, everything said once, one attribution per thought, an ending on what is open.
- The instructions that produced the old tone are gone: react, interrupt, lines from one word on, a second host who comments on everything. The repair is told not to bring them back.
- The length is an upper mark. The writer is not asked for more than ordered, and a script may end up to 30% early.
- Days are told as people say them. An episode about current events names its day once in the opening and then says "am Mittwoch", "gestern", "morgen", counted from the day it is made for. What is more than about a week away, and every episode that is not tied to a day, gets dates. Key points keep the full date. The final edit compares such words with the dates in the claims. A program does not check this yet.
- The final edit knows the five faults as typical weaknesses.

## Added: the style is data, the craft is the rule

The owner's objection to the last point: blocks, short sentences and "am Mittwoch" fit a daily news episode for an informed listener. They must not become rules for every episode. A relaxed episode on a timeless topic is told differently, and so is one for another listener.

- **The craft stays in the instructions** and holds for every episode: facts come from the claims, who claims what, the check, tact, everything said once, no line that only sounds good, days counted and never guessed, the limits.
- **The style is a file** in `podcast/styles/`, with a part for the storyboard, one for the writer and one for the final edit, and the list of habits a program counts for it. The parts are put into the three instructions. A style says who speaks how long, how sentences are built, how days are named, what the opening does, what counts as a weakness, and it brings its own example passage on an invented topic.
- **Two styles exist:** `news` is the one worked out above. `conversation` is two people who talk with each other about a timeless topic, with examples, with "du", with dates instead of weekdays. It shows that a style can be exchanged, and no script has been written with it yet.
- **Which style an episode gets** is a setting: a name, or `auto`, which takes `news` for current events and `conversation` for an episode from the model's knowledge. This is a placeholder. Choosing or composing the style from what is known about the listener, the topic and the occasion is [0034](0034-style-from-properties-of-listener-and-occasion.md).
- What moved out of the instructions: the news first, one thought per sentence, one attribution per thought, days as people say them, when blocks and when a conversation, the example passage, and the weaknesses that only hold for news.

## Consequences

- Before the first run, the estimate for 15 minutes was $0.65 for the script steps and $0.89 for the episode. It was calculated from the token counts of the run before, where a step stayed the same: storyboard $0.08, write $0.18, check $0.14, repair $0.16, check of the repair $0.09, instead of $0.84 together. With the research as estimated without an extra round ($0.25), an episode costs about $0.89, and about $1.01 with one. The run that was measured cost $1.28 with two. These are estimates until a run is measured ([costs](../costs.md)).
- The first run with this order of steps measured $0.675 for the script steps. With its token counts, the estimate for 15 minutes is $0.95 and for 8 minutes $0.62. With the limit of $1.00, the longest episode is 15 minutes, and an extra research round only fits if the research was clearly cheaper than estimated. Whether the limit rises or episodes stay short is the owner's decision. A lower thinking effort and the prompt cache could save more ([#61](https://github.com/MikaSchulz/PersonalAIPodcast/issues/61)).
- The check lets more through: background from the model's knowledge can be wrong. It is limited to timeless explanations, and episodes say that an AI made them.
- Fewer rewrites mean that a weak draft stays weaker than before. The storyboard has to carry more.
- The storyboard is not shown to the listener. Showing the choice of stories in the plan already is [#60](https://github.com/MikaSchulz/PersonalAIPodcast/issues/60).
- We decide again after three scripts the owner has read: if they are dull, the storyboard or the example dialogue is the place to change, not more criteria.
