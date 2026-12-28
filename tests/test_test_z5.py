import os
import sys
import unittest

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
import licht
import pruefung


class Lichtregel(unittest.TestCase):
    def test_gegenstand_und_handlung_bleiben(self):
        for satz in ("A laser cuts the door open.", "A neon sign points to the exit.", "The laser beam hits the robot and burns a hole into it.",
                     "Neon signs glow above the shop.", "A spotlight reveals the thief."):
            self.assertEqual((satz, []), licht.streichen(satz, ["Tom"]), satz)
            self.assertTrue(licht.funde(satz), satz)

    def test_reine_beleuchtung_faellt_weg(self):
        for satz in ("Neon tubes flicker in the background.", "Laser beams cut through the smoke.", "Cyan and magenta light beams flare up behind the fire.",
                     "Club lights illuminate the dance floor.", "Purple lights along the wall.", "Strobe lights flash."):
            neu, weg = licht.streichen("Tom dances. " + satz, ["Tom"])
            self.assertEqual(("Tom dances.", 1), (neu.strip(), len(weg)), satz)

    def test_ort_und_ausschluss(self):
        f = lambda t: licht.verboten({"briefing": t, "art": "kurzfilm"})
        self.assertEqual(set(), f("Eine Szene im Club"))
        self.assertEqual(set(), f("Leuchtreklame zeigt den Weg"))
        self.assertEqual(set(), f("Ein Raumschiff im All"))
        self.assertEqual({"laser"}, f("Nachtclub ohne Laser"))
        self.assertEqual({"laser"}, f("Nachtclub ohne Laser, aber mit Neonröhren"))
        self.assertEqual({"laser", "strobo"}, f("Disco ohne Laser und Stroboskop"))
        self.assertEqual(licht.ALLE, f("Wikingerfest mit Rave-Elementen"))
        self.assertEqual(licht.ALLE, f("Ausflug in den Golf Club"))
        self.assertIn("lasers", licht.regel({"briefing": "Nachtclub ohne Laser"}))
        self.assertEqual("", licht.regel({"briefing": "Nachtclub"}))

    def test_nur_ausgeschlossenes_wird_gestrichen(self):
        neu, weg = licht.streichen("Neon tubes glow. Laser beams sweep across the crowd.", [], frozenset({"laser"}))
        self.assertEqual("Neon tubes glow.", neu.strip())
        self.assertEqual(1, len(weg))

    def test_behalten(self):
        p = "[Shot 1] Tom waits. [Shot 2] At 00:03.000, Neon tubes flicker in the background. Tom leaves."
        neu, weg = licht.streichen(p, ["Tom"])
        self.assertEqual([{"satz": "Neon tubes flicker in the background", "shot": 2}], licht.merken(p, weg, []))
        self.assertEqual((p, []), licht.streichen(p, ["Tom"], behalten=[weg[0]]))
        self.assertEqual([], licht.funde(p, behalten=[weg[0]]))

    def test_hinweis_nur_einzeln_korrigierbar(self):
        w = [x for x in pruefung.pruefen("[Shot 1] A laser cuts the door open. Final state: Tom stands.", figuren=["Tom"], showlicht=(licht.ALLE, []))
             if x["regel"] == "showlicht"]
        self.assertTrue(w and w[0]["einzeln"] and w[0]["korrigierbar"])
        w = [x for x in pruefung.pruefen("[Shot 1] Tom dances under neon tubes.", figuren=["Tom"], showlicht=(licht.ALLE, [])) if x["regel"] == "showlicht"]
        self.assertFalse(w[0]["korrigierbar"])
        self.assertNotIn("showlicht", pruefung.AUTO)


if __name__ == "__main__":
    unittest.main()
