import unittest
from unittest.mock import patch
import drehbuch
import planer


class ProjektSprache(unittest.TestCase):
    def test_isolierte_zeile(self):
        for text in ("Jetzt!","Schau hin!","Na warte!","Hello!"):
            tag = "English" if text=="Hello!" else "German"
            d = dict(name="Mira",text=text)
            p = dict(art="kurzfilm",dialog_plan={"1":[dict(name="Kai",text="Ich bin hier, wie geht es dir?")],"3":[d]})
            f = dict(index=3,start_seconds=0,end_seconds=8)
            def bauen():
                return planer.kurzfilm_nachbearbeiten({},p,f)["video_prompt"]
            self.assertIn(f"[{tag}] {text}",bauen())
            self.assertFalse(drehbuch.sprachwarnungen(p,bauen()))
            if tag=="German":
                w=drehbuch.sprachwarnungen(p,f"<d>[English] {text}</d>")[0]
                self.assertEqual((w["zeile"],w["sprachziel"]),(0,"German"))
            p["dialogsprache"]="en"
            self.assertIn("[English] "+text,bauen())

    def test_fallback(self):
        with patch("sprache.englisch",return_value=False):
            self.assertEqual(drehbuch.projektsprache({}),"German")
            self.assertEqual(drehbuch.projektsprache(dict(szenen="1. The sun is rising.")),"English")
