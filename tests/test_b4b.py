import unittest
from unittest.mock import Mock
import bewegung,handlung,kontinuitaet
from test_b4a import montage
from test_handlung import aktion,fall
from test_b3 import FILM,modell,projekt
from test_dynamik import bauen

class TestB4b(unittest.TestCase):
    def test_stumm(self):
        rows=[aktion(i,"Mira "+verb) for i,verb in enumerate(("waves","jumps","spins","bows"),1)]
        p=montage("1. Mira winkt, springt, dreht sich und verbeugt sich.",rows,2)
        self.assertEqual([x["clip"] for x in p["beat_plan"]],[1,1,2,2])
        for i,a in enumerate(rows):
            self.assertIn(a["en"],p["prompts"][i//2]["video_prompt"])
            self.assertNotIn(a["en"],p["prompts"][1-i//2]["video_prompt"])
        kontinuitaet.pruefe_freigabe(p)

    def test_blick(self):
        p=fall()
        p["beats"][0]["blick"]="Mira looks at her hands"
        t=bauen(p,[dict(nr=1),dict(nr=2)])
        self.assertEqual(t.count("face each other"),2)
        self.assertNotIn("face each other",t.split("</d>")[0])

    def test_filter(self):
        for s in ["A camera drops from her bag","Batman asks for silence with a raised hand"]:
            self.assertFalse(bewegung.unbrauchbar(s,[],[]))
        for s in ["The camera pans left","Batman asks for silence with a raised hand: Hello","Mira asks Kai"]:
            self.assertTrue(bewegung.unbrauchbar(s,[],[]))

    def test_stand(self):
        updates=[]
        handlung.vorschlag(Mock(json_chat=modell),projekt(FILM),lambda i,n:updates.append((i,n)))
        self.assertEqual(updates,[(i,11) for i in range(1,12)])
