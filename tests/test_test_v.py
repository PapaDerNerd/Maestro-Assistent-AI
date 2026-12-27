import os, sys, unittest
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
import pruefung


class LiedzeileBleibt(unittest.TestCase):
    NEBEN = {"Viking Crew": "a group of Viking men and women in grey wool tunics"}

    def test_gesungene_zeile_unveraendert(self):
        p = "[Shot 1] Sven sings 'The fire's burning high, a wild and roaring crowd'. The crowd dances behind."
        neu, aen = pruefung.personen_ersetzen(p, self.NEBEN)
        self.assertIn("'The fire's burning high, a wild and roaring crowd'", neu)
        self.assertIn("Viking Crew dances behind", neu)
        self.assertEqual(len(aen), 1)

    def test_andere_anfuehrungszeichen(self):
        for z in ('"hello people"', "“hello people”", "‘it’s for the people’"):
            neu, _ = pruefung.personen_ersetzen(f"[Shot 1] Sven sings {z}. People jump.", self.NEBEN)
            self.assertIn(z, neu)
            self.assertIn("Viking Crew jump", neu)

    def test_besitz_apostroph_ist_keine_liedzeile(self):
        neu, _ = pruefung.personen_ersetzen("[Shot 1] Sven's boots pass the guests and the men's shields.", self.NEBEN)
        self.assertIn("Viking Crew", neu)


class NebenfigurEnglisch(unittest.TestCase):
    TEXT = "feiernde Wikinger, Männer und Frauen in schlichten graubraunen Wolltuniken, ohne Fell und ohne Lederriemen"

    def test_deutsche_woerter_einmal_nachfragen(self):
        import steckbrief
        antworten = ["A group of feiernde Wikinger in varied graubraunen Wolltuniken", "four Viking men and four Viking women in plain wool tunics"]

        class O:
            n = 0

            def json_chat(self, *a, **k):
                self.n += 1
                return {"aussehen": antworten[self.n - 1]}
        o = O()
        self.assertEqual(antworten[1], steckbrief.nebenfigur_uebersetzen(o, "Viking Crew", self.TEXT, ["Sven"], 8))
        self.assertEqual(2, o.n)

    def test_englisch_bleibt_beim_ersten_mal(self):
        import steckbrief

        class O:
            n = 0

            def json_chat(self, *a, **k):
                self.n += 1
                return {"aussehen": "four Viking men in plain wool tunics"}
        o = O()
        steckbrief.nebenfigur_uebersetzen(o, "Viking Crew", self.TEXT, ["Sven"], 4)
        self.assertEqual(1, o.n)


class ShowLichter(unittest.TestCase):
    def test_automatik(self):
        import licht
        self.assertTrue(licht.meiden({"style": "electronic dance", "briefing": "Wikingerfest mit Rave-Elementen am Feuer"}))
        self.assertTrue(licht.meiden({"briefing": "Fest am Feuer, keine Neonlichter"}))
        self.assertFalse(licht.meiden({"briefing": "Bar mit Neonlichtern"}))
        self.assertFalse(licht.meiden({"bilder": [{"rolle": "scene", "steckbrief": "a club with neon signs"}]}))
        self.assertFalse(licht.meiden({"videoart": "buehne"}))
        self.assertTrue(licht.meiden({"videoart": "buehne", "licht": "aus"}))
        self.assertFalse(licht.meiden({"licht": "an"}))

    def test_streichen(self):
        import licht
        p = ("[Shot 1] Sven jumps and sings 'laser lights'. Cyan and magenta light beams flare up behind the fire. The camera pushes in. "
             "Final state: Sven stands at the fire; the neon tubes are unlit; the fire burns.")
        neu, weg = licht.streichen(p, ["Sven"])
        self.assertEqual("[Shot 1] Sven jumps and sings 'laser lights'. The camera pushes in. "
                         "Final state: Sven stands at the fire; the fire burns.", neu)
        self.assertEqual(2, len(weg))

    def test_figur_bleibt_und_warnt(self):
        import licht
        p = "[Shot 1] Sven dances under neon tubes. Golden sun beams fall through the window."
        self.assertEqual((p, []), licht.streichen(p, ["Sven"]))
        self.assertEqual(["neon tubes"], licht.funde(p))
        w = pruefung.pruefen(p, figuren=["Sven"], showlicht=(__import__("licht").ALLE,))
        self.assertIn("showlicht", [x["regel"] for x in w])

    def test_regel_im_auftrag(self):
        import planer
        self.assertIn("LIGHT: every light", planer.figuren_text({"bilder": []}))
        self.assertNotIn("LIGHT: every light", planer.figuren_text({"bilder": [], "licht": "an"}))


if __name__ == "__main__":
    unittest.main()
