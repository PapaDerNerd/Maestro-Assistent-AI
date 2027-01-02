"""2.5.0 Test A: Seite 1 je Projektart und „Musikvideo Solo“ in der Planung."""
import json
import re
import unittest
from pathlib import Path

import bausteine
import briefing
import planer
import planung
import stil

BASIS = Path(__file__).resolve().parent.parent
POPROCK = json.dumps({"genres": ["poprock"], "look": ""})


def projekt(**mehr):
    return {"art": "musikvideo", "stil": POPROCK, "bilder": [{"label": n, "rolle": "character"} for n in ("Tom", "Rick")], **mehr}


class Solo(unittest.TestCase):
    def test_keine_band(self):
        p = projekt(besetzungsart="solo")
        self.assertNotIn("band", stil.satz(p))
        self.assertIn("joyful energy", stil.satz(p))
        self.assertNotIn("the characters are the band", stil.regie(p))
        self.assertIn("Never invent a band", planer.figuren_text(p))
        self.assertEqual({}, bausteine.katalog(p))

    def test_band_und_alte_projekte_wie_bisher(self):
        for p in (projekt(), projekt(besetzungsart="band")):
            self.assertIn("band energy", stil.satz(p))
            self.assertIn("the characters are the band", stil.regie(p))
            self.assertNotIn("SOLO MUSIC VIDEO", planer.figuren_text(p))
            self.assertIn("explosion", bausteine.katalog(p))

    def test_solo_nur_im_musikvideo(self):
        self.assertFalse(stil.solo(projekt(besetzungsart="solo", art="kurzfilm")))
        self.assertFalse(stil.solo(projekt(besetzungsart="solo", videoart="buehne")))

    def test_musical_bausteine_bleiben(self):
        self.assertIn("pose", bausteine.katalog(projekt(besetzungsart="solo", stil=json.dumps({"genres": ["musical"]}))))


class Seite(unittest.TestCase):
    html = (BASIS / "static" / "index.html").read_text(encoding="utf-8")
    js = (BASIS / "static" / "projektart.js").read_text(encoding="utf-8")

    def test_alte_plaene_bleiben_gueltig(self):
        self.assertEqual("", planung.NEUE_FELDER["besetzungsart"])
        self.assertIn("besetzungsart:''", self.html.split("const NEUE_FELDER")[1].split("}")[0])
        self.assertIn("'besetzungsart'", self.html.split("const FELDER")[1].split("];")[0])

    def test_jede_kennung_nur_einmal(self):
        ids = re.findall(r'\sid="([^"$]+)"', self.html[:self.html.index("<script>")])
        self.assertEqual(sorted({i for i in ids if ids.count(i) > 1}), [])

    def test_mehr_einstellungen(self):
        mehr = self.html.split('id="mehrEinst"')[1].split('id="claudeKarte"')[0]
        for i in ("kTechnik", "musikExtras", "kKulisse", "kBaukasten", "titelKlapp", "kRegie"):
            self.assertIn(f'id="{i}"', mehr)
        for i in ("kBriefing", "besetzung", "song", "szenen"):
            self.assertNotIn(f'id="{i}"', mehr)
        for k in re.findall(r'data-mehr="(\w+)"', mehr):
            self.assertRegex(self.js, rf"\b{k}: ")


if __name__ == "__main__":
    unittest.main()
