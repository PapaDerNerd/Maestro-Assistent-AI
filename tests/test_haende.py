"""Handbelegung: gefunden am 24.12.2026 im Musikvideo „Dam Dam Dudi“ (dritte Hand mit Glas beim Geigenspiel)."""
import sys
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
import haende
import prompt_sprache
import pruefung

F = ["Rick", "Mia"]


def arten(text):
    return [k["art"] for k in haende.konflikte(text, F)]


class Haende(unittest.TestCase):
    def test_drei_haende(self):
        for text in ("[Shot 1] Rick plays the violin, the amber drink in his right hand.",
                     "[Shot 1] Rick stands at the bar, the silver microphone in his right hand (outer hand); he holds the wooden violin in his left hand, bowing it with energy.",
                     "[Shot 1] Mia strums the guitar and holds a glass in her left hand.",
                     "[Shot 1] The violin in his left hand vibrates, the strings humming. The drink spins slightly in his right hand."):
            self.assertIn("drei_haende", arten(text), text)
            neu, aen = haende.reparieren(text, F)
            self.assertTrue(aen)
            self.assertEqual([], haende.konflikte(neu, F), neu)
            self.assertEqual((neu, []), haende.reparieren(neu, F))

    def test_richtiges_bleibt(self):
        for text in ("[Shot 1] Rick plays the violin under his chin, the bow in his right hand.",
                     "[Shot 1] Rick sings, the microphone in his right hand. The violin rests on the bar.",
                     "[Shot 1] Rick drinks, the glass in his right hand. He sets the glass on the bar. Rick plays the violin.",
                     "[Shot 1] Rick plays the violin. He lowers it and takes the glass in his right hand.",
                     "[Shot 1] Rick plays the guitar, the pick in his right hand. Mia dances, a glass in her left hand.",
                     "[Shot 1] Mia dances, a glass in her left hand. Rick plays the guitar.",
                     "[Shot 1] Rick picks up the violin that rests on the bar. Rick plays the violin.",
                     "[Shot 1] The violin lies on the bar. Rick picks up the violin. Rick plays the violin.",
                     "[Shot 1] Rick plays the violin. He puts the violin down. The violin rests on the bar.",
                     "[Shot 1] The violin in his left hand rests on his shoulder.",
                     "[Shot 1] Rick plays with the glass in his right hand.",
                     "[Shot 1] Rick holds the glass in his right hand. [Shot 2] At 00:04.000, Rick plays cards.",
                     "", "[Shot 1] Rick (S1) says, <d>[German] Er spielt playing the violin, the glass in his right hand.</d>"):
            self.assertEqual([], arten(text), text)
            self.assertEqual((text, []), haende.reparieren(text, F))

    def test_zwei_orte(self):
        text = "[Shot 1] Rick stands at the bar, the violin in his left hand (outer hand) rests on the bar, untouched."
        self.assertEqual(["zwei_orte"], arten(text))
        self.assertEqual("[Shot 1] Rick stands at the bar, the violin rests on the bar, untouched.", haende.reparieren(text, F)[0])

    def test_gespielt_bleibt_in_der_hand(self):
        text = "[Shot 1] The violin in his left hand rests on the bar, untouched. Rick plays the violin, the drink in his right hand. Final state: The violin rests on the bar."
        neu = haende.reparieren(text, F)[0]
        self.assertNotIn("violin rests", neu)
        self.assertNotIn("drink in his right hand", neu)
        self.assertIn("the right hand moving the bow", neu)
        self.assertEqual([], haende.konflikte(neu, F))

    def test_dialog_und_marken_bleiben(self):
        text = ("[Shot 1] Rick plays the violin, the glass in his right hand. Rick (S1) says, <d>[German] Das Glas in his right hand!</d> "
                "[Shot 2] At 00:04.000, Rick bows. Soundscape: soft room tone.")
        neu = haende.reparieren(text, F)[0]
        for teil in ("<d>[German] Das Glas in his right hand!</d>", "[Shot 2] At 00:04.000, Rick bows.", "Soundscape: soft room tone."):
            self.assertIn(teil, neu)

    def test_warnung_sperrt(self):
        w = [x for x in pruefung.pruefen("[Shot 1] Rick plays the violin, the glass in his right hand.", 10, "16:9", F) if x["regel"] == "haende_voll"]
        self.assertEqual(("rot", True), (w[0]["stufe"], w[0]["korrigierbar"]))

    def test_nachdreh(self):
        from unittest import mock
        import nachdreh
        from mcp_client import MaestroFehler
        alt = "[Shot 1] Rick plays the violin, the bernsteinfarbene drink in his right hand."

        class Maestro:
            def aufruf(self, name, *a, **k):
                assert name == "inspect_take", name   # nichts anderes, vor allem kein Render
                return {"review_id": "r"}
        with mock.patch.object(nachdreh, "pipeline_zustand", return_value={"status": "completed"}), \
                mock.patch.object(nachdreh, "clip_info", return_value={"datei": "a.mp4", "prompt": alt}):
            erg = nachdreh.pruefen(Maestro(), "p", 0, alt, vorrang=True, figuren=F)
            self.assertIn("the amber drink on the", erg["prompt"])
            self.assertTrue(erg["korrektur"])
            self.assertEqual(alt, erg["maestro_prompt"])
            with self.assertRaisesRegex(MaestroFehler, "Drei Hände"):
                nachdreh.starten(Maestro(), {"bilder": [{"label": "Rick", "rolle": "character"}]}, erg, "action",
                                 "Rick hat drei Hände im Bild.", "[Shot 1] Rick plays the violin, the glass in his right hand.")

    def test_deutsches_einzelwort(self):
        satz = "Rick leans against the bar, the bernsteinfarbene drink in his right hand."
        self.assertTrue(prompt_sprache.deutsch(satz, F))
        self.assertEqual(satz.replace("bernsteinfarbene", "amber"), prompt_sprache.getraenk(satz, F))
        self.assertTrue(prompt_sprache.deutsch("Mia wears a gemütliche jacket and smiles.", F))
        self.assertFalse(prompt_sprache.deutsch("Jörg and the tiger dance; the fiancé wears olive shoes and publishes clichés.", ["Jörg"]))


if __name__ == "__main__":
    unittest.main()
