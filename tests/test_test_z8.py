import os
import sys
import unittest

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
import dialogplan
import pruefung
import requisiten
import steckbrief as sb

REDE = "\nBernd: Wer war das?\nDino: Keine Ahnung."


def projekt(text, **mehr):
    return dict(dict(szenen="1. " + text + REDE, fenster=[{"index": 1}], requisit_namen={"Teller": "white plate"},
                     bilder=[{"label": n, "rolle": "character"} for n in ("Bernd", "Dino")],
                     konzept={"motive": ["Teller = a single white plate"]}), **mehr)


class Gegenstaende(unittest.TestCase):
    def test_rests_ist_kein_name(self):
        t = "Bernd points. Final state: the single white plate rests on the table."
        g = sb.gegenstaende_vorschlagen([{"video_prompt": t}] * 2)
        self.assertEqual([("the plate", "a single white plate")], [(x["name"], x["aussehen"]) for x in g])
        self.assertIn("the single white plate rests on the table", sb.dinge_kuerzen(t, g))

    def test_platz_oder_bewegt(self):
        g = {"name": "the plate", "aussehen": "a single white plate", "lage": ""}
        self.assertTrue(requisiten.platz_uebernehmen(projekt("Bernd zeigt auf den Teller auf dem Tisch."), g))
        self.assertEqual("is on the table", g["lage"])
        self.assertFalse(requisiten.platz_uebernehmen(projekt("Bernd nimmt den Teller vom Tisch."), dict(g)))
        self.assertTrue(requisiten.platz_uebernehmen(projekt("Bernd steht da."), {"name": "the statue"}))

    def test_moebel_und_streusel(self):
        p = projekt("Bernd steht hinter einem Holztisch. Bunte Zuckerstreusel kleben an seiner Schnauze, ein Donut liegt da.")
        self.assertFalse(dialogplan.belegt(p, "Holztisch"))
        self.assertFalse(dialogplan.belegt(p, "Zuckerstreusel"))
        self.assertTrue(dialogplan.belegt(p, "Donut"))
        self.assertTrue(dialogplan.belegt(projekt("Zuckerstreusel liegen auf dem Tisch."), "Zuckerstreusel"))

    def test_holztisch_ohne_antwort(self):
        p = projekt("Bernd steht hinter einem Holztisch. Dino sitzt auf dem Tisch.", dialog_plan={"1": [
            {"name": "Bernd", "text": "Wer war das?"}, {"name": "Dino", "text": "Keine Ahnung."}]})
        dialogplan.entwurf(p, {"requisiten": [{"de": "Holztisch", "en": "wooden table"}], "positionen": []})
        self.assertEqual({("Bernd", "behind the table"), ("Dino", "on the table")}, {(z["figur"], z["wert"]) for z in p["positionsliste"]})
        self.assertNotIn("Holztisch", p["requisit_namen"])


class Fehlalarme(unittest.TestCase):
    KOPF = ("[Shot 1] At 00:00.000, Opening state (continues from the previous clip): Bernd stands behind the table, "
            "Dino sits on the table; the previous clip ended on a medium wide shot. ")

    def regeln(self, t):
        return {w["regel"] for w in pruefung.vorbeugung(t, ["Bernd", "Dino"])}

    def test_auf_dem_tisch(self):
        t = "[Shot 1] Dino is already seated on top of the wooden table. Final state: Bernd stands behind the table, Dino sits on the table."
        self.assertFalse(self.regeln(t) & {"tisch", "sitzen"})
        self.assertIn("tisch", self.regeln("[Shot 1] Bernd sits at the table."))
        self.assertIn("sitzen", self.regeln("[Shot 1] Bernd and Dino sit in the room."))

    def test_haltung(self):
        self.assertEqual("", pruefung.haltung_sprung(self.KOPF + "Bernd stands behind the table. Dino is already seated on the table."))
        self.assertTrue(pruefung.haltung_sprung(self.KOPF + "Bernd stands behind the table. Dino walks across the room."))

    def test_top_of(self):
        self.assertEqual([], sb.konflikte("Dino sits on top of the table.", {"Dino": "blue"}))
        self.assertTrue(sb.konflikte("Dino wears a red top.", {"Dino": "blue"}))


if __name__ == "__main__":
    unittest.main()
