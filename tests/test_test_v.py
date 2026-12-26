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


if __name__ == "__main__":
    unittest.main()
