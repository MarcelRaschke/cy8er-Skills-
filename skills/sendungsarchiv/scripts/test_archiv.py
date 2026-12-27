# SPDX-FileCopyrightText: 2026 Marcel Raschke
# SPDX-License-Identifier: Apache-2.0 OR MIT

"""python3 -m unittest scripts/test_archiv.py  (braucht ffmpeg; Stunden sind hier 12 s lang)"""
import contextlib, io, json, shutil, subprocess, sys, tempfile, unittest
from pathlib import Path
sys.path.insert(0, str(Path(__file__).parent))
import archiv as A

TAG = "2026-12-18"


def ton(p, f, d=12, rate=44100, extra=()):
    subprocess.run(["ffmpeg", "-y", "-v", "error", "-f", "lavfi", "-i", f"sine={f}:sample_rate={rate}:duration={d}",
                    *extra, "-c:a", "libmp3lame", "-b:a", "128k", str(p)], check=True)


class T(unittest.TestCase):
    @classmethod
    def setUpClass(c):
        c.vorlage = Path(tempfile.mkdtemp())
        for i in range(6):
            ton(c.vorlage / f"lora_{TAG.replace('-', '')}-{i:02d}0000.mp3", 300 + 50 * i)

    @classmethod
    def tearDownClass(c):
        shutil.rmtree(c.vorlage)

    def setUp(s):
        s.t = tempfile.TemporaryDirectory()
        s.q, s.z = Path(s.t.name, "it's quelle"), Path(s.t.name, "ziel")
        shutil.copytree(s.vorlage, s.q)
        s.d = sorted(s.q.iterdir())

    def tearDown(s):
        s.t.cleanup()

    def los(s, *mehr, ziel=True):
        o = io.StringIO()
        with contextlib.redirect_stdout(o), contextlib.redirect_stderr(io.StringIO()):
            c = A.main([str(s.q), "--datum", TAG, "--soll", "12", "--toleranz", "0.5", *(["--ziel", str(s.z)] if ziel else []), *mehr])
        return c, (json.loads(o.getvalue()) if o.getvalue() else {})

    def rot(s, wort, code=2):
        c, b = s.los()
        s.assertEqual(c, code)
        s.assertIn(wort, " ".join(b["offen"]))
        s.assertEqual(list(s.z.glob("blue*")), [])

    def test_gut(s):
        vor = {p.name: p.read_bytes() for p in s.d}
        c, b = s.los()
        s.assertEqual((c, b["offen"], len(b["teile"])), (0, [], 6))
        s.assertAlmostEqual(b["mitschnitt"]["dauer"], 72, delta=1)
        s.assertEqual(vor, {p.name: p.read_bytes() for p in s.q.iterdir()})
        s.assertEqual(b["freigabe"], "offen")
        s.assertEqual(s.los()[0], 2)  # zweiter Lauf ueberschreibt nichts

    def test_stunde_fehlt(s): s.d[3].unlink(); s.rot("Stunde fehlt: 03:00")
    def test_abgebrochen(s): ton(s.d[2], 400, 7); s.rot("statt 12 s")
    def test_kopie(s): shutil.copy(s.d[1], s.d[4]); s.rot("gleicher Ton")
    def test_format(s): ton(s.d[5], 550, rate=48000); s.rot("Formate unterscheiden")
    def test_kein_ton(s): s.d[0].write_text("nein"); s.rot("Kein lesbarer Ton")
    def test_stille(s): ton(s.d[2], 400, extra=["-af", "volume=0"]); s.rot("Stille")
    def test_name_unklar(s): s.d[0].rename(s.q / "aufnahme1.mp3"); s.rot("nicht erkannt")

    def test_reihenfolge(s):
        n = []
        for i, p in enumerate(s.d):
            p.rename(s.q / f"teil {i}.mp3"); n.append(f"teil {i}.mp3")
        s.assertEqual(s.los("--reihenfolge", *n)[0], 0)

    def test_luecke_freigegeben(s):
        s.d[3].unlink()
        c, b = s.los("--trotz-luecken")
        s.assertEqual(c, 1)
        s.assertIn("unvollstaendig", b["mitschnitt"]["datei"])

    def test_format_auch_mit_freigabe_abgelehnt(s):
        ton(s.d[5], 550, rate=48000)
        s.assertEqual(s.los("--trotz-luecken")[0], 2)

    def test_nur_pruefen_schreibt_nichts(s):
        s.assertEqual(s.los(ziel=False)[0], 0)
        s.assertFalse(s.z.exists())

    def hist(s, inhalt, enc):
        p = Path(s.t.name, "h.txt"); p.write_bytes(inhalt.encode(enc)); return p

    def test_history_txt(s):
        p = s.hist("#\tTrack Title\tArtist\tTime\r\n1\tNacht \"Zug\"\tKölsch\t00:30\r\n2\t\tUnbekannt\t00:20\r\n", "utf-16")
        c, b = s.los("--history", str(p))
        s.assertEqual((c, b["tracks"]), (0, 2))
        t = (s.z / "tracklist.txt").read_text(encoding="utf-8")
        s.assertIn('Kölsch - Nacht "Zug"', t); s.assertIn("[Titel offen]", t)
        s.assertIn("nicht belegt", " ".join(b["offen_tracklist"]))

    def test_history_m3u8(s):
        p = s.hist("#EXTM3U\n#EXTINF:300,A - B\n/x/a.mp3\n#EXTINF:300,A - B\n/x/a.mp3\n/x/c.mp3\n", "utf-8")
        ts, off = A.tracklist(p, s.z, "x", 100)
        s.assertEqual(len(ts), 3)
        s.assertIn("gleich wie der vorige", " ".join(off))

    def test_history_spalten_fehlen(s):
        with s.assertRaises(A.Fehler): A.tracks(s.hist("foo\tbar\n1\t2\n", "utf-8"))


if __name__ == "__main__":
    unittest.main()
