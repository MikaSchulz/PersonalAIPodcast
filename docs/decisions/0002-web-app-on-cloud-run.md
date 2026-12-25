# 0002: Web app on Cloud Run

- **Status:** accepted
- **Date:** 2026-12-25

## Context

Episodes should be created on demand, with a topic, knowledge level, custom feeds and series. Today only a daily GitHub Actions run starts them.

## Options

- **Web app for the phone:** suits series, feeds and settings, needs hosting.
- **Chat with Claude:** no interface of our own, but also needs a hosted integration.
- **Form on GitHub:** possible right away without hosting, awkward on a phone.

## Decision

A web app hosted on Google Cloud Run, in its own Google Cloud project. There is already experience with Cloud Run from another project, and the [free tier](https://cloud.google.com/run/pricing) is expected to cover private use.

## Consequences

The app can be used from a phone. In return, sign-in, deployment and operations become tasks. The core stays separate from the interface, so M1 to M3 work without the web app.
