"""2.4.0 Test U: Aussehen eines Gegenstands, schwaches Konzept, Musik-Hinweise in Klammern."""
import sys
import unittest
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
import gegenstand_look
import konzept
import nachdreh
import suno

KOPF = ("[Shot 1] Fixed look (identical in every clip): Sven (beard; dark kilt). "
        "Scene (identical in every clip): Bühne = A wooden stage. ")
HORN = "curved ox drinking horn with a silver rim"


def projekt():
    a = KOPF + ("Sven sings beside the barrel. Final state: Sven stands beside the oak barrel, right hand raising the drinking horn overhead; "
                "the empty holder stands on the oak barrel screen right; the fire burns.")
    b = KOPF + "Sven dances. Final state: Sven stands centre stage; the drinking horn rests in its holder on the oak barrel screen right."
    c = KOPF + "Sven bows. Final state: Sven stands centre stage."
    return {"prompts": [{"video_prompt": x} for x in (a, b, c)],
            "konzept": {"motive": ["Trinkhorn = a single drinking horn: Fass → Sven → Fass", "Feuer = a single great fire pit: hinten"]}}


class Gegenstand(unittest.TestCase):
    def test_anwenden(self):
        p = projekt()
        self.assertEqual([{"name": "drinking horn", "clips": [1, 2]}], gegenstand_look.namen(p))
        self.assertEqual([1, 2], gegenstand_look.anwenden(p, "Drinking horn", "a single " + HORN + "."))
        a, b = (nachdreh.vorlage(p, i)["prompt"] for i in (0, 1))
        for t in (a, b):
            self.assertNotIn("holder", t)
            self.assertIn("A wooden stage. Exactly one " + HORN + " exists in the whole scene. Sven", t)
            self.assertNotRegex(t, r"(?<!ox )drinking horn")
        self.assertIn("the top of the oak barrel screen right is bare", a)
        self.assertIn(HORN + " lies on top of the oak barrel screen right", b)
        self.assertTrue(nachdreh.vorlage(p, 0)["fertig"])
        self.assertEqual({}, nachdreh.vorlage(p, 2))
        self.assertNotIn("nachdreh_vorlagen", p)   # nichts wird ungefragt angehakt
        gegenstand_look.anwenden(p, "drinking horn", HORN)
        self.assertEqual(a, nachdreh.vorlage(p, 0)["prompt"])   # zweimal klicken ändert nichts

    def test_falsche_eingaben(self):
        for name, look in (("", HORN), ("drinking horn", ""), ("drinking horn", "drinking horn"), ("sword", "long steel sword"),
                           ("drinking horn", "horn. [Shot 2]")):
            with self.assertRaises(ValueError):
                gegenstand_look.anwenden(projekt(), name, look)


class Konzept(unittest.TestCase):
    def test_schwaechen(self):
        p = {"art": "musikvideo", "bilder": [{"rolle": "scene"}, {"rolle": "character"}]}
        k = {"orte": ["Lagerfeuer", "Halle", "Flur"], "shots": [
            {"nr": 1, "idee": "Sven hält ein Trinkhorn, die Hände sind frei."}, {"nr": 2, "idee": "Die Gruppe tanzt."},
            {"nr": 3, "idee": "Die Gruppe tanzt!"}, {"nr": 4, "idee": ""}]}
        m = " ".join(konzept.schwaechen(k, p))
        for x in ("Clip 2, 3", "Keine Idee für Clip 4", "3 Orte", "freie Hände: Clip 1"):
            self.assertIn(x, m)
        gut = {"orte": ["Bühne"], "shots": [{"nr": 1, "idee": "Sven hebt das Horn."}, {"nr": 2, "idee": "Er tanzt mit freien Händen."}]}
        self.assertEqual([], konzept.schwaechen(gut, p))
        self.assertEqual([], konzept.schwaechen(k, dict(p, art="kurzfilm")))

    def test_ohne_aussehen(self):
        k = {"motive": ["Trinkhorn = a single drinking horn: Fass → Sven", f"Horn = a single {HORN}: Fass → Sven", "Feuer = a single fire pit: hinten"]}
        self.assertEqual(["Trinkhorn"], konzept.ohne_aussehen(k))


class Klammern(unittest.TestCase):
    def test_musikhinweis(self):
        for z in ("(Full power party drop)", "(Single heavy drum hit)", "(crowd cheering, laughter)"):
            self.assertTrue(suno.ist_anweisung(z), z)
        for z in ("(Dam dam dudi)", "(oh oh oh)", "(feel the drop)", "(One more time)"):
            self.assertFalse(suno.ist_anweisung(z), z)


if __name__ == "__main__":
    unittest.main()
