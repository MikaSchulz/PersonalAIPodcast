# What makes a good episode

**Status:** accepted

A good episode holds the listener's attention until they lose track of time, and its key points stick. It feels like sitting in the audience, not like having a report read out.

Whether an episode really grips and sticks, only a human can say. The criteria below describe what the storyboard and the writer aim for. The final edit reports which of them it sees met. That is information for the listener: no criterion is passed or failed, and none leads to a rewrite on its own ([0030](decisions/0030-storyboard-first-checker-marks-writer-repairs.md)).

## What a script is aimed at

**The listener comes first.** The storyboard begins by writing down what this listener knows and at what level the hosts talk, and lists the few things that need an explanation. Everything else is used without one. Without details about the listener, an informed adult who follows the news is assumed. Unless the order asks for something else, the tone is serious and calm. Talking down to the listener is the most serious weakness the final edit can name: explaining what they know, a host who plays ignorant, a cute comparison, a quip in a serious episode. The first real script of the new steps had exactly this weakness.

**How it is told** depends on the style of the episode, a file in `podcast/styles/` with a part for the storyboard, the writer and the final edit ([0030](decisions/0030-storyboard-first-checker-marks-writer-repairs.md#added-the-style-is-data-the-craft-is-the-rule)). The style for news tells in connected blocks: the news first, one thought per sentence without nesting, one attribution per thought, an exchange only where a question is really open, days as people say them, an ending on what is open. The style for a conversation lets two hosts with different views talk with each other, with examples and with dates instead of weekdays. For every style: everything is said once, and no line is there only because it sounds good.

**No effect is asked for.** The instructions do not tell the writer to sound gripping or vivid. They say what to do: say everything once, name few people, write no line that only sounds good, and tell it the way the style of the episode describes. The storyboard decides how each host reads the material and where they differ. A program counts habits of speech, such as lines that begin by agreeing, and the writer removes them in sections that are repaired anyway.

| Criterion | Met when |
| --- | --- |
| **Open question** | the first few sentences raise a question that matters to this listener, the answer comes later in the episode, and the sections in between lead to it |
| **Key points** | there are two to four, each can be said in one sentence, and the script makes them stand out |
| **Examples** | the key points are made concrete at the level of this listener: by what follows from them, by a scene or, where something is hard to grasp, by an example. Explaining what they know does not count. Links to their background appear only where they help to explain something |
| **Questions answered** | what this listener is likely to ask at that point and at their level is answered, one critical question among it, as an exchange or within what is told |
| **Repeating with a purpose** | every key point returns once, explained differently or in a new context |
| **Closing question** | the episode ends with a question about a key point, a short pause to think, then the answer. This can be the point's one return |
| **No filler** | apart from that, no statement appears twice, and no section could be cut without losing something |
| **Variety** | sections differ in how they work, for example story, question, comparison, objection |
| **Part of the audience** | it sounds spoken to someone, not read out. What that means depends on the style: in a conversation the hosts hold different views, the second one also doubts, draws conclusions and tells facts, and the listener may be addressed. In news told in blocks nobody has to react or address the listener |
| **Made for the ear** | a person, office or organisation is named only if the listener knows the name or needs it again, otherwise the role is enough. No section piles up names or figures |
| **Tact** | where people died or were hurt, there is no joke and no example that makes it look small. An example that shows a scale or how something works is fine there too |

**An overview of several stories**, such as the news of the day, tells a few stories in depth and some more as short news in between ([0029](decisions/0029-overviews-go-deep-on-a-few-stories.md)). For 15 minutes that is three stories in depth and about five short news. The key points come from the stories in depth, and the question of the episode carries them. Each of these stories says what it means for this listener, and only the most important point returns, because a return to every key point would feel forced ([why](editorial-work.md#check-against-our-own-concept)). Short news are two or three plain sentences per story, without example or question. Their facts are checked like all others.

## What the final edit does

**Facts.** Every statement about what happened, who said what, figures and dates has to follow from a claim of the research. What does not is marked with a reason, repaired once by the writer and compared again. What is still unsupported is cut, and so is a repaired line that the second check did not sort. A line that the first check did not sort and that is still there is named with the script. Three things may stand without a claim:

- timeless, undisputed background: what a term means, what a well-known organisation is, who a well-known person is. Never a figure, a date or anything about the events of the episode. A program helps with the first two: a line with a figure that is in no claim, a large number in words or a month is never accepted as background. A figure from the claims may be explained
- invented everyday examples, if they are recognisable as examples and contain no fact
- opinions of the hosts, if they are recognisable as opinions

**Advice.** At most three things that would make the episode clearly better for this listener, the most important first. The writer follows them in the same repair. The advice is shown with the script.

**Why no pass or fail:** in the first complete run, eleven criteria that each led to a rewrite made the script worse. The revision removed examples, places and exchanges, because two criteria pulled against two others, and a strict check always finds something.

Every script comes with its key points and sources as a short list, which later becomes the episode description.

## Judged by the human

1. Did you enjoy it to the end? If not, where did you drift off?
2. The next day, without looking: which points do you remember?

An episode is good if the first answer is yes and at least two of its key points are remembered. In M1 this is judged by reading the script, from M2 on by listening.

If the AI passes an episode that the human finds boring, the criteria are wrong and get changed, not the human's verdict.

## What research says

Most of these studies looked at students and written or on-screen material, not podcasts. They are good reasons to try something, not proof that it works here.

| Idea | Evidence |
| --- | --- |
| **Closing question** | Well supported. Recalling something beats going over it again ([meta-analysis, 2014](https://pubmed.ncbi.nlm.nih.gov/25150680/)). |
| **Returning to a topic after some time** | Well supported. Rated "high utility", like self-testing, in a [review of ten techniques, 2013](https://pubmed.ncbi.nlm.nih.gov/26173288/). |
| **Questions about how and why** | Moderately supported, in the same review. It covers questions learners answer themselves, not ones answered for them. |
| **Open question at the start** | Plausible. People remember answers they were curious about better, also a day later ([small study, 2014](https://pmc.ncbi.nlm.nih.gov/articles/PMC4252494)). |
| **Conversational tone** | Mixed. A [meta-analysis from 2013](https://researchers.westernsydney.edu.au/en/publications/designing-instructional-text-in-a-conversational-style-a-meta-ana/) found small to medium benefits, but none that were reliable beyond 35 minutes. |
| **Entertaining asides** | Harmful if they add nothing to the topic ([meta-analysis of 58 studies, 2020](https://news.wsu.edu/press-release/2020/03/19/seductive-details-inhibit-learning)). This is why links to the listener's background must help to explain. |
