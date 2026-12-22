import json
import unittest

import handlung_chat as chat
from test_handlung import fall
from test_dialogplan import BECHER

class TestB5b(unittest.TestCase):
    def test_quelle(self):
        p=dict(szenen=BECHER,idee_original="Original",namen=["Bernd","Dino"],
               requisit_namen={"Glühweinbecher":"red mug"},pfad="privat")
        text=chat.auftrag(p)
        daten=json.loads(text.split("Project data\n")[1])
        self.assertEqual(daten["props"]["Glühweinbecher"],"red mug")
        self.assertEqual(daten["original"],"Original")
        self.assertEqual(daten["script"],BECHER)
        self.assertEqual(daten["cast"],p["namen"])
        self.assertNotIn("privat",text)

    def test_entwurf(self):
        p=fall()
        r=[dict(chat.FELDER,**a) for a in p["beats"]]
        text="Hier ist der Entwurf.\n"+json.dumps(dict(beats=r))[:-1]+",}"
        self.assertEqual(chat.lesen(dict(p,antwort=text)),r)
        for k,v in [("szene",0),("nach",5),("voraus",["B3"]),("en","Kai says hello"),("gast","nein"),("sekunden",-1),("vorgang","xxx")]:
            with self.subTest(k=k),self.assertRaisesRegex(ValueError,"B1"):
                chat.lesen(dict(p,antwort=json.dumps(dict(beats=[dict(r[0],**{k:v})]))))
        with self.assertRaises(ValueError):
            chat.lesen(dict(p,antwort=text[:60]))
