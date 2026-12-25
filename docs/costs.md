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
| Haiku searches, Sonnet plans the searches and chooses (**proposed**, see below) | $0.15 | Sonnet chooses from titles and short notes instead of full results |
| Sonnet searches three times instead of five | $0.12 | fewer sources to choose from |
| Haiku also chooses the pages (**rejected for now**) | $0.21 | less suitable sources |
| Haiku checks quality and facts | $0.13 | errors slip through |
| Haiku writes the script | $0.12 | the part the listener notices most |
| Run as a batch at half price | up to $0.29 | nothing in quality, but time: one batch [usually takes up to an hour, at most 24](https://platform.claude.com/docs/en/build-with-claude/batch-processing), and the steps have to run one after the other. Only for scheduled episodes |
| Half the length | $0.10 to $0.17, depending on whether the source material shrinks too | depth |

Savings cannot simply be added up, because some affect the same step.

## Plan for M1

Sonnet finds the pages, because everything else builds on good sources. Haiku only reads them. Only weak passages are revised. That gives **about $0.64 per episode**, or about $19 for a daily episode over 30 days. See [decision 0012](decisions/0012-stronger-model-where-it-counts.md).

The first plan came to $0.51. The first real run then showed that finding pages reads more than twice as much as assumed, because Sonnet reads all earlier results again after each search. "Find" and "Read" now use the measured amounts, the other steps are still assumptions.

| Step | Model | Read | Written | Cost |
| --- | --- | --- | --- | --- |
| Find: 5 searches | Sonnet 5.6 | 90,000 | 3,700 | $0.267, of which $0.050 for searches |
| Read: 15 pages | Haiku 5.5 | 15 × 14,500 | 15 × 1,600 | $0.034 |
| Compare: find contradictions | Haiku 5.5 | 6,000 | 1,500 | $0.001 |
| Write the script | Sonnet 5.6 | 15,000 | 10,000 | $0.130 |
| Check quality | Sonnet 5.6 | 10,000 | 3,000 | $0.050 |
| Revise weak passages | Sonnet 5.6 | 18,000 | 3,000 | $0.066 |
| Check facts | Sonnet 5.6 | 20,000 | 5,000 | $0.090 |
| **Total** | | | | **about $0.64** |

For other lengths, the program scales the last four steps with the length and leaves the research unchanged. A 30-minute episode comes to about $0.97, which is very close to the limit of $1.00.

**Voice, from M2:** daily 15-minute episodes need about 500,000 characters per month, which is within the free tier.

## Proposal: cheaper search

Not built yet. The project owner decides, because it changes the flow approved in #17.

**Where the $0.27 for "Find" goes** (measured): $0.183 for reading 91,673 tokens, $0.050 for five searches, $0.037 for writing. All searches run in one Sonnet call. After each search, Sonnet reads all earlier results again, so the first result is paid for five times. One result has about 5,400 tokens, calculated backwards from the measured total.

**Proposed split:** Sonnet still decides what to look for and which sources are used, as the project owner wants. Haiku runs each search in its own call, so no result is read twice by the same model, and passes on title, address, date and a one-sentence note.

| Part | Model | Read | Written | Cost |
| --- | --- | --- | --- | --- |
| Plan five searches | Sonnet 5.6 | 3,000 | 1,000 | $0.016 |
| Search and note the results | Haiku 5.5 | 5 × 9,300 | 5 × 800 | $0.057, of which $0.050 for searches |
| Choose the pages | Sonnet 5.6 | 6,000 | 3,000 | $0.042 |
| **Total** | | | | **about $0.115 instead of $0.267** |

| Episode | Today | With the split |
| --- | --- | --- |
| 15 minutes | $0.64 | **$0.49** |
| Daily, 30 days | $19 | $15 |
| 30 minutes | $0.97 | $0.82 |

Token amounts are assumptions based on one run. **Feeds instead of searches** would save a cent per search, and little more after the split. They only help with current topics and cover only the sites the listener follows, so they stay an addition.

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
