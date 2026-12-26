# Project plan

> **Goal:** The app creates podcasts and whole series based on each user's wishes, on current events and on the topics that interest them.

A daily episode is one possible wish; three short episodes a day on different topics is another. New ideas are measured against this goal: what serves it directly goes into a milestone, everything else into the [ideas for later](#ideas-for-later).

The repo also serves as a template for how a human and an AI take a project from idea to acceptance.

## What this is about

| Question | Answer |
| --- | --- |
| **What** | Episodes on any topic, tailored to the listener's knowledge and interests. A topic can become a series that goes deeper and picks up new developments. |
| **Why** | The daily podcast this project started with only saw headlines and teasers, had its services hard-wired, and made one episode a day in a fixed format, whatever the listener wanted. |
| **Who for** | One user first, the project owner. The structure allows for more users later. The way of working should carry over to other projects. |
| **How** | In milestones. Each one ends with something to read, hear or use, and with an approval. |
| **With what** | An app with its server on Cloud Run, the Claude API for text, Google for the voice. The reasons are in the [decisions](decisions/README.md). |
| **Who does what** | The human decides and accepts. Claude plans, builds, tests and reviews. |
| **Done when** | All milestones are accepted and a three-episode series has been produced without manual work. |

**How episodes reach the listener:** they are stored in a private bucket and played in our own app, see [decision 0006](decisions/0006-episodes-in-a-private-bucket.md).

**Out of scope for now:** publishing to other listeners, multiple user accounts, an app store release.

**How much the user controls:** users create a podcast as a single episode or a series, as a dialogue or a monologue, and choose topic, prior knowledge, tone, language style, length and rhythm, with free text for anything else. The app turns this into an order with an estimated cost to confirm. Steps, fact check and limits stay with the app, see [decision 0011](decisions/0011-free-wish-fixed-order.md).

**App:** one web interface, packaged as an iPhone app and installed through Xcode, see [decision 0007](decisions/0007-iphone-app-with-capacitor.md).

**Format:** users choose between a dialogue with two hosts, the default, and a monologue. The dialogue is tried first with two of the current voices taking turns. If that sounds too stiff, the alternative is Gemini TTS, which voices both hosts in one go. Which voices the dialogue uses is decided in M2, based on a listening sample.

**What makes a good episode:** it grips, its key points stick, and examples come from everyday life. The AI checks every script against fixed criteria, the human has the final say, see [quality criteria](quality.md).

**Knowledge that grows:** research is stored in a structured way from M1 on, so later episodes can build on it and a semantic search (RAG) can be added without a rebuild, see [decision 0008](decisions/0008-structured-knowledge-rag-later.md).

**What is kept and for how long:** fast-moving news expires after about two weeks, developments after at most six months, and basics are not stored. The listening history prevents repetition but never blocks a requested episode, see [decision 0010](decisions/0010-knowledge-expires.md).

**Guardrails for data:** store our own summaries instead of full articles, respect opt-outs of websites, protect vectors like text, and keep profiles separate, see [decision 0009](decisions/0009-guardrails-for-stored-data.md).

## Milestones

The order settles the biggest uncertainty first: whether the content is actually good.

| Milestone | Result | Accepted when |
| --- | --- | --- |
| **M0 Foundation** | Plan, decisions, templates and automated checks | one task has gone through every step of the way of working |
| **M1 Episode as text** | Topic, knowledge level and feeds in, fact-checked script with sources out | three scripts on self-chosen topics are good by the [quality criteria](quality.md), and ten spot-checked claims per script are backed by sources |
| **M2 Voice** | Finished audio episodes, as a dialogue or a monologue | a full episode has been listened to, sounds right and is good by the quality criteria |
| **M3 Series** | An overview episode with a rough plan, then one episode at a time on approval ([0019](decisions/0019-series-grow-episode-by-episode.md)). Episodes build on earlier ones, start from a key point of an earlier episode and return to earlier key points after some time | three episodes of a series repeat nothing needlessly and each adds something new |
| **M4 App** | Describe a wish, confirm the order, play episodes, see key points in the description, mark interesting moments and go deeper from there, manage series and feeds, switch voice and model | an episode has been created and listened to entirely on a phone, including with the screen locked, and a marked moment has become a new episode |
| **M5 Schedule** | New episodes appear in the rhythm the user wants, for example daily or three short ones a day | two different rhythms run on their own for seven days and stay within the limits |
| **M6 Template** | Way of working separated from the podcast and reusable | a second, small project has been started with it |

Only the current and the next milestone are broken down into tasks. Later ones are broken down when their turn comes, because much will become clearer by then.

## Ideas for later

Not planned, no tasks yet. Each idea is looked at again when the milestone it fits comes up. Length, tone and rhythm are already part of the milestones.

- **Answer questions:** an episode answers a specific question or teaches a topic step by step instead of summarising news.
- **Choose hosts:** which voices and personalities speak.
- **A concept per episode:** the planning step proposes two or three concepts for a wish, the user picks one or writes their own ([0033](decisions/0033-a-concept-per-episode-fixed-craft.md), [#65](https://github.com/MikaSchulz/PersonalAIPodcast/issues/65)). Proposed, not built.
- **Style from properties:** what is known about listener, topic and occasion becomes values on a few scales, and rated example passages near these values reach the writer ([0034](decisions/0034-style-from-properties-of-listener-and-occasion.md), [#66](https://github.com/MikaSchulz/PersonalAIPodcast/issues/66)). The decision is proposed. The first four build steps of [style-profile.md](style-profile.md) are built: the records, a library of eleven profiles of which two can make an episode, and the choice of a profile for a wish. The choice ran three times with a real model (17 of 20, then 18 of 22 on new wishes, below the bar, then 21 of 22 on fresh wishes after practical help got its own profile) and does not reach an episode yet, which still takes its style from a setting.
- **Feedback after listening:** too long, too simple or more of this, with one tap. It goes into the private profile and shapes the next episode. Fits M4, once there is a player.
- **Very recent news:** reports from the last few hours, possibly including posts from X. Likely costs more, because of access to X and more frequent updates. To be checked first.
- **More users:** every personal episode costs AI and voice, and the free voice quota covers only about two daily listeners. Before opening up, we need measured costs per episode, a limit per user and an idea of who pays. Episodes shared by several listeners would be created only once.

## Where things live

| What | Where |
| --- | --- |
| Goal, scope, milestones, risks | this plan |
| Tasks and their status | [Milestones](https://github.com/MikaSchulz/PersonalAIPodcast/milestones) and [issues](https://github.com/MikaSchulz/PersonalAIPodcast/issues) on GitHub |
| What makes a good episode | [quality criteria](quality.md) |
| How editorial teams work, and what we take from it | [editorial work](editorial-work.md) |
| Which news sites can be used | [sources](sources.md) |
| Cost per episode, assumptions and measured values | [costs](costs.md) |
| How a wish gets its way of telling: the library, the listener's profile, the build steps and what is built | [style profile](style-profile.md) |
| How it is built, today and on Google Cloud | [architecture](architecture.md) |
| Key decisions and their reasons | [docs/decisions](decisions/README.md) |
| Working rules for Claude | [CLAUDE.md](../CLAUDE.md) |

## Way of working

At each of the three approvals, work continues only after the human says yes.

1. **Task:** An issue states the goal, the benefit and the acceptance criteria.
2. **Design:** Claude describes the solution, alternatives and risks in the issue. Anything fundamental becomes a decision record with status "proposed".
3. **Approval 1, design.**
4. **Implementation:** on its own branch, in small steps, with tests.
5. **Independent review:** A second Claude run checks the change against the issue without knowing how it was built, following [fixed instructions](../.claude/agents/acceptance-reviewer.md).
6. **Approval 2, result:** The human reads, hears or uses the result and ticks off the criteria.
7. **Approval 3, merge:** The human clears the merge.

For small tasks with no open questions, and for all M1 tasks except the final acceptance, approvals 2 and 3 are combined. Each milestone ends with a short retrospective, and what we learn goes into `CLAUDE.md` and this plan.

A task is **ready** when its goal and verifiable acceptance criteria are set and nothing blocks it.

It is **done** when all criteria are met, the checks are green, the documentation is correct and the human has accepted it.

## Risks

| Risk | Countermeasure |
| --- | --- |
| Invented or overstated claims | Script based only on the research dossier, separate fact check, sources with every episode |
| Personal details end up in the public repo | Profile, knowledge level and episodes are never committed and never appear in issues |
| Scripts pass the AI check but bore the listener | The human judges the first episodes, and the criteria are adjusted to that verdict |
| Costs run away | Limit per episode, credit without auto-reload, visible usage |
| A provider changes prices or disappears | Voice, AI and delivery behind stable interfaces |
| Stored third-party content infringes copyright | Guardrails in decision 0009; legal check before sharing with others |
| Many news sites exclude automated use | Leave them out before the paid search, see [which sites can be used](sources.md). Name gaps in the episode |
| Paywalls block full articles | Prefer free sources, name gaps openly in the episode |
| More process than podcast | Each milestone retrospective drops what did not help |
