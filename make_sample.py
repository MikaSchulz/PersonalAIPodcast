#!/usr/bin/env python3
"""Proof of concept: read a two-host dialogue with two Chirp 3 HD voices.

    python3 make_sample.py dialog.txt sample.wav          # needs GOOGLE_APPLICATION_CREDENTIALS
    python3 make_sample.py dialog.txt test.wav --fake     # tones instead of voices, no network
"""

from __future__ import annotations

import argparse
import io
import math
import struct
import wave

RATE = 24_000
VOICES = {"A": "de-DE-Chirp3-HD-Achernar", "B": "de-DE-Chirp3-HD-Charon"}


def parse(text: str) -> list[tuple[str, str]]:
    turns = []
    for number, line in enumerate(text.splitlines(), start=1):
        if not line.strip():
            continue
        speaker, separator, words = line.partition(":")
        if not separator or speaker.strip() not in VOICES or not words.strip():
            raise ValueError(f"Line {number} does not start with a known speaker: {line[:40]!r}")
        turns.append((speaker.strip(), words.strip()))
    return turns


def gap_seconds(words: str) -> float:
    """Short reactions follow quickly, longer answers get a moment to land."""
    return 0.18 if len(words) < 60 else 0.32


def fake_voice(speaker: str, words: str) -> bytes:
    frequency = {"A": 440, "B": 220}[speaker]
    samples = int(RATE * len(words) / 16)
    return b"".join(
        struct.pack("<h", int(6000 * math.sin(2 * math.pi * frequency * i / RATE))) for i in range(samples)
    )


def google_voice():
    from google.cloud import texttospeech

    client = texttospeech.TextToSpeechClient()

    def speak(speaker: str, words: str) -> bytes:
        response = client.synthesize_speech(
            input=texttospeech.SynthesisInput(text=words),
            voice=texttospeech.VoiceSelectionParams(language_code="de-DE", name=VOICES[speaker]),
            audio_config=texttospeech.AudioConfig(
                audio_encoding=texttospeech.AudioEncoding.LINEAR16, sample_rate_hertz=RATE
            ),
        )
        with wave.open(io.BytesIO(response.audio_content)) as audio:
            return audio.readframes(audio.getnframes())

    return speak


def trim_silence(pcm: bytes, threshold: int = 300, keep: float = 0.04) -> bytes:
    """Removes silence around a turn, so the gaps are ours and not the voice's."""
    samples = struct.unpack(f"<{len(pcm) // 2}h", pcm[: len(pcm) // 2 * 2])
    loud = [i for i, sample in enumerate(samples) if abs(sample) > threshold]
    if not loud:
        return pcm
    margin = int(RATE * keep)
    return pcm[max(loud[0] - margin, 0) * 2 : (loud[-1] + margin) * 2]


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("dialog")
    parser.add_argument("output")
    parser.add_argument("--fake", action="store_true")
    args = parser.parse_args()

    with open(args.dialog, encoding="utf-8") as f:
        turns = parse(f.read())
    speak = fake_voice if args.fake else google_voice()

    audio = bytearray()
    for index, (speaker, words) in enumerate(turns):
        if index:
            audio += b"\0\0" * int(RATE * gap_seconds(words))
        audio += trim_silence(speak(speaker, words))

    with wave.open(args.output, "wb") as out:
        out.setnchannels(1)
        out.setsampwidth(2)
        out.setframerate(RATE)
        out.writeframes(bytes(audio))

    characters = sum(len(words) for _, words in turns)
    print(f"{len(turns)} turns, {characters} characters, {len(audio) / 2 / RATE:.0f} seconds: {args.output}")


if __name__ == "__main__":
    main()
