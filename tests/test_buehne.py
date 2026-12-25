"""Videoart „Bühnenauftritt“ (Wunsch vom 24.12.2026): Ablauf ohne KI, keine Widersprüche bei Händen und Gegenständen."""
import re
import sys
import unittest
from pathlib import Path
from unittest import mock

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
import briefing
import buehne
import haende
import planung
import prompt_sprache
import pruefung
import steckbrief

TEILE = [("intro", "low"), ("verse", "medium"), ("verse", "medium"), ("chorus", "high"), ("instrumental", "high"),
         ("instrumental", "medium"), ("verse", "low"), ("chorus", "high"), ("bridge", "low"), ("outro", "low")]


def projekt(inst="geige", fmt="16:9", figuren=1, laenge=10.1, teile=TEILE, **k):
    bilder = [{"label": "Rick", "rolle": "character", "pronomen": "his", "steckbrief": "brown cowboy hat; denim vest", "mikro": ""},
              {"label": "Mia", "rolle": "character", "pronomen": "her", "steckbrief": "red dress"},
              {"label": "Tom", "rolle": "character", "pronomen": "his", "steckbrief": "white shirt"}][:figuren]
    bilder.append({"label": "Bar", "rolle": "scene", "steckbrief": "A rustic honky-tonk bar with a wooden stage"})
    fenster = [{"index": i + 1, "start_seconds": i * laenge, "end_seconds": (i + 1) * laenge, "section_label": t, "energy": e}
               for i, (t, e) in enumerate(teile)]
    p = {"art": "musikvideo", "videoart": "buehne", "buehne_instrument": inst, "format": fmt, "bilder": bilder, "shot_infos": [],
         "fenster": fenster, "briefing": "Bühnenauftritt", **k}
    buehne.einrichten(p)
    p["konzept"] = buehne.konzept(p, fenster)
    return p


def prompts(p, ki=None):
    aus = buehne.clip_prompts(p, p["fenster"], ki)
    for x in aus:
        x["video_prompt"] = steckbrief.alles_einfuegen(x["video_prompt"], p)
    steckbrief.uebergaben_alle(aus, p)
    return [x["video_prompt"] for x in aus]


class Buehne(unittest.TestCase):
    def test_alle_varianten_ohne_hinweise(self):
        for inst in ["", *buehne.INSTRUMENTE]:
            for fmt in ("16:9", "9:16"):
                for n in (1, 2, 3):
                    for gaeste in ("unscharf", "keine"):
                        p = projekt(inst, fmt, n, buehne_gaeste=gaeste)
                        namen = [b["label"] for b in p["bilder"][:-1]]
                        for nr, t in enumerate(prompts(p), 1):
                            w = pruefung.pruefen(t, 10.1, fmt, namen, steckbrief.steckbriefe(p), **steckbrief.pruef_extras(p))
                            self.assertEqual([], [(x["regel"], x["fund"]) for x in w], (inst, fmt, n, gaeste, nr, t))
                            self.assertEqual([], haende.konflikte(t, namen))
                            self.assertFalse(prompt_sprache.deutsch(t, namen), t)
                            self.assertEqual(gaeste == "unscharf", True if "Stage Guests" in t else gaeste == "unscharf")

    def test_geige_nur_instrumental(self):
        t = prompts(projekt())
        for nr in (1, 5, 6):
            self.assertIn("plays the violin", t[nr - 1])
        for nr in (2, 3, 4, 7, 8, 9, 10):
            self.assertNotIn("plays the violin", t[nr - 1])
            self.assertIn("the single violin rests on its own small stand", t[nr - 1])
        self.assertIn("lifts the single violin", t[4])
        self.assertNotIn("lifts the single violin", t[5])
        self.assertIn("until it touches its small stand", t[5])

    def test_ganze_vorbereitung_laesst_den_text_heil(self):
        for inst in ("", "geige", "gitarre"):
            p = projekt(inst)
            soll = prompts(p)
            fertig = buehne.clip_prompts(p, p["fenster"], None)
            with mock.patch.object(planung, "_fertig_pruefen"), mock.patch.object(planung, "melden"), mock.patch.object(planung, "ollama"):
                planung.vorbereiten(p, {}, p["fenster"], fertig)
            self.assertEqual(soll, [x["video_prompt"] for x in fertig])
            self.assertFalse(p.get("gegenstaende"))

    def test_gruppenname_wird_nicht_verdoppelt(self):
        text = "[Shot 1] The Stage Guests dance."
        self.assertEqual((text, []), pruefung.personen_ersetzen(text, {"Stage Guests": buehne.GAESTE_TEXT}))

    def test_uebergabe_passt(self):
        for inst in ("", "geige", "gitarre"):
            t = prompts(projekt(inst))
            for a, b in zip(t, t[1:]):
                ende = a.split("Final state: ")[-1].split(". ")[0]
                self.assertIn("Opening state (continues from the previous clip): " + ende, b)

    def test_gesangszeiten_haben_vorrang(self):
        p = projekt(ausrichtung={"zeilen": [{"start": 41.0, "ende": 48.0, "text": "x"}]})
        self.assertEqual([5], [c["nr"] for c in buehne.plan(p, p["fenster"]) if c["singt"]])

    def test_refrain_mit_musikbeschreibung_wird_gesungen(self):
        """Dam Dam Dudi, 25.12.2026: „[Chorus]“ + „[Explosive ... drop ...]“ wurde Instrumental, Rick geigte statt zu singen."""
        import konzept
        import suno
        text = ("[Pre-Chorus]\n[Beat drops out, fast rolling snare drum]\nHands up high\nOne, two, three, four!\n[Chorus]\n"
                "[Explosive 138 BPM festival drop with fast fiddle lead and huge crowd choir]\n[Maximum Energy Gang Vocals]\n"
                + "Dam Dam dudi Dam dudidudidam!\n" * 4 +
                "[Break]\n[Beats cut out completely, only a pumping bass drum and a wild country fiddle solo]\n[Final Chorus with the whole crowd]\nDam Dam dudi!")
        teile = suno.zerlegen(text)
        self.assertEqual(["Pre-Chorus 1", "Chorus 1", "Instrumental 1", "Chorus 2"], [a["name"] for a in teile["abschnitte"]])
        zeilen = [dict(z, start=None, ende=None, sicher=False, geschaetzt=False) for z in teile["zeilen"]]
        for i, (a, e, s) in enumerate([(-4, -2, True), (-2, 0, True), (0, 3.9, False), (3.9, 7.8, False), (7.8, 11.7, False), (11.7, 15.5, False), (40, 44, True)]):
            zeilen[i].update(start=a, ende=e, sicher=s, geschaetzt=not s)
        fenster = [{"index": i + 1, "start_seconds": a, "end_seconds": e, "energy": "0.595", "section_label": "instrumental"}
                   for i, (a, e) in enumerate([(0, 8.3), (8.3, 15.5), (18, 28)])]
        p = projekt(ausrichtung={"zeilen": zeilen})
        p["fenster"], p["shot_infos"] = fenster, []
        p["shot_infos"] = konzept.shot_infos(p, fenster)
        c = buehne.plan(p, fenster)
        self.assertEqual([("Chorus", True, False, 3), ("Chorus", True, False, 3)], [(x["teil"], x["singt"], x["spielt"], x["energie"]) for x in c[:2]])
        self.assertEqual((False, True), (c[2]["singt"], c[2]["spielt"]))
        for z in zeilen[2:6]:   # geschätzte Zeilen, die sich über ein Solo ziehen, sind kein Gesang
            z.update(start=0, ende=13)
        self.assertFalse(buehne.plan(p, fenster)[0]["singt"])

    def test_suno_text_mit_unsichtbaren_zeichen(self):
        """Suno setzt U+200B vor die Überschriften. Dann fehlten alle [Verse]/[Chorus] und leere Zeilen galten als Text (25.12.2026)."""
        import suno
        t = suno.zerlegen("[Intro]\n(Loud crowd shouting along: \"Hey!\")\n\u200b[Verse 1]\nBags are packed\n\u200b\n\u200b[Pre-Chorus]\n(Drums rolling faster)\n"
                          "One, two, three\n\ufeff[Chorus]\n[Explosive drop with fiddle and crowd choir]\nDam Dam dudi\n(oh oh)\n(feel the beat)")
        self.assertEqual([("Intro 1", 0), ("Verse 1", 1), ("Pre-Chorus 1", 1), ("Chorus 1", 3)], [(a["name"], len(a["zeilen"])) for a in t["abschnitte"]])

    def test_letzter_refrain_nach_dem_solo(self):
        """Dam Dam Dudi: Bridge endet 2:37, „Cheers“ kommt 3:49, der Refrain dazwischen blieb unerkannt. Er liegt am Ende der Lücke."""
        import suno
        def zeile(name, a=None, e=None):
            return dict(text="x", abschnitt=name, start=a, ende=e, sicher=a is not None, geschaetzt=False)
        z = [zeile("Verse 1", 50, 53.5), zeile("Bridge 1", 154, 157.5), *[zeile("Chorus 3") for _ in range(4)], zeile("Outro 1", 229, 230)]
        suno._luecken_fuellen(z)
        self.assertEqual([211.5, 229.0], [z[2]["start"], z[5]["ende"]])
        self.assertTrue(all(x["geschaetzt"] for x in z[2:6]))
        z = [zeile("Verse 1", 50, 53.5), zeile("Verse 1"), zeile("Verse 1", 100, 103)]   # mitten im Abschnitt nicht raten
        suno._luecken_fuellen(z)
        self.assertIsNone(z[1]["start"])

    def test_langer_refrain_und_intro(self):
        import konzept
        zeilen = [dict(text="Dam", abschnitt="Chorus 1", typ="Chorus", start=20 + 8.4 * i, ende=28.4 + 8.4 * i, sicher=False, geschaetzt=True) for i in range(4)]
        zeilen.append(dict(text="x", abschnitt="Verse 2", typ="Verse", start=53.6, ende=60, sicher=True, geschaetzt=False))
        fenster = [{"index": i + 1, "start_seconds": i * 10, "end_seconds": i * 10 + 10, "energy": "0.433", "section_label": "verse"} for i in range(6)]
        p = projekt(ausrichtung={"zeilen": zeilen})
        p["fenster"], p["shot_infos"] = fenster, konzept.shot_infos(p, fenster)
        self.assertEqual([("Intro", False, 2), ("Intro", False, 2), ("Chorus", True, 3), ("Chorus", True, 3), ("Chorus", True, 3)],
                         [(c["teil"], c["singt"], c["energie"]) for c in buehne.plan(p, fenster)][:5])

    def test_clip_beginnt_sofort_im_neuen_bild(self):
        """Clip 20 vom 25.12.2026 zeigte 0,7 s lang noch den Ausschnitt des vorigen Clips und fuhr dann zurück."""
        for t in prompts(projekt()):
            self.assertNotIn("previous clip ended", t)
            self.assertNotIn("Cut:", t)
            erster = t.split("[Shot 2]")[0]
            if "Stage Guests, softly" in erster:
                self.assertNotRegex(erster, r"The camera (?:pulls|drifts|moves)")

    def test_kamera_wechselt(self):
        p = projekt("", teile=[("verse", "medium")] * 24)
        plan = buehne.plan(p, p["fenster"])
        for a, b in zip(plan, plan[1:]):
            self.assertNotEqual(a["kameras"][-1][0], b["kameras"][0][0])
        self.assertGreaterEqual(len({k[0] for c in plan for k in c["kameras"]}), 6)

    def test_kurze_clips(self):
        for t in prompts(projekt(laenge=5.2)):
            self.assertNotIn("[Shot 2]", t)
            self.assertNotIn("plays the violin", t)

    def test_mikrofon(self):
        self.assertEqual("buehne", projekt("geige")["bilder"][0]["mikro"])
        self.assertEqual("hand", projekt("")["bilder"][0]["mikro"])
        p = projekt("", bilder=[{"label": "Rick", "rolle": "character", "mikro": "kein", "pronomen": "his"}])
        self.assertEqual("kein", p["bilder"][0]["mikro"])
        self.assertNotIn("microphone in", " ".join(prompts(p)))

    def test_geaenderte_idee_geht_an_die_ki(self):
        p = projekt()
        p["konzept"]["shots"][3]["idee"] = "Rick springt vor Freude in die Luft."
        ki = mock.Mock(return_value={"video_prompt": "[Shot 1] Rick jumps."})
        t = prompts(p, ki)
        self.assertEqual(1, ki.call_count)
        f, vorher, regeln = ki.call_args.args
        self.assertEqual(4, f["index"])
        self.assertIn("STAGE PERFORMANCE", regeln)
        self.assertIn("THIS CLIP: singing", regeln)
        self.assertIn("Rick jumps", t[3])

    def test_details_einmal_uebersetzt(self):
        p = projekt(buehne_details="leichter Nebel")
        ki = mock.Mock()
        ki.json_chat.return_value = {"text": "light fog"}
        self.assertEqual("light fog", buehne.details_englisch(ki, p))
        buehne.details_englisch(ki, p)
        self.assertEqual(1, ki.json_chat.call_count)
        self.assertTrue(all("On the stage: light fog." in t for t in prompts(p)))
        ki.json_chat.return_value = {"text": "leichter Nebel und die Lampe"}
        p["buehne_details"] = "Nebel und die Lampe"
        with self.assertRaises(ValueError):
            buehne.details_englisch(ki, p)

    def test_konzept_ohne_ollama(self):
        p = projekt()
        with mock.patch.object(planung, "ollama", side_effect=AssertionError("keine KI")), \
                mock.patch.object(planung.planer, "projekt_speichern"), mock.patch.object(planung, "melden"):
            planung.konzept_entwerfen(p)
        self.assertEqual("konzept_wartet", p["status"])
        self.assertEqual(10, len(p["konzept"]["shots"]))
        self.assertRegex(p["konzept"]["shots"][3]["idee"], "Refrain|Chorus")

    def test_geschichte_bleibt_wie_bisher(self):
        for d in ({"art": "musikvideo"}, {"art": "musikvideo", "videoart": "geschichte"}, {"art": "kurzfilm", "videoart": "buehne"}):
            self.assertFalse(buehne.aktiv(d))
        self.assertNotIn("BÜHNENAUFTRITT", briefing._daten_text({"art": "musikvideo", "liedtext": "x"}))
        self.assertIn("BÜHNENAUFTRITT", briefing._daten_text({"art": "musikvideo", "videoart": "buehne", "liedtext": "x"}))


if __name__ == "__main__":
    unittest.main()
