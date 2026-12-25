# How editorial teams work, and what we take from it

Looked up on 25 December 2026. It checks the design in [decision 0016](decisions/0016-work-like-an-editorial-team.md) and [0019](decisions/0019-series-grow-episode-by-episode.md) against real practice. The sources are single examples and training material, not a representative study.

## What teams do

| Topic | Practice | What we take from it |
| --- | --- | --- |
| **Daily news** | NPR's Up First picks [three stories in the afternoon](https://www.npr.org/sections/npr-extra/2019/04/10/686525041/an-intimate-look-at-how-up-first-nprs-daily-news-podcast-is-made-fresh-every-day), sends the scripts to reporters and their editors, and replaces stories overnight if the news calls for it (as of 2018) | Few stories instead of many. Research right before production, nothing kept for later |
| **Focus first** | NPR's training advises to settle a [driving question that asks why or how](https://www.npr.org/sections/npr-training/2025/05/30/g-s1-65796/want-razor-sharp-focus-in-your-audio-stories-this-group-activity-can-help) before reporting begins | The episode plan starts with one such question, and the listener sees it before the expensive steps |
| **Plan twice** | The German producer Klaus Uhrig makes [one storyboard after the basic research and a second after the interviews](https://beifahrersitz.substack.com/p/wie-macht-man-einen-richtig-guten), because reality nearly always turns out differently | The plan may change after the research. A series plan is a draft |
| **Series** | For German public broadcasters, a pitch names [topic, audience, length, planned number of episodes and rough budget](https://schnittwiese.de/podcasts-fuer-oeffentlich-rechtliche-sender-was-redaktionen-erwarten/), and the script is approved before recording | A rough series plan with costs comes first, then one approval per episode |
| **Fresh ears** | Uhrig has scripts read aloud to people who do not know the podcast (same interview) | The final edit is a fresh call without the history. Real listeners remain the better test |
| **Fact check** | Science magazines [cite a source for every fact](https://ksjhandbook.org/fact-checking-science-journalism-how-to-make-sure-your-stories-are-true/the-fact-checking-process/), and someone else checks the nearly finished text line by line. Newspapers check less, without a separate checker | Claims carry their source from the start. The check comes last and is a separate role |
| **Knowledge podcasts** | A typical episode of Science Vs has [over a hundred citations](https://en.wikipedia.org/wiki/Science_Vs) and background talks with dozens of scientists | Depth costs research. We say openly that ours is smaller |

## What does not carry over to an AI

- **No reporting of its own.** It cannot call anyone, be there or ask back. It only knows what others have published, and only on sites that allow us in.
- **No truly independent checker.** The same model writes and checks. Studies found that models tend to favour their own answers, though [how strongly is disputed](https://arxiv.org/abs/2601.22548v2).
- **Two sources are not always independent.** Many sites repeat the same agency report. The AI can look for the original, but may miss it.
- **No responsibility.** An editor answers for the result. Here the listener has the last word, and episodes say that they were made by AI.
- **Mistakes are common.** When public broadcasters tested AI assistants on news questions, [almost half of the answers had at least one significant issue](https://www.ebu.ch/research/open/report/news-integrity-in-ai-assistants), and a third had serious problems with sources. Those were ordinary assistants without our checks. It is a reason to check, not a measurement of our app.

## Check against our own concept

| Finding | Proposal |
| --- | --- |
| The [quality criteria](quality.md) are written for one topic. In a news overview, one open question for the whole episode and a return to every key point feel forced | For overviews, each story needs its own "what does this mean for you", and only the most important point returns |
| Suggesting the kind of episode in an extra call and comparing contradictions in another are steps nobody needs | Planning also decides the kind, checking the material also finds contradictions |
| #9 and #16 check the same script twice with the same material | One final edit |
| [0011](decisions/0011-free-wish-fixed-order.md) spends nothing before the order is confirmed, but the plan costs about 3 cents | Confirm the order first as today, then show the plan. Both steps stay quick, and a set rhythm skips the second |
| 0011 lets a confirmed rhythm run without asking, while a series should ask before each episode | Rhythm is for news and similar formats. A series asks, unless the listener switches that off |
| [0010](decisions/0010-knowledge-expires.md) keeps claims as long as a series runs, but a series without a fixed end never stops running | A series counts as finished six months after its last episode |
