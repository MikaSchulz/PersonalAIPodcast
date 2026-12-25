# 0001: Entscheidungen als ADRs festhalten

- **Status:** angenommen
- **Datum:** 2026-12-25

## Ausgangslage

Der Podcast ist über viele kleine Anpassungen gewachsen. Warum etwas so gebaut ist, steht nur in Commits und Kommentaren. Künftig arbeiten Mensch und KI abwechselnd daran, und eine KI beginnt jede Sitzung ohne Erinnerung.

## Möglichkeiten

- **Nur Commits und Issues:** kein Zusatzaufwand, aber Gründe sind später schwer zu finden.
- **Wiki oder externes Dokument:** bequem zu lesen, entfernt sich aber vom Code.
- **ADRs im Repo:** kurze Dateien neben dem Code, versioniert und für die KI lesbar.

## Entscheidung

Grundsatzentscheidungen stehen als nummerierte ADRs in `docs/entscheidungen`.

## Folgen

Gründe bleiben auffindbar, und neue Sitzungen können sie nachlesen. Dafür kostet jede Grundsatzentscheidung ein paar Minuten Schreibarbeit.
