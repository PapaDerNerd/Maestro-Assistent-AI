import json
import unittest

import helfer

FIG = [dict(label="Marie", rolle="character", steckbrief="grey hair"), dict(label="Bernd", rolle="character", steckbrief="dark blazer")]
FEST = "Fixed look (identical in every clip): Marie (grey hair; green cardigan), Bernd (dark textured blazer, dark blue shirt)."
P1 = f"[Shot 1] At 00:00.000, {FEST} Marie is already seated at the table. Marie sits down on the chair. Bernd (S1) says, <d>[German] Hallo.</d> Final state: Marie sits."
P2 = f"[Shot 1] At 00:00.000, {FEST} Marie stands up. Final state: Marie stands."


def antwort(x):
    return "Gern!\n```json\n" + json.dumps(x, ensure_ascii=False) + "\n```"


class Helfer(unittest.TestCase):
    def test_auftraege_ohne_pfade(self):
        d = dict(art="musikvideo", song=r"C:\Users\x\Musik\lied.mp3", liedtext="La", bilder=[dict(FIG[0], pfad=r"C:\Users\x\m.png")],
                 szenen="1. Marie steht im Garten", prompts=[P1, P2], dauern=[8, 8])
        for art in helfer.ARTEN:
            t = helfer.auftrag(dict(d, helfer=art))
            self.assertNotIn("Users", t)
            self.assertIn("JSON", t)
        self.assertIn("lied.mp3", helfer.auftrag(dict(d, helfer="song")))
        for falsch in (dict(helfer="song", song=""), dict(helfer="drehbuch", szenen=""), dict(helfer="gegenlesen"), dict(helfer="x")):
            with self.assertRaises(ValueError):
                helfer.auftrag(falsch)

    def test_gemeinsamer_text_nur_einmal(self):
        self.assertEqual(helfer.auftrag(dict(helfer="gegenlesen", prompts=[P1, P2])).count("green cardigan"), 1)

    def lesen(self, **b):
        return helfer.lesen(dict(helfer="gegenlesen", prompts=[P1, P2], antwort=antwort(dict(befunde=[dict(dict(clip=1, schwere="hoch", problem="Sitzt doppelt"), **b)]))))["befunde"][0]

    def test_gegenlesen(self):
        self.assertTrue(self.lesen(stelle=" Marie sits down on the chair.", ersatz="Marie looks up.")["geht"])
        for b in (dict(stelle="Marie", ersatz="She"), dict(stelle="gibt es nicht", ersatz="x"), dict(stelle="green cardigan", ersatz="red cardigan"),
                  dict(stelle="Hallo.", ersatz="Hello."), dict(stelle="Final state: Marie sits.", ersatz="Marie sits."),
                  dict(stelle="Marie sits down on the chair.", ersatz="Marie schaut auf und lächelt den Mann neben dem Tisch an."), dict(clip=9, stelle="Marie", ersatz="x"), {}):
            self.assertFalse(self.lesen(**b)["geht"], b)

    def test_einzelner_clip_schuetzt_feste_angaben(self):
        r = helfer.lesen(dict(helfer="gegenlesen", prompts=[P1], antwort=antwort(dict(befunde=[dict(clip=1, problem="x", stelle="green cardigan", ersatz="red cardigan")]))))
        self.assertFalse(r["befunde"][0]["geht"])

    def drehbuch(self, **r):
        return helfer.lesen(dict(helfer="drehbuch", szenen="1. Marie sitzt am Tisch\nMarie: Schön hier.", bilder=FIG, antwort=antwort(r)))

    def test_drehbuch(self):
        gut = "1. Marie sitzt am Tisch\n2. Marie lächelt\nMarie: Schön hier."
        self.assertEqual(self.drehbuch(dauer="6", drehbuch=gut)["drehbuch"], gut)
        self.assertEqual(self.drehbuch(dauer=1, drehbuch="")["dauer"], 5)
        for neu in ("1. Marie sitzt\nMarie: Hier ist es schön.", "Marie sitzt.", "1. Marie sitzt"):
            r = self.drehbuch(dauer=6, drehbuch=neu)
            self.assertTrue(r["abgelehnt"] and not r["drehbuch"], neu)
        with self.assertRaises(ValueError):
            self.drehbuch(foo=1)

    def test_song(self):
        r = helfer.lesen(dict(helfer="song", antwort=antwort(dict(briefing="Ein ruhiger Anfang am Meer, danach tanzen alle zusammen.", aufbau=[dict(teil="Intro", energie=9), "x", dict(teil="A", energie=None)], bildideen=["a", 3, None]))))
        self.assertEqual([a["energie"] for a in r["aufbau"]], [5, 0])
        self.assertEqual(r["bildideen"], ["a", "3"])
        with self.assertRaisesRegex(ValueError, "Datei|file"):
            helfer.lesen(dict(helfer="song", antwort=antwort(dict(fehler="no audio"))))

    def test_ort(self):
        r = helfer.lesen(dict(helfer="ort", szenen="", antwort=antwort(dict(
            ortsplan=[dict(ding="wooden bar", lage="left side"), dict(ding="wooden bar", lage="right side"), dict(ding="stage", lage="")],
            gegenstaende=[dict(name="jukebox", aussehen="red", lage="right wall"), dict(name="brick wall", aussehen="red", lage="back")]))))
        self.assertEqual([o["ding"] for o in r["ortsplan"]], ["wooden bar"])
        self.assertEqual([g["name"] for g in r["gegenstaende"]], ["jukebox"])
        for kaputt in (dict(ortsplan=[]), dict(ortsplan=[], gegenstaende=[]), []):
            with self.assertRaises(ValueError):
                helfer.lesen(dict(helfer="ort", antwort=antwort(kaputt)))


if __name__ == "__main__":
    unittest.main()
