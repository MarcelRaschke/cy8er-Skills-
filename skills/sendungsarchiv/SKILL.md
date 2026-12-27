---
name: sendungsarchiv
description: "Macht aus den Stundenaufnahmen einer Blue-Dimension-Sendung einen geprüften Mitschnitt und aus der Rekordbox-History eine Tracklist. Verwenden bei: Sendung von letzter Nacht archivieren, Tracklist aus der History erstellen, Stundenaufnahmen zusammenfügen, Mitschnitt der Nacht auf Freitag ablegen, fehlen Stunden in der Aufnahme, Archiv für die Sendung vorbereiten."
metadata:
  version: "2.0.0"
  author: "cy8er"
  experts: "radio, honesty"
---

# Sendungsarchiv

Liefert drei Dinge zur Freigabe: einen Mitschnitt, eine Tracklist und die Liste der offenen Stellen. Das Skript `scripts/archiv.py` prüft und baut. Es braucht Python ab 3.9 und ffmpeg, verändert keine Originale und sendet nichts.

## Ablauf

1. Sendedatum bestätigen. Gemeint ist der Freitag, an dem die Sendung um 00:00 beginnt: Nacht von Donnerstag auf Freitag, 00:00 bis 06:00 Uhr, Europe/Zurich. «Letzte Nacht» immer in ein Datum übersetzen und nennen.
2. Nur prüfen, noch nichts schreiben:

   ```
   python3 scripts/archiv.py AUFNAHMEN --datum 2026-12-18
   ```

   Das Skript liest Datum und Stunde aus dem Dateinamen, zum Beispiel `20261218-0300.mp3`. Erkennt es sie nicht, die Reihenfolge mit dem Nutzer klären und angeben. Ein `-` steht für eine fehlende Stunde:

   ```
   python3 scripts/archiv.py AUFNAHMEN --datum 2026-12-18 --reihenfolge a.mp3 b.mp3 - d.mp3 e.mp3 f.mp3
   ```

3. Jede offene Stelle nennen. Bei fehlender, zu kurzer oder doppelter Stunde zuerst um eine neue Aufnahme bitten, denn später ist sie im Studio vielleicht gelöscht.
4. History holen: USB-Stick in Rekordbox einlesen, die History-Playlist als TXT oder M3U8 exportieren. Beim Import kann der Player-Stick seine History verlieren, deshalb den Export sofort sichern. Liefen mehrere Sticks, von jedem die History verlangen.
5. Bauen, immer in einen neuen Zielordner:

   ```
   python3 scripts/archiv.py AUFNAHMEN --datum 2026-12-18 --history HISTORY.txt --ziel ARCHIV
   ```

6. Mitschnitt an den fünf Nahtstellen kurz anhören lassen. Bei einzeln kodierten MP3 bleibt dort systembedingt ein Loch von rund 35 Millisekunden.
7. Mitschnitt, `tracklist.txt` und die offenen Stellen aus `bericht.json` vorlegen und die Freigabe abwarten.

## Rückgabewerte

| Code | Bedeutung | Was tun |
|---|---|---|
| 0 | Aufnahmen vollständig, Ausgabe geschrieben, falls verlangt | Offene Stellen der Tracklist trotzdem vorlegen |
| 1 | Offene Stellen in den Aufnahmen | Nennen und klären |
| 2 | Abbruch, kein neuer Mitschnitt oder keine Tracklist | Meldung wiedergeben, nicht als Erfolg melden |

## Regeln

- Nichts veröffentlichen, hochladen oder ans Studio senden ohne ausdrückliche Freigabe für genau diese Sendung.
- `--trotz-luecken` nur, wenn der Nutzer die genannten Lücken gesehen und zugestimmt hat. Die Datei heisst dann `-unvollstaendig`.
- Tracks nie raten und keine Uhrzeiten erfinden. Die Liste zeigt eine Reihenfolge, keine Startzeiten.
- Die History ist ein Beleg mit Lücken: Tracks unter etwa einer Minute fehlen, direkte Wiederholungen eventuell auch, ebenso alles, was nicht vom Stick kam (Vinyl, Gäste mit eigenem Stick). Das bei der Übergabe sagen.
- Fertig melden erst, wenn die Dateien da sind und der Code 0 ist.
- Unterschiedliche Formate nicht heimlich umwandeln. Neukodieren ist eine Entscheidung des Nutzers.

## Abnahme

- [ ] Alle sechs Stunden vorhanden, voll lang, verschieden, im gleichen Format, ohne Dekodierfehler
- [ ] Mitschnitt so lang wie die Summe der Teile, Prüfsummen der Originale unverändert
- [ ] Jeder Eintrag der Tracklist stammt aus dem Export; Fehlendes ist als offen markiert
- [ ] Freigabe liegt vor, bevor etwas nach aussen geht

## Tests

`python3 scripts/test_archiv.py` baut sich eigene Testtöne. Jeder dieser Eingriffe muss erkannt werden: Stunde entfernt, Aufnahme abgebrochen, Stunde doppelt kopiert, andere Abtastrate, Datei ohne Ton, lange Stille, unklarer Dateiname.

## Grenzen

Überlappen sich zwei Aufnahmen oder fehlt an der Naht weniger als die Toleranz von zwei Sekunden, merkt das Skript es nicht. Die Dateinamen von Radio LoRa und ein echter Rekordbox-Export sind noch nicht getestet; bei Abweichungen `--reihenfolge` nutzen oder die gemeldete Kopfzeile zeigen.
