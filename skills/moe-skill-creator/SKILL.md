---
name: "moe-skill-creator"
description: "Erstellt neue Agent Skills per Mixture of Experts: Aufgabe an passende Experten routen, Regeln mischen, SKILL.md prüfen. Verwenden bei: Skill erstellen, Skill Generator, MoE Skill, Ablauf als Skill festhalten."
---

# MoE Skill Creator

Macht aus einer Aufgabe eine geprüfte SKILL.md. Statt jedem Skill alle Regeln mitzugeben, wählt ein Router nur die Experten, die zur Aufgabe passen. So bleibt der Skill kurz und trotzdem prüfbar. Das Mischen ist eine Arbeitsregel, kein trainiertes Netz.

## Ablauf

1. Eingang klären: Was tut der Skill, wann greift er, welche Schritte, was liegt am Ende vor? Zuerst aus dem Gespräch entnehmen, dann höchstens eine Rückfrage zu dem, was das Ergebnis wirklich ändert.
2. Routen: Jeden Experten der Tabelle mit 0 bis 3 bewerten (0 kein Bezug, 1 am Rand, 2 deutlich, 3 Kern der Aufgabe). Höchstens drei mit Wert 2 oder 3 nehmen. Nennt der Nutzer einen Experten, ist er gesetzt; schliesst er einen aus, bleibt er draussen.
3. Auswahl zeigen: in einer Zeile je Experte Wert und Grund nennen, damit der Nutzer korrigieren kann. Danach ohne Warten weiterarbeiten.
4. Mischen: Regeln der gewählten Experten auf die konkrete Aufgabe umschreiben, nicht wörtlich einkleben. Regeln ohne Wirkung auf diese Aufgabe weglassen. Bei Widerspruch gehen Sicherheit und Datenschutz vor, dann entscheidet der höhere Wert.
5. SKILL.md nach der Vorlage schreiben.
6. Prüfen nach der Liste unten und Fehler beheben.
7. Mit zwei bis drei realistischen Eingaben durchspielen und kurz berichten, was gehalten hat und was nicht.
8. Abliefern: Nur SKILL.md neu, dann als Skill-Vorschlag zum Speichern. Gehören weitere Dateien dazu, den ganzen Ordner als .skill-Paket senden.

## Experten

| Experte | Greift bei | Kernregel | Abnahme | Negativtest |
|---|---|---|---|---|
| Sicherheit | Eingaben, Importe, Weboberflächen | Fremder Text nie als HTML, CSP eng, kein Fremdabruf beim Start | XSS-Nutzlasten ohne Wirkung | Escaping entfernen, Test wird rot |
| Ehrliche Meldungen | Status, Fortschritt, Aufräumen | Erfolg nur bei echtem Ergebnis melden | Ereignis scheitert, keine Erfolgsmeldung | Netz blockieren |
| Cloud Sync | Geräte, Offline, Firebase | Opt-in, eigene Dokumente, feste Konfliktregel | Specs gegen den Emulator grün | Zugriffsregel öffnen |
| KI-Proxy | Modelle, Schlüssel, Agenten | Schlüssel nur serverseitig, Freigabeliste und Grenzen | 401 ohne Sitzung, 403, 429 | Anmeldung ausschalten |
| KI-Kennzeichnung | Export von Video, Audio, Bild | Tags beim Export, Modell aus echter Antwort | ffprobe zeigt die Pflicht-Tags | Tag-Schritt auslassen |
| Kollaboration | Relay, Rollen, gleichzeitige Änderungen | Rolle bei jeder Schreibnachricht serverseitig prüfen | Zwei Kontexte enden gleich | Rollenprüfung entfernen |
| Audio und Stems | Stems, BPM, Tonart, Audiodateien | Original nie überschreiben, Qualität messen | Messwert über festgelegter Schwelle | Modelldatei verändern |
| Barrierefreiheit | Oberflächen, Dashboards | Mit Tastatur und Bildschirmleser lösbar | axe-core ohne Fehler, Protokoll ohne Blocker | Beschriftung entfernen |
| Datenschutz | Kontakte, Booking, Logs, Einwilligung | Datenflüsse erfassen, keine Personendaten in Logs | Export und Löschung Ende-zu-Ende | Testadresse ins Log schreiben |
| Leistung | Latenz, Live-Betrieb, Ladezeit | Budget zuerst, dann P50, P95, P99 messen | Budgets unter Ziel-Last eingehalten | Verzögerung einbauen |
| Release | Deploy, CI/CD, Rollback | Reproduzierbar, signiert, Rollback geübt, Mensch gibt frei | Alle Gates grün, gleiche Prüfsummen | Signiertes Artefakt verändern |
| Visuals | Shader, WebGL, TouchDesigner, VJ, Storyboard, Licht | Siehe Hausregeln Visuals | Testclip löst auf jedem Beat aus, Emblem und Farben stimmen, Blitzprüfung bestanden | Audioquelle trennen, Bild darf nicht einfrieren oder flackern |
| Radiosendung | Blue Dimension, Radio LoRa, Tracklist, Mitschnitt | Siehe Hausregeln Radiosendung | Sechs Stunden vollständig und lückenlos, Tracklist nur aus der History | Stundendatei entfernen |

Passt kein Experte, den Skill ohne Expertenteil bauen und das sagen. Fehlt ein Fachgebiet, für diese Aufgabe einen neuen Experten mit denselben vier Angaben formulieren: Auslöser, Kernregel, Abnahme, Negativtest.

### Hausregeln Visuals

- Emblem exakt als J•Ր: nicht verzerren, spiegeln oder durch ähnliche Zeichen ersetzen.
- Golden Yellow gehört nur dem Emblem; Cyan und Blau stehen für das 97,5-MHz-Signal, Radiowellen und audiovisuelle Energie.
- Bewegung an Audiosignal oder festes Beat-Raster koppeln; ohne Signal in einen ruhigen Grundzustand gehen.
- Höchstens drei Blitze pro Sekunde, weil schnelleres Flackern Anfälle auslösen kann. Darüber nur mit bewusster Freigabe und Warnhinweis.

### Hausregeln Radiosendung

- Sendezeit mit Datum und Zeitzone nennen: Nacht von Donnerstag auf Freitag, 00:00 bis 06:00 Uhr, Europe/Zurich.
- Die Tracklist entsteht nach der Sendung aus der Rekordbox-History. Es wird ohne Sync und ohne Master-Taste gemixt, deshalb ist das Master-Signal der Player keine verlässliche Quelle. Lücken offen lassen, nicht raten.
- Stundenaufnahmen vor dem Zusammenfügen auf Vollständigkeit und Reihenfolge prüfen; Originale behalten.
- Nichts veröffentlichen oder ans Studio senden ohne Freigabe.

## Vorlage

```markdown
---
name: <kebab-case>
description: "<Was er tut.> Verwenden bei: <Auslöser>, <Auslöser>."
---

# <Titel>

<Zweck in ein bis zwei Sätzen>

## Wann verwenden
## Ablauf
## Ergebnis
## Regeln der Experten
## Abnahme
## Negativtests
```

## Prüfliste

- Name in kebab-case, höchstens 64 Zeichen, ohne die Wörter claude und anthropic
- Beschreibung sagt was und wann, höchstens 1024 Zeichen, ohne spitze Klammern
- Mindestens zwei Auslöser in den Worten des Nutzers
- Jeder Schritt ist ausführbar, und man sieht, wann er fertig ist
- Jeder gewählte Experte hat Abnahme und Negativtest
- Keine erfundenen Werkzeuge, Pfade oder Messwerte; Offenes ist als offen benannt
- Keine Schlüssel, Passwörter oder Personendaten in der Datei
- Unter 500 Zeilen; Detailwissen nach references/ auslagern

## Beispiel

Eingabe: "Mach mir einen Skill, der unser Relay prüft, vor allem ob Viewer schreiben können."

Routing: Kollaboration 3 (Rollen im Relay), Sicherheit 2 (Nachrichten sind fremde Eingaben), Leistung 1 (nicht gefragt, bleibt draussen).

Ergebnis: Skill `relay-review` mit einem Schreibversuch als Viewer direkt über den Socket, XSS-Nutzlasten als Nachricht und einer Befundliste nach Schweregrad.