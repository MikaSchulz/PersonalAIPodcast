# 0015: Firestore as the database

- **Status:** accepted
- **Date:** 2026-12-25

## Context

The app moves to Google Cloud. Files for scripts and audio go into a private bucket ([0006](0006-episodes-in-a-private-bucket.md)). Orders, claims, series and listening history need a place where they can be searched. The project owner wants to pay as little as possible, and [0008](0008-structured-knowledge-rag-later.md) asks for a way to add semantic search later.

## Options

Prices looked up on 2026-12-25, partly from stored copies of the pages. All three offer storage in the EU.

| | Fixed cost per month | Free limits | Semantic search |
| --- | --- | --- | --- |
| **Firestore** | $0 | [1 GiB, per day 50,000 reads and 20,000 writes](https://docs.cloud.google.com/firestore/quotas), for one database per project | [built in](https://firebase.google.com/docs/firestore/vector-search) |
| **Supabase** (Postgres) | $0, or [from $25](https://supabase.com/pricing) | 500 MB, two projects, pauses after a week without use, no backups | Postgres extension |
| **Cloud SQL** (Postgres) | [about $8 to $9](https://www.bytebase.com/dbcost/cloudsql/instance/db-f1-micro/) for the smallest instance, plus storage | none that lasts | Postgres extension |

What we expect, assuming one episode a day:

| | Expected | Free limit |
| --- | --- | --- |
| Writes per day | about 200 (order, 15 sources, up to 150 claims, history) | 20,000 |
| Reads per day | about 2,000 (looking up earlier claims, using the app) | 50,000 |
| Storage | below 0.3 GiB, including vectors, because claims expire after at most six months ([0010](0010-knowledge-expires.md)) | 1 GiB |

These are assumptions, nothing has been measured. Above the limits, Google lists $0.03 per 100,000 reads and $0.09 per 100,000 writes as its default prices. Ten times the reads would add a few cents a month.

## Decision

Firestore, in an EU region, as the only database in the project. It fits our data, which consists of small documents, costs nothing at our size and never pauses. It uses the same account and sign-in as everything else, so there is no database password.

## Consequences

- Firestore is not a relational database. Queries across several kinds of data have to be planned in advance, and moving to Postgres later means converting the data. Access stays behind `podcast/episode_store.py`, so the steps do not notice.
- Exceeding the free limits costs money instead of stopping the app. A budget alert is part of the setup.
- We decide again if queries become complicated or if usage comes close to the limits.
