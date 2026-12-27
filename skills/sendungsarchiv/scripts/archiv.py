#!/usr/bin/env python3
# SPDX-FileCopyrightText: 2026 Marcel Raschke
# SPDX-License-Identifier: Apache-2.0 OR MIT

"""Sendungsarchiv: Stundenaufnahmen pruefen, verlustfrei zusammenfuegen, Tracklist aus History-Export.
Nur Standardbibliothek plus ffmpeg/ffprobe. Sendet nichts, veraendert keine Originale."""
import argparse, csv, datetime as dt, hashlib, io, json, os, re, subprocess, sys
from pathlib import Path
from zoneinfo import ZoneInfo

TYPEN = {".mp3", ".ogg", ".flac", ".wav", ".m4a", ".aac", ".opus"}
MUSTER = re.compile(r"(?<!\d)(20\d\d)[-_.]?(\d\d)[-_.]?(\d\d)[-_ T.]*(\d\d)(?:[-_.:h]?(\d\d))?(?:[-_.:]?(\d\d))?(?!\d)")


class Fehler(Exception):
    pass


def lauf(*args):
    try:
        return subprocess.run([str(a) for a in args], capture_output=True, stdin=subprocess.DEVNULL)
    except FileNotFoundError:
        raise Fehler(f"{args[0]} fehlt. Bitte ffmpeg installieren.")


def sha(pfad):
    h = hashlib.sha256()
    with open(pfad, "rb") as f:
        while b := f.read(1 << 20):
            h.update(b)
    return h.hexdigest()


def medium(p):
    r = lauf("ffprobe", "-v", "error", "-select_streams", "a:0", "-show_entries",
             "stream=codec_name,sample_rate,channels", "-of", "json", p.resolve())
    s = (json.loads(r.stdout or b"{}").get("streams") or [None])[0]
    if not s:
        return None
    return {"codec": s["codec_name"], "rate": int(s["sample_rate"]), "kanaele": s["channels"]}


def decodiert(p):
    """Dauer aus wirklich dekodiertem Ton (Kopfdaten koennen falsch sein), Fehler, lange Stille, Tonsumme."""
    r = lauf("ffmpeg", "-hide_banner", "-nostats", "-v", "info", "-i", p.resolve(), "-map", "0:a:0", "-af",
             "silencedetect=noise=-60dB:d=10", "-f", "null", "-")
    log = r.stderr.decode("utf-8", "replace")
    zeiten = re.findall(r"time=(\d+):(\d\d):(\d\d(?:\.\d+)?)", log)
    dauer = (int(zeiten[-1][0]) * 3600 + int(zeiten[-1][1]) * 60 + float(zeiten[-1][2])) if zeiten else 0.0
    still = [(float(a), float(b)) for a, b in re.findall(r"silence_end: ([\d.]+) \| silence_duration: ([\d.]+)", log)]
    kaputt = len(re.findall(r"(?im)error while decoding|invalid data found|header missing|decode_frame|corrupt", log))
    m = lauf("ffmpeg", "-v", "error", "-i", p.resolve(), "-map", "0:a:0", "-c", "copy", "-f", "md5", "-")
    return dauer, [(round(e - d, 1), round(d, 1)) for e, d in still], kaputt + (r.returncode != 0), m.stdout.decode().strip()


def zeitfenster(datum, stunden=6):
    z = ZoneInfo("Europe/Zurich")
    tag = dt.date.fromisoformat(datum)
    return [dt.datetime(tag.year, tag.month, tag.day, h, tzinfo=z) for h in range(stunden)]


def pruefen(ordner, datum, reihenfolge=None, soll=3600.0, toleranz=2.0, stunden=6):
    fenster = zeitfenster(datum, stunden)
    offen, hinweise = [], []
    if fenster[0].weekday() != 4:
        hinweise.append(f"{datum} ist kein Freitag. Regulaer beginnt die Sendung Freitag um 00:00.")
    if reihenfolge:
        if len(reihenfolge) > stunden:
            raise Fehler("Mehr Dateien als Stunden angegeben.")
        zuord = {i: [Path(ordner, f)] for i, f in enumerate(reihenfolge) if f != "-"}
    else:
        zuord = {}
        for p in sorted(Path(ordner).iterdir()):
            if p.suffix.lower() not in TYPEN or p.name.startswith("."):
                continue
            m = MUSTER.search(p.stem)
            if not m:
                offen.append(f"Zeit im Dateinamen nicht erkannt: {p.name}. Reihenfolge mit --reihenfolge angeben.")
            elif "".join(m.groups()[:3]) == datum.replace("-", "") and int(m[4]) < stunden:
                zuord.setdefault(int(m[4]), []).append(p)
                if m[5] and m[5] != "00":
                    offen.append(f"{p.name} beginnt laut Name nicht zur vollen Stunde.")
            else:
                hinweise.append(f"Gehoert nicht zu dieser Sendung: {p.name}")
    teile, summen, formate = [], {}, {}
    for i in range(stunden):
        name = f"{i:02d}:00 bis {i + 1:02d}:00"
        ps = zuord.get(i, [])
        if not ps:
            offen.append(f"Stunde fehlt: {name}")
            continue
        if len(ps) > 1:
            offen.append(f"Mehrere Dateien fuer {name}: " + ", ".join(p.name for p in ps))
        p = ps[0]
        if not p.is_file():
            offen.append(f"Datei nicht gefunden: {p.name}")
            continue
        f = medium(p)
        if not f:
            offen.append(f"Kein lesbarer Ton: {p.name}")
            continue
        dauer, still, kaputt, ton = decodiert(p)
        if abs(dauer - soll) > toleranz:
            offen.append(f"{name}: {dauer:.1f} s statt {soll:.0f} s ({p.name})")
        if kaputt:
            offen.append(f"{name}: Dekodierfehler in {p.name}")
        for a, d in still:
            offen.append(f"{name}: {d:.0f} s Stille ab {int(a // 60):02d}:{int(a % 60):02d}")
        if ton in summen:
            offen.append(f"{name}: gleicher Ton wie {summen[ton]}")
        summen.setdefault(ton, name)
        formate.setdefault(tuple(f.values()), []).append(p.name)
        teile.append({"stunde": i, "datei": p.name, "pfad": str(p.resolve()), "dauer": round(dauer, 3), **f, "sha256": sha(p)})
    if len(formate) > 1:
        offen.append("Formate unterscheiden sich: " + "; ".join(f"{k}: {', '.join(v)}" for k, v in formate.items()))
    return {"sendung": f"{fenster[0]:%Y-%m-%d} 00:00 bis {stunden:02d}:00 Europe/Zurich", "teile": teile,
            "offen": offen, "hinweise": hinweise, "ein_format": len(formate) == 1, "vollstaendig": not offen}


def bauen(b, ziel, trotz_luecken=False):
    if not b["teile"]:
        raise Fehler("Keine brauchbaren Aufnahmen.")
    if not b["ein_format"]:
        raise Fehler("Verschiedene Formate lassen sich nicht ohne Neukodierung verbinden.")
    if b["offen"] and not trotz_luecken:
        raise Fehler("Offene Stellen vorhanden. Erst klaeren oder nach Freigabe --trotz-luecken setzen.")
    ziel = Path(ziel)
    ziel.mkdir(parents=True, exist_ok=True)
    quellen = [Path(t["pfad"]) for t in b["teile"]]
    end = quellen[0].suffix.lower()
    fertig = ziel / f"blue-dimension-{b['sendung'][:10]}{'-unvollstaendig' if b['offen'] else ''}{end}"
    if fertig.exists():
        raise Fehler(f"{fertig.name} existiert schon und wird nicht ueberschrieben.")
    liste, tmp = ziel / ".liste.txt", ziel / f".teil{end}"
    liste.write_text("".join("file '" + str(q).replace("'", "'\\''") + "'\n" for q in quellen), encoding="utf-8")
    try:
        r = lauf("ffmpeg", "-y", "-v", "error", "-f", "concat", "-safe", "0", "-i", liste.resolve(),
                 "-map", "0:a:0", "-c", "copy", tmp.resolve())
        if r.returncode:
            raise Fehler("ffmpeg: " + r.stderr.decode("utf-8", "replace")[-300:])
        ist, soll = decodiert(tmp)[0], sum(t["dauer"] for t in b["teile"])
        if abs(ist - soll) > 0.25 * len(quellen):
            raise Fehler(f"Mitschnitt hat {ist:.2f} s, erwartet {soll:.2f} s.")
        for t in b["teile"]:
            if sha(t["pfad"]) != t["sha256"]:
                raise Fehler(f"Original hat sich veraendert: {t['datei']}")
        os.replace(tmp, fertig)
    finally:
        liste.unlink(missing_ok=True)
        tmp.unlink(missing_ok=True)
    b["mitschnitt"] = {"datei": fertig.name, "dauer": round(ist, 3), "sha256": sha(fertig)}
    return fertig


def text(roh):
    for bom, enc in ((b"\xff\xfe", "utf-16"), (b"\xfe\xff", "utf-16"), (b"\xef\xbb\xbf", "utf-8-sig")):
        if roh.startswith(bom):
            return roh.decode(enc)
    try:
        return roh.decode("utf-8")
    except UnicodeDecodeError:
        raise Fehler("Zeichensatz des Exports unbekannt. Bitte als UTF-8 oder UTF-16 exportieren.")


SPALTEN = {"titel": {"track title", "title", "name", "titel", "tracktitel"},
           "artist": {"artist", "interpret", "künstler"}, "zeit": {"time", "zeit", "dauer", "total time"}}


def sekunden(s):
    s = (s or "").strip()
    if not re.fullmatch(r"\d+(:\d\d){0,2}", s):
        return None
    n = 0
    for x in s.split(":"):
        n = n * 60 + int(x)
    return n


def tracks(pfad):
    t = text(Path(pfad).read_bytes())
    sauber = lambda s: re.sub(r"\s+", " ", s or "").strip()
    if t.lstrip().startswith("#EXTM3U"):
        out, info = [], None
        for z in t.splitlines():
            if m := re.match(r"#EXTINF:\s*(-?\d+)[^,]*,(.*)", z):
                a, trenner, b = m[2].partition(" - ")
                info = {"artist": sauber(a) if trenner else "", "titel": sauber(b if trenner else a),
                        "sek": int(m[1]) if int(m[1]) > 0 else None}
            elif z.strip() and not z.startswith("#"):
                out.append(info or {"artist": "", "titel": "", "sek": None})
                info = None
        return out
    zeilen = list(csv.reader(io.StringIO(t), delimiter="\t", quoting=csv.QUOTE_NONE))
    if not zeilen:
        raise Fehler("Export ist leer.")
    kopf = [sauber(c).lower() for c in zeilen[0]]
    idx = {k: next((i for i, c in enumerate(kopf) if c in v), None) for k, v in SPALTEN.items()}
    if idx["titel"] is None or idx["artist"] is None:
        raise Fehler("Spalten fuer Titel und Artist nicht gefunden. Kopfzeile: " + " | ".join(kopf))
    feld = lambda z, k: sauber(z[idx[k]]) if idx[k] is not None and idx[k] < len(z) else ""
    return [{"artist": feld(z, "artist"), "titel": feld(z, "titel"), "sek": sekunden(feld(z, "zeit"))}
            for z in zeilen[1:] if any(c.strip() for c in z)]


def tracklist(pfad, ziel, sendung, laenge=21600):
    ts, offen, zeilen = tracks(pfad), [], [f"Blue Dimension, {sendung}", "Quelle: Rekordbox-History. Reihenfolge ohne Uhrzeiten.", ""]
    if not ts:
        raise Fehler("Keine Tracks im Export.")
    for i, x in enumerate(ts, 1):
        zeilen.append(f"{i:03d}  {x['artist'] or '[Artist offen]'} - {x['titel'] or '[Titel offen]'}")
        if not x["artist"] or not x["titel"]:
            offen.append(f"Track {i}: Angabe fehlt in der History")
        if i > 1 and (x["artist"], x["titel"]) == (ts[i - 2]["artist"], ts[i - 2]["titel"]) and x["titel"]:
            offen.append(f"Track {i}: gleich wie der vorige, bitte anhoeren")
    if any(x["sek"] is None for x in ts):
        offen.append("Trackzeiten fehlen, Abdeckung der Sendung nicht pruefbar")
    elif (s := sum(x["sek"] for x in ts)) < laenge:
        offen.append(f"Alle Tracks zusammen dauern {s // 60} min, die Sendung {laenge // 60} min. "
                     f"Rund {(laenge - s) // 60} min oder mehr sind nicht belegt (Originaltempo angenommen)")
    ziel = Path(ziel)
    ziel.mkdir(parents=True, exist_ok=True)
    try:
        with open(ziel / "tracklist.txt", "x", encoding="utf-8") as f:
            f.write("\n".join(zeilen) + "\n")
    except FileExistsError:
        raise Fehler("tracklist.txt existiert schon und wird nicht ueberschrieben.")
    return ts, offen


def main(argv=None):
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("ordner", help="Ordner mit den Stundenaufnahmen")
    p.add_argument("--datum", required=True, help="Datum des Freitags, JJJJ-MM-TT")
    p.add_argument("--reihenfolge", nargs="+", metavar="DATEI", help="Dateien ab 00 Uhr, '-' fuer eine fehlende Stunde")
    p.add_argument("--history", help="Rekordbox-Export der History, TXT oder M3U8")
    p.add_argument("--ziel", help="Ausgabeordner. Ohne Angabe wird nur geprueft")
    p.add_argument("--trotz-luecken", action="store_true", help="nur nach ausdruecklicher Freigabe")
    p.add_argument("--soll", type=float, default=3600, help="Sekunden je Aufnahme")
    p.add_argument("--toleranz", type=float, default=2)
    a = p.parse_args(argv)
    try:
        if a.ziel and Path(a.ziel).resolve() == Path(a.ordner).resolve():
            raise Fehler("Zielordner muss ein anderer sein als der Ordner der Originale.")
        b = pruefen(a.ordner, a.datum, a.reihenfolge, a.soll, a.toleranz)
        fehler = None
        if a.ziel:
            try:
                bauen(b, a.ziel, a.trotz_luecken)
            except Fehler as e:
                fehler = str(e)
            if a.history:
                try:
                    ts, off = tracklist(a.history, a.ziel, b["sendung"], int(a.soll * 6))
                    b["tracks"], b["offen_tracklist"] = len(ts), off
                except Fehler as e:
                    fehler = (fehler + " " if fehler else "") + str(e)
            b["fehler"], b["freigabe"] = fehler, "offen"
            Path(a.ziel).mkdir(parents=True, exist_ok=True)
            Path(a.ziel, "bericht.json").write_text(json.dumps(b, ensure_ascii=False, indent=2), encoding="utf-8")
        print(json.dumps(b, ensure_ascii=False, indent=2))
        if fehler:
            print("Nicht fertig: " + fehler, file=sys.stderr)
        return 2 if fehler else 0 if b["vollstaendig"] else 1
    except (Fehler, ValueError, OSError) as e:
        print(f"Abbruch: {e}", file=sys.stderr)
        return 2


if __name__ == "__main__":
    sys.exit(main())
