---
name: "agentmem-verify-runtime-sinks"
description: "Im Repo local-agent-memory (agentmem) vor dem Abschluss prüfen, ob Änderungen an Schema, Version, Tools, Env, Mirror- oder Embedding-Format alle Einstiegspunkte und Caches erreichen."
---

# agentmem: alle Laufzeit-Sinks verifizieren

Gilt für MarcelRaschke/local-agent-memory. Einsetzen, bevor eine Änderung an Schema, Versionierung, Memory-Shape, CLI-/MCP-Kommandos, Env-Keys, Mirror-Format oder Embedding-Eingabe als fertig gemeldet wird. Gates und Regeln stehen in CLAUDE.md; dieser Skill legt fest, WO geprüft wird.

## 1. Änderung einordnen

Producer, finalen Consumer und das Altverhalten benennen, das eine Teiländerung zurückließe. Dann in der Matrix unten die betroffenen Zeilen wählen.

## 2. Einstiegspunkte (jeder einzeln, mit Begründung abgedeckt / n. z. / unbekannt)

- `python3 -m agentmem` aus dem Checkout (`__main__.py`). So startet auch `.mcp.json` den MCP-Server: Quelle ist das Arbeitsverzeichnis, nicht das installierte Paket.
- Console-Script `agentmem` aus dem Wheel (`pyproject.toml` [project.scripts]).
- `/usr/bin/agentmem` aus dem .deb (`packaging/debian/agentmem`, lädt `/usr/lib/python3/dist-packages/agentmem`).
- MCP stdio `agentmem mcp`: eigene, handgepflegte `TOOLS`-Schemas und `_dispatch` in `mcp.py`, kein Durchlauf durch argparse.
- Bibliotheks-API `MemoryStore`, `Mirror`, `embed.index/search` (README-Beispiel).
- Mirror-`sync`: importiert von Menschen editierte Markdown-Dateien über `parse()`, ist damit der Import-Pfad für Altformate.

Bekannte Umgehung: `cmd_mcp` übergibt nur `--db`. MCP-Schreibvorgänge exportieren nie in den Spiegel, auch wenn `.mcp.json` `AGENTMEM_MIRROR` setzt. Jede Änderung, die den Spiegel betrifft, muss das explizit berücksichtigen.

## 3. Sink-Matrix

- Schema (`_SCHEMA`, `SCHEMA_VERSION`, `_migrate`): `MemoryStore`, Raw-SQL in `mirror.py` (`mirror_state`) und `embed.py` (`embeddings`), `stats()`, bestehende DBs inkl. `-wal`/`-shm`. `_migrate` führt nur `CREATE IF NOT EXISTS` aus: Spaltenänderungen brauchen eine echte Migration. Test gegen eine DB, die mit dem Vorgänger-Commit erzeugt wurde.
- Versionsalgorithmus (`compute_version`): `memories.version`, `embeddings.version`, `mirror_state.version`, Frontmatter `version:` in Spiegel-Dateien, von Agenten gehaltene `if_version`-Tokens. Prüfen, dass `mirror sync` nach der Umstellung keine Scheinkonflikte meldet.
- Memory-Shape (`Memory.to_dict`): CLI `--json`, MCP-Resultate (`search` ergänzt `score`), README-Beispiele, Tests.
- Kommandos/Argumente: argparse in `cli.py`, `TOOLS` + `_dispatch` in `mcp.py`, Manpage `packaging/debian/agentmem.1` (COMMANDS), README-Tabellen, `.mcp.json` args, CI-Smoke in `.github/workflows/ci.yml` (Wheel- und deb-install-Job).
- Env-Keys (`AGENTMEM_DB`, `_MIRROR`, `_LLAMA_URL`, `_EMBED_MODEL`, `_LLAMA_KEY`, `XDG_DATA_HOME`): werden in `cli.py` beim Import als Modulkonstanten gelesen, d. h. spätes Setzen im selben Prozess greift nicht. Außerdem Manpage ENVIRONMENT, README, `.mcp.json` env, `ci.yml`.
- Mirror-Format (`render`, `parse`, `FRONT`): bestehende Spiegelverzeichnisse, `mirror_state.file_hash` (Hash der gerenderten Bytes). Test: Spiegel mit altem `render` erzeugen, mit neuem Code `sync` und `export` laufen lassen.
- Embedding-Eingabe (`_text`, `normalize`, `pack`/`unpack`, Server-Verhalten): Veraltete Vektoren werden nur über `version` (Inhalts-Hash) und `model` erkannt. Änderungen an `_text` oder am Vektorformat invalidieren nichts: Model-Label erhöhen oder `agentmem embed --force` dokumentieren und testen.
- Paketversion: `agentmem/__init__.py` (deb, MCP `serverInfo`, `--version`), `pyproject.toml` (Wheel, separat gepflegt), `packaging/debian/changelog`, Manpage `.TH`, README-Dateinamen. Alle fünf müssen übereinstimmen.
- Paketinhalt: `build-deb.sh` installiert nur `agentmem/*.py` flach. Neue Unterpakete oder Datendateien fehlen sonst im .deb. `postinst` erzeugt `__pycache__`; `build/` und `dist/` sind gitignored und können alte Artefakte enthalten.

## 4. Suchen, auch außerhalb der Quellen

```sh
git grep -n -e OLD -e NEW
grep -rn OLD build dist 2>/dev/null                 # gitignored Artefakte
unzip -p dist/*.whl | grep -a -c OLD               # Wheel-Inhalt
dpkg-deb --fsys-tarfile dist/*.deb | tar -xO | grep -a -c OLD
grep -rn -e '0\.2\.0' -e OLDVERSION pyproject.toml agentmem/__init__.py packaging README.md
```

Rohformen prüfen statt nur Typen: `sqlite3 "$AGENTMEM_DB" '.schema' 'select * from meta'`, `agentmem --json ...`, Spiegel-Dateien per `cat`.

## 5. Pfade bis zum Endverbraucher ausführen (isolierter Zustand)

```sh
T=$(mktemp -d); export AGENTMEM_DB=$T/m.db AGENTMEM_MIRROR=$T/md XDG_DATA_HOME=$T/xdg
PYTHONPATH=. python3 -m agentmem put /areas/t.md -t "sink check" --tags ci
PYTHONPATH=. python3 -m agentmem --json search sink
printf '%s\n' \
  '{"jsonrpc":"2.0","id":1,"method":"initialize","params":{}}' \
  '{"jsonrpc":"2.0","id":2,"method":"tools/list"}' \
  '{"jsonrpc":"2.0","id":3,"method":"tools/call","params":{"name":"get","arguments":{"path":"/areas/t.md"}}}' \
  | PYTHONPATH=. python3 -m agentmem mcp
```

Danach dasselbe über das installierte Wheel und das .deb (CI-Job `deb-install` oder lokal per Docker). Embedding-Pfade nur gegen einen Loopback-llama.cpp-Server oder den Fake-Embedder aus `tests/test_embed.py`, nie gegen Remote.

Nie die echte DB unter `~/.local/share/agentmem/` oder einen echten Spiegel anfassen, löschen oder migrieren. Altzustand für Migrationstests per `git worktree add $T/old HEAD~1` erzeugen.

## 6. Gates (aus CLAUDE.md)

```sh
python3 -X dev -W error::ResourceWarning -m unittest discover -s tests -t .
semgrep scan --config p/python --config p/security-audit --error
packaging/build-deb.sh dist && lintian --fail-on error,warning dist/*.deb
```

Jede Verhaltensänderung braucht einen Test, bevorzugt einen, der den neuen Wert über den Endverbraucher (CLI-Output, MCP-Response, Spiegel-Datei) prüft, nicht nur über `MemoryStore`.

## Abschlusskriterium

Keine vollständige Abdeckung melden, solange ein relevanter Einstiegspunkt "unbekannt" ist oder ein unerklärter Alt-Token verbleibt. Engere Prüfungen und Lücke benennen.

```text
CLI (Checkout): abgedeckt, test_cli + Smoke.
MCP stdio: abgedeckt, test_mcp + Raw-JSON-RPC; Spiegel: n. z., MCP exportiert nicht.
Wheel/.deb: Wheel gebaut und gegrept; deb-install nur in CI.
Embeddings: n. z., _text unverändert.
Version: 5/5 Stellen gleich.
Ergebnis: Gates grün; deb-install auf arm64 ungeprüft.
```