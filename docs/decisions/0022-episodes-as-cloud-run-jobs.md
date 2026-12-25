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
2. The computer stays the place for trying out prompts and code, with the same program.
3. Orders, profile and results are files in the private bucket ([0006](0006-episodes-in-a-private-bucket.md)). Firestore ([0015](0015-firestore-as-database.md)) is only set up in M3, when episodes have to search earlier claims.
4. The job does not repeat itself after an error. Google's default is [three automatic repeats](https://docs.cloud.google.com/run/docs/configuring/max-retries), but a call that broke off may already have been paid. A human continues the episode instead.

If accepted, this replaces the "where" in 0013. Building it is a separate approval in [#24](https://github.com/MikaSchulz/PersonalAIPodcast/issues/24).

## Consequences

- **A job has no keyboard.** Today the program asks in the terminal whether to start and whether the plan is fine. In the cloud, one execution has to stop after the plan and a second one goes on after the approval. Going on already works with `continue --yes`. Starting without also accepting the plan has to be added.
- The time limit has to be raised from Google's default of 10 minutes.
- Two executions of the same episode at the same time could pay twice and overwrite each other. The program does not prevent that yet.
- `podcast/episode_store.py` gets a second version for the bucket. Order and profile are read outside of it today and need the same.
- News sites may refuse data centres more often than home connections. The same order is run in both places to compare.
- We decide again if one episode no longer fits into one run, or if many listeners need many episodes at once.
