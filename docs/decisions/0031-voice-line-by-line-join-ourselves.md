---
status: proposed
date: 2026-12-25
---

# 0031: Voice dialogues line by line and join the episode ourselves

## Context

M2 turns the finished script into an episode to listen to. The script is a list of sections with lines, each spoken by host `a` or `b`, plus a `pause` before the last answer. A 15-minute dialogue has 90 to 140 lines, on average 110 to 140 characters long (three test scripts, 25 December 2026).

[0004](0004-keep-current-google-voice.md) keeps Google's Chirp 3 HD and asks for a replaceable voice. Chirp speaks with one voice per request. Google's Gemini voices can speak a dialogue between two hosts in one go. `podcast/tts.py` can only read one text with one voice and is not connected.

## Options

**How the dialogue is made**

- **Chirp 3 HD, one request per line, joined by our program (chosen):** free for up to about two episodes a day, and the program knows exactly when each line starts. But a voice does not hear what the other one said, so reactions can sound flat. The hosts cannot talk over each other.
- **Gemini 3.8 Flash TTS, both hosts in one request:** can follow instructions on style and voice short reactions while the other one speaks. Costs about $0.41 per episode from January 2027. In autumn 2026, several users reported [voices that change within a recording](https://discuss.ai.google.dev/t/gemini-3-8-tts-voice-consistency-issue/186103) and [a host with the wrong voice in dialogues](https://discuss.ai.google.dev/t/gemini-3-8-flash-tts-multi-speaker-female-speakers-turns-rendered-in-a-male-sounding-voice-at-fixed-token-positions/198552). Google rolled out a fix for the second problem on 23 November. We have not tested either.
- **ElevenLabs:** already ruled out in 0004 because of the price.

**How the pieces become one file**

- **ffmpeg (chosen):** a proven free program that joins, evens out the loudness and writes MP3. One more program in the container and on the Mac.
- **Appending MP3 pieces, as `tts.py` does today:** nothing to install. But gaps cannot be controlled, and loudness cannot be evened out.
- **Google's own service for long texts:** [shuts down on 28 January 2027](https://docs.cloud.google.com/text-to-speech/docs/release-notes).

## Decision

1. **Voices:** `a` is Achernar, `b` is Charon, both Chirp 3 HD, set in `config.yaml`. The text is voiced in pieces. In a dialogue, a piece is one line. A monologue uses only `a`, and a piece is one whole section, because one speaker sounds better in one flow. A section is split where it has a `pause`.
2. **Every piece is saved as soon as it is there**, uncompressed, under a name made from its text, voice and settings. After an interruption, only missing pieces are voiced. If the text changes, only the pieces concerned are voiced again.
3. **The program sets the gaps**, not the voice. It cuts the silence around each piece and adds its own. Starting values, to be tuned by ear:

   | Where | Gap |
   | --- | --- |
   | dialogue: before a short reaction, under 60 characters | 0.2 seconds |
   | dialogue: before any other line | 0.35 seconds |
   | between sections | 0.9 seconds |
   | `pause`, time to think before the answer | 4 seconds |

4. **Loudness:** both hosts are brought to the same level, each with one fixed value for the whole episode, then the episode as a whole to a usual podcast level. The result is one MP3 in mono at 64 kbps, about 7 MB for 15 minutes.
5. **A timeline is saved with the audio:** when each piece starts, so every line of a dialogue and every section of a monologue. Key points in the description can link to their moment. In M4, a marked moment leads back to its section, and with it to the claims, which the script names per section anyway.
6. **What is spoken may differ from what is written.** A short list in the settings says how to speak what the voice gets wrong, for example names and abbreviations. The script stays unchanged. The list only gets entries for mistakes that were heard.
7. **The voice is a step of its own after the final script**, started with its own command. In M2, the script can be read first. In the cloud it follows without asking, as [0022](0022-episodes-as-cloud-run-jobs.md) says.
8. **One small interface:** a voice gets a series of lines with speakers and returns pieces of audio, each with the lines it covers. A voice that takes a whole section at once, such as Gemini, gives larger pieces, so the timeline is only exact to the section. Only Chirp is built now. A second one follows when it is really needed.
9. **Sign-in and place:** the owner's Google sign-in on the computer, the job's own identity in the cloud, no stored key. Requests go to Google's [EU address](https://docs.cloud.google.com/text-to-speech/docs/endpoints). Google says it [does not log text or audio](https://docs.cloud.google.com/text-to-speech/docs/data-logging) of this service.
10. **A stop before it costs anything:** the program adds up the characters voiced this month and stops before 900,000. Google charges from 1,000,000. Repeated tries count too. The count is kept next to the episodes. Computer and cloud each see only their own, so once episodes run in the cloud, the 900,000 are divided between them in the settings.

**The ear decides first.** Before this is built, the owner listens to about two minutes of a real script made this way ([#15](https://github.com/MikaSchulz/PersonalAIPodcast/issues/15)). If it sounds too stiff, the same passage is voiced with Gemini, for about 5 cents, and we decide again.

## What it costs

One 15-minute dialogue, 16,500 characters. Prices from Google's pages for [Cloud](https://cloud.google.com/text-to-speech/pricing) and [Gemini](https://aistudio.google.com/docs/pricing), looked up on 25 December 2026. The Cloud page was only available as a copy from October. Audio of the Gemini voices is charged at 25 tokens per second.

| Voice | Per episode | 30 episodes a month | 60 a month |
| --- | --- | --- | --- |
| **Chirp 3 HD**, $30 per million characters after the first million each month | **$0** | **$0** (495,000 characters) | $0 (990,000, but our stop comes first) |
| Chirp 3 HD without the free million | $0.50 | $14.85 | $29.70 |
| Gemini 3.8 Flash TTS, until 31 December 2026 | $0.21 | $6 | $12 |
| Gemini 3.8 Flash TTS, from 1 January 2027 | $0.41 | $12 | $25 |

With the text at about $0.89 as estimated in the proposal for a new writing process ([#59](https://github.com/MikaSchulz/PersonalAIPodcast/pull/59)), an episode stays at **about $0.89 with Chirp** and comes to **about $1.30 with Gemini**. That is above the limit of $1.00, so choosing Gemini also means deciding about the limit.

Gemini also has a free tier. We would not use it: Google [uses that data to improve its products](https://aistudio.google.com/docs/pricing), and scripts can reveal personal interests.

Storage: the MP3s of a year of daily episodes are about 2.6 GB, roughly 5 cents a month at the end of that year. The uncompressed pieces, about 45 MB per episode, are deleted once the episode is accepted.

## Consequences

- **Episodes will probably run longer than ordered.** The program assumes 1,100 characters per minute, measured with one voice. The earlier dialogue sample took 90 seconds for 1,485 characters including gaps, so 990 per minute. A 15-minute order would become almost 17 minutes. Its lines were shorter than those of real scripts, so the true value is probably in between. It is measured with the first full episode, separately for dialogue and monologue.
- About 90 to 140 requests per episode. Google allows [200 per minute and 5,000 bytes each](https://docs.cloud.google.com/text-to-speech/quotas). The longest line so far has 343 bytes. A monologue section can be longer, so [#13](https://github.com/MikaSchulz/PersonalAIPodcast/issues/13) is still needed.
- The free million may be shared with other uses of the same Google account. The program only sees its own.
- This refines 0004 and amends [0006](0006-episodes-in-a-private-bucket.md), which assumed 32 kbps.
- **Not tested yet:** how real scripts sound, how Chirp reads German dates, numbers and foreign names, and whether the EU address offers both voices.
- We decide again if the sample or the first full episode sounds stiff, or if Google changes the free million.
