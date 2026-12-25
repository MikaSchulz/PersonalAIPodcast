# 0003: Claude API mit festem Ablauf statt Agent in einer Sandbox

- **Status:** vorgeschlagen
- **Datum:** 2026-12-25

## Ausgangslage

Für eine Folge muss die KI im Web suchen, ganze Artikel lesen, ein Skript schreiben und Fakten prüfen. Das soll wenig kosten, eine feste Grenze haben und nicht vom persönlichen Claude-Login abhängen.

## Möglichkeiten

- **Claude API mit festem Ablauf:** Websuche und Seitenabruf laufen bei Anthropic. Je Schritt passt ein eigenes Modell. Weniger frei als ein Agent.
- **Claude Managed Agents:** Agent samt Sandbox, von Anthropic betrieben. Noch Beta, [0,08 $ je Stunde Laufzeit](https://platform.claude.com/docs/en/about-claude/pricing) zusätzlich, Verbrauch schwerer planbar.
- **Claude Agent SDK auf Cloud Run:** Technik von Claude Code, aber Betrieb und Absicherung liegen bei uns.
- **Vertex AI:** alles auf einer Google-Rechnung. Claude kann dort keine Webseiten abrufen, und API-Guthaben von Anthropic gilt nicht.

## Entscheidung

Claude API mit festen Schritten: recherchieren, schreiben, prüfen. Feeds abrufen, Dubletten entfernen und Audio zusammensetzen erledigt normaler Code. Eine Sandbox braucht es, wenn die KI selbst Programme ausführt, und das kommt hier nicht vor. Start mit Haiku 5.5 zum Lesen und Sonnet 5.6 zum Schreiben und Prüfen.

## Folgen

Geschätzt 0,40 $ KI-Kosten je Folge von 15 Minuten, der Wert kann doppelt so hoch ausfallen. M1 misst nach. Jeder Schritt ist einzeln testbar.

Wir entscheiden neu, wenn die Recherche mit festem Ablauf zu flach bleibt oder die KI eigene Auswertungen rechnen soll.
