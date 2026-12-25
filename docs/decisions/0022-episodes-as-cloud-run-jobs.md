# 0022: Produce episodes as Cloud Run jobs in Belgium

- **Status:** proposed
- **Date:** 2026-12-25

## Context

[0013](0013-produce-on-own-computer-first.md) keeps production on the owner's computer until the app exists in M4. The owner has since decided to run on Google Cloud earlier and to use the computer for trying things out. [0002](0002-web-app-on-cloud-run.md) only covers the app, not the work behind it: an episode takes several minutes, mostly waiting for the AI, and must not be paid for twice.

## Options

**How it runs**

- **Cloud Run job, one execution per episode (chosen):** the same program as on the computer, started with other arguments. Runs [up to 7 days](https://docs.cloud.google.com/run/docs/configuring/task-timeout) and costs nothing while idle.
- **Inside the web app:** one part less. But the app does not exist yet, and an update or a closed connection could stop an episode halfway.
- **One small service per step, connected by a queue or workflow:** steps can be repeated and scaled one by one. Too much to set up and watch for one listener, and the program already saves every step.
- **Stay on the computer until M4:** nothing to set up, but it has to be switched on, and problems with Google Cloud show up late.

**Where**

- **`europe-west1`, Belgium (chosen):** in the EU and in Cloud Run's [cheaper price group](https://cloud.google.com/run/pricing).
- **`europe-west3`, Frankfurt:** in Germany, but in the more expensive group.

## Decision

1. Episodes run as a Cloud Run job in an own Google Cloud project in `europe-west1`. Bucket and database are in the same region. This is in the EU, as [0009](0009-guardrails-for-stored-data.md) asks.
2. Changes to prompts or code are tried out on the owner's computer first. When they work and are merged, Google Cloud gets the same program. Real episodes are produced there, not on the computer.
3. **Everything is settled before the job starts.** The listener fills in the order, gets the plan, changes it and approves it. Only then does the production start. It researches, writes and later voices the episode without asking or waiting. Episodes in a confirmed rhythm ([0011](0011-free-wish-fixed-order.md), from M5) do not ask for each plan. Until the app exists, a short separate run in the cloud makes the plan.
4. **Two kinds of storage, each for what it does well.** Firestore, the database of Google's Firebase, stays as decided in [0015](0015-firestore-as-database.md). New is the profile: it moves there too, apart from general knowledge and fully deletable, as [0009](0009-guardrails-for-stored-data.md) asks.

| | Private bucket ([0006](0006-episodes-in-a-private-bucket.md)) | Firestore |
| --- | --- | --- |
| Good at | whole files of any size | many small entries that have to be searched and changed |
| Holds | audio, scripts, results of each step | orders, profile, series, claims, listening history |
| Cannot | search inside the files | hold entries [above 1 MiB](https://firebase.google.com/docs/firestore/quotas), and audio is larger |
| From | the start | M3, with the first series. Until then there is nothing to search, so order and profile are files in the bucket too |

5. The job does not repeat itself after an error. Google's default is [three automatic repeats](https://docs.cloud.google.com/run/docs/configuring/max-retries), but a call that broke off may already have been paid. A human continues the episode instead.

**How computer and cloud stay alike**

| Part | What we do |
| --- | --- |
| Program | One program, packed into one container image. The image is built from every merge and can also be started on the computer. For quick tries, plain Python is enough |
| Commands | The same on both sides: first plan, then produce. Today one command does both and asks in between |
| Settings | The same `config.yaml`. Only the place of the files differs, set in one variable. The sign-in is found automatically ([0014](0014-sign-in-without-a-stored-key.md)) |
| Storage | One set of tests runs against the folder and the bucket. Later, Google's [emulators](https://firebase.google.com/docs/emulator-suite) stand in for bucket and Firestore, so nothing is paid and no real data is touched |
| Before a new image is used | One short run in the cloud with stand-ins instead of the AI, which costs nothing. A run with the real AI only after a yes |

Three differences remain and only show up in the cloud: other sign-in, other internet address, which news sites may refuse, and Google's time limit.

If accepted, this replaces the "where" in 0013. Building it is a separate approval in [#24](https://github.com/MikaSchulz/PersonalAIPodcast/issues/24).

## Consequences

- **Planning happens before the job.** It takes one AI call, about $0.04. Once the app exists (M4), the app does it. Until then a first, short run only makes the plan and ends, and the approved plan starts the real run. Going on from a saved plan already works with `continue --yes`. A command that only plans, and changing the plan without a terminal, have to be added.
- The time limit has to be raised from Google's default of 10 minutes.
- Two executions of the same episode at the same time could pay twice and overwrite each other. The program does not prevent that yet.
- `podcast/episode_store.py` gets a second version for the bucket. Order and profile are read outside of it today and need the same.
- News sites may refuse data centres more often than home connections. The same order is run in both places to compare.
- We decide again if one episode no longer fits into one run, or if many listeners need many episodes at once.
