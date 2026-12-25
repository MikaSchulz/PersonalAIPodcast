# From a wish to a style profile

Status: **design, proposed, nothing built.** It turns the decisions [0033](decisions/0033-a-concept-per-episode-fixed-craft.md) and [0034](decisions/0034-style-from-properties-of-listener-and-occasion.md) into something that can be built, and needs the owner's approval before any code. Task: [#66](https://github.com/MikaSchulz/PersonalAIPodcast/issues/66).

## What it is for

A user should get the AI to make exactly the podcast they want, down to the detail, without knowing how prompts work. Today the way an episode sounds comes from two style files that we wrote ([0030](decisions/0030-storyboard-first-checker-marks-writer-repairs.md)). A user cannot change them.

The answer is a **style profile**: a record that belongs to one user and says how their episodes are told. The user builds it by talking, hears or reads the result before anything expensive happens, corrects it in their own words, and the corrections are kept.

Three principles:

1. **One sentence is enough, every detail is possible.** The AI fills what it can derive and asks only what is missing and matters. Everything it filled in can be opened and changed.
2. **Judge a sample, not settings.** Nobody knows whether they want "sentence build 2 of 5". Everybody knows whether a passage sounds right.
3. **A correction is kept as a pair.** "Not like this, because ..., but like this" steers a model better than a rule, and it is how a user naturally complains.

## 1. From wish to profile

### The questions

Every question has a default, so none has to be answered. "Derived" means the AI fills it from the wish, the profile so far and the topic, and marks it as its own guess.

| # | Group | Question | Default | Asked when |
| --- | --- | --- | --- | --- |
| 1 | Topic | What is it about? | none, the only required answer | always, it is the wish |
| 2 | Occasion | Once, a series, or regularly? How long? | once, the length from the profile | only if the wish does not say |
| 3 | Listener | What do you already know about this topic? (new, I follow it, I work in it, or own words) | derived from the profile for this topic area, otherwise "follows it" | the first time for a topic area |
| 4 | Listener | What do you want from it? (keep up, understand, decide, be entertained) | derived from the wish | only if two readings would give clearly different episodes |
| 5 | Listener | Education, optional | empty | never asked, a field in the profile |
| 6 | Style | The values on the scales of 0034 (density, explanation, sentence build, conversation, assessment, distance, pace, lightness) | derived from 1 to 5 by the table | never as numbers. Shown as a sample, see part 2 |
| 7 | Hosts | One or two? Who are they, and how do they differ? | two, proposed by the AI to fit the topic | shown with the sample, changed on request |
| 8 | Structure | How is an episode built? (for example news first then background, one story told through, questions and answers) | derived from occasion and material | shown with the sample |
| 9 | Dos and don'ts | What must be in, what never? | empty | never asked, collected from corrections |
| 10 | Own prompt | Anything else, in your words, as long as you like | empty | always offered, never required |

### The order

1. **The wish.** One text field. "Jeden Morgen zehn Minuten Nachrichten, sachlich, ich kenne mich aus."
2. **The AI reads it** and fills questions 2 to 8. One call.
3. **At most two questions back,** only where the answer is missing and changes the episode. For a new user that is usually prior knowledge. Each has tappable answers and "decide for me".
4. **The proposal:** three lines in plain words (for whom, how it is told, who speaks) and the sample passage of part 2. "Show details" opens every value with where it came from.
5. **Correct or confirm.** Any number of corrections within the limit of part 4.
6. **The order** with its cost, as in [0011](decisions/0011-free-wish-fixed-order.md). Only after this is anything researched.

A user in a hurry answers step 1 and taps twice. A user who wants control opens the details and writes a page under question 10.

## 2. Check by reading or hearing

Before the paid research, the user gets a passage of about 45 seconds in the proposed style, on an invented topic near theirs. It is text first. With the voice of M2 it can be played.

Under it is one field: "What is wrong with it?" The answer is free text. The AI turns it into three things and shows them before they count:

- **changed values**, in words: "shorter sentences" moves sentence build from 3 to 1
- **a pair**: the passage it objected to, the reason in the user's words, and the new passage
- **a do or don't**, if it is a rule and no scale: "days as weekdays"

Then comes a new sample. The user sees what changed and can take a correction back.

### Test case: could a user have reached the news style this way?

The style in [news.md](../podcast/styles/news.md) came from one evening of the owner reading samples and objecting. Replayed through this interface, with the objections shortened and put in English:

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
- Five rounds of reading is a lot. The profile is made once and then reused, and later corrections come one at a time after an episode.
- Not tested: whether the AI turns such sentences into the right values on its own. That evening a human did it. This is the first thing to try in the build steps.

## 3. What is stored and where

Four kinds of records. Field names are a proposal.

**Listener**, one per user:

| Field | Content |
| --- | --- |
| `knowledge` | per topic area: level or own words, source, date |
| `education` | optional, own words |
| `defaults` | length, format, purpose |

**Style profile**, several per user, each for a scope: `everything`, a topic area, or one series. The narrowest that fits an order wins.

| Field | Content |
| --- | --- |
| `scope`, `title` | what it is for, in the user's words |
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

The **shared library** is ours: written by us, on invented topics, public in the repo. The **user's library** is private: their pairs from corrections. A pair moves from a user to the shared library only if the user offers it and its text contains nothing of theirs.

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
| Read the wish, fill the profile | 1,500 | 600 | about 1 cent |
| One sample passage | 2,500 | 1,200 | about 2 cents |
| One correction: values, pair, rule, with the check of guard 2 | 2,500 | 700 | about 1 cent |
| A new sample after it | 2,500 | 1,200 | about 2 cents |
| **Making a profile with three corrections** | | | **about 12 cents, once** |
| Playing a sample with the voice, about 800 characters | | | about 2 cents, or free within the monthly free characters |
| **Per episode:** the composed style in four steps, about 1,000 tokens each instead of about 700 today | | | **well under 1 cent more** |

Making a profile is not part of an episode and would not fit under its limit of $1.00 next to a 15-minute episode. Proposal: its own limit of $0.25 per profile, about eight corrections, enforced by code like the limit of an episode. The owner decides.

## 5. Build steps

Small, on the Mac, without the app. Each ends with something the owner can try, and the next one starts only after a yes. The paid calls of each step need their own yes.

| # | Step | The owner can then | Paid calls |
| --- | --- | --- | --- |
| 1 | **Records and store.** The four records, `ProfileStore` with files, versions, delete. The two style files become two profiles | open a profile as a file and change it | none |
| 2 | **Compose.** The style part of the instructions is built from a profile. With the profile "news" the instructions say the same as today | see that nothing changed for the existing style | none |
| 3 | **Sample.** `main.py sample <profile>` writes a passage in that style | read a sample for each of the two profiles | about 2 cents each |
| 4 | **Correct.** `main.py correct <profile> "..."` shows changed values, pair and rule, asks for a yes, saves a new version and a new sample. With "give me guesses" | replay the evening: start from the default and try to reach the news style. **This is the test whether the idea holds** | about 3 cents a round |
| 5 | **Guards.** The check of rules and prompts, contradictions, the limit per profile | try to talk the profile into dropping sources | about 1 cent a try |
| 6 | **From a wish.** `main.py profile "..."` fills a profile from one sentence and asks at most two questions | make a second, different profile from a sentence | about 1 cent |
| 7 | **In the episode.** An order names a profile, or the narrowest fitting one is taken. The episode stores which version it used | run an episode with their own profile | a normal episode |
| 8 | **Feedback** after an episode moves values and can add a pair | say "too dense" and see the next sample change | about 3 cents |

After step 4 we know whether corrections in words work. If they do not, steps 5 to 8 are not built and we think again.

Later, not in these steps: the app screens ([M4](plan.md)), Firestore, a vector search, sharing pairs between users.

### What of pull request 59 is needed

All of this builds on it:

- the storyboard before writing, and the check that only marks, because the profile is put into exactly these steps
- the split into craft and style ([0030](decisions/0030-storyboard-first-checker-marks-writer-repairs.md)), which is the place where a profile goes in
- the two style files, which become the first two profiles and the first entries of the shared library
- the habits a program counts per style, which become a field of the profile

Pull request 59 is not merged and its last state has not run with a real model. Two ways to go on, for the owner to choose:

- **Merge 59 first**, after one test run, and build the steps above on main. Cleaner, costs one run.
- **Build on top of 59** in a new pull request while 59 waits. Faster, and step 2 would show any fault of 59 anyway. Step 7 then is the first real run of both.

## Open questions for the owner

1. Is the order of questions right: one wish, at most two questions back, then a sample?
2. A limit of its own for making a profile, proposed $0.25?
3. Merge pull request 59 first, or build on top of it?
4. Scope of a profile: is "everything, a topic area, or one series" enough, or does one user need several profiles for the same topic, for example mornings and weekends?
