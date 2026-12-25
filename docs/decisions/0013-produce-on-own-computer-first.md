# 0013: Produce episodes on the owner's computer until the app exists

- **Status:** accepted, the sentence about the API key is superseded by [0014](0014-sign-in-without-a-stored-key.md)
- **Date:** 2026-12-25

## Context

M1 to M3 have no app yet, but episodes, the listener's profile and the API key have to live somewhere. The repo is public.

## Options

- **The owner's computer:** everything stays private and no hosting is needed. It has to be switched on, and nothing runs from the phone.
- **GitHub Actions:** no setup, but in a public repo any signed-in GitHub user can download the files a run produces.
- **Claude cloud sessions:** convenient while building, but they restrict personal API keys and access to many websites.
- **Cloud Run right away:** the goal from [0002](0002-web-app-on-cloud-run.md), but it needs sign-in and operations before we know whether the scripts are good.

## Decision

Episodes are produced on the owner's computer. The API key is in the local `.env` file. Before the first real run, M1 sets up folders for profile, orders and episodes that Git ignores (#6).

## Consequences

The old daily podcast on GitHub Actions is switched off and stays that way. This decision is about the new episodes.

Decision 0002 stays valid and takes effect with M4. Storage sits behind an interface, so moving to the private bucket ([0006](0006-episodes-in-a-private-bucket.md)) does not affect the steps.
