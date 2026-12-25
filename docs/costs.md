# What an episode costs

**This is mostly an estimate.** Only the research has been measured, once. The other text amounts are assumptions and could be off by a factor of two. M1 replaces them with measured values (#11).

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

Sonnet decides what to search for and which pages are used, because everything else builds on good sources. Haiku searches and reads. Only weak passages are revised. That gives **about $0.49 per episode**, or about $15 for a daily episode over 30 days. See decisions [0012](decisions/0012-stronger-model-where-it-counts.md) and [0018](decisions/0018-cheaper-model-searches.md).

| Step | Model | Read | Written | Cost |
| --- | --- | --- | --- | --- |
| Plan five searches | Sonnet 5.6 | 3,000 | 1,000 | $0.016 |
| Search and note the results | Haiku 5.5 | 5 × 9,300 | 5 × 800 | $0.057, of which $0.050 for searches |
| Choose the pages | Sonnet 5.6 | 6,000 | 3,000 | $0.042 |
| Read: 15 pages | Haiku 5.5 | 15 × 14,500 | 15 × 1,600 | $0.034 |
| Compare: find contradictions | Haiku 5.5 | 6,000 | 1,500 | $0.001 |
| Write the script | Sonnet 5.6 | 15,000 | 10,000 | $0.130 |
| Check quality | Sonnet 5.6 | 10,000 | 3,000 | $0.050 |
| Revise weak passages | Sonnet 5.6 | 18,000 | 3,000 | $0.066 |
| Check facts | Sonnet 5.6 | 20,000 | 5,000 | $0.090 |
| **Total** | | | | **about $0.49** |

For other lengths, the program scales the last four steps with the length and leaves the research unchanged. A 30-minute episode comes to about $0.82.

**Why the search was split.** The first plan came to $0.51 with $0.15 for finding pages. The first real run measured $0.27, which made it $0.64: $0.183 for reading 91,673 tokens, $0.050 for five searches, $0.037 for writing. All searches ran in one Sonnet call. After each search, Sonnet read all earlier results again, so the first result was paid for five times. One result has about 5,400 tokens, calculated backwards from the measured total. Now each search is its own Haiku call, which brings finding pages to about $0.12. Only the size of a result is measured, the rest of the split is assumed.

**Voice, from M2:** daily 15-minute episodes need about 500,000 characters per month, which is within the free tier.

## Proposal: research loop and final edit

Not built yet. The project owner decides, see [decision 0016](decisions/0016-work-like-an-editorial-team.md).

| Step | Model | Read | Written | Cost |
| --- | --- | --- | --- | --- |
| Plan: kind, driving question, points, searches | Sonnet 5.6 | 3,000 | 1,500 | $0.021 |
| Search and note the results | Haiku 5.5 | 5 × 9,300 | 5 × 800 | $0.057, of which $0.050 for searches |
| Choose the pages | Sonnet 5.6 | 6,000 | 3,000 | $0.042 |
| Read: 15 pages | Haiku 5.5 | 15 × 14,500 | 15 × 1,600 | $0.034 |
| Check the material, find contradictions, ask and answer questions | Sonnet 5.6 | 12,000 | 4,000 | $0.064 |
| Write the script | Sonnet 5.6 | 17,000 | 10,000 | $0.134 |
| Final edit: quality and facts | Sonnet 5.6 | 22,000 | 7,000 | $0.114 |
| Revise weak passages | Sonnet 5.6 | 18,000 | 3,000 | $0.066 |
| Check the changes | Sonnet 5.6 | 12,000 | 1,500 | $0.039 |
| **Total with current sources** | | | | **about $0.57** |
| Extra research round: 2 searches, 5 pages, check again | both | | | $0.09 each, at most two |

For a timeless topic, the model writes down what it knows ($0.062), and only two searches and five pages check it. That replaces the research and comes to **about $0.49**.

| Episode | Plan for M1 | Current sources | with one extra round | Timeless |
| --- | --- | --- | --- | --- |
| 15 minutes | $0.49 | **$0.57** | $0.67 | **$0.49** |
| 15 minutes, daily for 30 days | $15 | $17 | $20 | $15 |
| 30 minutes | $0.82 | $0.92 | above the limit, so none | $0.84 |

Only the size of a search result, the amounts for "Read" and the prices are backed by data. Everything else is an assumption and can be off by a factor of two.

**Feeds instead of searches** would save a cent per search. They only help with current topics and cover only the sites the listener follows, so they stay an addition.

## Proposal: series

Planned for M3, see [decision 0019](decisions/0019-series-grow-episode-by-episode.md). The listener pays for each episode only when approving it.

| When | What | Cost |
| --- | --- | --- |
| Start | Overview episode with full research | $0.57 |
| Start | Rough plan for three to six more episodes | $0.05 |
| Changing the plan | One short call | about $0.03 |
| Each further episode | Plan and check of the stored research ($0.05), two searches ($0.02), choice ($0.02), five pages ($0.01), then writing and final edit as usual ($0.35) | **$0.46** |

| Episodes made | Series in total | Per episode | As single episodes | Saved |
| --- | --- | --- | --- | --- |
| 1 | $0.62 | $0.62 | $0.57 | 5 cents more |
| 2 | $1.08 | $0.54 | $1.14 | 5% |
| 3 | $1.54 | $0.51 | $1.71 | 10% |
| 5 | $2.46 | $0.49 | $2.85 | 14% |
| 10 | $4.75 | $0.48 | $5.70 | 17% |

Each further episode saves 20%, the average stays a little below because of the overview. All values are for 15 minutes and are assumptions, without extra research rounds.

## How the limit works

The limit is $1.00 per episode, set in `config.yaml`.

1. Before every call, the program works out the most it could cost: the counted length of the request plus a small margin, the longest allowed answer and the paid searches.
2. If that could break the limit, the call is not made and the run stops. Finished steps are kept, and a later run continues after them.
3. After the call, the highest cost is replaced by the measured one. If the connection breaks off, the highest cost stays, because the call may have been charged. Requests that Claude refuses cost nothing.

**One gap remains:** nobody knows in advance how long the results of a web search are. The program assumes 10,000 tokens per search, which should be generous. The second barrier is the prepaid credit without auto-reload.

`python3 main.py costs <episode>` compares measured and estimated cost per step.

## Measured values

From real runs in M1.

| Date | Length | Estimated | Measured | Notes |
| --- | --- | --- | --- | --- |
| 2026-12-25 | research only | $0.17 | $0.275 | Find: $0.270, 91,673 read, 3,711 written, 5 searches. Read: $0.005 for 2 pages, 29,037 read, 3,198 written. Stopped, because 9 of 11 pages opted out |
