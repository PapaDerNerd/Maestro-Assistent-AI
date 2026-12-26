"""Gesang heraushören und Bühnenvideo abgleichen (gesang.py), 25.12.2026 nach „Dam Dam Dudi“."""
import json
import sys
import tempfile
import unittest
from pathlib import Path
from unittest import mock

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
sys.path.insert(0, str(Path(__file__).resolve().parent))
import buehne  # noqa: E402
import gesang  # noqa: E402
import konzept  # noqa: E402
import nachdreh  # noqa: E402
import steckbrief  # noqa: E402
import zustand  # noqa: E402
from test_buehne import projekt  # noqa: E402

FENSTER = [{"index": i + 1, "start_seconds": i * 10.0, "end_seconds": i * 10.0 + 10, "energy": "0.5", "section_label": "verse"} for i in range(8)]


def buehnenprojekt(**mehr):
    p = projekt(**{"buehne_instrument": "geige", **mehr})
    p["fenster"] = [dict(f) for f in FENSTER]
    p["shot_infos"] = konzept.shot_infos(p, p["fenster"])
    buehne.einrichten(p)
    p["konzept"] = buehne.konzept(p, p["fenster"])
    return p


def prompts(p):
    aus = buehne.clip_prompts(p, p["fenster"], None)
    for x in aus:
        x["video_prompt"] = steckbrief.alles_einfuegen(x["video_prompt"], p)
    return aus


class GesangTest(unittest.TestCase):
    def test_zeiten_aus_lautstaerke(self):
        werte = [-90] * 40 + [-22] * 40 + [-90] * 4 + [-25] * 20 + [-90] * 40 + [-30] * 3 + [-90] * 20
        self.assertEqual([[10.0, 26.0]], gesang.zeiten({"schritt": .25, "stimme": werte}))   # Atempause bleibt drin, Zwischenruf fällt weg
        self.assertEqual([], gesang.zeiten({"schritt": .25, "stimme": [-80] * 100}))
        self.assertEqual([], gesang.zeiten({}))
        # Geigensolo 1:33 bis 1:47: ein „Woooo“ von 2,5 s und leise Geigenreste in der Stimmspur sind kein Gesang
        solo = [-22] * 40 + [-90] * 18 + [-23] * 10 + [-90] * 10 + [-36] * 12 + [-24] * 40
        self.assertEqual([[0.0, 10.0], [22.5, 32.5]], gesang.zeiten({"schritt": .25, "stimme": solo, "begleitung": [-17] * len(solo)}))

    def test_wechsel_mitten_im_clip(self):
        p = buehnenprojekt(stimme_zeiten=[[14.0, 33.0], [46.0, 80.0]])
        c = buehne.plan(p, p["fenster"])
        self.assertEqual([("spielt", 0.0)], [x for x in c[0]["folge"]][:1])
        self.assertEqual(["spielt", "singt"], [a for a, _ in c[1]["folge"]])   # 10-14 s: zu kurz zum Zurückstellen
        self.assertEqual([0.0, 4.0], [s for _, s in c[1]["folge"]])
        self.assertEqual([("singt", 0.0), ("spielt", 3.0)], c[3]["folge"])   # Geige setzt sofort ein (26.12.2026)
        self.assertEqual([("spielt", 0.0), ("stellt", 3.5), ("singt", 6.0)], c[4]["folge"])
        self.assertTrue(all(a == "singt" for x in c[5:] for a, _ in x["folge"]))
        for x, t in zip(c, prompts(p)):
            text = t["video_prompt"]
            self.assertEqual(0, x["folge"][0][1])   # Clip 22: das Zurückstellen begann erst nach 1,5 s, davor war nichts beschrieben
            self.assertEqual(len(x["folge"]), len(x["kameras"]))
            self.assertEqual(len(x["folge"]), text.count("[Shot "))
            for shot in text.split("[Shot ")[1:]:
                kern = shot.split("Opening state")[-1].split("Final state:")[0]
                self.assertFalse(" sings " in kern and "plays the violin" in kern, kern)
        t = [x["video_prompt"] for x in prompts(p)]
        self.assertIn("The small stand beside", t[4])
        self.assertIn("Already playing in the first frame of this shot, Rick plays the violin", t[3])
        self.assertIn("the violin and both hands in the frame", t[3])
        self.assertFalse(any("lifts the single" in x for x in t))
        for x in t:   # jeder spätere Shot nennt die Bühne, sonst kam kurz ein weißer Studiohintergrund (26.12.2026)
            self.assertTrue(all("The background is the same stage" in s for s in x.split("[Shot ")[2:]))

    def test_kurze_pausen_und_reste(self):
        p = buehnenprojekt(stimme_zeiten=[[0.5, 21.0], [24.5, 40.8], [50.0, 80.0]])
        c = buehne.plan(p, p["fenster"])
        self.assertEqual([["singt"]] * 4, [sorted({a for a, _ in x["folge"]}) for x in c[:4]])   # 3,5 s Pause lohnt keine Geige
        self.assertNotIn("singt", [a for a, _ in c[4]["folge"]])   # 0,8 s Gesang am Clipanfang geht auf
        p = buehnenprojekt(stimme_zeiten=[])
        self.assertTrue(all(not x["singt"] and x["spielt"] for x in buehne.plan(p, p["fenster"])))

    def test_mit_gurt_und_ohne_instrument(self):
        for inst in ("gitarre", ""):
            p = buehnenprojekt(stimme_zeiten=[[12.0, 25.0]], buehne_instrument=inst)
            c = buehne.plan(p, p["fenster"])
            self.assertEqual([("frei", 0.0), ("singt", 2.0)], c[1]["folge"])
            self.assertFalse(c[1]["stellt"])
            self.assertTrue(prompts(p)[1]["video_prompt"])

    def test_abgleich_findet_nur_falsche_clips(self):
        alt = buehnenprojekt(ausrichtung={"zeilen": [dict(text="x", abschnitt="Verse 1", typ="Verse", start=20.0, ende=40.0, sicher=True)]})
        alt["prompts"] = prompts(alt)
        self.assertEqual([3, 4], [c["nr"] for c in buehne.plan(alt, alt["fenster"]) if c["singt"]])
        with tempfile.TemporaryDirectory() as ordner:
            song = Path(ordner) / "s.wav"
            song.write_bytes(b"x")
            alt["song"] = str(song)

            def messen(p, melden):
                p["stimme_zeiten"] = [[20.0, 54.0]]
            log = []
            with mock.patch.object(gesang, "messen", messen), mock.patch("planer.projekt_speichern"):
                r = gesang.abgleich(alt, log.append)
                self.assertEqual([5, 6], r["clips"])
                self.assertEqual({"4", "5"}, {k for k, v in alt["nachdreh_vorlagen"].items() if int(k) + 1 in r["clips"]})
                v = nachdreh.vorlage(alt, 4)
                self.assertTrue(v["fertig"] and " sings " in v["prompt"] and len(v["problem"]) >= 12)
                alt["nachdreh_verlauf"] = [{"job_id": str(i), "clip_index": 7, "status": "fertig"} for i in range(11)]
                self.assertEqual(1, len(gesang.abgleich(alt, log.append)["clips"]))   # Budget
            with mock.patch.object(gesang, "messen", lambda p, m: p.pop("stimme_zeiten", None)):
                self.assertRaises(ValueError, gesang.abgleich, alt, log.append)

    def test_zu_spaete_geige_und_eigene_wahl(self):
        """26.12.2026: Clip 4, 10 und 23 griffen erst zur Geige, als sie schon zu hören war."""
        p = buehnenprojekt(stimme_zeiten=[[14.0, 33.0], [46.0, 80.0]])
        p["prompts"] = prompts(p)
        with mock.patch.object(gesang, "messen", lambda q, m: None), mock.patch("planer.projekt_speichern"):
            self.assertEqual([], gesang.abgleich(p, print)["clips"])
            t = p["prompts"][3]["video_prompt"]
            p["prompts"][3]["video_prompt"] = t.replace("[Shot 2] At 00:03.000, ", "[Shot 2] At 00:03.000, Rick lifts the single violin from its small stand. ")
            p["nachdreh_verlauf"] = [{"job_id": str(i), "clip_index": 7, "status": "fertig"} for i in range(12)]
            r = gesang.abgleich(p, print)
            self.assertEqual(([], [4]), (r["clips"], r["rest"]))   # Budget leer
            nachdreh.budget_freigeben(p)
            self.assertEqual([4], gesang.abgleich(p, print)["clips"])
        self.assertIn("too late", nachdreh.vorlage(p, 3)["problem"])
        self.assertNotIn("6", p["nachdreh_vorlagen"])
        self.assertTrue(nachdreh.vorlage(p, 6)["fertig"])   # nicht beanstandet, aber selbst wählbar

    def test_trennung_bekommt_ffmpeg_mit(self):
        """Test P: ffmpeg lag nur im Pinokio-Ordner, die Trennung brach mit WinError 2 ab."""
        with tempfile.TemporaryDirectory() as ordner, mock.patch("einblendung.ffmpeg_finden", return_value=str(Path(ordner) / "ffmpeg.exe")), \
                mock.patch.object(zustand, "LOGS", Path(ordner)), mock.patch.object(gesang.subprocess, "run") as run:
            run.return_value.stdout = b'{"fehler": "X: y", "spur": "Traceback Zeile 7"}'
            self.assertEqual("X: y", gesang._lauf(("py", "app"), Path("a.mp3"), Path("a.json"), "auto", Path(ordner)))
            self.assertTrue(run.call_args.kwargs["env"]["PATH"].endswith(ordner))
            self.assertIn("Zeile 7", (Path(ordner) / "fehler.log").read_text(encoding="utf-8"))

    def test_messen_ohne_werkzeug_und_mit_zwischenspeicher(self):
        with tempfile.TemporaryDirectory() as ordner, mock.patch.object(zustand, "DATEN", Path(ordner)):
            song = Path(ordner) / "s.mp3"
            song.write_bytes(b"abc")
            p, log = {"song": str(song)}, []
            with mock.patch.object(gesang, "python_finden", return_value=None):
                gesang.messen(p, log.append)
            self.assertNotIn("stimme_zeiten", p)
            self.assertIn("Liedtext", log[-1])
            aufrufe = []

            def lauf(fund, audio, cache, geraet, basis):
                aufrufe.append(geraet)
                if geraet == "cpu":
                    cache.write_text(json.dumps({"schritt": .25, "stimme": [-90] * 40 + [-20] * 40}))
                return "OutOfMemoryError"
            with mock.patch.object(gesang, "python_finden", return_value=("py", "app")), mock.patch.object(gesang, "_lauf", lauf), \
                    mock.patch.object(zustand, "ollama"):
                gesang.messen(p, log.append)
                self.assertEqual([[10.0, 20.0]], p["stimme_zeiten"])
                p.update(bereiche=[[5.0, 12.0], [18.0, 20.0]], song_original=str(song))
                gesang.messen(p, log.append)
            self.assertEqual(["auto", "cpu"], aufrufe)   # zweites Mal aus dem Zwischenspeicher
            self.assertEqual([[5.0, 7.0], [7.0, 9.0]], p["stimme_zeiten"])


if __name__ == "__main__":
    unittest.main()
