# Architecture

How the podcast is built today, how it would run on Google Cloud, and where the reasons are. As of 25 December 2026.

Today, a program on the owner's Mac takes an order and researches it up to a finished dossier. Script, voice, app and Google Cloud are planned.

**How to read it.** The diagrams follow the [C4 model](https://c4model.com): each one looks one level deeper into the one before.

| Look | Meaning |
| --- | --- |
| Dark blue, none of the words below | exists |
| White with a dashed border, "planned" | does not exist yet |
| Grey, "old" | belongs to the switched-off daily podcast |
| Light grey, "outside" | run by someone else |

**How to jump.** Click an element to go one level deeper, to the code or to the decision behind it.

- In [architecture.html](architecture.html), clicking works everywhere. Download it or open it from your copy of the repo in a browser. It shows this document as published on `main` and needs the internet.
- On GitHub, clicks in diagrams have been [blocked for some people](https://github.com/orgs/community/discussions/46096). If that happens, use the links under each diagram.

| Level | Diagram |
| --- | --- |
| 1 Context | [Context](#context) |
| 2 Containers | [On the Mac today](#on-the-mac-today), [On Google Cloud, proposed](#on-google-cloud-proposed) |
| 3 Components | [Inside the program](#inside-the-program) |
| Sequence | [How an episode is made](#how-an-episode-is-made) |
| Old part | [The old daily podcast](#the-old-daily-podcast) |
| Decisions | [What is decided and what is open](#what-is-decided-and-what-is-open) |

## Context

Who and what the podcast works with.

```mermaid
flowchart TB
    listener["<b>Listener</b><br/>[person]<br/>orders episodes, approves the plan"]
    podcast["<b>Personal AI podcast</b><br/>[system, exists up to the research]<br/>turns a wish into an episode"]
    daily["<b>Daily podcast</b><br/>[system, old, switched off]<br/>one news episode a day"]
    claude["<b>Claude API</b><br/>[outside, Anthropic]<br/>plans, searches, reads, checks"]
    sites["<b>Websites and feeds</b><br/>[outside]<br/>news and background"]
    voice["<b>Google voice</b><br/>[outside, planned for M2]<br/>turns the script into audio"]
    listener -->|"order, approval"| podcast
    podcast -->|"dossier today, episodes later"| listener
    podcast -->|"tasks with a cost limit"| claude
    podcast -->|"reads feeds and opt-outs"| sites
    claude -->|"searches and reads pages"| sites
    podcast -.->|"script"| voice
    classDef person fill:#0b3a6b,stroke:#0b3a6b,color:#ffffff
    classDef exists fill:#1158a7,stroke:#0b3a6b,color:#ffffff
    classDef planned fill:#ffffff,stroke:#1158a7,stroke-width:2px,stroke-dasharray:6 4,color:#12263a
    classDef old fill:#6b7280,stroke:#4b5563,color:#ffffff
    classDef outside fill:#dfe5ec,stroke:#8a97a6,color:#12263a
    class listener person
    class podcast exists
    class daily old
    class claude,sites outside
    class voice planned
    click listener href "https://github.com/MikaSchulz/PersonalAIPodcast/blob/main/docs/plan.md" "Who it is for" _blank
    click podcast href "https://github.com/MikaSchulz/PersonalAIPodcast/blob/main/docs/architecture.md#on-the-mac-today" "One level deeper: what runs on the Mac" _blank
    click daily href "https://github.com/MikaSchulz/PersonalAIPodcast/blob/main/docs/architecture.md#the-old-daily-podcast" "The old daily podcast" _blank
    click claude href "https://github.com/MikaSchulz/PersonalAIPodcast/blob/main/docs/decisions/0003-claude-api-with-fixed-steps.md" "Why the Claude API" _blank
    click sites href "https://github.com/MikaSchulz/PersonalAIPodcast/blob/main/docs/sources.md" "Which sites can be used" _blank
    click voice href "https://github.com/MikaSchulz/PersonalAIPodcast/blob/main/docs/decisions/0004-keep-current-google-voice.md" "Why this voice" _blank
```

| Element | Go to |
| --- | --- |
| Personal AI podcast | [on the Mac today](#on-the-mac-today), [on Google Cloud](#on-google-cloud-proposed) |
| Daily podcast | [old part](#the-old-daily-podcast) |
| Claude API | [why the API with fixed steps](decisions/0003-claude-api-with-fixed-steps.md), [which model does what](decisions/0018-cheaper-model-searches.md) |
| Websites and feeds | [which sites can be used](sources.md), [guardrails](decisions/0009-guardrails-for-stored-data.md) |
| Google voice | [why this voice](decisions/0004-keep-current-google-voice.md) |

## On the Mac today

Everything here exists. Personal things stay on the Mac, and the public repo only holds code and documents.

```mermaid
flowchart TB
    listener["<b>Listener</b><br/>[person]<br/>types in the terminal"]
    subgraph mac["Owner's Mac"]
        program["<b>Podcast program</b><br/>[Python 3.12, exists]<br/>main.py episode, continue, costs"]
        private["<b>private/</b><br/>[folder, exists, ignored by Git]<br/>profile, orders, results as JSON"]
        settings["<b>config.yaml</b><br/>[file, exists]<br/>models, limit, feeds, closed sites"]
        signin["<b>ant</b><br/>[Anthropic's program, exists]<br/>browser sign-in, no stored key"]
    end
    subgraph github["GitHub, public"]
        repo["<b>Repository</b><br/>[exists]<br/>code, docs, issues, no episodes"]
        checks["<b>Checks</b><br/>[GitHub Actions, exists]<br/>ruff and pytest"]
    end
    claude["<b>Claude API</b><br/>[outside]"]
    sites["<b>Websites and feeds</b><br/>[outside]"]
    listener -->|"starts, answers yes or no"| program
    program -->|"saves every step"| private
    program -->|"reads"| settings
    program -->|"gets short-lived access"| signin
    program -->|"steps of an episode"| claude
    program -->|"feeds, robots.txt, opt-outs"| sites
    claude -->|"web search and fetch"| sites
    repo -->|"git pull, by hand"| program
    repo -->|"every pull request"| checks
    classDef person fill:#0b3a6b,stroke:#0b3a6b,color:#ffffff
    classDef exists fill:#1158a7,stroke:#0b3a6b,color:#ffffff
    classDef planned fill:#ffffff,stroke:#1158a7,stroke-width:2px,stroke-dasharray:6 4,color:#12263a
    classDef old fill:#6b7280,stroke:#4b5563,color:#ffffff
    classDef outside fill:#dfe5ec,stroke:#8a97a6,color:#12263a
    class listener person
    class program,private,settings,signin,repo,checks exists
    class claude,sites outside
    click listener href "https://github.com/MikaSchulz/PersonalAIPodcast/blob/main/docs/plan.md" "Who it is for" _blank
    click program href "https://github.com/MikaSchulz/PersonalAIPodcast/blob/main/docs/architecture.md#inside-the-program" "One level deeper: the parts of the program" _blank
    click private href "https://github.com/MikaSchulz/PersonalAIPodcast/blob/main/podcast/episode_store.py" "Code that saves the results" _blank
    click settings href "https://github.com/MikaSchulz/PersonalAIPodcast/blob/main/config.yaml" "The settings" _blank
    click signin href "https://github.com/MikaSchulz/PersonalAIPodcast/blob/main/docs/decisions/0014-sign-in-without-a-stored-key.md" "Why no key" _blank
    click repo href "https://github.com/MikaSchulz/PersonalAIPodcast/blob/main/docs/decisions/0005-tasks-in-github-issues.md" "How we work on GitHub" _blank
    click checks href "https://github.com/MikaSchulz/PersonalAIPodcast/blob/main/.github/workflows/checks.yml" "The checks" _blank
    click claude href "https://github.com/MikaSchulz/PersonalAIPodcast/blob/main/docs/decisions/0003-claude-api-with-fixed-steps.md" "Why the Claude API" _blank
    click sites href "https://github.com/MikaSchulz/PersonalAIPodcast/blob/main/docs/sources.md" "Which sites can be used" _blank
```

| Element | Go to |
| --- | --- |
| Podcast program | [its parts](#inside-the-program), [why one program](decisions/0023-one-program-with-saved-steps.md) (proposed) |
| `private/` | [code](../podcast/episode_store.py), [why on the own computer](decisions/0013-produce-on-own-computer-first.md) |
| `config.yaml` | [settings](../config.yaml) |
| `ant` | [why no key](decisions/0014-sign-in-without-a-stored-key.md), [set up](../README.md) |
| Repository | [way of working](plan.md#way-of-working), [why GitHub issues](decisions/0005-tasks-in-github-issues.md) |
| Checks | [workflow](../.github/workflows/checks.yml) |
| Claude API, websites | [why the API](decisions/0003-claude-api-with-fixed-steps.md), [which sites](sources.md) |

## On Google Cloud, proposed

Nothing here exists yet. The design is in [#24](https://github.com/MikaSchulz/PersonalAIPodcast/issues/24) and not approved. [0022](decisions/0022-episodes-as-cloud-run-jobs.md) changes two points of it: Firestore waits until M3 instead of being set up right away, and an episode takes two commands instead of one, first the plan, then the start after the approval. Until the app exists, a short extra run of the program makes the plan. To keep the picture readable, websites are left out: they are used exactly as on the Mac.

```mermaid
flowchart TB
    listener["<b>Listener</b><br/>[person]"]
    phone["<b>iPhone app</b><br/>[Capacitor, planned for M4]<br/>order, approve, listen"]
    terminal["<b>Terminal or Cloud Shell</b><br/>[planned, until M4]<br/>order, plan, approve, start"]
    actions["<b>GitHub Actions</b><br/>[planned]<br/>builds and deploys after a merge"]
    subgraph cloud["Own Google Cloud project, europe-west1"]
        app["<b>Web app</b><br/>[Cloud Run service, planned for M4]<br/>sign-in, order, plan, player"]
        clock["<b>Schedule</b><br/>[Cloud Scheduler, planned for M5]"]
        job["<b>Podcast program</b><br/>[Cloud Run job, planned]<br/>runs an approved plan to the end"]
        bucket["<b>Private bucket</b><br/>[Cloud Storage, planned]<br/>files: results, scripts, audio"]
        database["<b>Firestore</b><br/>[Firebase database, planned for M3]<br/>orders, profile, series, claims, history"]
        identity["<b>Service identity</b><br/>[Workload Identity, planned]<br/>access without a stored key"]
        budget["<b>Budget alert</b><br/>[planned]<br/>warns, does not stop"]
    end
    claude["<b>Claude API</b><br/>[outside]"]
    voice["<b>Google voice</b><br/>[outside, planned for M2]"]
    listener -.-> phone
    listener -.-> terminal
    phone -.->|"after sign-in"| app
    terminal -.->|"starts after the plan is approved"| job
    app -.->|"starts after approval"| job
    clock -.->|"starts in the wanted rhythm"| job
    actions -.->|"new version"| job
    job -.->|"reads the plan, saves every step"| bucket
    job -.->|"looks up earlier claims"| database
    app -.->|"saves the plan, plays from"| bucket
    app -.->|"plan"| claude
    app -.->|"proves who it is"| identity
    app -.->|"orders, series, history"| database
    job -.->|"proves who it is"| identity
    job -.->|"steps of an episode"| claude
    job -.->|"script"| voice
    classDef person fill:#0b3a6b,stroke:#0b3a6b,color:#ffffff
    classDef exists fill:#1158a7,stroke:#0b3a6b,color:#ffffff
    classDef planned fill:#ffffff,stroke:#1158a7,stroke-width:2px,stroke-dasharray:6 4,color:#12263a
    classDef old fill:#6b7280,stroke:#4b5563,color:#ffffff
    classDef outside fill:#dfe5ec,stroke:#8a97a6,color:#12263a
    class listener person
    class phone,terminal,actions,app,clock,job,bucket,database,identity,budget,voice planned
    class claude outside
    click listener href "https://github.com/MikaSchulz/PersonalAIPodcast/blob/main/docs/plan.md" "Who it is for" _blank
    click phone href "https://github.com/MikaSchulz/PersonalAIPodcast/blob/main/docs/decisions/0007-iphone-app-with-capacitor.md" "Why Capacitor" _blank
    click terminal href "https://github.com/MikaSchulz/PersonalAIPodcast/issues/24" "The design in issue 24" _blank
    click actions href "https://github.com/MikaSchulz/PersonalAIPodcast/issues/24" "The design in issue 24" _blank
    click app href "https://github.com/MikaSchulz/PersonalAIPodcast/blob/main/docs/decisions/0002-web-app-on-cloud-run.md" "Why a web app" _blank
    click clock href "https://github.com/MikaSchulz/PersonalAIPodcast/blob/main/docs/plan.md#milestones" "Milestone M5" _blank
    click job href "https://github.com/MikaSchulz/PersonalAIPodcast/blob/main/docs/decisions/0022-episodes-as-cloud-run-jobs.md" "Why a job, proposed" _blank
    click bucket href "https://github.com/MikaSchulz/PersonalAIPodcast/blob/main/docs/decisions/0006-episodes-in-a-private-bucket.md" "Why a bucket" _blank
    click database href "https://github.com/MikaSchulz/PersonalAIPodcast/blob/main/docs/decisions/0015-firestore-as-database.md" "Why Firestore" _blank
    click identity href "https://github.com/MikaSchulz/PersonalAIPodcast/blob/main/docs/decisions/0014-sign-in-without-a-stored-key.md" "Why no key" _blank
    click budget href "https://github.com/MikaSchulz/PersonalAIPodcast/issues/24" "The design in issue 24" _blank
    click claude href "https://github.com/MikaSchulz/PersonalAIPodcast/blob/main/docs/decisions/0003-claude-api-with-fixed-steps.md" "Why the Claude API" _blank
    click voice href "https://github.com/MikaSchulz/PersonalAIPodcast/blob/main/docs/decisions/0004-keep-current-google-voice.md" "Why this voice" _blank
```

| Element | When | Go to |
| --- | --- | --- |
| Podcast program as a job | with #24 | [why a job, and why Belgium](decisions/0022-episodes-as-cloud-run-jobs.md) (proposed) |
| Private bucket | with #24 | [why a bucket](decisions/0006-episodes-in-a-private-bucket.md) |
| Service identity | with #24 | [why no key](decisions/0014-sign-in-without-a-stored-key.md) |
| GitHub Actions, budget alert, terminal | with #24 | [design](https://github.com/MikaSchulz/PersonalAIPodcast/issues/24) |
| Google voice | M2 | [why this voice](decisions/0004-keep-current-google-voice.md) |
| Firestore | M3 | [why Firestore](decisions/0015-firestore-as-database.md) |
| Web app | M4 | [why a web app](decisions/0002-web-app-on-cloud-run.md) |
| iPhone app | M4 | [why Capacitor](decisions/0007-iphone-app-with-capacitor.md) |
| Schedule | M5 | [milestones](plan.md#milestones) |

**What changes compared with the Mac**

| | On the Mac | On Google Cloud |
| --- | --- | --- |
| Program | started in the terminal | the same program as a Cloud Run job |
| Files such as results and audio | folder `private/` | private bucket |
| Orders, profile, series, claims, listening history | orders and profile in `private/`, claims in the dossier of each episode, the rest does not exist yet | Firestore from M3, until then orders, profile and dossiers in the bucket |
| Access to Claude | browser sign-in with `ant` | Workload Identity Federation |
| Approving the plan | question in the terminal | before the job starts, which then runs through without asking |
| New version | `git pull` by hand | after every merge |
| Used for | trying out changes to prompts and code before they are merged | producing the real episodes |

**What is still missing in the program for this:** a second storage version for the bucket, also for order and profile, access to Claude through Google's identity, a command that only plans, changing the plan without a terminal, and protection against running the same episode twice at once.

## Inside the program

The parts of the program and who uses whom. Left out: `episode` also creates the Claude client, the cost meter and the opt-out check and hands them to the steps. Planning, research and material use small helpers from `prompting`, and some parts read fixed values from `costs`, `optout` or `planning`. The listener's order and profile files are read by `order` itself.

```mermaid
flowchart TB
    main["<b>main.py</b><br/>[commands]"]
    episode["<b>episode</b><br/>[conductor]<br/>order of the steps, approvals, rounds"]
    subgraph content["Steps"]
        order["<b>order</b><br/>reads and checks the wish"]
        planning["<b>planning</b><br/>question, points, searches"]
        research["<b>research</b><br/>search, choose, read"]
        material["<b>material</b><br/>claims, gaps, dossier"]
        script["<b>script and final edit</b><br/>[planned]"]
    end
    subgraph rules["Rules"]
        steps["<b>steps</b><br/>never repeats a saved step"]
        costs["<b>costs</b><br/>estimate, meter, limit"]
        optout["<b>optout</b><br/>may we read this site?"]
    end
    subgraph providers["Replaceable providers"]
        ai["<b>ai</b><br/>talks to Claude"]
        feeds["<b>feeds</b><br/>titles from RSS"]
        web["<b>web</b><br/>fetches pages safely"]
        store["<b>episode_store</b><br/>saves orders and results"]
    end
    prompts["<b>prompts/</b><br/>instructions per step"]
    main --> episode
    episode --> order
    episode --> planning
    episode --> research
    episode --> material
    episode -.-> script
    episode --> steps
    episode --> store
    planning --> feeds
    planning --> ai
    research --> ai
    material --> ai
    research --> optout
    research -->|"adds claims"| material
    planning --> prompts
    research --> prompts
    material --> prompts
    ai -->|"every call"| costs
    steps --> store
    costs --> store
    feeds --> web
    optout --> web
    classDef person fill:#0b3a6b,stroke:#0b3a6b,color:#ffffff
    classDef exists fill:#1158a7,stroke:#0b3a6b,color:#ffffff
    classDef planned fill:#ffffff,stroke:#1158a7,stroke-width:2px,stroke-dasharray:6 4,color:#12263a
    classDef old fill:#6b7280,stroke:#4b5563,color:#ffffff
    classDef outside fill:#dfe5ec,stroke:#8a97a6,color:#12263a
    class main,episode,order,planning,research,material,steps,costs,optout,ai,feeds,web,store,prompts exists
    class script planned
    click main href "https://github.com/MikaSchulz/PersonalAIPodcast/blob/main/main.py" "Open the code" _blank
    click episode href "https://github.com/MikaSchulz/PersonalAIPodcast/blob/main/docs/architecture.md#how-an-episode-is-made" "How an episode is made" _blank
    click order href "https://github.com/MikaSchulz/PersonalAIPodcast/blob/main/podcast/order.py" "Open the code" _blank
    click planning href "https://github.com/MikaSchulz/PersonalAIPodcast/blob/main/podcast/planning.py" "Open the code" _blank
    click research href "https://github.com/MikaSchulz/PersonalAIPodcast/blob/main/podcast/research.py" "Open the code" _blank
    click material href "https://github.com/MikaSchulz/PersonalAIPodcast/blob/main/podcast/material.py" "Open the code" _blank
    click steps href "https://github.com/MikaSchulz/PersonalAIPodcast/blob/main/podcast/steps.py" "Open the code" _blank
    click costs href "https://github.com/MikaSchulz/PersonalAIPodcast/blob/main/podcast/costs.py" "Open the code" _blank
    click optout href "https://github.com/MikaSchulz/PersonalAIPodcast/blob/main/podcast/optout.py" "Open the code" _blank
    click ai href "https://github.com/MikaSchulz/PersonalAIPodcast/blob/main/podcast/ai.py" "Open the code" _blank
    click feeds href "https://github.com/MikaSchulz/PersonalAIPodcast/blob/main/podcast/feeds.py" "Open the code" _blank
    click web href "https://github.com/MikaSchulz/PersonalAIPodcast/blob/main/podcast/web.py" "Open the code" _blank
    click store href "https://github.com/MikaSchulz/PersonalAIPodcast/blob/main/podcast/episode_store.py" "Open the code" _blank
    click script href "https://github.com/MikaSchulz/PersonalAIPodcast/issues/8" "Issue 8" _blank
    click prompts href "https://github.com/MikaSchulz/PersonalAIPodcast/blob/main/podcast/prompts" "Open the instructions" _blank
```

| Part | Code | Why it is like this |
| --- | --- | --- |
| Conductor | [episode](../podcast/episode.py), started by [main.py](../main.py) | [research loop](decisions/0016-work-like-an-editorial-team.md) |
| Order | [order](../podcast/order.py) | [free wish, fixed order](decisions/0011-free-wish-fixed-order.md) |
| Plan | [planning](../podcast/planning.py) | [like an editorial team](decisions/0016-work-like-an-editorial-team.md) |
| Research | [research](../podcast/research.py) | [cheaper model searches](decisions/0018-cheaper-model-searches.md) |
| Material | [material](../podcast/material.py) | [structured knowledge](decisions/0008-structured-knowledge-rag-later.md) |
| Saved steps | [steps](../podcast/steps.py), [episode_store](../podcast/episode_store.py) | [one program with saved steps](decisions/0023-one-program-with-saved-steps.md) (proposed) |
| Costs | [costs](../podcast/costs.py) | [limit per episode](decisions/0012-stronger-model-where-it-counts.md), [numbers](costs.md) |
| Opt-outs | [optout](../podcast/optout.py) | [guardrails](decisions/0009-guardrails-for-stored-data.md), [exceptions](decisions/0017-exceptions-need-written-permission.md) |
| Claude | [ai](../podcast/ai.py) | [Claude API](decisions/0003-claude-api-with-fixed-steps.md) |
| Web and feeds | [web](../podcast/web.py), [feeds](../podcast/feeds.py) | [which sites](sources.md) |
| Instructions to the AI | [prompts](../podcast/prompts), [prompting](../podcast/prompting.py) | |
| Script and final edit | planned: [#8](https://github.com/MikaSchulz/PersonalAIPodcast/issues/8), [#16](https://github.com/MikaSchulz/PersonalAIPodcast/issues/16), [#9](https://github.com/MikaSchulz/PersonalAIPodcast/issues/9) | [final edit](decisions/0016-work-like-an-editorial-team.md) |

## How an episode is made

Every step saves its result as a file. After an interruption, the program goes on with the first step that has no result. Before every AI call, the cost limit is checked.

```mermaid
flowchart TB
    o["<b>1. Order</b><br/>[no AI]<br/>order.json"]
    a1{"Listener:<br/>start?"}
    p["<b>2. Plan</b><br/>[Sonnet, with feed titles]<br/>draft.json"]
    a2{"Listener:<br/>plan fine?"}
    k["<b>3. Own knowledge</b><br/>[Sonnet, only if the plan asks for it]<br/>known.json"]
    s["<b>4. Search</b><br/>[Haiku, open sites only]<br/>hits.json"]
    c["<b>5. Choose pages</b><br/>[Sonnet]<br/>links.json"]
    r["<b>6. Read</b><br/>[Haiku, page by page]<br/>reading.json, notes.json"]
    m["<b>7. Check the material</b><br/>[Sonnet]<br/>checked.json"]
    x["<b>8. Dossier</b><br/>[claims with source]<br/>dossier.json"]
    w["<b>9. Write the script</b><br/>[Sonnet, planned]"]
    f["<b>10. Final edit</b><br/>[Sonnet, planned]"]
    v["<b>11. Voice</b><br/>[Google, planned for M2]"]
    o --> a1
    a1 -->|"yes"| p
    p --> a2
    a2 -->|"change it"| p
    a2 -->|"yes, plan.json"| k
    k --> s
    s --> c
    c --> r
    r --> m
    m -->|"something is missing, at most twice"| s
    m -->|"enough"| x
    x -.-> w
    w -.-> f
    f -.->|"weak passages, once"| w
    f -.-> v
    classDef person fill:#0b3a6b,stroke:#0b3a6b,color:#ffffff
    classDef exists fill:#1158a7,stroke:#0b3a6b,color:#ffffff
    classDef planned fill:#ffffff,stroke:#1158a7,stroke-width:2px,stroke-dasharray:6 4,color:#12263a
    classDef old fill:#6b7280,stroke:#4b5563,color:#ffffff
    classDef outside fill:#dfe5ec,stroke:#8a97a6,color:#12263a
    class a1,a2 person
    class o,p,k,s,c,r,m,x exists
    class w,f,v planned
    click o href "https://github.com/MikaSchulz/PersonalAIPodcast/blob/main/podcast/order.py" "Open the code" _blank
    click a1 href "https://github.com/MikaSchulz/PersonalAIPodcast/blob/main/podcast/episode.py" "Open the code" _blank
    click a2 href "https://github.com/MikaSchulz/PersonalAIPodcast/blob/main/podcast/episode.py" "Open the code" _blank
    click p href "https://github.com/MikaSchulz/PersonalAIPodcast/blob/main/podcast/planning.py" "Open the code" _blank
    click k href "https://github.com/MikaSchulz/PersonalAIPodcast/blob/main/podcast/prompts/knowledge.md" "Open the instructions" _blank
    click s href "https://github.com/MikaSchulz/PersonalAIPodcast/blob/main/podcast/prompts/search.md" "Open the instructions" _blank
    click c href "https://github.com/MikaSchulz/PersonalAIPodcast/blob/main/podcast/prompts/choose.md" "Open the instructions" _blank
    click r href "https://github.com/MikaSchulz/PersonalAIPodcast/blob/main/podcast/prompts/read.md" "Open the instructions" _blank
    click m href "https://github.com/MikaSchulz/PersonalAIPodcast/blob/main/podcast/prompts/check.md" "Open the instructions" _blank
    click x href "https://github.com/MikaSchulz/PersonalAIPodcast/blob/main/podcast/material.py" "Open the code" _blank
    click w href "https://github.com/MikaSchulz/PersonalAIPodcast/issues/8" "Issue 8" _blank
    click f href "https://github.com/MikaSchulz/PersonalAIPodcast/blob/main/docs/decisions/0016-work-like-an-editorial-team.md" "Why a final edit" _blank
    click v href "https://github.com/MikaSchulz/PersonalAIPodcast/blob/main/docs/decisions/0004-keep-current-google-voice.md" "Why this voice" _blank
```

Files of extra rounds end in `_1` and `_2`. The costs of all calls are in `usage.json`. Planning, searching, choosing and reading have run with the real Claude API. Own knowledge, the check of the material and extra rounds have only been tested with stand-ins.

| Steps | Code | Instructions to the AI |
| --- | --- | --- |
| Order, approvals | [order](../podcast/order.py), [episode](../podcast/episode.py) | none |
| Plan | [planning](../podcast/planning.py) | [plan](../podcast/prompts/plan.md) |
| Own knowledge | [material](../podcast/material.py) | [knowledge](../podcast/prompts/knowledge.md) |
| Search, choose, read | [research](../podcast/research.py) | [search](../podcast/prompts/search.md), [choose](../podcast/prompts/choose.md), [read](../podcast/prompts/read.md) |
| Check, dossier | [material](../podcast/material.py) | [check](../podcast/prompts/check.md) |

## The old daily podcast

Everything here is old and switched off, but the code is still in the repo. The voice is needed again in M2. The Drive upload stays until the app replaces it, see [decision 0006](decisions/0006-episodes-in-a-private-bucket.md).

```mermaid
flowchart TB
    workflow["<b>daily-podcast.yml</b><br/>[GitHub Actions, old, switched off]"]
    main["<b>main.py</b><br/>[old options]"]
    news["<b>news_fetcher</b><br/>[old]<br/>headlines from RSS"]
    cli["<b>Claude Code</b><br/>[outside]<br/>writes the script"]
    writer["<b>script_writer</b><br/>[old]<br/>the same with an API key"]
    tts["<b>tts</b><br/>[old]<br/>Google voice"]
    drive["<b>drive_uploader</b><br/>[old]<br/>Google Drive"]
    workflow --> main
    workflow --> cli
    main --> news
    main --> writer
    main --> tts
    main --> drive
    classDef person fill:#0b3a6b,stroke:#0b3a6b,color:#ffffff
    classDef exists fill:#1158a7,stroke:#0b3a6b,color:#ffffff
    classDef planned fill:#ffffff,stroke:#1158a7,stroke-width:2px,stroke-dasharray:6 4,color:#12263a
    classDef old fill:#6b7280,stroke:#4b5563,color:#ffffff
    classDef outside fill:#dfe5ec,stroke:#8a97a6,color:#12263a
    class workflow,main,news,writer,tts,drive old
    class cli outside
    click workflow href "https://github.com/MikaSchulz/PersonalAIPodcast/blob/main/.github/workflows/daily-podcast.yml" "Open the workflow" _blank
    click main href "https://github.com/MikaSchulz/PersonalAIPodcast/blob/main/main.py" "Open the code" _blank
    click news href "https://github.com/MikaSchulz/PersonalAIPodcast/blob/main/podcast/news_fetcher.py" "Open the code" _blank
    click cli href "https://github.com/MikaSchulz/PersonalAIPodcast/blob/main/.github/workflows/daily-podcast.yml" "Open the workflow" _blank
    click writer href "https://github.com/MikaSchulz/PersonalAIPodcast/blob/main/podcast/script_writer.py" "Open the code" _blank
    click tts href "https://github.com/MikaSchulz/PersonalAIPodcast/blob/main/podcast/tts.py" "Open the code" _blank
    click drive href "https://github.com/MikaSchulz/PersonalAIPodcast/blob/main/podcast/drive_uploader.py" "Open the code" _blank
```

| Element | Go to |
| --- | --- |
| Workflow | [daily-podcast.yml](../.github/workflows/daily-podcast.yml) |
| Headlines, script | [news_fetcher](../podcast/news_fetcher.py), [script_writer](../podcast/script_writer.py) |
| Voice, upload | [tts](../podcast/tts.py), [drive_uploader](../podcast/drive_uploader.py) |

## What is decided and what is open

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
