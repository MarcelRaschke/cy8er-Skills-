# cy8er-Skills-

Sammlung der Agent Skills von cy8er. Jeder Skill liegt in einem eigenen Ordner unter `skills/` und folgt dem Agent-Skills-Format: eine `SKILL.md` mit Frontmatter (`name`, `description`), dazu optional Skripte.

Zusammengeführt aus den früheren Repos `my-agent-skills` und `codexskills` (jetzt archiviert).

## Skills

| Skill | Wofür | Dateien |
|---|---|---|
| [moe-skill-creator](skills/moe-skill-creator/SKILL.md) | Skill Generator: neue Skills per Mixture of Experts bauen (Aufgabe an passende Experten routen, Regeln mischen, SKILL.md prüfen) | SKILL.md |
| [sendungsarchiv](skills/sendungsarchiv/SKILL.md) | Stundenaufnahmen einer Blue-Dimension-Sendung prüfen und zusammenfügen, Tracklist aus der Rekordbox-History | SKILL.md, `scripts/archiv.py`, `scripts/test_archiv.py` |
| [djjj-codebase-research](skills/djjj-codebase-research/SKILL.md) | Schreibgeschützte Codebase-Recherche für djjessejay.ch mit Belegen `datei:zeile` | SKILL.md |
| [agentmem-verify-runtime-sinks](skills/agentmem-verify-runtime-sinks/SKILL.md) | Vor dem Abschluss einer Änderung in local-agent-memory alle Einstiegspunkte und Caches prüfen | SKILL.md |

Dazu `.github/COMMIT_MESSAGE_TEMPLATE.md`, die Commit-Vorlage aus `codexskills`. Aktivieren mit:

```sh
git config commit.template .github/COMMIT_MESSAGE_TEMPLATE.md
```

## Installieren

Claude Code, für alle Projekte:

```sh
git clone https://github.com/MarcelRaschke/cy8er-Skills- ~/cy8er-skills
mkdir -p ~/.claude/skills
ln -s ~/cy8er-skills/skills/* ~/.claude/skills/
```

Nur für ein Projekt: denselben Link nach `.claude/skills/` im Projekt setzen.

claude.ai: den Skill-Ordner als ZIP packen und unter Einstellungen → Fähigkeiten hochladen.

## Neuen Skill anlegen

1. Mit dem `moe-skill-creator` die SKILL.md erzeugen lassen.
2. Ordner `skills/<name>/` anlegen, `name` im Frontmatter gleich dem Ordnernamen.
3. Prüfen:

   ```sh
   python3 scripts/validate_skills.py
   ```

   Geprüft werden Name (kebab-case, höchstens 64 Zeichen, ohne „claude“ und „anthropic“), Beschreibung (höchstens 1024 Zeichen, ohne spitze Klammern), Länge unter 500 Zeilen und typische Schlüsselmuster.

Die CI (`.github/workflows/ci.yml`) führt den Validator und die Tests von `sendungsarchiv` (mit ffmpeg) bei jedem Push und Pull Request aus.

## Lizenz

Dual-lizenziert, nach Wahl der Nutzer:

- Apache License 2.0 ([LICENSE-APACHE](LICENSE-APACHE), https://www.apache.org/licenses/LICENSE-2.0)
- MIT License ([LICENSE-MIT](LICENSE-MIT), https://opensource.org/license/mit)

SPDX-Ausdruck: `Apache-2.0 OR MIT`.

Beiträge werden, sofern nicht ausdrücklich anders vermerkt, unter denselben beiden Lizenzen angenommen, ohne zusätzliche Bedingungen.
