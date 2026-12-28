"""Zufalls-Drehbücher (zufall.py): Jede Vorlage muss sich lesen lassen und in 10 Sekunden passen."""
import json
import random
import re
import unittest

import drehbuch
import kurzregie
import zufall


class ZufallTest(unittest.TestCase):
    def test_alle_vorlagen(self):
        for liste, namen in ((zufall.ALLEIN, ["Onkel_Bernd"]), (zufall.ZU_ZWEIT, ["Onkel_Bernd", "Marie"])):
            self.assertEqual(len({e[0] for e in liste}), len(liste))
            for e in liste:
                for text in e[5:7]:
                    s = drehbuch.zerlegen(text.format(o="Alte Bibliothek", a=namen[0], b=namen[-1]), namen)
                    reden = [d for x in s for d in x["dialoge"]]
                    self.assertEqual(len(reden), sum(z.startswith("{") for z in text.split("\n")), e[0])
                    self.assertTrue(all(d["name"] in namen for d in reden))
                    self.assertEqual(len(s), sum(z[0].isdigit() for z in text.split("\n")), e[0])
                    self.assertLessEqual(drehbuch.sprechdauer(reden) if reden else 0, 5.5, e[0])
                    self.assertLessEqual(len(s), 3)

    def test_leser_verliert_keine_handlung(self):
        class KI:
            def json_chat(self, system, text, schema, **k):
                self.teile = list(json.loads(text)["clauses"].values())
                gesehen.extend(self.teile)
                return {i: dict(actions=["Tom nods"], type="action", result="") for i in json.loads(text)["clauses"]}
        for liste, namen in ((zufall.ALLEIN, ["Tom"]), (zufall.ZU_ZWEIT, ["Tom", "Mia"])):
            for e in liste:
                for text in e[5:7]:
                    gesehen = []
                    _, ruhend = kurzregie.planen(KI(), dict(szenen=text.format(o="Alte Bibliothek", a="Tom", b="Mia"), namen=namen))
                    self.assertFalse([t for t in gesehen if "Bibliothek" in t], e[0])   # Der Ort gehört nicht zur Handlung
                    self.assertFalse([t for t in ruhend if t != "Alte Bibliothek" and not re.search(r"steh(?:t|en) da|stands? (?:there|next)", t)], e[0])
                    self.assertTrue(gesehen, e[0])

    def test_mehrzahl_fester_gegenstaende(self):
        import steckbrief
        satz = steckbrief.dinge_satz("", [dict(name="bar stools", aussehen="wooden", lage="along bar", haltung="upright"),
                                          dict(name="tip jar", aussehen="white", lage="on bar", haltung="upright")], True)
        self.assertIn("bar stools = wooden; they stand along bar, upright; they never move;", satz)
        self.assertIn("tip jar = white; it stands on bar, upright; it never moves and exists exactly once", satz)

    def test_wuerfeln(self):
        rng = random.Random(1)
        titel = ""
        for i in range(200):
            z = zufall.wuerfeln(["Tom", "Mia"] if i % 2 else ["Tom"], "", False, titel, rng)
            self.assertNotEqual(z["titel"], titel)   # nie zweimal hintereinander dasselbe
            titel = z["titel"]
            self.assertNotIn("{", z["szenen"])
            self.assertEqual("Mia" in z["szenen"], bool(i % 2))
        z = zufall.wuerfeln(["Tom"], "Neonhalle", True, "", rng)
        self.assertIn("1. Neonhalle, Tom", z["szenen"])
        self.assertIn("Place: Neonhalle", z["briefing"])
        self.assertTrue(set(zufall.wuerfeln([], "", False, "", rng)["namen"]) <= {"Anna", "Tom"})

    def test_ort_passt_zur_handlung(self):
        rng = random.Random(2)
        drinnen = {o[0] for o in zufall.ORTE if o[2]}
        for _ in range(300):
            z = zufall.wuerfeln(["Tom"], "", False, "", rng)
            if "regnen" in z["szenen"]:
                self.assertNotIn(z["szenen"][3:].split(",")[0], drinnen)


if __name__ == "__main__":
    unittest.main()
