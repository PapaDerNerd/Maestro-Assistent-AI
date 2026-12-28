"""Fehler aus dem Film „Weihnachten im Loft“ (24.12.2026)."""
import unittest

import regieliste
import requisiten
import steckbrief

M, B = "Tante_Marie", "Onkel_Bernd"
BOX = dict(requisit_namen={"Geschenkbox": "golden gift box"}, bilder=[dict(label=M), dict(label=B)], gegenstaende=[],
           szenen="1. Onkel_Bernd kommt von rechts ins Bild und hält eine goldene Geschenkbox.\n2. Onkel_Bernd gibt Tante_Marie die goldene Geschenkbox.")


class Loft(unittest.TestCase):
    def satz(self, en, vorgang="hold"):
        return regieliste.wechsel(dict(id="B1", en=en, vorgang=vorgang, objekt="Geschenkbox", von=B, zu=""), requisiten.inventar(BOX), [M, B])[4]

    def test_auftritt_bleibt(self):
        ding = f"{B} holds the single golden gift box"
        self.assertEqual(self.satz(f"{B} steps into the frame from the right side and holds the golden gift box in his right hand"),
                         f"{B} steps into the frame from the right side. {ding} in his right hand")
        self.assertEqual(self.satz(f"{B} walks to the sofa, carrying the golden gift box"), f"{B} walks to the sofa. {ding}")
        self.assertEqual(self.satz(f"{B} holds the golden gift box"), ding)

    def moebel(self, plan):
        p = [dict(video_prompt="[Shot 1] Scene (identical in every clip): Loft = A loft; the wooden dining table with black chairs right side. Marie waits.")]
        steckbrief.moebel_alle(p, dict(ortsplan=plan, bilder=[dict(label="Loft", rolle="scene", steckbrief="A loft")]))
        return p[0]["video_prompt"]

    def test_kein_zweiter_tisch(self):
        self.assertNotIn(steckbrief.MARKE_MOEBEL, self.moebel([dict(ding="wooden dining table with black chairs", lage="right side")]))
        self.assertNotIn("long dark wooden table", self.moebel([dict(ding="round white table", lage="right side")]))


if __name__ == "__main__":
    unittest.main()
