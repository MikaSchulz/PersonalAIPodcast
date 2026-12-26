---
status: proposed
date: 2026-12-26
---

# 0036: Set up Google Cloud with Terraform from this repo, with a free check after every update

## Context

[0022](0022-episodes-as-cloud-run-jobs.md) decided that episodes are made by a Cloud Run job in Belgium. It left open how the job, the bucket and the rights around them are set up. The owner wants Terraform, wants to pay as little as possible, and does not want anything set up or paid without being asked. The repo is public. While building it, four details of 0022 turned out to need a decision of their own.

## Options

**Where the setup is described**

- **Terraform in the public repo, settings and state only on the owner's computer (chosen):** every change can be reviewed and tested like code. The project ID appears in the public log of a deployment. It is not secret and opens nothing without a sign-in. If the computer is lost, the state is lost too, and the existing parts have to be imported again.
- **Terraform in a private folder:** nothing public at all. But no checks, no review, and the repo would not show how the program runs.
- **State in a bucket:** survives a lost computer. One more thing to set up and protect, for one person who changes the setup rarely.

**How an update is tested before it is used**

- **A command `check` that tests files, writing guide and sign-in (chosen):** free, and it covers what differs between computer and cloud. The steps of an episode are tested before every merge.
- **A whole episode with stand-ins for the AI, as 0022 planned:** the prepared answers would have to follow every change of the prompts, and they would be part of the program for this purpose only.

**How spending is limited**

- **Google's spend cap on Cloud Run plus warning mails for the rest (chosen):** since October 2026, Google can [pause a service at an amount](https://docs.cloud.google.com/billing/docs/how-to/budgets-spend-caps). It covers Cloud Run, but not storage or the database, and it takes effect with a delay. Terraform cannot set it yet, so it is set separately, by hand or through Google's interface.
- **Taking the billing account away automatically at an amount:** stops everything, but Google [may delete what is stored](https://docs.cloud.google.com/billing/docs/how-to/disable-billing-with-notifications), and it is one more program to run.
- **Warnings only:** simplest, stops nothing.

## Decision

1. `infra/` describes everything on Google Cloud. Without a billing account it only contains the free database. Applying it is always a separate yes, after the owner has seen the plan.
2. One variable, `PODCAST_STORAGE`, decides between the folder and the bucket. File names are the same in both.
3. After a merge, GitHub builds the image, puts it on the job and runs `check` there. If that fails, the version before is used again. GitHub signs in with its own identity, only from this workflow on `main`. It has no right to read files or messages, but whoever can change `main` can change the program that reads them, so `main` has to be protected first ([#49](https://github.com/MikaSchulz/PersonalAIPodcast/issues/49)).
4. The writing guide of the owner is private. On the computer it is a folder, on Google Cloud a copy in Firestore. This brings Firestore forward from M3, for this one purpose, and is not part of #24. Orders, profile and results stay files.
5. A mark in the episode's folder keeps two runs from paying for the same steps. A run that was killed leaves it behind, and `--take-over` ignores it.
6. What the job prints is kept in Belgium for two weeks, because it can say something about the listener.

## Consequences

- An episode on Google Cloud takes two commands, `plan` and `continue --yes`, with `change` in between if needed. [scripts/cloud.sh](../../scripts/cloud.sh) starts them until the app exists.
- `docker compose` runs the same image against stand-ins for bucket and database, so the setup can be tried without Google.
- Linking a billing account ends the hard stop of the free database: above its free limits it costs money instead of refusing.
- The parts exist at Google since 26 December 2026, with a spend cap of 1 euro a month. The sign-in to Claude and the deployment have not been tried.
- We decide again if a second person changes the setup, which needs a shared state, or when Terraform can set the spend cap.
