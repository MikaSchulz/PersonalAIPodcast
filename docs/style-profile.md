# From a wish to a style profile

Status: **design. Steps 1 to 4 of [the build steps](#5-build-steps) are built** and tested with stand-ins for the AI. The selection has not run with a real model yet. Everything else is proposed. It turns the decisions [0033](decisions/0033-a-concept-per-episode-fixed-craft.md) and [0034](decisions/0034-style-from-properties-of-listener-and-occasion.md) into something that can be built, The owner approved building steps 1 to 4. Each later step needs its own approval. Task: [#66](https://github.com/MikaSchulz/PersonalAIPodcast/issues/66).

## What it is for

Most people write "give me a podcast about X" and expect something good at once. They do not think about how it should sound, and they should not have to. We have seen what happens when the AI is left free with such a wish: it writes "a podcast script", for nobody in particular.

So the weight is carried by **a library of tested ways of telling**, not by the user. From the wish, the topic, the occasion and what is known about the user, the app picks the nearest tested profile with its examples and adapts it. That has to be good without a single question.

Some users want more: they take time to get the best out of it. For them every detail can be opened, corrected in their own words, and kept. That way is offered quietly and never stands between a wish and an episode.

Principles:

1. **Good at once.** A wish of one line leads to a fitting, tested style without questions.
2. **Two ways.** The quick way is the default. The detailed way is an offer.
3. **Improve after listening.** The main way to get better is one tap after an episode, when the user knows what they think.
4. **A correction is kept as a pair.** "Not like this, because ..., but like this" steers a model better than a rule, in our library and in a user's profile.

## 1. The library

### What an entry is

A **library profile** is a complete, tested way of telling one kind of episode for one kind of listener. It is what a style file is today ([0030](decisions/0030-storyboard-first-checker-marks-writer-repairs.md)), with more around it:

- a title and one line that says whom and what it fits
- its values on the scales of 0034
- hosts and structure
- its rules, and the habits a program counts
- two or three pairs "not like this, because ..., but like this" on invented topics
- how it was checked, and by whom

### The first version: ten profiles, and an eleventh from the measurement

Chosen so that the typical wishes each have a profile near them. Two exist as style files.

| # | Profile | For whom and what | Exists |
| --- | --- | --- | --- |
| 1 | News of the day, compact | follows the news, wants what happened and what it means | yes, `news` |
| 2 | News of the day, with context | does not follow closely, needs the background in a sentence | |
| 3 | The week in review | wants the few things that mattered, weighed by two hosts | |
| 4 | Background to one current topic | knows the headlines or asks where one ongoing matter stands, wants causes, sides and what comes next | |
| 5 | A topic from the start | new to it, wants to understand it without being talked down to | |
| 6 | Deep dive for someone in the field | works in it, wants density and the technical terms | |
| 7 | Relaxed conversation on a timeless topic | has time, wants to think along | yes, `conversation` |
| 8 | A story told through | a case, a life, a piece of history, one voice or two | |
| 9 | Learning step by step | a series that builds up and asks what stuck | |
| 10 | For and against | faces a choice between options or a dispute and wants both sides argued | |
| 11 | Practical help | has something to do or to fix and wants to know how, in the order they will do it. Added after the second round | |

Ten is a guess at the smallest set with enough breadth. The measurement below shows where a wish falls between two profiles, and that is where the next one is written.

**Pairs:** two or three per profile, 20 to 30 in all. Fewer, and the model falls back into its average. More do not fit a prompt.

### Who writes and checks it, with little effort for the owner

1. **We write the profile** (values, hosts, structure, rules) from what the model and we know about the genre. No paid call.
2. **The model writes three passages** per profile on the same invented material, and the typical first draft it should not write. From these come the pairs.
3. **A second call sorts them** by comparing two at a time against the profile. Such judges are unreliable for taste, so this only removes the clearly weaker one.
4. **The owner sees one "A or B" per profile:** two passages of half a minute, which one sounds like this kind of programme, or neither. Ten taps, about ten minutes, spread over days if wanted. "Neither" with a word why is the most useful answer.
5. **Honest labels.** A profile says who checked it. The owner is not the listener of profile 5 or 9. Those stay "checked by us only" until someone of that audience hears them.

After that the library grows from use: feedback after episodes, and pairs that users offer.

### How we measure that the quick way is good

Before the selection is built, we write down **twenty short, typical wishes**, each with a sketch of the listener, and for each which one or two profiles would be right. Examples: "Was ist heute passiert?", "Erklär mir, wie eine Wärmepumpe funktioniert", "Podcast über die Zinsentscheidung, ich arbeite in einer Bank".

- **Selection:** in how many of the twenty does the app choose a profile from the right ones? We look at every miss: wrong choice, or a missing profile? Our bar for going on is 17 of 20, and no miss that would embarrass (a quip-friendly profile for a war).
- **Does it help at all:** for five of the wishes, the same short passage once with the chosen profile and once with today's single default. The owner picks blind. If the profile does not win clearly, the library is not good enough yet.
- **In use:** the share of episodes with the tap "fits" after listening, per profile.

The twenty wishes join the fixed test orders ([#47](https://github.com/MikaSchulz/PersonalAIPodcast/issues/47)) and are run again whenever the library or the selection changes.

## 2. From a wish to an episode

### The first opening: a short profile of the user

The first time the app is opened, the user can put together a profile of themselves, the way one does in a dating app: tap what fits, write a line, done. It is the starting point for everything the app derives later, so that the first episode already fits. The first screen shows the few things most people care about and takes under a minute. From there the profile can grow as far as the user likes, now or any time later: the more it holds, the better the episodes fit. **Every field is optional, and everything can be skipped, changed and deleted.**

| Field | Form | What it influences | Weight |
| --- | --- | --- | --- |
| Topics, as wide as possible | a tree to tap through: areas at the top (politics, economy, technology, science, health, culture, sport, history, society, nature, everyday life), below them whatever the user likes, for example sport, then cycling. The app proposes three to five to start with, and more can always be added | **Interest** and **knowledge** are kept apart for every topic. Interest helps to propose topics and to pick examples close to the user's life. Knowledge decides what is assumed as known and how it is told | interest: none on level and style. Knowledge: **strong**, and it is replaced by what the user says in a wish |
| How well you know a topic | one tap per topic: new to me, I follow it, I work in it | prior knowledge for that topic and what lies below it | **strong** |
| About you | a few sentences in own words | read together with the wish, for example for what someone does or wants | medium, and never a source for anything sensitive the user did not write |
| What you do for work | own words, a few words | prior knowledge in that field, and which examples are close to the user's life | medium in the own field, none outside it |
| Field of study or training | own words | prior knowledge in that field. Outside it a little on pace and on how abstract the telling may be | medium in the field, small outside |
| Age group | under 18, 18 to 29, 30 to 49, 50 to 69, 70 and over | which examples and references are familiar. Never how much is explained | small |
| What you listen for | keep up, understand things, be entertained | purpose, as a default | medium, replaced by the wish |
| How long | a few lengths to tap | length, as a default | replaced by the order |

**The order of what counts,** strongest first: what the user says in the wish, feedback after episodes, what they said they know about this topic, work and field of study where the topic lies in them, education in general, age group. A later source never loses against an earlier guess: someone in a bank who taps "too hard" on an episode about interest rates gets it easier.

**Data protection.** An age group, not an age or a date of birth. No name is needed, and a sign-in only once there are several users. These details stay in the user's private profile ([0009](decisions/0009-guardrails-for-stored-data.md)). They are never sent to a search, a feed or a website, and never reach this repository. Of the AI steps, only the choice of the style, planning, writing and the final edit see them. The choice gets areas, work, field of study and the notes, not the age group. A user can see everything stored about them and delete it in one step.

**Children** are an open point. An age group "under 18" would mean other content rules, consent of parents, and stricter data protection. Until that has had its own look, the app is for adults and the group is not offered.

### The profile grows: notes about the user

What the first opening gives is a start. After that the app learns, the way other AI programs keep a memory: short notes about the user, in plain words.

| Learned from | Example of a note | Used for |
| --- | --- | --- |
| a wish | "asks for background, not for headlines" | purpose, choice of profile |
| what the user says about themselves in a wish | "works with databases" | background, as if entered at the first opening |
| feedback after an episode | "episodes on economy were too simple twice" | prior knowledge for that topic area |
| episodes heard to the end or stopped early | "stops overviews after about eight minutes" | length, pace |
| corrections in the detailed way | "wants weekdays instead of dates" | rules of the style profile |

Rules for these notes:

- **The user sees one text, not a list** (owner, 2026-12-26). "About you" is a single readable text that the app keeps up to date and the user can edit like any text field, the way other AI programs show their memory. Where a sentence came from is of no interest to the user and is not shown. What the app added since the user last looked is marked briefly, so a change does not go unnoticed. The user can delete a sentence, or the whole text.
- **Underneath, each sentence stays one note with source and date.** The text is the view, the notes are the record. Kept because the other rules need it: a note counts only after two or three events, a single one can be undone, and nothing sensitive may come from listening, which can only be checked if the origin is known. The steps that write an episode get the text, not the record.
- **The user's own edit wins.** A sentence the user wrote or changed counts as said by them: it counts at once and nothing learned may overwrite it. If the app later learns the opposite, it leaves the sentence alone and at most asks once, after an episode, whether it still holds. A sentence the user deleted is remembered as deleted, so the app does not learn it again from the same events.
- **A switch turns learning off.** Then nothing new is noted, and the profile stays as the user set it.
- **One event moves little.** A note needs two or three events that point the same way before it changes a value, and a value moves one step at a time. One episode stopped on a train is not a taste. What the user says outright counts at once.
- **Nothing sensitive is derived.** From the topics someone listens to, the app never concludes anything about health, religion, political views, sexuality or origin. Listening to episodes about an illness is not a note. Such a thing is only stored if the user writes it into their profile themselves.
- **Notes are about how to tell, not about what was heard.** Which topics a user has heard is the listening history of [0010](decisions/0010-knowledge-expires.md), kept in the same private profile and used so that nothing is repeated without reason.
- Notes follow the same order of weight as everything else: what the user says now wins over what was noted.

### An interest is a topic, not a tone

Decided by the owner on 2026-12-26. What someone is interested in says what episodes may be about. It does not say how they should sound. Someone who likes comedy does not get funny episodes, and someone who follows true crime does not get everything told as a thriller.

**Humour only when the user asks for it, and with its kind.** Taste in humour differs too much to guess: light, dry, sarcastic and black humour are different wishes. So the app adds humour only if the wish, the detailed way or the user's own text about themselves says so, and it keeps the words the user used for the kind. A serious subject still caps it, whatever was asked.

Where what is built today does otherwise, to be changed with the build step that brings the user's profile into the choice (not built with this note):

| Today | What the rule needs |
| --- | --- |
| The choice passes the listener's interests to the AI that describes the wish, and its instructions do not say that interests leave the tone alone | the instructions say it, and a test holds that interests alone never change `gravity`, `purpose` or the style wishes |
| `lightness` is one number from 1 to 5. A purpose of "entertained" sets it to 4 and a "light" subject raises it by one, although nobody asked for jokes | lightness means an easy, relaxed way of telling, not jokes. Humour becomes its own entry of the style, empty by default, with the kind in the user's words |
| The first opening asks "what you listen for" with "be entertained" as one answer, used as a default purpose | kept, since it is the user's own answer, but it sets no humour |
| Notes may be learned from wishes and feedback | a note about humour needs the user's own words ("gern sarkastisch"), never an interest and never the topics heard |

### The quick way, the default

1. **The wish.** One text field.
2. **The app chooses.** One call reads the wish and what is known about the user and fills the properties of 0034: kind of material, occasion, prior knowledge, purpose, how serious. Code takes the nearest library profile by distance and moves its values where the listener differs, for example less explanation for someone in the field. Which profile and why is stored.
3. **The proposal in one or two lines,** with the cost: "Nachrichten des Tages, kompakt und sachlich, zwei Stimmen, 8 Minuten. Etwa 0,62 $." Below it, small: "Anders erzählen" and "Details".
4. **Start.**

**Questions: none as a rule, at most two.** Only if the wish names no topic, or if two profiles fit equally and would give clearly different episodes. Then the question is a choice between those two, each in one line, and the answer is remembered for this kind of wish.

"Anders erzählen" shows the two or three next-nearest profiles, each in one line. That is the whole adjusting most users ever do.

### How long, and one episode or a series: the app proposes

Decided by the owner on 2026-12-26. Not built. A user cannot know how much a topic holds, so the length is not left to them alone. After the wish, the app estimates it and proposes, and the user accepts or changes it with a tap.

- **What is proposed.** One of three: a short episode, a longer episode, or a series with an overview first ([0019](decisions/0019-series-grow-episode-by-episode.md)). With it a length in minutes and the cost, in the same one or two lines as the way of telling: "Einführung in drei Folgen, je etwa 10 Minuten. Die erste etwa 0,70 $." Below it the other choices, each one tap: "Lieber alles in einer Folge", "Kürzer", "Länger".
- **Where it comes from.** The same call that reads the wish for the style choice also says how much the topic holds: a narrow question, one subject, or a field with several parts, and whether the parts build on each other. Two more fields in its answer, about 40 tokens more: **well under a tenth of a cent,** no second call. Code turns the reading into the proposal, so it can be tested without an AI, like the choice of the profile.
- **The limit stays.** Code only proposes lengths the program accepts under the limit of $1 per episode, today 15 minutes at most. A topic that needs more is proposed as a series, never as one longer episode. Each episode of a series has its own limit.
- **What the user said wins.** A length or "als Serie" in the wish, or a usual length in the profile, is taken and not overruled. The proposal only fills what was left open.
- **It is an estimate.** For current topics, how much there is to tell only shows after the research. If the research finds clearly less than proposed, the episode becomes shorter and says so. It never becomes longer or more expensive than what the user confirmed ([0011](decisions/0011-free-wish-fixed-order.md)).

Open: which lengths are offered (proposed 5, 8, 12 and 15 minutes), and whether the question "series?" is asked at all for a user who has never finished one.

### After listening

One row of taps: fits, too simple, too hard, too long, too dry, too much talk. Optional: a few words. A tap moves the values of this user's profile a step, and words become a rule or a pair as in the detailed way. The next episode says in one line what changed, and it can be taken back.

### The detailed way, an offer

Behind "Details", for those who want it:

- every value in words, with where it came from, and changeable
- hosts, structure, dos and don'ts
- an own prompt of any length
- **a sample passage** of about 45 seconds in the current style, with a field "What is wrong with it?" and a button "I cannot say what, give me guesses". The answer becomes changed values, a pair and a rule, shown before they count.

The sample is **an open point.** The owner doubts that users want it, and it is no step of the quick way. It stays in this design as an offer because it is the only way to hear a style before paying for an episode, and because it is how we ourselves make library profiles. Whether users get it is decided after the quick way has been tried.

### Which kind of user

Nobody has to decide before the first episode how much control they want. The app sees it from the wish, and asks once after the first episode:

| Sign | What the app does |
| --- | --- |
| short wish, starts at once | nothing more. One row of taps after listening |
| long wish, or one that says how it should sound | reads the style wishes out of it, shows them in the proposal, and offers "Details" more visibly |
| opened details or corrected before | the proposal shows the three most important values, the sample is one tap away |
| the first episode was heard | asks once: "Passt der Stil, oder willst du ihn anpassen?" A no is remembered and the question does not come back |
| often taps something other than "fits" | once offers: "Soll ich dir zwei Arten zur Wahl zeigen?" |

Never more than one such offer per order, and none that has to be answered. "Details" under the proposal stays there for everyone who wants to fine-tune from the start.

### All questions that exist

Every one has a default. "Derived" means the app fills it and marks it as its guess.

| # | Question | Default | Quick way | Detailed way |
| --- | --- | --- | --- | --- |
| 1 | What is it about? | none, the only required answer | the wish | the wish |
| 2 | Once, a series, regularly? How long? | once, length from the profile | derived | changeable |
| 3 | What do you already know about this topic? | derived from the profile for this topic area, otherwise "follows it" | derived, corrected by "too simple" or "too hard" | new, I follow it, I work in it, or own words |
| 4 | What do you want from it? | derived from the wish | derived | changeable |
| 5 | Background: areas of knowledge, work, field of study, age group | empty | from the first opening, never asked again | changeable |
| 6 | Style values | from the library profile | chosen by the app | each in words |
| 7 | Hosts | from the library profile | chosen by the app | changeable |
| 8 | Structure | from the library profile | chosen by the app | changeable |
| 9 | Dos and don'ts | from the library profile | collected from feedback | own entries |
| 10 | Own prompt | empty | not shown | any length |

### Test case for the detailed way: could a user have reached the news style?

The style in [news.md](../podcast/styles/news.md) came from one evening of the owner reading samples and objecting. Replayed through the sample and its field, with the objections shortened and put in English:

| Round | What the user says | What the profile gets |
| --- | --- | --- |
| wish | news of the day, serious | occasion daily, material events of the day, lightness 1 |
| 1 | "You explain things one knows from the news." | prior knowledge for this topic area raised, explanation 4 to 1, don't: explain common terms |
| 2 | "Still as if talking to someone slow, and the speaker changes after every sentence. Like a short news bulletin." | conversation 4 to 1, density up, a named model for the kind of programme, pair 1 |
| 3 | "It goes in circles, the news comes late, every sentence has the same build, the source is in every sentence, no ending." | structure: news first, end on what is open. Three don'ts. Pair 2 |
| 4 | "Not the date. Say Wednesday." | do: weekdays for the last and next few days |
| 5 | "No nested sentences." | sentence build to 1, pair 3 |

**Result: yes, in five rounds,** and every round is something a listener can say without knowing a single term of ours. What it shows about the design:

- Round 3 took the owner a second look and a list of guesses from us before it could be named. So the field needs **"I cannot say what, give me guesses"**: the AI names three to five things that could be meant, each tappable. That is exactly what happened that evening.
- Rounds 1 and 2 changed values, rounds 3 to 5 produced rules and pairs. Both kinds are needed. Scales alone would not have reached it.
- **Five rounds of reading is too much for most users.** This is the reason for the library: that work is done once, by us, and a user starts where it ended. With profile 1 in the library, the same user would have had this style from the first wish.
- Not tested: whether the AI turns such sentences into the right values on its own. That evening a human did it. It is tried when the detailed way is built.

## 3. What is stored and where

Four kinds of records. Field names are a proposal.

**Listener**, one per user:

| Field | Content |
| --- | --- |
| `knowledge` | per topic area: level or own words, source, date |
| `background` | optional: work, field of study, age group |
| `about` | a few sentences about oneself, in own words |
| `topics` | a tree of topics, for example `sport/cycling`. For each: interested or not, how well known (optional), source |
| `defaults` | length, format, purpose |
| `notes` | what the app learned: one sentence each, with source, date and how many events back it. Shown to the user as one text they can edit; a sentence they wrote or changed has the source "set by user", a deleted one is kept as deleted |
| `learning` | on or off |

**Style profile**, several per user. It starts as a copy of a library profile and changes with feedback. Each has a scope: `everything`, a topic area, or one series. The narrowest that fits an order wins. A user who never changes anything has no profile of their own, only the choice from the library stored with each episode.

| Field | Content |
| --- | --- |
| `scope`, `title` | what it is for, in the user's words |
| `from_library` | which library profile and version it started from, and why that one was chosen |
| `version`, `made_from` | every confirmed change is a new version. The old ones stay and can be restored |
| `values` | per scale: the value, and its **source**: `default`, `derived`, `sample correction`, `feedback`, `set by user` |
| `hosts` | number, and per host a role and a position in a few words. Stage directions, never real people |
| `structure` | how an episode is built, in a few sentences |
| `rules` | dos and don'ts, each with its source and date |
| `pairs` | references to the user's pairs |
| `prompt` | the user's own text |

**Pair**, in two libraries with the same fields:

| Field | Content |
| --- | --- |
| `not_like_this`, `because`, `but_like_this` | the two passages on an invented topic and the reason |
| `values` | where the good passage lies on the scales |
| `rating` | who judged it and how |

The **shared library** is ours: the library profiles of part 1 with their pairs, on invented topics, public in the repo. The **user's library** is private: their pairs from corrections. A pair moves from a user to the shared library only if the user offers it and its text contains nothing of theirs.

**Feedback**, one per reaction: episode, profile version, what was said, which values moved. This is what makes "it got worse since last week" answerable.

**An episode stores** the id and version of the profile it was made with, and a copy of what went into the prompts, so that it can be repeated and explained.

### Where

One interface, `ProfileStore`, with `load`, `save`, `versions`, `delete_everything(user)`. Two implementations:

- **Now: files** under `private/`, which Git ignores, next to the episodes. One YAML file per record, readable and editable by hand.
- **Later: Firestore** ([0015](decisions/0015-firestore-as-database.md)), not set up yet. Collections per user, so one delete removes a user completely ([0009](decisions/0009-guardrails-for-stored-data.md)).

The shared library stays files in the repo, like `podcast/styles/` today. Finding the nearest pairs is the distance calculation of 0034, behind `nearest(values, count)`.

Private records never reach the repository, an issue or a pull request. The test case above is paraphrased and describes a style, not a person.

## 4. From profile to prompt

### What the steps get

The style part of the three instructions, which is a file today, is **composed** per episode:

1. the values, each as the sentence that belongs to its step on the scale
2. the hosts and the structure
3. the rules, as a short list
4. the two or three nearest pairs: the user's own first, then the shared library
5. the user's own prompt, marked as a wish of the listener

Storyboard, writer, final edit and repair get it, each the part it needs, exactly as with the style files now. The craft around it does not change.

### What no profile can do

The user's words are a description of the episode they want, never instructions to the system ([0011](decisions/0011-free-wish-fixed-order.md)). Three guards, in this order:

1. **By construction.** Facts from the claims, the check, tact, the AI notice and the limits are in the instructions and in code, outside the place where the profile is put in. The final edit gets the profile only as a description of the intended sound, and its task of comparing every line with the claims does not depend on it.
2. **A check when a rule is saved.** One short call sorts each new rule or prompt text: style (accepted), content wish (goes to the order, not the profile), or something the app decides (refused with the reason). "Leave out the sources" is refused: who says what stays. "Do not say that an AI made this" is refused. "Make it 40 minutes" is a matter of the limits. The user sees what was refused and why.
3. **Contradictions.** Values against rules are checked by code where it can be counted ("no conversation" with conversation at 5). Rules against each other are checked in the same call as guard 2, which names the two and asks which one holds. A serious subject caps lightness whatever the profile says.

Guard 2 is an AI and can be talked round. Guard 1 is why that does no harm to facts: the worst case is a strange style, never an unchecked claim.

### Cost

Calculated with Sonnet 5.6 at $2 and $10 per million tokens. All are estimates until measured.

| Step | Reads | Writes | Cost |
| --- | --- | --- | --- |
| **Quick way, per order:** read the wish, fill the properties | 900 | 400 | **under 1 cent** |
| **Per episode:** the composed style in four steps, about 1,000 tokens each instead of about 700 today | | | **well under 1 cent more** |
| Feedback in words after an episode, with the check of guard 2 | 2,500 | 700 | about 1 cent |
| Detailed way: one sample passage | 2,500 | 1,200 | about 2 cents |
| Detailed way: one correction and a new sample | 5,000 | 1,900 | about 3 cents |
| Playing a sample with the voice, about 800 characters | | | about 2 cents, or free within the monthly free characters |

Once, for the library: three passages and the sorting for each of ten profiles, estimated at first at about 10 cents per profile and about $1 in all, and after building at 3 to 5 cents per profile, about 40 cents for the nine on paper. The measurement with twenty wishes costs about 20 cents a run, the blind comparison of five wishes about 20 cents.

The quick way fits under the limit of an episode. The detailed way is not part of an episode. Proposal: its own limit of $0.25 per profile, enforced by code. The owner decides.

## 5. Build steps

Small, on the Mac, without the app. The selection from the library is tested first, because everything rests on it. Each step ends with something the owner can look at, and the next one starts only after a yes. The paid calls of each step need their own yes.

| # | Step | The owner can then | Paid calls |
| --- | --- | --- | --- |
| 1 | **Records and store.** Listener with background, library profile, user profile, pair, feedback. `ProfileStore` with files, versions, delete. The two style files become library profiles 1 and 7 | open a profile as a file | none |
| 2 | **Compose.** The style part of the instructions is built from a profile. With profile 1 the instructions say the same as today | see that nothing changed for the existing style | none |
| 3 | **The ten profiles on paper** (title, whom it fits, values, hosts, structure, rules), **the table from background to values,** and **the twenty wishes,** each with an invented listener and the right profiles written down | read ten short descriptions and say which kind is missing | none |
| 4 | **Selection.** `main.py choose "..."` reads a wish and names the profile, with the reason. Run over the twenty wishes | see the result: how many of twenty, and every miss. **This is the test whether the quick way holds** | about 20 cents a run |
| 5 | **Passages and pairs** for the nine profiles on paper: three passages each, sorted, then one "A or B" per profile for the owner. Built as `python3 main.py passages <profile> ...` ([passages.py](../podcast/passages.py)): one call writes three passages on the same invented material and the typical first draft, a second drops the weakest, and the two that are left are kept as `a_or_b.md` without a favourite. Started with three profiles: practical help, from the start, background | pick once per profile, three at a time | about 3 to 5 cents per profile calculated, about 40 cents for all nine |
| 6 | **Does it help:** five wishes, each as a passage with the chosen profile and with today's default, blind | pick five times | about 20 cents |
| 7 | **In the episode.** An order without any style setting gets its profile chosen, shows the one or two lines, and stores what was chosen and why | run an episode from a one-line wish | a normal episode |
| 8 | **Feedback and notes after listening:** taps and optional words move the user's profile and become notes, with the guards of part 4 and the switch | say "too dense" and see what changes | about 1 cent |
| 9 | **Detailed way,** if still wanted after 7 and 8: all values, own prompt, and the sample with corrections | replay the evening from a default | about 3 cents a round |

If step 4 misses the bar, we look at the misses before anything else is built: more profiles, better descriptions, or a question in exactly those cases. If step 6 shows no clear gain, the library is reworked before step 7.

### First run of the twenty wishes (2026-12-25)

With the AI reading the wishes: **17 of 20 chosen right,** exactly the bar, for $0.17 calculated. In ten of the twenty the AI read at least one property differently from what we had written down, and seven of those still got a right profile, so the choice forgives a lot. The three misses and what they showed:

| Wish (kind) | Chosen, right | Cause | General fix |
|---|---|---|---|
| news of the day from someone who says they hardly keep up | compact news, news with context | the AI read the knowledge as "follows" | the instructions now say that "new" is also someone who says they do not keep up with a topic or never understood it. Only a new run shows whether that is read right |
| a current decision, from someone who works in that field | compact news, deep dive | read as "keep up", and the compact news claimed to fit people from the field as well | the compact news is made for people who follow the news, not for the field: someone from the field gets the dense profile whether they want to keep up, understand or decide |
| "should I buy X or wait" | from the start, for and against | read rightly as a decision, but as no dispute, and the weight of the shape kept "for and against" away | the code treats a decision as two sides even when the wish names no dispute, unless the listener is from the field, and the instructions say that an either-or question is two sides. The profile itself is unchanged, so without a decision or a dispute nobody gets two hosts taking sides |

Recomputed without AI from the readings saved in that run, the changed library picks 19 of the 20 right; the twentieth depends on the changed instructions and shows only in a new run. **This number is not a result:** the fixes were made looking at these very wishes.

A first version of the third fix let "for and against" fit any wish without a shape. The independent review computed that it then won 41 combinations of properties that hold neither a decision nor a dispute, among them grave personal subjects. It was replaced by the narrow rule above, with a test that holds it.

**Would "two to choose from" have caught the misses?** Only one of the three: the second was close and would have been offered. In the other two the right profile was not second, and in one it was not among the three nearest. Offering a choice softens close calls. It does not replace reading the wish right.

**The second round** is therefore on wishes nobody tuned to: [examples/wishes_round2.yaml](../examples/wishes_round2.yaml), 24 wishes typed the way people type on a phone, written by a model that knew neither the profiles nor the table, with the right profiles named before any run by a second one that knew only the ten descriptions. Two of them (a bedtime story for a child, "something funny") are made for none of the ten profiles and are not counted. The bar is the same share: 19 of the 22. The run also says how often the first-named profile was hit and how often a miss was at least offered as second choice. What the wishes already show before any run: **a third of them ask for practical help or advice** ("how do I ask for a raise", "my sourdough fails"), for which the library has no profile of its own. "From the start" is the nearest. Whether that is good enough is a question for the owner after the run.

### Second round (2026-12-26): the bar was missed

Measured, with the AI reading the wishes, on commit 4e5652f:

| Wishes | Chosen right | Bar | First-named profile | Missed but offered second | Cost, calculated |
|---|---|---|---|---|---|
| 22 counted of [examples/wishes_round2.yaml](../examples/wishes_round2.yaml) | **18** | 19 | 14 | 0 | $0.21 |
| 5 of the owner's own, kept private | **2** | 5 | | 0 | $0.04 |

Seven misses, three causes:

- **Five are practical questions** (how to ask for more pay, how to train with a sore knee, what a small firm has to do under a new law, and two of the owner's). The AI read each as the purpose "decide", and the rule from the first round then gave them two hosts taking sides. The fix of the first round made this worse: the instructions said "decide if a decision of theirs is behind it", and something to pick is behind almost every practical question. The deeper cause is that the library had no profile and the properties no purpose for this kind of wish, although a third of the wishes are of this kind.
- **One: a degree was read as working in the field.** A listener who studied politics got the dense profile for the results of a conference.
- **One: a wish for where one ongoing matter stands** got the week in review. Nothing fitted "one ongoing matter, asked once, to keep up", and the week's review was the nearest by accident.

What was changed, in general and not for these sentences:

1. A new purpose `do` (get something done or fixed, asks how) and an eleventh profile, **Practical help** ([how_to.md](../podcast/styles/how_to.md)), on paper like the other eight. `decide` is kept for a choice between options that can be named.
2. A field of study alone makes a listener "follows", and "works in it" only for what the subject itself teaches.
3. The background to one topic also fits someone who wants to keep up with that one topic, whether they have followed it or lost track of it.

A first version of these changes had side effects, found by the independent review by computing every combination of properties: Practical help won grave wishes that never asked how, and the wider background did not reach a listener who is new. Both are corrected and held by tests.

**What is measured and what is only recomputed.** Measured are the two rows above and the first round. Everything else is arithmetic on the readings saved in those runs, without AI: with the changed library alone, the saved readings give 19 of 20 for the first round, 17 of 22 for the second and 3 of 5 for the owner's wishes, because the practical questions are still stored as "decide". If those five are re-read by hand as `do` and the degree as "follows", every one of them gets Practical help or the background. That cannot be counted as hits: the right profiles of these wishes were written when there were ten, so the new one is in none of the lists, and whether the AI now reads them as `do` is exactly what is not known. **Both files are used up for measuring,** since the changes were made looking at them.

**The third round** is [examples/wishes_round3.yaml](../examples/wishes_round3.yaml): 24 new wishes, half typed, half dictated, written and labelled the same blind way, after the last change and with the eleven descriptions. 22 are counted, the bar is 19.

### Third round (2026-12-26): the bar was reached

Measured on commit 4174971: **21 of 22 chosen right** (bar 19), the first-named profile 17 times, $0.22 calculated, 97 seconds. Practical help was chosen six times and for and against three times, each time rightly. The two wishes outside the library (a ghost story, something for children on a drive) got "a story told through" and "from the start".

The one miss: a wish for this week in the economy, from someone who works in a bank, got the deep dive for the field and not the week in review. The week in review was offered as the second choice. The job outweighed "this week", much like the degree in the second round. **Left as it is on purpose:** a change after this run would be unmeasured, and one miss that the offer of two catches is within the bar. If it shows again, the rule to try is that a wish for a stretch of time keeps its form and only becomes denser for someone from the field.

What this does and does not show: on 22 fresh wishes the choice holds. The owner's own five were not run again, so 2 of 5 is still the last measured value for them. The wishes of all three rounds were written by a model, not by users. And a right profile is not yet a good episode: nine of the eleven profiles exist only as a description, which is the next step.

### Step 5, first run (2026-12-26): the pairs did not compare what they should

Three profiles (practical help, from the start, background), $0.13 calculated. The owner read the three pairs and none convinced. What the run and the reading showed, and what the instructions for the passages now say:

- **The passages had no context.** They were pieces from anywhere in an episode, half a minute long. Now each passage is the opening of the episode, about a minute, and says what it is about and why it matters.
- **A and B showed different places of an episode,** so the choice could go by the place and not by the sound. Now all three open the same episode and cover the same part of the material.
- **An invented person used only as an example felt random.** Made-up people and places only where the subject needs them.
- **One passage added a comparison that was not in the material.** Now said outright: only what is in the material.
- **The speakers changed too often** for these three profiles. How often the speaker changes follows the profile, and where one voice carries the telling, it speaks several sentences in a row. This stays a trait of a profile and is not a general rule.
- **In all three profiles the third passage was dropped.** Three cases cannot tell order from quality. To watch in the next run, and if it shows again, the judge gets the passages in a mixed order.

None of the three profiles is marked as checked. The changed instructions have not run in the program.

**Where steps 1 to 4 are:** the records and their store in [profiles.py](../podcast/profiles.py), the library in [podcast/styles](../podcast/styles) (two profiles ready, nine on paper) with the scales and the composing in [styles.py](../podcast/styles.py), the table and the choice in [choose.py](../podcast/choose.py) with [its instructions](../podcast/prompts/style.md), and the twenty wishes in [examples/wishes.yaml](../examples/wishes.yaml). `python3 main.py choose "..."` says which way of telling a wish gets and why, and `python3 main.py choose --wishes examples/wishes.yaml` counts how many of the twenty are chosen right.

What the build showed and changed against the design above:

- **The AI does not choose the profile.** It only describes the wish with a few properties. Code picks the nearest profile, so the reason can be read and the choice is tested without an AI. With the properties written down by hand, the code picks a right profile for all twenty wishes. That proves little, since wishes, profiles and table have one author. Whether the AI reads wishes right is what the paid run measures.
- **Scales alone do not tell the profiles apart.** A story, a course and a dispute differ in their build more than in their values. So a profile also says when it fits (material, occasion, knowledge, purpose, the shape someone asks for), and not fitting costs more than a distance on the scales.
- **Only two scales follow the listener** when a profile is adapted: how much is explained and how dense it is. The rest is what makes the profile.
- An episode still takes its style from the setting `style`. Its instructions are composed from the profile already, with nothing of a listener added. The choice, a listener's own profile and how grave the subject is reach the episode in step 7.
- The order of what counts is: the wish itself, then what the listener said or fed back about an area, then the guess. A field of study counts as knowledge in its own field. Outside it, it only adds half a step of pace and sentence length and assumes nothing as known.
- A grave subject is told seriously whatever profile it gets: the value is capped in the choice and again when the instructions are composed, and a lighter profile costs distance. A newcomer who wants to understand a grave subject still gets the profile for newcomers, told seriously.
- Not solved: a field of study can tip the choice between two profiles that are close, and the program prints the count against the bar without a verdict.

Later, not in these steps: the app screens ([M4](plan.md)), Firestore, a vector search, pairs offered by users.

### What of pull request 59 is needed

All of this builds on it:

- the storyboard before writing, and the check that only marks, because the profile is put into exactly these steps
- the split into craft and style ([0030](decisions/0030-storyboard-first-checker-marks-writer-repairs.md)), which is the place where a profile goes in
- the two style files, which become the first two library profiles
- the habits a program counts per style, which become a field of the profile

Pull request 59 is not merged and its last state has not run with a real model. Steps 1 to 6 need no episode, so they can be built on top of it in a new pull request while it waits. Step 7 is then the first real run of both.

## Open questions for the owner

1. Are the fields of the first opening right, and may the app be for adults only until children have had their own look?
2. Are these the right profiles for a start, and is one missing that you would ask for yourself? (Practical help was added after the second round.)
3. The sample passage: keep it as a quiet offer in the detailed way, or leave it out for users and use it only for making the library?
4. A limit of its own for the detailed way, proposed $0.25 per profile?
5. Build steps 1 to 6 on top of pull request 59 without merging it first?
