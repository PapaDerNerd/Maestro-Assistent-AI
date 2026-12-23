"""Ortswechsel nach draußen ohne eigenes Bild (aussen.py)."""
import unittest
from unittest import mock

import aussen
import handlung
import kette
import render
import steckbrief
from drehbuch import zerlegen

N = ["Marie", "Bernd"]


def projekt(szenen, beats):
    return dict(art="kurzfilm", szenen=szenen, bilder=[dict(label=n, rolle="character") for n in N] + [
        dict(label="cafe", rolle="scene", steckbrief="cozy cafe with a bar")],
        beats=[dict(id=f"B{i}", szene=s, nach=0, zeit="solo", en=en, text="") for i, (s, en) in enumerate(beats, 1)])


SZENEN = "1. Marie sitzt am Tisch\n2. Beide gehen aus dem Cafe raus\n3. Marie und Bernd gehen draussen vorbei\n4. Beide lachen"
BEATS = [(1, "Marie looks up"), (2, "Bernd and Marie walk out of the cafe"), (3, "Marie and Bernd walk past the window outside"), (4, "Marie and Bernd laugh")]


class AussenTest(unittest.TestCase):
    def test_szenen(self):
        p = projekt(SZENEN, BEATS)
        self.assertEqual(aussen.szenen(p), {3, 4})   # bleibt draußen, bis jemand hineingeht
        self.assertEqual(aussen.szenen(projekt(SZENEN + "\n5. Beide sitzen wieder drinnen", BEATS)), {3, 4})
        # Nur eine Figur geht, oder niemand geht: der Ort bleibt.
        self.assertEqual(aussen.szenen(projekt(SZENEN, [(2, "Bernd walks out of the cafe")])), set())
        self.assertEqual(aussen.szenen(projekt("1. Bernd steht draußen am Fenster", [(1, "Bernd stands outside")])), set())
        self.assertEqual(aussen.gebaeude(p), "cafe")
        self.assertIn("in natural daylight", aussen.satz(p))
        self.assertIn("at night", aussen.satz({**p, "briefing": "Mitten in der Nacht"}))

    def test_geht_raus(self):
        for en, soll in (("Bernd and Marie walk out of the cafe", N), ("Bernd leaves the house", ["Bernd"]), ("Marie goes outside", ["Marie"]),
                         ("Bernd walks out of the frame", []), ("Bernd leaves the table", []), ("Marie walks past the window outside", [])):
            self.assertEqual(aussen.geht_raus(dict(en=en), N), soll, en)
        self.assertEqual(aussen.geht_raus(dict(en="Bernd and Marie go", text="Bernd und Marie gehen nach draußen"), N), N)
        self.assertEqual(aussen.geht_raus(dict(en="Bernd relies on Marie", text="Bernd verlässt sich auf Marie"), N), [])

    def test_paar_verschwindet(self):
        import kurzregie
        import regieliste
        # So antwortete qwen3 am 23.12.2026: zwei Sätze, als weg gemeldet wurde nur Bernd. Marie blieb stehen.
        a = dict(id="B1", szene=2, nach=0, zeit="solo", text="", en="Bernd walks out of the cafe. Marie walks out of the cafe", figur="Bernd", abwesend=True)
        p = projekt(SZENEN, BEATS)
        p.update(beats=[a], beat_plan=[])
        z = {("marie", "position"): "Marie stands upright"}
        with mock.patch.object(handlung, "am_takt", side_effect=lambda p, t, danach=False: [] if danach else [a]):
            regieliste.fortschreiben(p, dict(nr=2, szene="", dialog=None, reden=[], fenster=False), {}, N, {}, z)
        self.assertEqual(z, {("bernd", ""): "", ("marie", ""): ""})
        self.assertEqual(kurzregie.gemeinsam(a["en"], N), "Bernd and Marie walk out of the cafe together")
        self.assertEqual(kurzregie.gemeinsam("Bernd goes outside. Marie goes outside", N), "Bernd and Marie go outside together")
        for en in ("Bernd smiles. Marie smiles", "Bernd walks left. Marie walks right", "Bernd leaves"):
            self.assertEqual(kurzregie.gemeinsam(en, N), en)
        self.assertEqual(aussen.verschwindet(dict(en="Bernd and Marie walk out of the frame"), N), N)

    def test_gehen(self):
        geht = dict(en="Marie and Bernd walk past the cafe window together")
        self.assertEqual(aussen.unterwegs(geht, N), N)
        self.assertEqual(aussen.unterwegs(dict(en="Bernd walks to the car"), N), [])
        erstes, kamera = aussen.beginn({}, [geht], N)
        self.assertIn("Marie and Bernd side by side on the sidewalk, already walking", erstes)
        self.assertIn("moves sideways along with Marie and Bernd", kamera)
        self.assertEqual(aussen.beginn({}, [dict(en="Bernd laughs")], N), ("The very first frame already shows Bernd on the sidewalk", ""))
        p = projekt(SZENEN, BEATS)
        gehend = "Marie and Bernd are still walking side by side on the sidewalk"
        self.assertEqual(aussen.platz(p, geht, "Bernd", N, ""), gehend)
        self.assertEqual(aussen.platz(p, dict(en="Bernd laughs"), "Bernd", N, gehend), gehend)
        self.assertEqual(aussen.platz(p, dict(en="Bernd stops"), "Bernd", N, gehend), "Bernd is outside in front of the cafe")
        # Aus der erwähnten Tür kam im Testfilm ein zweites Paar.
        self.assertNotRegex(aussen.satz(p), "door|interior|now")
        self.assertTrue(aussen.im_prompt(aussen.ALT))

    def test_eigener_clip(self):
        p = projekt(SZENEN, BEATS)
        for n in (2, 3):
            f = [dict(index=i + 1, start_seconds=i * 8, end_seconds=i * 8 + 8) for i in range(n)]
            handlung.verteilen(p, zerlegen(SZENEN, N), f)
            clip = lambda nr: {c for s, c in p["beat_slots"].items() if s.split(".")[0] == str(nr)}
            self.assertLess(max(clip(1) | clip(2)), min(clip(3) | clip(4)))
            self.assertEqual(set(p["beat_slots"].values()), set(range(1, n + 1)))
        with self.assertRaises(ValueError):
            handlung.verteilen(p, zerlegen(SZENEN, N), [dict(index=1, start_seconds=0, end_seconds=10)])

    def test_innenraum_faellt_weg(self):
        p = projekt(SZENEN, BEATS)
        p.update(ortsplan=[dict(ding="wooden bar", lage="left")], kulisse_fest=True,
                 gegenstaende=[dict(name="potted plant", aussehen="green", lage="on sill", haltung="upright")])
        innen = "[Shot 1] At 00:00.000, Marie looks up. Soundscape: Warm bar room ambience; no music."
        aus = f"[Shot 1] At 00:00.000, {aussen.satz(p)}. Marie laughs. Soundscape: Warm bar room ambience; no music."
        self.assertIn("wooden bar", steckbrief.alles_einfuegen(innen, p))
        fertig = steckbrief.alles_einfuegen(aus, p)
        for wort in ("wooden bar", "potted plant", "cozy", "bar room"):
            self.assertNotIn(wort, fertig)
        self.assertIn("Quiet street ambience", fertig)
        p["prompts"] = [dict(video_prompt=innen), dict(video_prompt=aus)]
        p["fenster"] = [dict(index=i + 1, start_seconds=i * 8, end_seconds=i * 8 + 8) for i in range(2)]
        self.assertEqual(list(kette.neustarts(p)), [1])
        for i, soll in ((0, 3), (1, 2)):   # das Ortsbild geht nur beim Innenclip mit
            with mock.patch.object(render, "kontext_holen", side_effect=RuntimeError) as k, self.assertRaises(RuntimeError):
                render.einzelclip(p, i, 8, "", False)
            self.assertEqual(len(k.call_args[0][0]["bilder"]), soll)


if __name__ == "__main__":
    unittest.main()
