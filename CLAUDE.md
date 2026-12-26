# Personal AI podcast

Goal, milestones and way of working are in `docs/plan.md`, key decisions in `docs/decisions/`. Read both before you propose or build anything.

## Working together

- Work on exactly one issue. If there is none, propose one.
- Build only once the design is approved. Merge only after an explicit yes.
- If a task involves a key decision, add an ADR with status "proposed". If it contradicts an accepted ADR, stop and ask.
- Change only what the issue asks for. Anything else you notice becomes a new issue.
- Before asking for approval, run the checks and have the `acceptance-reviewer` agent review the change. Give it only the issue and the change, not how it was built. Put its result in the pull request.
- Write down what matters from every conversation in the same task, so it can be looked up later:
  - decisions as an ADR, with reasons and the options that were rejected
  - ideas and scope in `docs/plan.md`
  - estimates with assumptions, sources and date, and later the measured values, for example in `docs/costs.md`
- Say openly what is untested or did not work.

## Language

Everything in the repo and on GitHub is in English: code, docs, commits, issues, pull requests. Talk to the project owner in German. Podcast episodes stay in German.

## Keep private things out

The repo is public. Credentials, profile, knowledge level, interests and generated episodes do not belong in commits, issues or pull requests.

## Code

- Python 3.12. `python3 main.py --help` shows the modes, settings are in `config.yaml`.
- Checks: `pip install -r requirements.txt -r requirements-dev.txt`, then `ruff check .` and `pytest -q`. They run on every pull request and need no network or credentials.
- `references/` transcribes real episodes on the owner's computer. Read [0035](docs/decisions/0035-real-episodes-as-private-style-references.md) before using a transcript.
- AI, voice, sources and delivery stay replaceable: provider code lives in its own module.
