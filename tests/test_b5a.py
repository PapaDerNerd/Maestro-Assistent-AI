import unittest
import re
import handlung, kontinuitaet
from test_dialogplan import BECHER, projekt
from test_handlung import aktion
from test_dynamik import bauen

class TestB5a(unittest.TestCase):
    def test_test_i_mit_liste(self):
        p=projekt(BECHER)
        p["briefing"]="Regieentscheidungen\nDino steht vor der Theke."
        rows=[aktion(i,t,0,s) for i,(t,s) in enumerate([
            ("Bernd lifts the red mug with his right hand",1),
            ("Dino puffs up his chest",2),("Dino points at himself",2),
            ("Bernd passes the mug to Dino",3)],1)]
        p.update(beats=rows,beat_script=BECHER)
        handlung.budget(p)
        t=bauen(p,[dict(nr=i) for i in [1,2,3]])
        self.assertEqual(re.findall(r"At [0-9:.]+",t),["At 00:00.000","At 00:03.300","At 00:06.300"])
        for pos in ("stands behind the counter","in front of the counter"):
            self.assertEqual(t.count(pos),2)
        self.assertEqual(t.count("Final state:"),1)
        self.assertIn("Initially the single red mug rests on the counter.",t)
        self.assertIn("who takes it with both tiny arms",t)
        self.assertEqual(t.count("lifts the single"),1)
        self.assertEqual(t.count("hands the single"),1)
        p["prompts"]=[dict(video_prompt=t)]
        kontinuitaet.pruefe_freigabe(p)
        self.assertFalse(kontinuitaet.bericht(p,1,t)["hinweise"])
