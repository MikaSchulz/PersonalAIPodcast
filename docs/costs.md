# What an episode costs

**This is mostly an estimate.** Only the research and writing one script have been measured, once each. The other text amounts are assumptions and could be off by a factor of two. M1 replaces them with measured values (#11).

Example: one 15-minute dialogue, about 16,500 spoken characters.

## Prices

Looked up on 25 December 2026, in US dollars. The Google page was only available as a stored copy from October.

| Service | Price |
| --- | --- |
| Claude Sonnet 5.6 | $2 per million tokens read, $10 per million written |
| Claude Haiku 5.5 | $0.10 per million read, $0.50 per million written. For requests above 100,000 tokens: $0.50 and $2.50 |
| Web search | $10 per 1,000 searches |
| Fetching pages | free, only the text read is charged |
| Google voice Chirp 3 HD | 1 million characters per month free, then $30 per million |

Sources: [Anthropic](https://platform.claude.com/docs/en/about-claude/pricing), [Google](https://cloud.google.com/text-to-speech/pricing). A token is a piece of a word, in German text roughly three characters.

## First estimate, every step as planned in ADR 0003

| Step | Model | Read | Written | Cost |
| --- | --- | --- | --- | --- |
| Find: 5 searches | Sonnet 5.6 | 40,000 | 2,000 | $0.150, of which $0.050 for searches |
| Read: 15 pages | Haiku 5.5 | 15 × 8,000 | 15 × 1,500 | $0.023 |
| Write the script | Sonnet 5.6 | 15,000 | 10,000 | $0.130 |
| Check quality | Sonnet 5.6 | 10,000 | 3,000 | $0.050 |
| Revise the whole script once | Sonnet 5.6 | 18,000 | 8,000 | $0.116 |
| Check facts | Sonnet 5.6 | 20,000 | 5,000 | $0.090 |
| **Total** | | | | **about $0.56** |

"Written" includes the model's thinking, which is charged like text. The script itself is about 5,500 of the 10,000 tokens.

**Why it costs this much:** Sonnet writes for five times the price it reads, and the script passes through it several times: writing, checking, revising, checking facts. Reading the 15 pages hardly matters.

## Ways to save

The first one is part of the plan for M1. The others are measured against that plan.

| Change | Saves about | What may suffer |
| --- | --- | --- |
| Revise only weak passages (**planned**) | $0.05 | transitions, if passages change on their own |
| Haiku searches, Sonnet plans the searches and chooses (**done**) | $0.15 | Sonnet chooses from titles and short notes instead of full results |
| Three searches instead of five | $0.02 | fewer sources to choose from |
| Haiku also plans and chooses (**rejected for now**) | $0.06 | less suitable sources |
| Haiku checks quality and facts | $0.13 | errors slip through |
| Haiku writes the script | $0.12 | the part the listener notices most |
| Run as a batch at half price | up to $0.22 | nothing in quality, but time: one batch [usually takes up to an hour, at most 24](https://platform.claude.com/docs/en/build-with-claude/batch-processing), and the steps have to run one after the other. Only for scheduled episodes |
| Half the length | $0.10 to $0.17, depending on whether the source material shrinks too | depth |

Savings cannot simply be added up, because some affect the same step.

## Plan for M1

Sonnet plans, chooses, checks and writes, because everything else builds on that. Haiku searches and reads. The research may go back for what is missing, and only weak passages are revised. See decisions [0012](decisions/0012-stronger-model-where-it-counts.md), [0016](decisions/0016-work-like-an-editorial-team.md) and [0018](decisions/0018-cheaper-model-searches.md). Writing has been measured once and cost more than assumed here, the steps after it have not been measured completely, see [measured values](#measured-values).

| Step | Model | Read | Written | Cost |
| --- | --- | --- | --- | --- |
| Plan: kind, driving question, points, searches | Sonnet 5.6 | 17,000 | 1,500 | $0.049 |
| Search and note the results | Haiku 5.5 | 5 × 9,300 | 5 × 800 | $0.057, of which $0.050 for searches |
| Choose the pages | Sonnet 5.6 | 6,000 | 3,000 | $0.042 |
| Read: 15 pages | Haiku 5.5 | 15 × 14,500 | 15 × 1,600 | $0.034 |
| Check the material, find contradictions, ask and answer questions | Sonnet 5.6 | 12,000 | 4,000 | $0.064 |
| Write the script | Sonnet 5.6 | 17,000 | 10,000 | $0.134 |
| Final edit: quality and facts | Sonnet 5.6 | 22,000 | 7,000 | $0.114 |
| Revise weak passages | Sonnet 5.6 | 18,000 | 3,000 | $0.066 |
| Check the changes | Sonnet 5.6 | 12,000 | 1,500 | $0.039 |
| **Total with current sources** | | | | **about $0.60** |

What the episode is based on decides how much is searched and read. If the model writes down what it knows, that costs $0.062.

| Based on | Searches | Pages | Own knowledge | 15 minutes | with one extra round | with two | 30 minutes |
| --- | --- | --- | --- | --- | --- | --- | --- |
| Current sources | 5 | 15 | no | **$0.60** | $0.71 | $0.83 | $0.95 |
| Both | 3 | 10 | yes | **$0.61** | $0.72 | $0.84 | $0.96 |
| Own knowledge | 2 | 5 | yes | **$0.58** | $0.69 | $0.81 | $0.93 |

Daily episodes of 15 minutes come to about $18 per month. An extra round costs about $0.11: two searches, the choice, five pages and another check. It only starts if everything still to come is expected to fit below the limit. At 30 minutes with one round, the estimate is above $1.00, so a round only starts if the steps before cost less than expected. The program scales the last four steps with the length and leaves the research unchanged. Each change the listener asks for in the plan costs about $0.05. Planning includes the titles from [open feeds](sources.md), up to 350 lines, which add about 3 cents. Since [#36](https://github.com/MikaSchulz/PersonalAIPodcast/issues/36), general German news feeds give up to 15 titles instead of 4. That is at most 88 more lines of about 50 tokens, so less than one cent. The number of tokens per line is measured, the extra cost is calculated from it and not measured yet.

**Corrected on 25 December 2026, when the loop was built:** the design estimated $0.49 for a timeless topic and $0.09 per extra round. Both were too low, because the design had left out part of the work: choosing the pages in an extra round, and searching and choosing for a timeless topic. A timeless topic is therefore hardly cheaper, but needs far fewer pages.

Only the size of a search result, the amounts for "Read" and the prices are backed by data. Everything else is an assumption and can be off by a factor of two.

**Why the search was split.** The first plan came to $0.51 with $0.15 for finding pages. The first real run measured $0.27, which made it $0.64: $0.183 for reading 91,673 tokens, $0.050 for five searches, $0.037 for writing. All searches ran in one Sonnet call. After each search, Sonnet read all earlier results again, so the first result was paid for five times. One result has about 5,400 tokens, calculated backwards from the measured total. Now each search is its own Haiku call, which brings finding pages to about $0.12. Only the size of a result is measured, the rest of the split is assumed.

**Voice, from M2:** daily 15-minute episodes need about 500,000 characters per month, which is within the free tier.

**Feeds instead of searches** would save a cent per search. They only help with current topics and cover only a limited set of sites, so they stay an addition.

**Correcting the length.** If the script is more than 20% too short or too long, one extra call rewrites some sections. Assumed: 25,000 tokens read and 5,000 written, about $0.10 for 15 minutes. It only runs if the final edit still fits below the limit, otherwise the script stays as it is and says so. With this estimate, that is the case from about 25 minutes on. Because it should be the exception, it is not part of the estimate.

**What writing can cost at most:** the answer may use up to 20,000 tokens for 15 minutes, including the thinking, so $0.20 plus about 2 cents for reading. The material of the finished run, without sources that are no longer used, comes to roughly 10,000 tokens together with the instructions, calculated from the number of characters. The estimate assumes 17,000.

**The final edit only pays for what is needed.** A script without weaknesses and corrections ends after one call. The revision runs only if a quality criterion is missed, the second check only if something changed. The second check may read about 17,000 tokens instead of the 12,000 assumed above, because it needs the whole script to judge the quality again. That would be 1 cent more, calculated from the number of characters. The estimate is corrected with the first measured run.

**Long episodes may miss their revision.** Before each call, its highest possible cost has to fit below the limit. With these estimates, that is no longer the case for the revision from about 25 minutes on, or earlier with extra research rounds. The script then stays unrevised and names its weaknesses. Whether the limit or the reserve should change is decided with measured values.

## Later: series

Planned for M3, see [decision 0019](decisions/0019-series-grow-episode-by-episode.md). The listener pays for each episode only when approving it.

| When | What | Cost |
| --- | --- | --- |
| Start | Overview episode with full research | $0.60 |
| Start | Rough plan for three to six more episodes | $0.05 |
| Changing the plan | One short call | about $0.03 |
| Each further episode | Plan and check of the stored research ($0.06), two searches ($0.02), choice ($0.02), five pages ($0.01), then writing and final edit as usual ($0.35) | **$0.47** |

| Episodes made | Series in total | Per episode | As single episodes | Saved |
| --- | --- | --- | --- | --- |
| 1 | $0.65 | $0.65 | $0.60 | 5 cents more |
| 2 | $1.12 | $0.56 | $1.20 | 6% |
| 3 | $1.59 | $0.53 | $1.79 | 11% |
| 5 | $2.53 | $0.51 | $2.99 | 15% |
| 10 | $4.88 | $0.49 | $5.98 | 18% |

Each further episode saves about 20%, the average stays a little below because of the overview. All values are for 15 minutes and are assumptions, without extra research rounds.

## How the limit works

The limit is $1.00 per episode, set in `config.yaml`.

1. Before every call, the program works out the most it could cost: the counted length of the request plus a small margin, the longest allowed answer and the paid searches.
2. If that could break the limit, the call is not made and the run stops. Finished steps are kept, and a later run continues after them.
3. After the call, the highest cost is replaced by the measured one. If the connection breaks off, the highest cost stays, because the call may have been charged. Requests that Claude refuses cost nothing.

**One gap remains:** nobody knows in advance how long the results of a web search are. The program assumes 10,000 tokens per search, which should be generous. The second barrier is the prepaid credit without auto-reload.

**Tests on a Claude plan** ([0028](decisions/0028-ai-access-behind-a-port.md)): calls that the plan covers count towards the limit with what they would have cost on the API, so a test stops at about the same point as a real run. The most such a call could cost is estimated from the length of its text, on the safe side, because counting needs the API. The report shows separately what the plan covered and what was paid.

`python3 main.py costs <episode>` compares measured and estimated cost per step.

## Measured values

From real runs in M1.

| Date | Length | Estimated | Measured | Notes |
| --- | --- | --- | --- | --- |
| 2026-12-25 | research only | $0.17 | $0.275 | Find: $0.270, 91,673 read, 3,711 written, 5 searches. Read: $0.005 for 2 pages, 29,037 read, 3,198 written. Stopped, because 9 of 11 pages opted out |
| 2026-12-25 | research only | $0.17 | $0.137 | Plan: $0.040, 13,693 read, 1,268 written, with 236 titles. Find: $0.063, 5 searches of 10,000 to 28,000 read. Choose: $0.019, 3,906 read, 1,090 written. Read: $0.016 for 8 of 15 pages, on average 13,150 read, 1,340 written. Stopped, because one site shut out Claude ([#35](https://github.com/MikaSchulz/PersonalAIPodcast/issues/35)) |
| 2026-12-25 | research only, with two extra rounds | $0.47 | $0.434 | The run above, continued to the end. Plan: $0.040, 13,693 read, 1,268 written. Find: $0.111, 9 searches, 160,597 read, 10,284 written. Choose: $0.046, 3 times, 7,959 read, 2,968 written. Read: $0.058, 34 calls for 18 sources, 372,591 read, 42,024 written. Check: $0.179, 3 times, 42,668 read, 9,394 written. With the steps still to be built, about $0.79 for the whole episode, estimated $0.82 |
| 2026-12-25 | script for 15 minutes, on the Claude plan | $0.134 | $0.188 | Write: 15,203 read, 15,790 written, of which roughly a third is the script and the rest thinking and structure. 15,431 characters, 94% of the target, so no correction of the length. No API credit used, the amount is what it would have cost |
| 2026-12-25 | final edit, on the Claude plan | $0.114 | $0.219 | 24,728 read, 17,000 written. **Broke off at its token limit, without a result.** It had to write a sentence for every fact. Now it only lists the numbers for what is fine, and may write up to 25,000 tokens |

**The final edit comes first.** It can only start if its highest possible cost is still left, about $0.31 for 15 minutes and $0.40 for 30. So an extra research round or a correction of the length now only starts if that amount stays free, with writing counted at its measured cost. For 15 minutes, an extra round starts up to about $0.39 spent after the check. For 30 minutes, there is no room for one, and even without it the final edit can only start if the research costs less than about $0.23, estimated $0.25. So **30 minutes are at the edge of the limit**, 25 are safe without extra rounds. Whether to raise the limit, shorten the longest episode or save elsewhere is the owner's decision, once a complete run has been measured.

**What this means for the estimate:** the last four steps were estimated at $0.35, but writing alone costs 40% more than assumed, mostly for thinking. If the other three are off by as much, an episode costs about $0.75 instead of $0.60, and one with two extra rounds hardly fits below $1.00. The program still uses the old assumptions. They are corrected once the final edit has been measured completely, because they decide how long an episode may be and whether an extra round starts.
