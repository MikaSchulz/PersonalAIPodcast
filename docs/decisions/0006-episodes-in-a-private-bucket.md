# 0006: Store episodes in a private bucket and play them in our own app

- **Status:** accepted
- **Date:** 2026-12-25

## Context

Finished episodes have to reach the listener's phone. Today they are uploaded to Google Drive and played from there. Scripts and episodes can reveal personal interests, so they must not be publicly accessible.

## Options

- **Cloud Storage in our Google Cloud project:** same account, sign-in and bill as the app, no extra provider.
- **Amazon S3:** equally capable, but a second cloud account with its own keys and bill.
- **Google Drive as today:** works, but needs a separate login, and the app cannot easily remember the playback position or show sources.
- **Private podcast feed:** works with any podcast app, but anyone with the link can listen, and series, sources and settings stay outside.

## Decision

Audio, script and sources are stored in a private Cloud Storage bucket. The app plays episodes only after sign-in; the bucket itself is never public. Storage sits behind an interface, like the voice and the AI.

A private podcast feed can be added later from the same bucket.

## Consequences

Storage costs almost nothing: Google's voice delivers [MP3 at 32 kbps](https://docs.cloud.google.com/text-to-speech/docs/reference/rest/Shared.Types/AudioEncoding), so a 15-minute episode is about 3.6 MB. A year of daily episodes is about 1.3 GB. At [current prices](https://cloud.google.com/storage/pricing) of about $0.02 per GB stored and $0.12 per GB transferred, that is a few cents per month.

The app needs its own player, including playback with the screen locked. Google Drive upload stays until the app replaces it.
