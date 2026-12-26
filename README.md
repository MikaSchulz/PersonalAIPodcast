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

After that it researches and saves a dossier: claims in our own words, each with a link to its source or marked as the AI's own knowledge. If something important is missing, it searches again, at most twice. Pages that opt out of automated use are skipped and counted. Writing and checking have not been tried with the real Claude API yet, the research has.

Then it writes the script and saves it as `script.md` for reading, with key points and sources. Under each section you see which claims it rests on. If the length is off by more than a fifth, it is corrected once. A final edit then checks the [quality](docs/quality.md) and compares every fact with the dossier. Wrong or unsupported statements are corrected or cut, and weak passages are rewritten once. `script.md` lists every correction with its reason, and what is still missing. The check is made by an AI too and can miss mistakes.

If a run stops, `.venv/bin/python main.py continue <episode>` goes on after the last finished step. `.venv/bin/python main.py costs <episode>` shows what an episode has cost. Everything in `private/` stays on your computer.

## Keep real episodes as style references

Give the program a Spotify link to an episode you like. It finds the same episode in the public feed of the show and transcribes it on your computer, without cost:

```
.venv/bin/pip install -r requirements-transcribe.txt     # once
.venv/bin/python main.py transcribe "https://open.spotify.com/episode/..."
```

The first time, it also loads about 0.5 GB of speech models. Each episode gets a folder in `private/examples/`, which Git ignores:

| File | What is in it |
| --- | --- |
| `about.yaml` | show, publisher, date, genres, keywords, links, and `what_i_like` for your own notes |
| `transcript.md` | the transcript for reading, with times and speakers |
| `transcript.json` | the same for programs |
| `measures.json` | how long a speaker talks in one go, handovers, sentence length, pace. Up to four words in between, such as "Ja, genau.", count as an interjection, not as a handover |

- If the title is not found or fits several shows, add `--show "Name of the show"`. An audio file works instead of a link.
- **Who is who:** speakers that sound the same are joined, and all get a name by how long and where they are heard: hosts, station voice, guests. Who is heard only for a moment is called "Unclear 1", "Unclear 2". The text is not used for that. These are guesses, and a guest who talks a lot from the start counts as a host. You can correct the names at the end of `about.yaml`. Then `.venv/bin/python main.py speakers` updates transcript and measurements in a moment, without transcribing again.
- `--speakers 5` sets the number of voices, station voice and interviewed people included. Only use it if you know the number exactly, because a number that is too small mixes different voices.
- `--again` makes a second transcript of the same episode, for example without `--speakers`. The first one stays.
- Shows that exist only on Spotify do not work, because their audio is copy-protected.
- `about.yaml` says whether an AI may read the transcript, in `ai_may_read_transcript`. You can change it there for your own private learning. Transcripts and everything learned from them stay on your computer and out of this repo: [decision 0035](docs/decisions/0035-real-episodes-as-private-style-references.md).

**Tried so far** on a Mac with real episodes: link, feed and transcript work. Station voices and interviewed people count as speakers too, and one voice can be split, so split voices are joined automatically. Very short clips are sometimes given to the wrong speaker.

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

**Tried with a real plan only once**, with one short question. A whole episode has not run this way yet.

## Work on the code

```
.venv/bin/pip install -r requirements.txt -r requirements-dev.txt
.venv/bin/ruff check . && .venv/bin/pytest -q
```

Every package has one exact version, so your computer and the checks use the same ones. To add or change a package, edit `requirements.in` or `requirements-dev.in` and run the command at the top of that file with [uv](https://docs.astral.sh/uv/). Updates arrive once a month as a pull request from Dependabot. After pulling one, run the first command above again.

The checks need neither network nor sign-in. Settings are in [config.yaml](config.yaml), rules for working with Claude in [CLAUDE.md](CLAUDE.md).
