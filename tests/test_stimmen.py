"""Stimmen im fertigen Film angleichen (stimmen.py)."""
import copy
import re
import shutil
import subprocess
import tempfile
import unittest
from pathlib import Path
from unittest import mock

import galerie
import planer
import schutz
import stimmen
import zustand
from mcp_client import MaestroFehler

FF = shutil.which("ffmpeg")


def toene(ziel, plan, dauer, bild=True):
    """Film mit Tönen: plan = [(von, bis, Frequenz)]."""
    e = "+".join(f"0.3*sin(2*PI*{f}*t)*between(t,{a},{b})" for a, b, f in plan)
    v = ["-f", "lavfi", "-i", f"color=s=64x96:r=24:d={dauer}"] if bild else []
    subprocess.run([FF, "-v", "error", "-y", *v, "-f", "lavfi", "-i", f"aevalsrc='{e}':d={dauer}", "-shortest", str(ziel)], check=True)


def hoehe(datei, von, bis):
    """Tonhöhe über Nulldurchgänge."""
    d = subprocess.run([FF, "-v", "error", "-ss", str(von), "-to", str(bis), "-i", str(datei), "-ac", "1", "-ar", "16000", "-f", "s16le", "-"],
                       capture_output=True, check=True).stdout
    import array
    a = array.array("h", d)
    return sum(x < 0 <= y for x, y in zip(a, a[1:])) / (len(a) / 16000)


class ZeilenTest(unittest.TestCase):
    def test_dialog(self):
        p = ("Batman and harley stand. Harley (S2) says cheekily, <d>[German] Na?</d> She laughs. "
             "batman (S1) says, <d>[German] Was wird\n das?</d> Someone says <d>Hm.</d>")
        self.assertEqual(stimmen.dialog(p, ["Batman", "Harley"]),
                         [dict(name="Harley", text="Na?"), dict(name="Batman", text="Was wird das?"), dict(name="", text="Hm.")])

    def test_wechsel_an_der_langen_pause(self):
        def ton(*teile):
            return [w for sek, an in teile for w in [.2 if an else 0.0] * int(sek * 50)]
        # wie Clip 1 im Batman-Film: kurze Zeile mit Pause darin, dann die lange Zeile
        w = ton((.8, 0), (1, 1), (.5, 0), (1, 1), (1, 0), (.7, 1), (.4, 0), (2.4, 1), (.2, 0))
        self.assertEqual(stimmen.wechsel(w, [13, 42]), [3.8])
        self.assertEqual(stimmen.wechsel(w, [13]), [])
        self.assertEqual(stimmen.wechsel(ton((4, 1)), [10, 30]), [1.0])


@unittest.skipUnless(FF, "ffmpeg fehlt")
class AngleichenTest(unittest.TestCase):
    def setUp(self):
        t = tempfile.TemporaryDirectory()
        self.addCleanup(t.cleanup)
        self.o = o = Path(t.name)
        self.p = zustand.AKTUELL
        alt = copy.deepcopy(dict(self.p))
        self.addCleanup(lambda: (self.p.clear(), self.p.update(alt)))
        toene(o / "film.mp4", [(.3, 1.3, 300), (2.3, 3.7, 300), (4.3, 5.5, 300)], 6)
        for n in ("b.wav", "h.wav"):
            (o / n).write_bytes(n.encode())
        self.p.clear()
        self.p.update(name="Film", art="kurzfilm", status="fertig", schnitte=[dict(datei="film.mp4")],
                      fenster=[dict(start_seconds=0, end_seconds=4), dict(start_seconds=4, end_seconds=6)],
                      prompts=[dict(video_prompt="Batman (S1) says, <d>[German] Was wird das?</d> Harley (S2) says, <d>[German] Mein Finger, na?</d>"),
                               dict(video_prompt="Batman (S1) says, <d>[German] Ach so.</d>")],
                      bilder=[dict(label="Batman", stimme=str(o / "b.wav")), dict(label="Harley", stimme=str(o / "h.wav"))])
        self.jobs = []

        def aufruf(name, d=None, timeout=0):
            if name == "execute_operation":
                self.assertEqual(d["operation_id"], stimmen.OP)
                self.assertEqual(d["body"]["video_path"], "film.mp4")
                ref = d["body"]["voice_ref_paths"][0]
                self.jobs.append(ref)
                toene(o / f"{ref}_revoiced.mp4", [(0, 6, 100 if "b.wav" in ref else 600)], 6)
                return {"result": {"job_id": ref}}
            return dict(status="completed", output_files=[f"{d['job_id']}_revoiced.mp4"])
        m = mock.Mock(aufruf=aufruf)
        for ziel, name, wert in ((stimmen, "mcp", lambda: m), (stimmen, "ollama", mock.Mock()), (galerie, "ordner", lambda c: o),
                                 (planer, "projekt_speichern", mock.Mock()), (planer, "hochladen", lambda _, p, __: Path(p).name),
                                 (schutz, "_op_id", lambda _, op: op),
                                 (schutz, "maestro_lage", lambda _: dict(auftraege=[], belegt=False))):
            x = mock.patch.object(ziel, name, wert)
            x.start()
            self.addCleanup(x.stop)

    def lauf(self, von=None):
        v = stimmen.vorschlag(self.p)
        stimmen.angleichen(stimmen.pruefen(self.p, von or [z["von"] for z in v["zeilen"]]))
        return self.o / self.p["schnitte"][-1]["datei"]

    def test_jede_figur_bekommt_ihre_stimme(self):
        v = stimmen.vorschlag(self.p)
        self.assertEqual([(z["clip"], z["name"]) for z in v["zeilen"]], [(1, "Batman"), (1, "Harley"), (2, "Batman")])
        self.assertAlmostEqual(v["zeilen"][1]["von"], 1.8, delta=.1)
        self.assertEqual(v["zeilen"][2]["von"], 4.0)
        ziel = self.lauf()
        for von, bis, soll in ((.3, 1.3, 100), (2.3, 3.7, 600), (4.3, 5.5, 100)):
            self.assertAlmostEqual(hoehe(ziel, von, bis), soll, delta=15)
        self.assertEqual(self.jobs, ["b.wav", "h.wav"])   # ein Auftrag je Figur, nicht je Clip
        self.assertAlmostEqual(len(stimmen.pegel(FF, ziel)) * stimmen.RASTER, 6, delta=.1)
        self.assertEqual(stimmen.quelle(self.p), "film.mp4")   # nicht die schon getauschte Fassung
        self.assertEqual(stimmen.vorschlag(self.p)["fertig"], ziel.name)

    def test_leise_stimmen_werden_wieder_laut(self):
        toene(self.o / "leise.wav", [(.3, 1.3, 300), (2.3, 3.7, 300)], 6, bild=False)
        subprocess.run([FF, "-v", "error", "-y", "-i", str(self.o / "leise.wav"), "-af", "volume='if(lt(t,1.8),0.1,0.3)':eval=frame",
                        str(self.o / "l2.wav")], check=True)
        stimmen.gleich_laut(FF, self.o / "film.mp4", self.o / "l2.wav", self.o / "laut.mp4")
        soll, ist = (stimmen.pegel(FF, self.o / n) for n in ("film.mp4", "laut.mp4"))
        for a, b in ((20, 60), (120, 180)):
            self.assertAlmostEqual(sum(ist[a:b]) / sum(soll[a:b]), 1, delta=.12)
        self.assertLess(max(ist[75:105]), .01)   # die Pause bleibt still

    def test_grenze_aendern_rendert_nicht_neu(self):
        self.lauf()
        ziel = self.lauf([0, 3, 4])
        self.assertEqual(len(self.jobs), 2)
        self.assertAlmostEqual(hoehe(ziel, 2.3, 2.9), 100, delta=15)
        self.assertEqual(stimmen.vorschlag(self.p)["zeilen"][1]["von"], 3)

    def test_ohne_probe_bleibt_original(self):
        self.p["bilder"][1]["stimme"] = ""
        ziel = self.lauf()
        self.assertEqual(self.jobs, ["b.wav"])
        self.assertAlmostEqual(hoehe(ziel, 2.3, 3.7), 300, delta=15)
        self.p["bilder"][0]["stimme"] = ""
        v = stimmen.vorschlag(self.p)
        self.assertEqual((v["moeglich"], v["hinweis"]), (False, True))

    def test_falsche_zeiten(self):
        for von in ([0, 5, 4], [0, 1], [0, 1, 99], ["x", 1, 2], []):
            with self.assertRaises(MaestroFehler):
                stimmen.pruefen(self.p, von)
        self.assertFalse(stimmen.vorschlag(dict(self.p, art="musikvideo"))["moeglich"])


if __name__ == "__main__":
    unittest.main()
