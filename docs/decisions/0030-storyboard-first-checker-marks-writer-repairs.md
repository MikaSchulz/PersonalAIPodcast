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
6. **Write.** The writer follows the storyboard and has few firm rules: facts only from the claims, who claims what, the length, the form. Everything else is described as what a good episode sounds like, not as a list to tick off.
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

The instructions of the first run worked against the listener: the storyboard asked for a scene, example or comparison in every section, the example dialogue showed a host who plays ignorant, and a listener without details was passed on as "not given", which was read as "knows nothing".

- The storyboard starts with the listener: what they know and at what level the hosts talk, and the few things that need explaining. The writer explains only those.
- Without details, the listener is an informed adult who follows the news.
- A scene is what carries a section: a moment, a tension, a consequence, a disagreement. Examples and comparisons are for what is hard to grasp, and not every section has one.
- Both hosts are well informed. Neither plays the one who does not know.
- The final edit asks first whether level and tone fit the listener.

Rejected: a fixed rule such as "never explain a term". What needs explaining depends on the listener, so the storyboard decides it per episode.

## Added: ask for no effect

A model that is asked to sound gripping or charming writes text that sounds like nothing. Counted in the script of the first run: about one line in eight began by agreeing, a host summed up what was just said five times, and several sections ended on a line that only sounded good.

- The instructions name no effect (gripping, vivid, losing track of time). They say what to do: say everything once, name few people, write no line that only sounds good.
- The storyboard decides how each host reads the material and where they differ, from the claims. Without that, a dialogue is one text split over two voices.
- A program counts habits of speech: lines that begin by agreeing, lines that begin with "Also", nested sentences, requests to imagine something. If they come too often, the writer gets the lines in the sections that are repaired anyway, and deletes or simplifies. Alone they start no repair and no section is rewritten for them, so this adds no call. The writer is not given the list beforehand, because a list of bans tends to bring in what it bans. Which habits are counted is part of the style.
- The final edit can name hosts without views and section endings that only sound good in its advice.

Not built, each needs a decision and a real run:

- **Two openings to choose from**, written in the same call and chosen by the final edit: about 1 cent per episode by calculation.
- **A stronger model for writing only**: Opus 5.6 at $4 and $20 per million tokens doubles the writing step from about $0.19 to about $0.39, which puts 15 minutes at about $1.16, above the limit. For the storyboard only it adds about $0.10.

## Added: the craft is the rule, the style is the listener's own file

How an episode should sound differs from listener to listener and from one kind of episode to the next. What suits a daily news episode must not become a rule for a relaxed episode on a timeless topic. So the instructions are split:

- **The craft stays in the instructions** and holds for every episode: facts come from the claims, who claims what, the check, tact, everything said once, no line that only sounds good, days counted and never guessed, the limits. The length is an upper mark: the writer is not asked for more than ordered, and a script may end up to 30% early.
- **Every section has a delivery,** decided in the storyboard: in `blocks`, one host tells a connected part and the other takes over with the next. In `conversation`, the hosts talk with each other. Which fits where is said by the style.
- **A style is a file outside the repository,** in a folder that Git ignores (`styles_dir` in the settings, by default `private/styles/`). It has a title, a part for the storyboard, one for the writer and one for the final edit, and it can list the habits a program counts for it and the kinds of episode `auto` takes it for. The three parts are put into the three instructions. A style says, for example, who speaks how long, how sentences are built, how days are named, and what counts as a weakness.
- **The repository holds no styles.** How someone wants their episodes told is personal, and so is everything learned from their feedback. The program has one built-in style, `plain`, which only says that tone and level come from the order. Every episode gets it when the folder is missing or holds nothing for this kind of episode. A style that the settings name and that has no file is refused before anything is paid.
- **Which style an episode gets** is a setting: a name, or `auto`. Choosing a style from what is known about the listener, the topic and the occasion is not part of this decision.

Rejected: styles as files in the repository. They would publish personal taste, and every correction a listener makes would become a rule for everyone.

## Consequences

- Before the first run, the estimate for 15 minutes was $0.65 for the script steps and $0.89 for the episode. It was calculated from the token counts of the run before, where a step stayed the same: storyboard $0.08, write $0.18, check $0.14, repair $0.16, check of the repair $0.09, instead of $0.84 together. With the research as estimated without an extra round ($0.25), an episode costs about $0.89, and about $1.01 with one. The run that was measured cost $1.28 with two. These are estimates until a run is measured ([costs](../costs.md)).
- The first run with this order of steps measured $0.675 for the script steps. With its token counts, the estimate for 15 minutes is $0.95 and for 8 minutes $0.62. With the limit of $1.00, the longest episode is 15 minutes, and an extra research round only fits if the research was clearly cheaper than estimated. Whether the limit rises or episodes stay short is the owner's decision. A lower thinking effort and the prompt cache could save more ([#61](https://github.com/MikaSchulz/PersonalAIPodcast/issues/61)).
- The check lets more through: background from the model's knowledge can be wrong. It is limited to timeless explanations, and episodes say that an AI made them.
- Fewer rewrites mean that a weak draft stays weaker than before. The storyboard has to carry more.
- The storyboard is not shown to the listener. Showing the choice of stories in the plan already is [#60](https://github.com/MikaSchulz/PersonalAIPodcast/issues/60).
- We decide again after three scripts the owner has read: if they are dull, the storyboard or the example dialogue is the place to change, not more criteria.
