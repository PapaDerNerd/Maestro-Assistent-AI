import unittest
from test_handlung import fall
from test_dynamik import bauen
import handlung, dynamik, drehbuch, steckbrief, kontinuitaet
from mcp_client import MaestroFehler


class TestB2(unittest.TestCase):
    def test_leere_regie(self):
        for wert in ("0", "0.", "null", "N/A", "…", "none", "-", "123", "undefined"):
            with self.subTest(wert=wert):
                p=fall()
                p["beats"][0]["en"]=wert
                with self.assertRaises(ValueError):
                    handlung.pruefen(p)
                with self.assertRaises(ValueError):
                    dynamik.lesen(p, {"regie":[dict(nr=1,vor=wert)]}, True)

    def test_bewegung(self):
        p=fall()
        a=p["beats"][0]
        vorher=handlung.schaetzung([a],[])
        a.update(ziel="Both hands reach shoulder height",blick="Mira studies her hands",
                 ende="Her palms face Kai", sekunden=3.5)
        handlung.pruefen(p)
        self.assertGreater(handlung.schaetzung([a],[]),vorher)
        t=bauen(p,[dict(nr=1),dict(nr=2)])
        for k in ("ziel","blick","ende"):
            self.assertLess(t.index(a[k]),t.index("Schau!"))
        self.assertNotIn("eye contact",t)
        self.assertNotIn("look at each other",t)
        self.assertIn("locked-off",t)
        p["prompts"]=[dict(video_prompt=t)]
        kontinuitaet.pruefe_freigabe(p)
        for schlecht in (t.replace(a["blick"],""),t.replace("Schau!", "Nein!"),t+" 0. Final state: empty."):
            p["prompts"][0]["video_prompt"]=schlecht
            with self.assertRaises(MaestroFehler):
                kontinuitaet.pruefe_freigabe(p)

    def test_original(self):
        p=fall()
        p["idee_original"]='Kai: „Schau!“ Mira: „Was?“ Kai: „Da fehlt etwas!“'
        with self.assertRaises(ValueError):
            handlung.pruefen(p)

    def test_alias(self):
        def name(cast):
            return drehbuch.zerlegen('1. Mira winkt.\nMira Stern: "Hallo!"',cast)[0]["dialoge"][0]["name"]
        self.assertEqual(name(["mira"]),"mira")
        self.assertEqual(name(["Mira", "Mira Stern"]), "Mira Stern")

    def test_ausruestung(self):
        b=dict(label="Mira",steckbrief="blue jacket",ausruestung="wooden bat")
        self.assertNotIn("bat",steckbrief.voll(b))
        b["dabei"]="ja"
        self.assertIn("wooden bat",steckbrief.voll(b))

    def test_listausfall(self):
        with self.assertRaises(ValueError):
            handlung.pruefen(dict(beat_required=True,beats=[]))

    def test_gast(self):
        p=fall()
        p["beats"][-1].update(gast=True,en="Nia lifts the curtain")
        t=bauen(p,[dict(nr=1),dict(nr=2)])
        self.assertIn("Nia lifts the curtain", t)
        self.assertNotIn("no other person",t.lower())

    def test_ausgelassene_rede_im_plan(self):
        p=fall()
        p["dialog_plan"]["1"].pop()
        with self.assertRaises(ValueError):
            handlung.pruefen(p)

    def test_nummeriertes_original(self):
        p=fall()
        p["idee_original"]=p["szenen"].replace("Kai: Na das!", "Kai: Was denn?")
        with self.assertRaises(ValueError):
            handlung.pruefen(p)
