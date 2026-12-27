#!/usr/bin/env python3
# SPDX-FileCopyrightText: 2026 Marcel Raschke
# SPDX-License-Identifier: Apache-2.0 OR MIT

"""Prüft alle Skills unter skills/ gegen die Prüfliste des moe-skill-creator.

Nur Standardbibliothek. Exit 0 = alles ok, 1 = Fehler gefunden.
"""
import re
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
NAME_RE = re.compile(r"^[a-z0-9]+(?:-[a-z0-9]+)*$")
SECRET_RE = re.compile(
    r"(?i)(-----BEGIN [A-Z ]*PRIVATE KEY-----|\bgh[pousr]_[A-Za-z0-9]{20,}|\bsk-[A-Za-z0-9]{20,}"
    r"|\bAKIA[0-9A-Z]{16}\b|\bxox[abp]-[A-Za-z0-9-]{10,})"
)


def frontmatter(text: str) -> dict:
    m = re.match(r"^---\n(.*?)\n---\n", text, re.S)
    if not m:
        return {}
    out = {}
    for line in m.group(1).splitlines():
        if line.startswith((" ", "\t")) or ":" not in line:
            continue
        key, val = line.split(":", 1)
        out[key.strip()] = val.strip().strip('"').strip("'")
    return out


def check(skill_dir: Path) -> list[str]:
    errs = []
    md = skill_dir / "SKILL.md"
    if not md.is_file():
        return [f"{skill_dir.name}: SKILL.md fehlt"]
    text = md.read_text(encoding="utf-8")
    fm = frontmatter(text)
    name, desc = fm.get("name", ""), fm.get("description", "")
    if not name:
        errs.append("name fehlt im Frontmatter")
    else:
        if name != skill_dir.name:
            errs.append(f"name '{name}' passt nicht zum Ordner '{skill_dir.name}'")
        if not NAME_RE.match(name) or len(name) > 64:
            errs.append(f"name '{name}' ist nicht kebab-case oder länger als 64 Zeichen")
        if re.search(r"claude|anthropic", name, re.I):
            errs.append("name enthält 'claude' oder 'anthropic'")
    if not desc:
        errs.append("description fehlt im Frontmatter")
    else:
        if len(desc) > 1024:
            errs.append(f"description hat {len(desc)} Zeichen (max. 1024)")
        if "<" in desc or ">" in desc:
            errs.append("description enthält spitze Klammern")
    lines = text.count("\n") + 1
    if lines >= 500:
        errs.append(f"SKILL.md hat {lines} Zeilen (unter 500 halten, Details nach references/)")
    for f in skill_dir.rglob("*"):
        if f.is_file() and f.suffix in {".md", ".py", ".sh", ".json", ".yml", ".yaml", ".txt"}:
            if SECRET_RE.search(f.read_text(encoding="utf-8", errors="ignore")):
                errs.append(f"{f.relative_to(skill_dir)}: sieht nach einem Schlüssel aus")
    return [f"{skill_dir.name}: {e}" for e in errs]


def main() -> int:
    dirs = sorted(p for p in (ROOT / "skills").iterdir() if p.is_dir())
    if not dirs:
        print("Keine Skills unter skills/ gefunden")
        return 1
    errors = [e for d in dirs for e in check(d)]
    for d in dirs:
        print(f"{'FEHLER' if any(e.startswith(d.name + ':') for e in errors) else 'ok    '} {d.name}")
    for e in errors:
        print(f"  - {e}")
    return 1 if errors else 0


if __name__ == "__main__":
    sys.exit(main())
