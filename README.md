# Personal AI podcast

Makes podcast episodes on the topics you want, fitted to what you already know. Episodes are in German.

**Being built.** Today the program plans an episode, researches it, writes the script and checks it. Voice, series and an iPhone app follow.

| Read on | |
| --- | --- |
| [Project plan](docs/plan.md) | goal, milestones, way of working |
| [Architecture](docs/architecture.md) and [clickable diagrams](https://mikaschulz.github.io/PersonalAIPodcast/) | how it is built |
| [Decisions](docs/decisions/README.md) | why it is built this way |
| [Costs](docs/costs.md) | what an episode costs |
| [Issues](https://github.com/MikaSchulz/PersonalAIPodcast/issues) | what is being worked on |

## Set up once

On macOS or Linux, with Python 3.12 or newer:

```
git clone https://github.com/MikaSchulz/PersonalAIPodcast.git && cd PersonalAIPodcast
python3 -m venv .venv && .venv/bin/pip install -r requirements.txt
curl -fsSL https://platform.claude.com/install/ant.sh | sh
ant auth login     # choose the organization that has the credit
ant auth status    # shows which sign-in is used
mkdir -p private && cp examples/order.yaml examples/profile.yaml private/
```

No API key is needed ([decision 0014](docs/decisions/0014-sign-in-without-a-stored-key.md)). If `ANTHROPIC_API_KEY` is set in your terminal, it wins over the sign-in. If Claude Code warns that its own `/login` is about to expire, renew that first. Otherwise it can switch to this sign-in and be billed to the Console organization.

## Make an episode

Change your copies in `private/` and start:

```
.venv/bin/python main.py episode private/order.yaml
```

The program shows the order with its estimated cost and asks before it starts. Then it plans the episode for about 4 cents and shows the plan: the question it answers, its points, whether it needs current sources, and the searches. Accept it with `y`, or write what should be different.

After that it researches and saves a dossier: claims in our own words, each with a link to its source or marked as the AI's own knowledge. If something important is missing, it searches again, once at most. Pages that opt out of automated use are skipped and counted. Research, storyboard, writing, final edit and repair have each been tried with real Claude. Styles from a private folder have only run with stand-ins.

Then it plans the script in a storyboard, as an editorial team would: the angle, the order, one idea and one scene per section, and what is left out. It writes the script from that and saves it as `script.md` for reading, with key points and sources. Under each section you see which claims it rests on. A final edit compares every statement with the dossier, marks what is not backed and gives up to three pieces of advice. The writer repairs the marked sections once, the repaired sections are compared again, and what is still unsupported is cut. `script.md` lists what was rewritten or cut with the reason, the advice, and what is still missing. The check is made by an AI too and can miss mistakes. Whether an episode [grips](docs/quality.md) is for you to say.

If a run stops, `.venv/bin/python main.py continue <episode>` goes on after the last finished step. `.venv/bin/python main.py costs <episode>` shows what an episode has cost. Everything in `private/` stays on your computer, unless you use Google Cloud as described below.

`.venv/bin/python main.py check` tests for free whether files, profile and sign-in work.

## On Google Cloud

The same program can run as a job on Google Cloud, with the files in a private bucket. **The parts exist, but no episode has been made there yet.** [infra](infra/README.md) describes the setup. Nobody can answer questions there, so an episode takes two commands:

```
export PODCAST_PROJECT=<your project>
scripts/cloud.sh plan private/order.yaml
scripts/cloud.sh change <episode> "what should be different"     # only if needed
scripts/cloud.sh continue <episode> --yes
scripts/cloud.sh get <episode>
```

With [Docker](https://docs.docker.com/desktop/), the setup runs on your own computer too, with stand-ins for bucket and database: `docker compose run --build --rm podcast check`.

## Try it out on your Claude plan

If you have a paid Claude plan, your own tests can use its limits instead of API credit ([decision 0028](docs/decisions/0028-ai-access-behind-a-port.md)). It needs [Claude Code](https://code.claude.com/docs/en/setup), up to date and signed in with your Claude account:

```
claude update
claude auth login
.venv/bin/python main.py episode private/order.yaml --ai plan
```

- Searching and reading pages still use the API and cost credit, because only there our rules for sites are certain to hold.
- `continue` stays on the plan. `--ai api` or `--ai plan` changes that, also for an episode that was started the other way.
- The program stops if Claude Code is not signed in with a plan, and when the limits of the plan are reached.
- Switch off usage credits in Claude under Settings > Usage. Otherwise Claude Code goes on for money when the limits are reached.
- Only for yourself: a plan must not answer for other listeners. Results can differ a little from the API.
- Claude Code adds the email address of your account to every call. Nothing else from your computer gets in, apart from its system and folder names.

**Tried with a real plan:** one short question and three scripts with their final edit, the last of them in the present order of steps.

## Work on the code

```
.venv/bin/pip install -r requirements.txt -r requirements-dev.txt
.venv/bin/ruff check . && .venv/bin/pytest -q
```

Every package has one exact version, so your computer and the checks use the same ones. To add or change a package, edit `requirements.in` or `requirements-dev.in` and run the command at the top of that file with [uv](https://docs.astral.sh/uv/). Updates arrive once a month as a pull request from Dependabot. After pulling one, run the first command above again.

The checks need neither network nor sign-in. Settings are in [config.yaml](config.yaml), among them `style` and `styles_dir`, see below. Rules for working with Claude in [CLAUDE.md](CLAUDE.md).

**An episode made of pieces.** If you keep a writing guide (`private/stilwissen/`, in the cloud its copy in Firestore) and a brief, the program picks the stories of the episode. For each it first makes a fact sheet: every fact once with all its sources, what they contradict each other on and what is missing. Then the story is planned, checked against the material, written and checked again, with the orders of your guide. Plan and text are each corrected at most twice. With `[[field objected ?]]` in the order `check`, the check of the text is told what the checks of the plan objected to. The guide holds every instruction for that and, as its part `ablauf`, the recipe that says which parts make up which order. Its part `regeln` can hold rules with the steps and choices they are for ([format](podcast/rules.py)); where the recipe says `[[rules step]]`, the program puts in those that hold for the brief. The brief is `private/brief.yaml`:

```yaml
listener: |        # lines about the listener, as your guide expects them
  ...
values: {}         # the listener's value on each scale of your guide
length: "..."      # how long one piece is, in the words of your guide
pieces: 3          # how many stories, 3 if left out
extra: ""          # optional: one more line for every piece
```

Under each piece the program reports how it will sound: words per sentence and how much they vary, the longest sentence, the readability index LIX, numbers per 100 words, sentences in a row with the same first word, and the longest stretch of one speaker ([code](podcast/measure.py)). Counting needs no AI and stops nothing. What stands out is named if the recipe of your guide sets `limits`:

```yaml
limits:            # all optional, the numbers are yours
  words_per_minute: ...
  average_words: [..., ...]   # from, to
  sentence_words: ...         # the longest sentence
  turn_seconds: ...           # one speaker at a stretch
  least_spread: ...           # below it, sentences are too alike in length
  lix: ...
  numbers_per_100_words: ...
  same_starts: ...
```

A choice on a scale can bring `limits` of its own, for example for one voice. If the recipe also has an order `reshape` (fields `text` and `marked`), the sentences that stand out are reworded once. Only they are replaced, and only if that helps and the check against the material finds nothing in them.

The pieces stand one after the other in `script.md`. Nothing greets, joins or closes them yet. Without guide or brief, an episode is made from a storyboard as before. Why: [ADR 0037](docs/decisions/0037-pieces-written-by-a-private-guide.md) and [0038](docs/decisions/0038-fact-sheet-and-rules-per-piece.md).

**How an episode is told** is yours to say, and stays on your machine. A style is a Markdown file in `private/styles/`, a folder that Git ignores:

```markdown
---
title: My evening news
basis: [current, mixed]   # optional: `style: auto` takes this file for such episodes. Also: knowledge
habits: [agreeing]        # optional: what a program counts. Also: summing_up, nested, imagine
---
# storyboard

What the planning step should know about this way of telling.

# write

What the writer should know: who speaks how long, how sentences are built, an example passage.

# final_edit

What counts as a weakness in this style.
```

With `style: auto`, an episode gets the first file whose `basis` names its kind, and otherwise the built-in style `plain`, which takes tone and level from your order. Without the folder every episode is told plainly. A style that the settings name and that has no file is refused before anything is paid.
