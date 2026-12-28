# Architecture

How the podcast is built today, how it would run on Google Cloud, and where the reasons are. As of 26 December 2026.

Today, a program on the owner's Mac takes an order, researches it, writes the script and checks it. Voice and app are planned. Google Cloud is set up, but no episode has been made there. For the voice, the code is there but not connected.

The diagrams are in [workspace.dsl](workspace.dsl): one model of the podcast in the [C4 style](https://c4model.com), drawn by [Structurizr](https://structurizr.com) ([why](decisions/0024-structurizr-for-the-architecture.md)). This page only holds what does not fit into a diagram.

## Open the diagrams

**On the web:** <https://mikaschulz.github.io/PersonalAIPodcast/>. Nothing to install, works on the phone too, and updates itself after every change on `main` ([why there](decisions/0025-diagrams-on-github-pages.md)).

**As a file on the computer:** run this in the folder of the repo, then open `output/architecture/index.html` in a browser. [Docker](https://docs.docker.com/desktop/) is only needed while it runs.

```
python3 scripts/architecture_site.py
```

**In Structurizr itself**, which also shows the list of all decisions and follows changes to the model right away:

```
docker run -it --rm -p 127.0.0.1:8080:8080 -v "$PWD/docs:/usr/local/structurizr" structurizr/structurizr:2026.10.26 local
```

To keep it running in the background, use `-d --name podcast-structurizr` instead of `-it`, and stop it with `docker stop podcast-structurizr`.

Or with Java 21 and [structurizr.war](https://download.structurizr.com/structurizr.war), saved outside the repo. This is always the newest version, while the Docker one is pinned:

```
java -jar ~/Downloads/structurizr.war local docs
```

Then open <http://localhost:8080>. It takes about 20 seconds to start and stops with Ctrl+C. The diagrams and decisions stay on the computer, only links to code open GitHub.

## Jump around

- **Double-click a box**, or tap it twice on the phone, to go one level deeper, to its code or to the decision behind it. If there are several targets, a list appears: "Podcast program" in diagram 2 offers three diagrams and the code.
- **Alt and double-click** skips the list and opens the main link of the box.
- Code and decisions open in a new tab. If nothing happens, the browser may block new tabs.
- **Decisions** on the start page of Structurizr shows all decisions with status and date. Links between them work there too.

Where it does not work:

- On GitHub itself, also in its wiki. It shows the model only as text.
- Decisions on the web page and in the file open on GitHub, not next to the diagrams.
- On arrows, on the frames of groups, and on the frames "Folder private/" and "Outside".
- Inside the other frames in 6 and 7. Double-click their name at the bottom left.
- On links to files that are not on `main` yet, such as decisions waiting for approval.

| Diagram | Shows |
| --- | --- |
| 1 Context | who and what the podcast works with |
| 2 All parts | program, files, and later app and database |
| 3 The steps, 4 The safeguards | the inside of the program |
| 5 How an episode is made | the order of the steps |
| 6 On the Mac, 7 On Google Cloud | where the same parts run |
| 8 Files and setup | what decides between folder and bucket |

Blue exists. A dashed border means planned. Grey is run by someone else. The diagrams follow the light or dark mode of the computer.

## Mac and cloud

The same program in two places, only the parts around it differ. The Mac side exists. The cloud side is decided in [0022](decisions/0022-episodes-as-cloud-run-jobs.md) and described in [infra](../infra/README.md). Its parts exist since 26 December 2026, but no episode has been made there. What is open is in [#24](https://github.com/MikaSchulz/PersonalAIPodcast/issues/24).

| | On the Mac | On Google Cloud | Go to |
| --- | --- | --- | --- |
| Used for | trying out changes | producing the real episodes | [0022](decisions/0022-episodes-as-cloud-run-jobs.md) |
| Program | the same | the same, as a Cloud Run job | [why one program](decisions/0023-one-program-with-saved-steps.md) |
| Files | folder `private/` | private bucket | [code](../podcast/storage.py), [why a bucket](decisions/0006-episodes-in-a-private-bucket.md) |
| Sign-in to Claude | browser, with `ant` | Google identity | [why no key](decisions/0014-sign-in-without-a-stored-key.md) |
| Who answers | the Claude API. For own tests also Claude Code on the owner's plan, with `--ai plan` | only the Claude API | [0028](decisions/0028-ai-access-behind-a-port.md) |
| Writing guide, used when a brief is there too | folder `private/stilwissen/` | copy in Firestore | [code](../podcast/guide.py), [0037](decisions/0037-pieces-written-by-a-private-guide.md) |
| Approving the plan | question in the terminal | `plan` ends with the plan, `continue --yes` accepts it | [0022](decisions/0022-episodes-as-cloud-run-jobs.md) |
| New version | `git pull` | automatic after a merge, back to the last one if its check fails | [deploy](../.github/workflows/deploy.yml) |
| Settings | `config.yaml` | the same file | [settings](../config.yaml) |

**How both stay alike:** same program, same commands, same settings, and the same tests for both kinds of storage. Details are in [0022](decisions/0022-episodes-as-cloud-run-jobs.md).

**What has not been tried:** a whole episode on Google Cloud, the sign-in to Claude there and the deployment. Files, database and image have run against stand-ins, with `docker compose`.

**Where the plan is made:** until the app exists, a short first run of the same program in the cloud makes only the plan and ends. After the approval, a second run produces the episode. Later the app makes the plan.

0022 changes one point of #24: an episode takes two commands instead of one. [0036](decisions/0036-google-cloud-set-up-with-terraform.md) says how the setup is described and what stops the costs.

## How an episode is made

Every step saves its result as a file. After an interruption, the program goes on with the first step that has no result. Before every AI call, the cost limit is checked.

| Step | Result | Code | Instructions to the AI |
| --- | --- | --- | --- |
| Order | `order.json` | [order](../podcast/order.py) | none |
| Plan | `draft.json`, once approved `plan.json` | [planning](../podcast/planning.py) | [plan](../podcast/prompts/plan.md) |
| Approval | | [episode](../podcast/episode.py) | none |
| Own knowledge, before the search. Empty for plans that rely on current sources | `known.json` | [material](../podcast/material.py) | [knowledge](../podcast/prompts/knowledge.md) |
| Search | `hits.json` | [research](../podcast/research.py) | [search](../podcast/prompts/search.md) |
| Choose | `links.json` | [research](../podcast/research.py) | [choose](../podcast/prompts/choose.md) |
| Read | `reading.json`, then `notes.json` | [research](../podcast/research.py) | [read](../podcast/prompts/read.md) |
| Check | `checked.json`, at the end `dossier.json` | [material](../podcast/material.py) | [check](../podcast/prompts/check.md) |
| Storyboard: angle, key points, order, one idea and one scene per section | `storyboard.json` | [storyboard](../podcast/storyboard.py) | [storyboard](../podcast/prompts/storyboard.md), for overviews also [storyboard_overview](../podcast/prompts/storyboard_overview.md) |
| Write | `written.json`, and `script.md` for reading | [script](../podcast/script.py) | [write](../podcast/prompts/write.md) |
| Final edit: marks what the material does not back, gives up to three pieces of advice | `edited.json` | [final_edit](../podcast/final_edit.py) | [final_edit](../podcast/prompts/final_edit.md) |
| Repair what was marked, also the length. Only if there is something | `revised.json` | [script](../podcast/script.py) | [write](../podcast/prompts/write.md) |
| Compare the repaired sections, cut what is still unsupported | `final.json`, and `script.md` again | [final_edit](../podcast/final_edit.py) | [final_edit](../podcast/prompts/final_edit.md) |

The final edit never changes the script itself. A marked line that the writer did not repair is cut. If the last check cannot be paid or fails, the repair is left out and every marked line is cut. A program names what it can count: the length, a section without claims, the same host twice in a row, short news in the wrong place. The final edit cannot start another round of research yet, see [#55](https://github.com/MikaSchulz/PersonalAIPodcast/issues/55). Why the steps are split like this: [0030](decisions/0030-storyboard-first-checker-marks-writer-repairs.md).

Every section of the script names the key points and claims it covers. Claims that do not exist are taken out by the program, and so are sources that went on one of our lists after they were read.

Files of the extra round end in `_1`. The costs of all calls are in `usage.json`, who answers them in `ai.json`. Everything up to the check, with two extra rounds, has run with the real Claude API. Storyboard, script, final edit and repair have run with real Claude on a plan. Own knowledge and styles from a private folder have only been tested with stand-ins.

## Decisions

All decisions are in the [list](decisions/README.md). Checked against the code and the plan on 25 December 2026:

**New since this check**

| Decision | Why it was missing |
| --- | --- |
| [0022](decisions/0022-episodes-as-cloud-run-jobs.md) Produce episodes as Cloud Run jobs in Belgium | The owner decided to move to Google Cloud earlier. [0013](decisions/0013-produce-on-own-computer-first.md) still says the computer until M4 |
| [0023](decisions/0023-one-program-with-saved-steps.md) One program that runs saved steps in order | Built, but never written down |
| [0024](decisions/0024-structurizr-for-the-architecture.md) Structurizr as the one source for the architecture | New question: which tool |
| [0025](decisions/0025-diagrams-on-github-pages.md) Show the diagrams on GitHub Pages | New question: how to see them without Structurizr |
| [0026](decisions/0026-remove-the-daily-podcast-now.md) Remove the old daily podcast now | It was planned for M2, but nothing needs it any more |
| [0027](decisions/0027-no-state-controlled-media-or-summarisers.md) Leave out state-controlled media and summarisers | New question: which sources are reliable enough. Shown by the first complete research run |
| [0028](decisions/0028-ai-access-behind-a-port.md) Exchangeable access to the AI | New wish: own tests on the Claude plan instead of API credit |

**Accepted, but partly outdated.** Accepted decisions are not rewritten, so this is what applies today:

| Decision | What applies today |
| --- | --- |
| [0003](decisions/0003-claude-api-with-fixed-steps.md) Claude API with fixed steps | The choice stands. Order of steps: [0016](decisions/0016-work-like-an-editorial-team.md). Its $0.40 per episode was too low, see [costs](costs.md) |
| [0006](decisions/0006-episodes-in-a-private-bucket.md) Private bucket and own app | The choice stands. The Google Drive upload it wanted to keep until then is gone, see [0026](decisions/0026-remove-the-daily-podcast-now.md) |
| [0008](decisions/0008-structured-knowledge-rag-later.md) Structured knowledge | The choice stands, but two details are not built: claims do not note the episode they were used in, and their numbers are only unique within one episode. Needed for series in M3 |
| [0009](decisions/0009-guardrails-for-stored-data.md) Guardrails | All rules stand. Frankfurt was an example for storage in the EU, 0022 chooses Belgium |
| [0014](decisions/0014-sign-in-without-a-stored-key.md) Sign-in without a key | The choice stands. The program no longer reads a `.env` file, so only a key set in the terminal wins over the sign-in. For own tests there is a second sign-in, see [0028](decisions/0028-ai-access-behind-a-port.md) |
| [0015](decisions/0015-firestore-as-database.md) Firestore | The choice stands. It lists orders among the data for Firestore, 0022 keeps them as files until M3. The profile is not mentioned there, 0022 adds it, apart from general knowledge |
| [0016](decisions/0016-work-like-an-editorial-team.md), [0018](decisions/0018-cheaper-model-searches.md) Steps and models | The choices stand. Their cost figures were estimates, the current ones are in [costs](costs.md) |

**Not decided yet, on purpose**

| Question | When |
| --- | --- |
| Voices for the dialogue | M2 |
| How the listener signs in to the app | M4 |
