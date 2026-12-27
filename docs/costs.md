# What an episode costs

**This is mostly an estimate.** The research and the script steps have been measured in a few runs, see the measured values below. The other text amounts are assumptions and could be off by a factor of two. M1 replaces them with measured values (#11).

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

## Google Cloud, one episode a day

Worked out on 26 December 2026 for the setup in [infra](../infra/README.md), nothing measured yet. Without AI and voice. Google's pages were stored copies from September and October.

| Item | Assumed per month | Free per month | Cost |
| --- | --- | --- | --- |
| Computing time | 30 runs of 30 minutes with one processor: 54,000 seconds | [240,000 seconds](https://cloud.google.com/run/pricing) | $0 |
| Memory | 27,000 GiB-seconds | 450,000 | $0 |
| Program versions | about 0.25 GB | [0.5 GB](https://docs.cloud.google.com/free) | $0 |
| Database | a few reads per run | 50,000 reads a day | $0 |
| Files | below 1 GB, later about 1.3 GB of audio a year | free only in three US regions | [$0.02 per GB](https://cloud.google.com/storage/pricing) |
| Operations on files | about 10,000 writes and 20,000 reads | free only in three US regions | about $0.06 |
| **Total** | | | **below $0.10** |

The free computing time is shared by all projects of a billing account.

Measured on 26 December 2026: `check` takes 28 to 47 seconds as a job, and one program version is 73.4 MB. No episode has run there yet.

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

Sonnet plans, chooses, checks and writes, because everything else builds on that. Haiku searches and reads. The research may go back once for what is missing. The script is planned in a storyboard, written, checked, repaired once and the repaired sections are checked again. See decisions [0012](decisions/0012-stronger-model-where-it-counts.md), [0016](decisions/0016-work-like-an-editorial-team.md), [0018](decisions/0018-cheaper-model-searches.md) and [0030](decisions/0030-storyboard-first-checker-marks-writer-repairs.md). The numbers for the steps up to writing and for the repair follow [measured values](#measured-values). The storyboard and both checks follow the one run measured in the new order of steps.

| Step | Model | Read | Written | Cost |
| --- | --- | --- | --- | --- |
| Plan: kind, driving question, points, searches | Sonnet 5.6 | 17,000 | 1,500 | $0.049 |
| Search and note the results | Haiku 5.5 | 5 × 9,300 | 5 × 800 | $0.057, of which $0.050 for searches |
| Choose the pages | Sonnet 5.6 | 6,000 | 3,000 | $0.042 |
| Read: 15 pages | Haiku 5.5 | 15 × 14,500 | 15 × 1,600 | $0.034 |
| Check the material, find contradictions, ask and answer questions | Sonnet 5.6 | 12,000 | 4,000 | $0.064 |
| Storyboard: angle, order, one idea per section | Sonnet 5.6 | 14,500 | 7,000 | $0.099 |
| Write the script | Sonnet 5.6 | 19,000 | 13,600 | $0.174 |
| Final edit: marks unsupported statements, gives advice | Sonnet 5.6 | 24,000 | 13,700 | $0.185 |
| Repair what was marked | Sonnet 5.6 | 29,000 | 8,500 | $0.143 |
| Check the repaired sections | Sonnet 5.6 | 24,000 | 5,300 | $0.101 |
| **Total with current sources** | | | | **about $0.95** |

What the episode is based on decides how much is searched and read. If the model writes down what it knows, that costs $0.062.

| Based on | Searches | Pages | Own knowledge | 15 minutes | with one extra round | 10 minutes | 8 minutes |
| --- | --- | --- | --- | --- | --- | --- | --- |
| Current sources | 5 | 15 | no | **$0.95** | $1.06 | $0.71 | $0.62 |
| Both | 3 | 10 | yes | **$0.96** | $1.07 | $0.72 | $0.63 |
| Own knowledge | 2 | 5 | yes | **$0.93** | $1.04 | $0.69 | $0.60 |

**What the limit of $1.00 allows:** an order whose estimate is above the limit is refused, so the longest episode is now 15 minutes. An extra research round costs about $0.11: two searches, the choice, five pages and another check. It only starts if everything still to come is expected to fit below the limit. For 15 minutes that is the case only if the research so far cost clearly less than estimated, about $0.18 instead of $0.25, so an extra round will rarely start. Whether to raise the limit, keep episodes short or save further ([#61](https://github.com/MikaSchulz/PersonalAIPodcast/issues/61)) is the owner's decision.

Daily episodes of 15 minutes come to about $28 per month, of 8 minutes to about $19. The program scales the steps from the storyboard on with the length and leaves the research unchanged. Each change the listener asks for in the plan costs about $0.05. Planning includes the titles from [open feeds](sources.md), up to 350 lines, which add about 3 cents.

**Corrected on 25 December 2026, when the loop was built:** the design estimated $0.49 for a timeless topic and $0.09 per extra round. Both were too low, because the design had left out part of the work: choosing the pages in an extra round, and searching and choosing for a timeless topic. A timeless topic is therefore hardly cheaper, but needs far fewer pages.

Only the size of a search result, the amounts for "Read" and the prices are backed by data. Everything else is an assumption and can be off by a factor of two.

**Why the search was split.** The first plan came to $0.51 with $0.15 for finding pages. The first real run measured $0.27, which made it $0.64: $0.183 for reading 91,673 tokens, $0.050 for five searches, $0.037 for writing. All searches ran in one Sonnet call. After each search, Sonnet read all earlier results again, so the first result was paid for five times. One result has about 5,400 tokens, calculated backwards from the measured total. Now each search is its own Haiku call, which brings finding pages to about $0.12. Only the size of a result is measured, the rest of the split is assumed.

**Voice, from M2:** daily 15-minute episodes need about 500,000 characters per month, which is within the free tier.

**Feeds instead of searches** would save a cent per search. They only help with current topics and cover only a limited set of sites, so they stay an addition.

**The length is part of the repair.** A script that is more than 10% too long or more than 30% too short is not corrected in a call of its own any more. The repair after the final edit brings it to its length together with everything else that was marked. The storyboard gives every section its length, so that the first draft comes closer.

**What writing can cost at most:** the answer may use up to 20,000 tokens for 15 minutes, including the thinking, so $0.20 plus about 3 cents for reading.

**The script steps only pay for what is needed.** A script in which nothing is marked and whose length fits ends after the final edit. The repair runs only if something was marked, the last check only if the repair changed something. The estimate counts both, because the first complete run needed both.

**If the money runs out before the end,** the repair is left out, every marked line is cut and the script says so. The repair only starts if the repair and its check both still fit, so that a repair is normally not paid for and then thrown away. This uses the estimate of the repair; a repair that writes far more than estimated can still leave too little for its check. At 15 minutes that leaves room for it as long as the research stayed without an extra round. Nothing unchecked is kept.

## An episode made of pieces

Estimated on 2026-12-26, measured on 2026-12-27 (below). Assumptions: orders of 6,000 to 10,000 characters (about 2,000 to 3,500 tokens), pieces of 110 to 150 words, Sonnet for every step at the prices above, and three times as many tokens written as are kept, for the thinking.

| Step | Calls per piece | Read | Written | Cost |
| --- | --- | --- | --- | --- |
| Plan | 1 | 3,300 | 3,500 | $0.042 |
| Check, of plan and text, and of a corrected text | 2 to 3 | 2,400 | 2,000 | $0.050 to $0.074 |
| Correction, only if a check asks | 0 to 2 | 2,700 | 2,500 | $0 to $0.061 |
| Writing | 1 | 3,500 | 2,000 | $0.027 |
| **One piece** | 4 to 7 | | | **$0.12 to $0.21** |

Picking the stories reads the claims once, about $0.03. An episode of three pieces is then about $0.40 to $0.65 without research. The estimate printed before a run does not know this way yet; the limit per episode stops both ways.

Measured on 2026-12-27, one run of three pieces of 58 to 102 words over the Claude plan, priced as if paid through the API. The stories were already chosen, so picking them is not included.

| Step | Calls | Read | Written | Cost |
| --- | --- | --- | --- | --- |
| Plan | 3 | 16,995 | 7,010 | $0.104 |
| Check | 8 | 33,357 | 19,881 | $0.266 |
| Writing | 3 | 17,637 | 2,878 | $0.064 |
| Correction | 2 | 9,806 | 1,293 | $0.033 |
| **Three pieces** | 16 | | | **$0.47** |

That is about $0.16 per piece, inside the estimate. The check is more than half of it.

Measured on 2026-12-27 with the fact sheet and the second check of a corrected plan ([0038](decisions/0038-fact-sheet-and-rules-per-piece.md)), one run of two pieces of 127 and 137 words from saved research, over the Claude plan, priced as if paid through the API:

| Step | Calls | Read | Written | Cost |
| --- | --- | --- | --- | --- |
| Picking the stories | 1 | 10,307 | 684 | $0.028 |
| Fact sheet | 2 | 8,688 | 10,767 | $0.125 |
| Plan | 2 | 11,752 | 6,665 | $0.091 |
| Check of the plan | 2 | 10,312 | 8,974 | $0.111 |
| Correction of the plan | 2 | 13,238 | 2,536 | $0.052 |
| Second check of the plan | 2 | 10,292 | 9,272 | $0.113 |
| Writing | 2 | 9,136 | 5,224 | $0.070 |
| Check of the text | 2 | 9,696 | 5,977 | $0.080 |
| **Two pieces** | 15 | | | **$0.67** |

That is about $0.32 per piece, twice as much as before and above the first estimate. The fact sheet costs $0.06, checking a corrected plan again $0.06, both without a correction of the text or rewording. Three pieces come to about $1.00 before the research, so the limit of $1.00 per episode stops such an episode. `script.md` then holds the pieces made until then. With research, two pieces fit just about. Fewer `pieces` in the brief lower the cost.

Since then plan and text can each be corrected a second time. By the values above a second round (correction and check) adds about $0.08, so at most $0.16 per piece. Not measured yet.

## Later: series

Calculated with the earlier estimate of $0.60 per episode. It is redone with measured values when series are built in M3.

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
| 2026-12-25 | script for 15 minutes with the complete final edit, on the Claude plan | $0.353 | $0.844 | The order of steps before [0030](decisions/0030-storyboard-first-checker-marks-writer-repairs.md). Write: $0.166, 15,959 read, 13,451 written. Correct the length: $0.135, 23,876 read, 8,709 written. Final edit: $0.220, 24,730 read, 17,061 written. Revise: $0.162, 25,733 read, 11,029 written. Check the changes: $0.161, 24,001 read, 11,333 written. The script reached 76% of its length when written, 90% after the correction and 82% in the end, because the revision and the cuts shortened it again |
| 2026-12-25 | script for 15 minutes with the new order of steps ([0030](decisions/0030-storyboard-first-checker-marks-writer-repairs.md)), on the Claude plan | $0.648 | $0.675 | Storyboard: $0.099, 14,545 read, 6,991 written. Write: $0.174, 19,192 read, 13,580 written. Final edit: $0.184, 23,702 read, 13,703 written. Repair: $0.117, 28,912 read, 5,887 written, four sections. Check of the repair: $0.100, 23,604 read, 5,302 written. 13,701 characters when written, 13,541 in the end, 82% of the target. Four statements marked, one more by the second check, 10 of 11 criteria reported as met |

**What the complete run showed:** with its research ($0.434, two extra rounds), this episode cost $1.28 instead of the estimated $0.60. More than half of what the model wrote was thinking. The steps after writing were estimated far too low, and three of the five calls were more expensive than they had to be because of how the work was split: a separate call for the length, a final edit that wrote a sentence and a new line for every problem and judged eleven criteria with proof, and a second check that judged the whole script again.

**What was changed because of it** ([0030](decisions/0030-storyboard-first-checker-marks-writer-repairs.md)): the length is part of the repair, the final edit only marks, the last check only compares the repaired sections, and the research goes back once at most. The estimate above uses the measured token counts where the step stayed the same. The storyboard, the shorter final edit and the shorter last check were measured in the run after it.

**The run with the new order of steps** cost $0.675 for the script steps instead of $0.844, and $1.11 with the same research. The estimate above now uses its token counts. About the length it showed: the writer delivered 83% of the length again, section by section, and nobody asked for more. That is no longer treated as a fault: the length is an upper mark, a script may end up to 30% early, and only one that is more than 10% too long or more than 30% too short is brought to its length by the repair. Filling up is worse than ending early.

**The final edit comes first.** It can only start if its highest possible cost is still left, about $0.31 for 15 minutes. So an extra research round only starts if that amount stays free.

**Still possible:** a lower thinking effort for single steps and reusing the same material from the cache, see [#61](https://github.com/MikaSchulz/PersonalAIPodcast/issues/61). Both need a real run to see what they save and what suffers.
