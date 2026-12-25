# 0004: Keep the current Google voice, replaceable

- **Status:** accepted
- **Date:** 2026-12-25

## Context

Besides the AI, the voice is the only part that can cost a notable amount. The current voice, Chirp 3 HD, sounds good enough.

## Options

- **Chirp 3 HD:** in use, [1 million characters per month free](https://cloud.google.com/text-to-speech/pricing).
- **Gemini 3.8 Flash TTS:** more expressive, about $0.40 per 15-minute episode.
- **ElevenLabs v3:** expressive, [$0.08 per 1,000 characters](https://elevenlabs.io/pricing/api), so about $1.30 per episode.

## Decision

Chirp 3 HD stays. The voice sits behind an interface and can be switched in the settings.

## Consequences

Daily 15-minute episodes need about 500,000 characters per month and stay within the free tier. A new provider has to be integrated once.
