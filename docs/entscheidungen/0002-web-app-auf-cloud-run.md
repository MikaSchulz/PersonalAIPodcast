# 0002: Web-App auf Cloud Run

- **Status:** angenommen
- **Datum:** 2026-12-25

## Ausgangslage

Folgen sollen auf Zuruf entstehen, mit Thema, Wissensstand, eigenen Feeds und Serien. Heute startet nur ein täglicher GitHub-Actions-Lauf.

## Möglichkeiten

- **Web-App fürs Handy:** passt zu Serien, Feeds und Einstellungen, braucht Hosting.
- **Chat mit Claude:** keine eigene Oberfläche, braucht aber ebenfalls eine gehostete Anbindung.
- **Formular auf GitHub:** ohne Hosting sofort möglich, am Handy umständlich.

## Entscheidung

Eine Web-App, gehostet auf Google Cloud Run in einem eigenen Google-Cloud-Projekt. Mit Cloud Run gibt es schon Erfahrung aus einem anderen Projekt, und bei privater Nutzung reicht voraussichtlich das [Gratiskontingent](https://cloud.google.com/run/pricing).

## Folgen

Die App lässt sich vom Handy aus bedienen. Dafür kommen Anmeldung, Deployment und Betrieb als Aufgaben hinzu. Der Kern bleibt von der Oberfläche getrennt, damit M1 bis M3 ohne Web-App auskommen.
