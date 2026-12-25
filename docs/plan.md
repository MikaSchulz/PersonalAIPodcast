# Projektplan

Aus dem täglichen Nachrichten-Podcast wird ein persönlicher Podcast auf Zuruf. Das Repo ist zugleich Vorlage dafür, wie Mensch und KI ein Projekt von der Idee bis zur Abnahme bringen.

## Worum es geht

| Frage | Antwort |
| --- | --- |
| **Was** | Folgen zu frei gewählten Themen, zugeschnitten auf Wissensstand und Interessen. Aus einem Thema kann eine Serie werden, die tiefer geht und neue Entwicklungen aufgreift. |
| **Warum** | Heute sieht die KI nur Überschrift und Teaser, Dienste sind fest verbaut, und es gibt nur einen Tageslauf in einem festen Format. |
| **Für wen** | Zuerst für den Projektinhaber. Die Arbeitsweise soll sich auf andere Projekte übertragen lassen. |
| **Wie** | In Meilensteinen. Jeder endet mit etwas, das man lesen, hören oder benutzen kann, und mit einer Freigabe. |
| **Womit** | Web-App auf Cloud Run, Claude API für den Text, Google für die Stimme. Begründungen stehen in den [Entscheidungen](entscheidungen/README.md). |
| **Wer** | Der Mensch entscheidet und nimmt ab. Claude plant, baut, testet und prüft. |
| **Wann fertig** | Wenn alle Meilensteine abgenommen sind und eine Serie mit drei Folgen ohne Handarbeit entstanden ist. |

**Nicht dabei:** Veröffentlichung für fremde Hörer, mehrere Nutzerkonten, eine App im App Store.

## Meilensteine

Die Reihenfolge klärt zuerst die größte Unsicherheit: ob die Inhalte wirklich gut werden.

| Meilenstein | Ergebnis | Abgenommen, wenn |
| --- | --- | --- |
| **M0 Fundament** | Plan, Entscheidungen, Vorlagen und automatische Prüfungen | eine Aufgabe alle Schritte der Arbeitsweise durchlaufen hat |
| **M1 Folge als Text** | Thema, Wissensstand und Feeds rein, geprüftes Skript mit Quellen raus | drei Skripte zu eigenen Themen überzeugen und je Skript zehn stichprobenartig geprüfte Aussagen belegt sind |
| **M2 Stimme** | Fertige Audiofolgen | eine ganze Folge gehört wurde und der Klang passt |
| **M3 Serien** | Folgen, die auf den vorigen aufbauen | drei Folgen einer Serie nichts unnötig wiederholen und jede etwas Neues bringt |
| **M4 Bedienung** | Web-App: Folgen anstoßen, Serien und Feeds verwalten, Stimme und Modell wechseln | eine Folge ganz am Handy erstellt wurde |
| **M5 Ausgabe und Zeitplan** | Privater Podcast-Feed, Tagesfolge als eine Serie unter vielen | neue Folgen sieben Tage lang von selbst in der Podcast-App erscheinen |
| **M6 Vorlage** | Arbeitsweise vom Podcast gelöst und wiederverwendbar | ein zweites, kleines Projekt damit gestartet ist |

Nur der laufende und der nächste Meilenstein sind in Aufgaben zerlegt. Spätere werden zerlegt, wenn sie an der Reihe sind, weil sich bis dahin noch vieles klärt.

## Wo was steht

| Was | Wo |
| --- | --- |
| Ziel, Umfang, Meilensteine, Risiken | dieser Plan |
| Aufgaben und ihr Stand | [Meilensteine](https://github.com/MikaSchulz/PersonalAIPodcast/milestones) und [Issues](https://github.com/MikaSchulz/PersonalAIPodcast/issues) auf GitHub |
| Grundsatzentscheidungen und ihre Gründe | [docs/entscheidungen](entscheidungen/README.md) |
| Arbeitsregeln für Claude | [CLAUDE.md](../CLAUDE.md) |

## Arbeitsweise

An den drei Freigaben geht es erst nach dem Ja des Menschen weiter.

1. **Auftrag:** Ein Issue nennt Ziel, Nutzen und Abnahmekriterien.
2. **Entwurf:** Claude beschreibt im Issue Lösung, Alternativen und Risiken. Grundsätzliches wird eine Entscheidung mit Status „vorgeschlagen“.
3. **Freigabe 1, Entwurf.**
4. **Umsetzung:** auf einem eigenen Branch, in kleinen Schritten, mit Tests.
5. **Gegenprüfung:** Ein zweiter Claude-Durchlauf prüft die Änderung gegen das Issue, ohne den Bauverlauf zu kennen.
6. **Freigabe 2, Ergebnis:** Der Mensch liest, hört oder benutzt das Ergebnis und hakt die Kriterien ab.
7. **Freigabe 3, Übernahme:** Der Mensch gibt den Merge frei.

Bei kleinen Aufgaben ohne offene Fragen können Freigabe 2 und 3 zusammenfallen. Am Ende jedes Meilensteins steht ein kurzer Rückblick, dessen Erkenntnisse in `CLAUDE.md` und diesen Plan einfließen.

**Bereit zum Start** ist eine Aufgabe, wenn Ziel und prüfbare Abnahmekriterien feststehen und nichts sie blockiert.

**Fertig** ist sie, wenn alle Kriterien erfüllt sind, die Prüfungen grün sind, die Dokumentation stimmt und der Mensch abgenommen hat.

## Risiken

| Risiko | Gegenmaßnahme |
| --- | --- |
| Erfundene oder überzogene Aussagen | Skript nur aus dem Recherche-Dossier, eigener Faktencheck, Quellen bei jeder Folge |
| Persönliche Angaben landen im öffentlichen Repo | Profil, Wissensstand und Folgen werden nie eingecheckt und stehen nicht in Issues |
| Kosten laufen davon | Grenze je Folge, Guthaben ohne automatisches Aufladen, Verbrauch anzeigen |
| Ein Anbieter ändert Preise oder fällt weg | Stimme, KI und Ausgabe hinter festen Schnittstellen |
| Paywalls verhindern das Lesen ganzer Artikel | Freie Quellen bevorzugen, Lücken in der Folge offen nennen |
| Mehr Prozess als Podcast | Im Rückblick jedes Meilensteins streichen, was nicht geholfen hat |
