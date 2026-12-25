# Architecture

How the podcast is built today, how it would run on Google Cloud, and where the reasons are. As of 25 December 2026.

Today, a program on the owner's Mac takes an order and researches it up to a finished dossier. Script, voice, app and Google Cloud are planned.

**How to read it.** The diagrams follow the [C4 model](https://c4model.com): each one looks one level deeper into the one before.

| Look | Meaning |
| --- | --- |
| Blue, none of the words below | exists |
| White with a dashed border, "planned" | does not exist yet |
| Grey, "old" | belongs to the switched-off daily podcast |
| Light grey, "outside" | run by someone else |

**How to jump.** Click an element to go one level deeper, to the code or to the decision behind it.

- In [architecture.html](architecture.html), clicking works everywhere. Download it or open it from your copy of the repo in a browser. It shows this document as published on `main` and needs the internet.
- On GitHub, clicks in diagrams have been [blocked for some people](https://github.com/orgs/community/discussions/46096). If that happens, use the links under each diagram.

| Level | Diagram |
| --- | --- |
| 1 Context | [Context](#context) |
| 2 Containers | [Mac and cloud](#mac-and-cloud), [Later](#later) |
| 3 Components | [Inside the program](#inside-the-program) |
| Sequence | [How an episode is made](#how-an-episode-is-made) |
| Old part | [Old daily podcast](#old-daily-podcast) |
| Reasons | [Decisions](#decisions) |

## Context

Who and what the podcast works with.

```mermaid
flowchart TB
    listener["<b>Listener</b>"]
    podcast["<b>Personal AI podcast</b><br/>makes episodes to order"]
    claude["<b>Claude API</b><br/>outside"]
    sites["<b>Websites and feeds</b><br/>outside"]
    voice["<b>Google voice</b><br/>planned, M2"]
    listener -->|"order, approval"| podcast
    podcast -->|"plan, search, check"| claude
    podcast -->|"news, rules for bots"| sites
    podcast -.->|"script"| voice
    classDef person fill:#0b3a6b,stroke:#0b3a6b,color:#ffffff
    classDef exists fill:#1158a7,stroke:#0b3a6b,color:#ffffff
    classDef outside fill:#dfe5ec,stroke:#8a97a6,color:#12263a
    classDef planned fill:#ffffff,stroke:#1158a7,stroke-width:2px,stroke-dasharray:6 4,color:#12263a
    class listener person
    class podcast exists
    class claude,sites outside
    class voice planned
    click listener href "https://github.com/MikaSchulz/PersonalAIPodcast/blob/main/docs/plan.md" "Who it is for" _blank
    click podcast href "https://github.com/MikaSchulz/PersonalAIPodcast/blob/main/docs/architecture.md#mac-and-cloud" "One level deeper: where it runs" _blank
    click claude href "https://github.com/MikaSchulz/PersonalAIPodcast/blob/main/docs/decisions/0003-claude-api-with-fixed-steps.md" "Why the Claude API" _blank
    click sites href "https://github.com/MikaSchulz/PersonalAIPodcast/blob/main/docs/sources.md" "Which sites can be used" _blank
    click voice href "https://github.com/MikaSchulz/PersonalAIPodcast/blob/main/docs/decisions/0004-keep-current-google-voice.md" "Why this voice" _blank
```

| Element | Go to |
| --- | --- |
| Personal AI podcast | [where it runs](#mac-and-cloud) |
| Claude API | [why the API with fixed steps](decisions/0003-claude-api-with-fixed-steps.md), [which model does what](decisions/0018-cheaper-model-searches.md) |
| Websites and feeds | [which sites can be used](sources.md), [guardrails](decisions/0009-guardrails-for-stored-data.md) |
| Google voice | [why this voice](decisions/0004-keep-current-google-voice.md) |

## Mac and cloud

The same program in two places. Only the parts around it differ. The Mac side exists. The cloud side is proposed in [#24](https://github.com/MikaSchulz/PersonalAIPodcast/issues/24) and not approved yet.

### On the Mac, today

```mermaid
flowchart TB
    listener["<b>Listener</b><br/>in the terminal"]
    github["<b>GitHub</b><br/>code and checks"]
    program["<b>Podcast program</b><br/>on the Mac"]
    files["<b>Folder private/</b><br/>on the Mac"]
    claude["<b>Claude API</b><br/>outside"]
    sites["<b>Websites and feeds</b><br/>outside"]
    listener -->|"order, approval"| program
    github -->|"git pull"| program
    program -->|"every step"| files
    program -->|"sign-in: browser"| claude
    program -->|"news"| sites
    classDef person fill:#0b3a6b,stroke:#0b3a6b,color:#ffffff
    classDef exists fill:#1158a7,stroke:#0b3a6b,color:#ffffff
    classDef outside fill:#dfe5ec,stroke:#8a97a6,color:#12263a
    class listener person
    class github,program,files exists
    class claude,sites outside
    click listener href "https://github.com/MikaSchulz/PersonalAIPodcast/blob/main/docs/plan.md" "Who it is for" _blank
    click claude href "https://github.com/MikaSchulz/PersonalAIPodcast/blob/main/docs/decisions/0014-sign-in-without-a-stored-key.md" "How the program signs in" _blank
    click sites href "https://github.com/MikaSchulz/PersonalAIPodcast/blob/main/docs/sources.md" "Which sites can be used" _blank
    click github href "https://github.com/MikaSchulz/PersonalAIPodcast/blob/main/.github/workflows/checks.yml" "The checks" _blank
    click program href "https://github.com/MikaSchulz/PersonalAIPodcast/blob/main/docs/architecture.md#inside-the-program" "One level deeper: the parts of the program" _blank
    click files href "https://github.com/MikaSchulz/PersonalAIPodcast/blob/main/podcast/episode_store.py" "Code that saves the results" _blank
```

### On Google Cloud, proposed

```mermaid
flowchart TB
    listener["<b>Listener</b><br/>in the terminal"]
    github["<b>GitHub</b><br/>builds, planned"]
    program["<b>Podcast program</b><br/>Cloud Run job, planned"]
    files["<b>Private bucket</b><br/>planned"]
    claude["<b>Claude API</b><br/>outside"]
    sites["<b>Websites and feeds</b><br/>outside"]
    listener -.->|"order, approval"| program
    github -.->|"after a merge"| program
    program -.->|"every step"| files
    program -.->|"sign-in: Google identity"| claude
    program -.->|"news"| sites
    classDef person fill:#0b3a6b,stroke:#0b3a6b,color:#ffffff
    classDef planned fill:#ffffff,stroke:#1158a7,stroke-width:2px,stroke-dasharray:6 4,color:#12263a
    classDef outside fill:#dfe5ec,stroke:#8a97a6,color:#12263a
    class listener person
    class github,program,files planned
    class claude,sites outside
    click listener href "https://github.com/MikaSchulz/PersonalAIPodcast/blob/main/docs/plan.md" "Who it is for" _blank
    click claude href "https://github.com/MikaSchulz/PersonalAIPodcast/blob/main/docs/decisions/0014-sign-in-without-a-stored-key.md" "How the program signs in" _blank
    click sites href "https://github.com/MikaSchulz/PersonalAIPodcast/blob/main/docs/sources.md" "Which sites can be used" _blank
    click github href "https://github.com/MikaSchulz/PersonalAIPodcast/issues/24" "The design in issue 24" _blank
    click program href "https://github.com/MikaSchulz/PersonalAIPodcast/blob/main/docs/decisions/0022-episodes-as-cloud-run-jobs.md" "Why a job, proposed" _blank
    click files href "https://github.com/MikaSchulz/PersonalAIPodcast/blob/main/docs/decisions/0006-episodes-in-a-private-bucket.md" "Why a bucket" _blank
```

| | On the Mac | On Google Cloud | Go to |
| --- | --- | --- | --- |
| Used for | trying out changes | producing the real episodes | [0022](decisions/0022-episodes-as-cloud-run-jobs.md) (proposed) |
| Program | the same | the same, as a Cloud Run job | [its parts](#inside-the-program), [why one program](decisions/0023-one-program-with-saved-steps.md) (proposed) |
| Files | folder `private/` | private bucket | [code](../podcast/episode_store.py), [why a bucket](decisions/0006-episodes-in-a-private-bucket.md) |
| Sign-in to Claude | browser, with `ant` | Google identity | [why no key](decisions/0014-sign-in-without-a-stored-key.md) |
| Approving the plan | question in the terminal | before the production starts | [0022](decisions/0022-episodes-as-cloud-run-jobs.md) (proposed) |
| New version | `git pull` | automatic after a merge | [checks](../.github/workflows/checks.yml) |
| Settings | `config.yaml` | the same file | [settings](../config.yaml) |

**How both stay alike:** same program, same commands, same settings, and the same tests for both kinds of storage. Details are in [0022](decisions/0022-episodes-as-cloud-run-jobs.md).

**What is still missing in the program for the cloud:** storage in the bucket, also for order and profile, sign-in through Google's identity, separate commands for planning and producing, and protection against running the same episode twice at once.

**Where the plan is made:** until the app exists, a short first run of the same program in the cloud makes only the plan and ends. After the approval, a second run produces the episode. Later the app makes the plan.

0022 changes two points of #24: Firestore waits until M3 instead of being set up right away, and an episode takes two commands instead of one. A budget alert warns about costs but does not stop anything.

## Later

What joins on Google Cloud after the first episodes. Nothing here exists yet. Claude and the websites stay as they are and are left out.

```mermaid
flowchart TB
    phone["<b>iPhone app</b><br/>planned, M4"]
    clock["<b>Schedule</b><br/>planned, M5"]
    app["<b>Web app</b><br/>order, plan, player<br/>planned, M4"]
    program["<b>Podcast program</b><br/>planned"]
    subgraph storage["Storage"]
        database["<b>Firestore</b><br/>orders, series, history<br/>planned, M3"]
        bucket["<b>Private bucket</b><br/>scripts, audio<br/>planned"]
    end
    voice["<b>Google voice</b><br/>planned, M2"]
    phone -.-> app
    app -.->|"approved plan"| program
    clock -.->|"starts"| program
    app -.-> storage
    program -.-> storage
    program -.-> voice
    classDef planned fill:#ffffff,stroke:#1158a7,stroke-width:2px,stroke-dasharray:6 4,color:#12263a
    class phone,clock,app,program,database,bucket,voice planned
    click phone href "https://github.com/MikaSchulz/PersonalAIPodcast/blob/main/docs/decisions/0007-iphone-app-with-capacitor.md" "Why Capacitor" _blank
    click clock href "https://github.com/MikaSchulz/PersonalAIPodcast/blob/main/docs/plan.md#milestones" "Milestone M5" _blank
    click app href "https://github.com/MikaSchulz/PersonalAIPodcast/blob/main/docs/decisions/0002-web-app-on-cloud-run.md" "Why a web app" _blank
    click program href "https://github.com/MikaSchulz/PersonalAIPodcast/blob/main/docs/architecture.md#inside-the-program" "One level deeper: the parts of the program" _blank
    click database href "https://github.com/MikaSchulz/PersonalAIPodcast/blob/main/docs/decisions/0015-firestore-as-database.md" "Why Firestore" _blank
    click bucket href "https://github.com/MikaSchulz/PersonalAIPodcast/blob/main/docs/decisions/0006-episodes-in-a-private-bucket.md" "Why a bucket" _blank
    click voice href "https://github.com/MikaSchulz/PersonalAIPodcast/blob/main/docs/decisions/0004-keep-current-google-voice.md" "Why this voice" _blank
```

| Element | When | Go to |
| --- | --- | --- |
| Google voice | M2 | [why this voice](decisions/0004-keep-current-google-voice.md) |
| Firestore: orders, profile, series, claims, listening history | M3 | [why Firestore](decisions/0015-firestore-as-database.md), [what goes where](decisions/0022-episodes-as-cloud-run-jobs.md) (proposed) |
| Private bucket: results of each step, scripts, audio | with #24 | [why a bucket](decisions/0006-episodes-in-a-private-bucket.md) |
| Web app, also makes the plan with Claude | M4 | [why a web app](decisions/0002-web-app-on-cloud-run.md) |
| iPhone app | M4 | [why Capacitor](decisions/0007-iphone-app-with-capacitor.md) |
| Schedule | M5 | [milestones](plan.md#milestones) |

## Inside the program

The parts of the program, the same on the Mac and in the cloud. Arrows show the main direction, the table says exactly who uses whom.

```mermaid
flowchart TB
    episode["<b>episode</b><br/>runs the steps in order"]
    subgraph content["Steps of an episode"]
        order["<b>order</b><br/>the wish"]
        planning["<b>planning</b><br/>the plan"]
        research["<b>research</b><br/>search and read"]
        material["<b>material</b><br/>claims and gaps"]
        script["<b>script</b><br/>planned"]
    end
    subgraph rules["Rules for every step"]
        steps["<b>steps</b><br/>never pay twice"]
        costs["<b>costs</b><br/>limit"]
        optout["<b>optout</b><br/>allowed to read?"]
    end
    subgraph providers["Replaceable connections"]
        ai["<b>ai</b><br/>Claude"]
        web["<b>web</b><br/>pages"]
        feeds["<b>feeds</b><br/>headlines"]
        store["<b>episode_store</b><br/>files"]
    end
    episode --> content
    content --> rules
    content --> providers
    rules --> providers
    classDef exists fill:#1158a7,stroke:#0b3a6b,color:#ffffff
    classDef planned fill:#ffffff,stroke:#1158a7,stroke-width:2px,stroke-dasharray:6 4,color:#12263a
    class episode,order,planning,research,material,steps,costs,optout,ai,web,feeds,store exists
    class script planned
    click episode href "https://github.com/MikaSchulz/PersonalAIPodcast/blob/main/docs/architecture.md#how-an-episode-is-made" "How an episode is made" _blank
    click order href "https://github.com/MikaSchulz/PersonalAIPodcast/blob/main/podcast/order.py" "Open the code" _blank
    click planning href "https://github.com/MikaSchulz/PersonalAIPodcast/blob/main/podcast/planning.py" "Open the code" _blank
    click research href "https://github.com/MikaSchulz/PersonalAIPodcast/blob/main/podcast/research.py" "Open the code" _blank
    click material href "https://github.com/MikaSchulz/PersonalAIPodcast/blob/main/podcast/material.py" "Open the code" _blank
    click steps href "https://github.com/MikaSchulz/PersonalAIPodcast/blob/main/podcast/steps.py" "Open the code" _blank
    click costs href "https://github.com/MikaSchulz/PersonalAIPodcast/blob/main/podcast/costs.py" "Open the code" _blank
    click optout href "https://github.com/MikaSchulz/PersonalAIPodcast/blob/main/podcast/optout.py" "Open the code" _blank
    click ai href "https://github.com/MikaSchulz/PersonalAIPodcast/blob/main/podcast/ai.py" "Open the code" _blank
    click web href "https://github.com/MikaSchulz/PersonalAIPodcast/blob/main/podcast/web.py" "Open the code" _blank
    click feeds href "https://github.com/MikaSchulz/PersonalAIPodcast/blob/main/podcast/feeds.py" "Open the code" _blank
    click store href "https://github.com/MikaSchulz/PersonalAIPodcast/blob/main/podcast/episode_store.py" "Open the code" _blank
    click script href "https://github.com/MikaSchulz/PersonalAIPodcast/issues/8" "Issue 8" _blank
```

| Part | Uses | Why it is like this |
| --- | --- | --- |
| [episode](../podcast/episode.py), started by [main.py](../main.py) | every step and rule, `ai`, `episode_store` | [research loop](decisions/0016-work-like-an-editorial-team.md) |
| [order](../podcast/order.py) | reads the order and profile files itself | [free wish, fixed order](decisions/0011-free-wish-fixed-order.md) |
| [planning](../podcast/planning.py) | `ai`, `feeds`, `web`, `costs` | [like an editorial team](decisions/0016-work-like-an-editorial-team.md) |
| [research](../podcast/research.py) | `ai`, `optout`, `material` | [cheaper model searches](decisions/0018-cheaper-model-searches.md) |
| [material](../podcast/material.py) | `ai`, `costs`, `optout`, `planning` | [structured knowledge](decisions/0008-structured-knowledge-rag-later.md) |
| [steps](../podcast/steps.py) | `episode_store` | [one program with saved steps](decisions/0023-one-program-with-saved-steps.md) (proposed) |
| [costs](../podcast/costs.py) | `episode_store` | [limit per episode](decisions/0012-stronger-model-where-it-counts.md), [numbers](costs.md) |
| [optout](../podcast/optout.py) | `web` | [guardrails](decisions/0009-guardrails-for-stored-data.md), [exceptions](decisions/0017-exceptions-need-written-permission.md) |
| [ai](../podcast/ai.py) | `costs` for every call | [Claude API](decisions/0003-claude-api-with-fixed-steps.md) |
| [web](../podcast/web.py) | nothing else | [which sites](sources.md) |
| [feeds](../podcast/feeds.py) | `web` | [which sites](sources.md) |
| [episode_store](../podcast/episode_store.py) | nothing else | [bucket later](decisions/0006-episodes-in-a-private-bucket.md) |
| Script and final edit | planned: [#8](https://github.com/MikaSchulz/PersonalAIPodcast/issues/8), [#16](https://github.com/MikaSchulz/PersonalAIPodcast/issues/16), [#9](https://github.com/MikaSchulz/PersonalAIPodcast/issues/9) | [final edit](decisions/0016-work-like-an-editorial-team.md) |

Planning, research and material also use small helpers from [prompting](../podcast/prompting.py) and the instructions in [prompts](../podcast/prompts).

## How an episode is made

Every step saves its result as a file. After an interruption, the program goes on with the first step that has no result. Before every AI call, the cost limit is checked.

```mermaid
flowchart TB
    subgraph setup["1. Set up, together with the listener"]
        direction LR
        order["<b>Order</b>"] --> plan["<b>Plan</b><br/>Sonnet"]
        plan --> yes{"Approved?"}
        yes -->|"change"| plan
    end
    subgraph finding["2. Research, on its own"]
        direction LR
        search["<b>Search</b><br/>Haiku"] --> choose["<b>Choose</b><br/>Sonnet"]
        choose --> read["<b>Read</b><br/>Haiku"]
        read --> check["<b>Check</b><br/>Sonnet"]
        check -->|"gaps, twice at most"| search
    end
    subgraph making["3. Make the episode, on its own"]
        direction LR
        write["<b>Script</b><br/>Sonnet, planned"] -.-> edit["<b>Final edit</b><br/>Sonnet, planned"]
        edit -.->|"once"| write
        edit -.-> voice["<b>Voice</b><br/>Google, planned"]
    end
    setup --> finding
    finding -.->|"dossier"| making
    making -.->|"a fact is missing"| finding
    classDef exists fill:#1158a7,stroke:#0b3a6b,color:#ffffff
    classDef person fill:#0b3a6b,stroke:#0b3a6b,color:#ffffff
    classDef planned fill:#ffffff,stroke:#1158a7,stroke-width:2px,stroke-dasharray:6 4,color:#12263a
    class order,plan,search,choose,read,check exists
    class yes person
    class write,edit,voice planned
    click order href "https://github.com/MikaSchulz/PersonalAIPodcast/blob/main/podcast/order.py" "Open the code" _blank
    click plan href "https://github.com/MikaSchulz/PersonalAIPodcast/blob/main/podcast/planning.py" "Open the code" _blank
    click yes href "https://github.com/MikaSchulz/PersonalAIPodcast/blob/main/podcast/episode.py" "Open the code" _blank
    click search href "https://github.com/MikaSchulz/PersonalAIPodcast/blob/main/podcast/prompts/search.md" "Open the instructions" _blank
    click choose href "https://github.com/MikaSchulz/PersonalAIPodcast/blob/main/podcast/prompts/choose.md" "Open the instructions" _blank
    click read href "https://github.com/MikaSchulz/PersonalAIPodcast/blob/main/podcast/prompts/read.md" "Open the instructions" _blank
    click check href "https://github.com/MikaSchulz/PersonalAIPodcast/blob/main/podcast/prompts/check.md" "Open the instructions" _blank
    click write href "https://github.com/MikaSchulz/PersonalAIPodcast/issues/8" "Issue 8" _blank
    click edit href "https://github.com/MikaSchulz/PersonalAIPodcast/blob/main/docs/decisions/0016-work-like-an-editorial-team.md" "Why a final edit" _blank
    click voice href "https://github.com/MikaSchulz/PersonalAIPodcast/blob/main/docs/decisions/0004-keep-current-google-voice.md" "Why this voice" _blank
```

| Step | Result | Code | Instructions to the AI |
| --- | --- | --- | --- |
| Order | `order.json` | [order](../podcast/order.py) | none |
| Plan | `draft.json`, once approved `plan.json` | [planning](../podcast/planning.py) | [plan](../podcast/prompts/plan.md) |
| Approval | | [episode](../podcast/episode.py) | none |
| Own knowledge, before the search and only if the plan asks for it | `known.json` | [material](../podcast/material.py) | [knowledge](../podcast/prompts/knowledge.md) |
| Search | `hits.json` | [research](../podcast/research.py) | [search](../podcast/prompts/search.md) |
| Choose | `links.json` | [research](../podcast/research.py) | [choose](../podcast/prompts/choose.md) |
| Read | `reading.json`, then `notes.json` | [research](../podcast/research.py) | [read](../podcast/prompts/read.md) |
| Check | `checked.json`, at the end `dossier.json` | [material](../podcast/material.py) | [check](../podcast/prompts/check.md) |

Files of extra rounds end in `_1` and `_2`. The costs of all calls are in `usage.json`. Planning, searching, choosing and reading have run with the real Claude API. Own knowledge, the check and extra rounds have only been tested with stand-ins.

## Old daily podcast

Switched off, but the code is still in the repo. The voice is needed again in M2. The Drive upload stays until the app replaces it, see [decision 0006](decisions/0006-episodes-in-a-private-bucket.md).

```mermaid
flowchart LR
    news["<b>Headlines</b><br/>old"]
    cli["<b>Claude Code</b><br/>outside"]
    tts["<b>Google voice</b><br/>old"]
    drive["<b>Google Drive</b><br/>old"]
    news -->|"topics"| cli
    cli -->|"script"| tts
    tts -->|"MP3"| drive
    classDef old fill:#6b7280,stroke:#4b5563,color:#ffffff
    classDef outside fill:#dfe5ec,stroke:#8a97a6,color:#12263a
    class news,tts,drive old
    class cli outside
    click news href "https://github.com/MikaSchulz/PersonalAIPodcast/blob/main/podcast/news_fetcher.py" "Open the code" _blank
    click cli href "https://github.com/MikaSchulz/PersonalAIPodcast/blob/main/.github/workflows/daily-podcast.yml" "Open the workflow" _blank
    click tts href "https://github.com/MikaSchulz/PersonalAIPodcast/blob/main/podcast/tts.py" "Open the code" _blank
    click drive href "https://github.com/MikaSchulz/PersonalAIPodcast/blob/main/podcast/drive_uploader.py" "Open the code" _blank
```

| Element | Go to |
| --- | --- |
| Daily start | [daily-podcast.yml](../.github/workflows/daily-podcast.yml), which calls [main.py](../main.py) |
| Headlines | [news_fetcher](../podcast/news_fetcher.py) |
| Script | Claude Code in the workflow, or [script_writer](../podcast/script_writer.py) with an API key |
| Google voice | [tts](../podcast/tts.py) |
| Google Drive | [drive_uploader](../podcast/drive_uploader.py) |

## Decisions

All decisions are in the [list](decisions/README.md). Checked against the code and the plan on 25 December 2026:

**New, waiting for approval**

| Decision | Why it was missing |
| --- | --- |
| [0022](decisions/0022-episodes-as-cloud-run-jobs.md) Produce episodes as Cloud Run jobs in Belgium | The owner decided to move to Google Cloud earlier. [0013](decisions/0013-produce-on-own-computer-first.md) still says the computer until M4 |
| [0023](decisions/0023-one-program-with-saved-steps.md) One program that runs saved steps in order | Built, but never written down |

**Accepted, but partly outdated.** Accepted decisions are not rewritten, so this is what applies today:

| Decision | What applies today |
| --- | --- |
| [0003](decisions/0003-claude-api-with-fixed-steps.md) Claude API with fixed steps | The choice stands. Order of steps: [0016](decisions/0016-work-like-an-editorial-team.md). Its $0.40 per episode was too low, see [costs](costs.md) |
| [0008](decisions/0008-structured-knowledge-rag-later.md) Structured knowledge | The choice stands, but two details are not built: claims do not note the episode they were used in, and their numbers are only unique within one episode. Needed for series in M3 |
| [0009](decisions/0009-guardrails-for-stored-data.md) Guardrails | All rules stand. Frankfurt was an example for storage in the EU, 0022 proposes Belgium |
| [0015](decisions/0015-firestore-as-database.md) Firestore | The choice stands. It lists orders among the data for Firestore, 0022 proposes to keep them as files until M3. The profile is not mentioned there, 0022 proposes to add it, apart from general knowledge |
| [0016](decisions/0016-work-like-an-editorial-team.md), [0018](decisions/0018-cheaper-model-searches.md) Steps and models | The choices stand. Their cost figures were estimates, the current ones are in [costs](costs.md) |

**Not decided yet, on purpose**

| Question | When |
| --- | --- |
| Setting up Google Cloud with a script or with Terraform | with the approval of [#24](https://github.com/MikaSchulz/PersonalAIPodcast/issues/24) |
| Voices for the dialogue | M2 |
| Removing the old daily podcast | M2, once the voice has moved |
| How the listener signs in to the app | M4 |
