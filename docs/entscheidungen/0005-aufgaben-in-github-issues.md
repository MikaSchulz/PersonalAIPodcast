# 0005: Aufgaben in GitHub Issues und Meilensteinen

- **Status:** vorgeschlagen
- **Datum:** 2026-12-25

## Ausgangslage

Der Plan braucht Aufgaben, deren Stand Mensch und KI jederzeit sehen. Das Repo ist öffentlich.

## Möglichkeiten

- **GitHub Issues und Meilensteine:** direkt mit Branches und Pull Requests verknüpft, für Claude lesbar, kein weiteres Werkzeug. Aufgaben sind öffentlich sichtbar.
- **Aufgabenliste im Repo:** einfach, aber jede Statusänderung ist ein Commit.
- **Todoist oder MeisterTask:** gut für den Alltag, aber ohne Verbindung zum Code.

## Entscheidung

Ein GitHub-Meilenstein je Meilenstein im Plan, ein Issue je Aufgabe. Zerlegt werden nur der laufende und der nächste Meilenstein. Das Label `mensch` kennzeichnet Aufgaben, die nur der Mensch erledigen kann.

## Folgen

Der Fortschritt ist je Meilenstein sichtbar, und ein Merge schließt seine Aufgabe. Persönliche Angaben gehören nicht in Issues.
