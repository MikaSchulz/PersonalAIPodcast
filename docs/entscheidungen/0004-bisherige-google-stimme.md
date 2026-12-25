# 0004: Bisherige Google-Stimme, austauschbar

- **Status:** angenommen
- **Datum:** 2026-12-25

## Ausgangslage

Die Stimme ist der einzige Teil, der neben der KI nennenswert kosten kann. Die bisherige Stimme Chirp 3 HD klingt gut genug.

## Möglichkeiten

- **Chirp 3 HD:** im Einsatz, [1 Million Zeichen im Monat frei](https://cloud.google.com/text-to-speech/pricing).
- **Gemini 3.8 Flash TTS:** ausdrucksstärker, rund 0,40 $ je Folge von 15 Minuten.
- **ElevenLabs v3:** ausdrucksstark, [0,08 $ je 1.000 Zeichen](https://elevenlabs.io/pricing/api), also rund 1,30 $ je Folge.

## Entscheidung

Chirp 3 HD bleibt. Die Stimme liegt hinter einer Schnittstelle und lässt sich in den Einstellungen wechseln.

## Folgen

Tägliche Folgen von 15 Minuten brauchen rund 500.000 Zeichen im Monat und bleiben im Gratiskontingent. Ein neuer Anbieter muss einmal angebunden werden.
