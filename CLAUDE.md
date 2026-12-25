# Persönlicher KI-Podcast

Ziel, Meilensteine und Arbeitsweise stehen in `docs/plan.md`, Grundsatzentscheidungen in `docs/entscheidungen/`. Lies beides, bevor du etwas vorschlägst oder baust.

## Zusammenarbeit

- Arbeite an genau einem Issue. Gibt es keines, schlage eines vor.
- Baue erst, wenn der Entwurf freigegeben ist. Merge nur nach ausdrücklichem Ja.
- Trifft eine Aufgabe eine Grundsatzentscheidung, lege ein ADR mit Status „vorgeschlagen“ an. Widerspricht sie einem angenommenen ADR, halte an und frage.
- Ändere nur, was das Issue verlangt. Was dir sonst auffällt, wird ein neues Issue.
- Sag offen, was nicht getestet ist oder nicht geklappt hat.

## Privates bleibt draußen

Das Repo ist öffentlich. Zugangsdaten, Profil, Wissensstand, Interessen und erzeugte Folgen gehören weder in Commits noch in Issues oder Pull Requests.

## Code

- Python 3.12. `python3 main.py --help` zeigt die Betriebsarten, Einstellungen stehen in `config.yaml`.
- KI, Stimme, Quellen und Ausgabe bleiben austauschbar: Anbieter-Code steht in einem eigenen Modul.
- Texte für Menschen auf Deutsch, Code und Kommentare auf Englisch.
