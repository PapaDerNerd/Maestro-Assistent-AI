import os
import sys
import time
import unittest
from unittest.mock import patch

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
import anfang
import cliplaenge
import drehbuch
import handlung
import kontinuitaet
import planer
from mcp_client import MaestroFehler
from tests.test_test_w import film, maestro, skript


def szene(*woerter, name="Suse"):
    return {"text": "Suse steht da.", "dialoge": [{"name": name, "text": " ".join(["Wort"] * n)} for n in woerter]}


class Dialogverteilung(unittest.TestCase):
    def test_codex_beispiel(self):
        s = [szene(2), szene(9), szene(9)]
        plan, warn = drehbuch.verteilen(s, cliplaenge.fenster(2, 124))
        self.assertEqual([11, 9], [sum(drehbuch.woerter(d["text"]) for d in plan[i]) for i in (1, 2)])
        self.assertFalse(warn)

    def test_szenen_passen_zum_dialog(self):
        s, f = [szene(2), szene(9), szene(9)], cliplaenge.fenster(2, 124)
        plan = {str(k): v for k, v in drehbuch.zuordnen(s, f)[1].items()}
        self.assertEqual({"1": [0, 1], "2": [2]}, plan)
        self.assertEqual(("1, 2", "a | b"), planer.szenen_fuer_shot(["a", "b", "c"], 1, 2, plan))
        self.assertEqual(("1", "a"), planer.szenen_fuer_shot(["a", "b", "c"], 1, 2))   # ohne Plan wie bisher

    def test_reihenfolge_und_vollstaendigkeit(self):
        import random
        z = random.Random(4)
        for _ in range(200):
            s = [szene(*[z.randint(1, 20) for _ in range(z.randint(0, 3))]) for _ in range(z.randint(1, 8))]
            f = cliplaenge.fenster(z.randint(1, 9), z.choice([124, 192, 243]))
            plan, szenen = drehbuch.zuordnen(s, f)
            self.assertEqual([id(d) for x in s for d in x["dialoge"]], [id(d) for nr in sorted(plan) for d in plan[nr]])
            self.assertEqual(set(range(len(s))), {k for t in szenen.values() for k in t})
            for nr, ds in plan.items():
                self.assertTrue(all(any(d is e for k in szenen[nr] for e in s[k]["dialoge"]) for d in ds))


class Filmlaenge(unittest.TestCase):
    def test_hoechstens_300(self):
        s = [szene(20) for _ in range(30)]
        for f in (cliplaenge.lange, cliplaenge.berechnen):
            t = time.time()
            wahl = f({"art": "kurzfilm"}, s, 345, 300)
            self.assertLess(time.time() - t, 20)
            if wahl:
                self.assertLessEqual(wahl[0] * wahl[1] / 24, 300)

    def test_sprecherwechsel_zaehlt(self):
        p, s = film(skript(2, 0), 13, True)
        liste = cliplaenge.fenster(1, 311)
        grenze = 2 * drehbuch.sprechdauer(s[0]["dialoge"]) + 2 * handlung.reserve(p["beats"][0])
        with patch.object(planer, "_clip_dauer", return_value=max(grenze + .1, 2 * drehbuch.sprechdauer(s[0]["dialoge"]) / .85 + .01)):
            with patch.object(handlung, "wechselzeit", return_value=99):
                self.assertFalse(cliplaenge.passt(p, s, liste))


class UeberMaestrosGrenze(unittest.TestCase):
    def setUp(self):
        self.p, s = film(skript(), 92, False)
        kontext, liste = maestro(92)
        self.assertTrue(cliplaenge.anpassen(self.p, kontext, liste, s, 12, 64, lambda t: None))
        self.s = s

    def test_braucht_eigenes_ok(self):
        self.assertEqual(5.2, self.p["clip_ueber_grenze"]["grenze"])
        with self.assertRaisesRegex(MaestroFehler, "Maestro"):
            kontinuitaet.pruefe_freigabe(self.p)
        self.p["prompts"] = []
        kontinuitaet.pruefe_freigabe(self.p, zeit_ok=handlung.stand(self.p))

    def test_maestro_lehnt_laenge_still_ab(self):
        log = []
        cliplaenge.nachpruefen(self.p, self.s, maestro(92)[1], log.append)
        self.assertNotIn("clip_ueber_grenze", self.p)
        self.assertTrue(log)


class AnfangMitGesang(unittest.TestCase):
    B = {"art": "schnitt", "bis": 2.8, "schnitt_danach": 7.0}

    def test_keine_zeitlupe(self):
        self.assertIn("minterpolate", anfang.filter_text(self.B))
        self.assertEqual("", anfang.filter_text({**self.B, "rede": True}))
        self.assertIn("tpad", anfang.filter_text({**self.B, "art": "studio", "rede": True}))
        self.assertIn("Lippen", anfang.art_text({**self.B, "rede": True}))

    def test_rede_erkannt(self):
        self.assertTrue(anfang.mit_rede("[Shot 1] Sven sings 'The shields are put away' loudly. [Shot 2] At 00:05.900, x."))
        self.assertTrue(anfang.mit_rede("[Shot 1] Tom says, <d>[German] Hallo.</d>"))
        self.assertFalse(anfang.mit_rede("[Shot 1] Sven waits, lips closed. [Shot 2] He sings 'The shields are put away'."))


if __name__ == "__main__":
    unittest.main()
