"""Lokale Reproduktion von drei zusammengefassten Szenen mit vier Dialogen."""
import json
import unittest
from unittest.mock import Mock, patch

import bewegung
import dynamik
import handlung
import kontinuitaet
from ollama_client import OllamaAntwortFehler
from test_dialogplan import projekt
from test_dynamik import bauen

FILM = """1. Mira hebt die Hände und versucht zu schnippen. Der Versuch scheitert.
Kai: "Was wird das?"
Mira: "Ein Trick!"
2. Kai deutet auf Miras Hände. Mira sieht hin, sucht und tauscht die eigene Hand.
Kai: Schau hin!
3. Mira schnippt. Konfetti fällt. Nia seilt Mira ab.
Mira: Jetzt!"""

AKTIONEN = [
    ("Arme heben","Mira lifts both arms","setup","1.0"),
    ("Schnippen versuchen","Mira tries to snap her fingers","attempt","1.0"),
    ("Schnippen scheitert","Her rigid fingers remain still","failure","1.0"),
    ("Auf Hände zeigen","Kai points at her hands","action","2.0"),
    ("Hinsehen","Mira looks down at her hands","reaction","2.1"),
    ("Suchen","Mira searches her pocket","search","2.1"),
    ("Ersatz finden","Mira finds a spare hand","discovery","2.1"),
    ("Eigene Hand tauschen","Mira swaps her own hand","swap","2.1"),
    ("Schnippen","Mira snaps her fingers","payoff","3.0"),
    ("Konfetti","Confetti falls","effect","3.1"),
    ("Rettung","Nia lowers Mira on a rope","rescue","3.1")]


def zeilen(i,j):
    return [dict(text=t,typ=typ) for t,_,typ,_ in AKTIONEN[i:j]]


def modell(system, nutzer, form, **kw):
    d=json.loads(nutzer)
    if system==bewegung.REGEL:
        return dict(actions=zeilen(0,2)+[dict(text="Sucht und tauscht",typ="action")]+zeilen(8,9))
    if "changes" in form["properties"]:
        return dict(changes=[dict(after=2,replace=False,parts=zeilen(2,5)),
                             dict(after=3,replace=True,parts=zeilen(5,8)),
                             dict(after=4,replace=False,parts=zeilen(9,11))])
    if system==bewegung.ZUORDNUNG:
        result={}
        for key in d["actions"]:
            i=int(key[1:])
            slot=AKTIONEN[i-1][3]
            if i==10:
                assert "3.2" not in form["properties"][key]["properties"]["slot"]["enum"]
                if not d["correction"]:
                    slot="3.2"
            result[key]=dict(slot=slot,zeit="solo",gast=i==11,
                             voraus=[] if i in (1,3) else [f"B{i-1}"])
        return result
    en=next(en for t,en,_,_ in AKTIONEN if t==d["action"])
    if en=="Mira snaps her fingers":
        if not d["repair"]:
            return dict(en="Mira says Jetzt!",blick="Mira looks at Kai")
        assert d["requested"]==["en"]
    return dict(en=en)


class B3(unittest.TestCase):
    @patch("sprache.englisch",return_value=False)
    def test_von_drei_szenen_zur_montage(self,_):
        p=projekt(FILM)
        client=Mock()
        client.json_chat.side_effect=modell
        rows=handlung.vorschlag(client,p)
        self.assertEqual(len(rows),11)
        self.assertEqual(rows[1]["typ"],"Versuch")
        self.assertEqual(rows[2]["voraus"],["B2"])
        self.assertEqual(rows[7]["zeit"],"wechsel")
        self.assertEqual(rows[8]["blick"],"Mira looks at Kai")
        self.assertEqual(rows[9]["nach"],1)
        self.assertTrue(rows[10]["gast"])
        repariert=[]
        for call in client.json_chat.call_args_list:
            self.assertFalse(call.kwargs["denken"])
            if call.args[0]==bewegung.ZUORDNUNG:
                d=json.loads(call.args[1])
                self.assertLessEqual(len(d["actions"]),4)
                if d["correction"]:
                    repariert.append(list(d["actions"]))
        self.assertEqual(repariert,[["B3"],["B10"]])
        p.update(beats=rows,beat_script=FILM,idee_original=FILM)
        handlung.pruefen(p)
        handlung.budget(p)
        self.assertTrue(p["zeitbudget"])
        text=bauen(p,[dict(nr=i) for i in range(1,4)])
        self.assertEqual(text.count("<d>"),4)
        self.assertEqual(text.count("Jetzt!"),1)
        self.assertEqual(sorted([a["en"] for a in rows],key=text.index),[a["en"] for a in rows])
        self.assertLess(text.index("Jetzt!"),text.index("Confetti falls"))
        self.assertLess(text.index("Mira swaps"),text.index("Jetzt!"))
        self.assertNotIn("eye contact",text)
        self.assertNotIn("no other person",text)
        p["prompts"]=[dict(video_prompt=text)]
        from mcp_client import MaestroFehler
        with self.assertRaises(MaestroFehler):
            kontinuitaet.pruefe_freigabe(p)
        kontinuitaet.pruefe_freigabe(p,zeit_ok=handlung.stand(p))

    def test_fehler_bleibt_lokal(self):
        p=projekt(FILM)
        def fehler(system,nutzer,*args,**kw):
            d=json.loads(nutzer)
            if d.get("action")=="Ersatz finden":
                raise OllamaAntwortFehler("length")
            return modell(system,nutzer,*args,**kw)
        client=Mock()
        client.json_chat.side_effect=fehler
        p["beats"]=handlung.vorschlag(client,p)
        self.assertEqual(p["beats"][6]["en"],"")
        self.assertEqual(p["beats"][7]["en"],AKTIONEN[7][1])
        with self.assertRaisesRegex(ValueError,"B7"):
            handlung.pruefen(p,True)

    def test_ungueltige_zuordnung(self):
        c=Mock()
        c.json_chat.return_value=dict(B1=dict(slot="3.2",zeit="solo",voraus=["B1"],gast=False))
        p=projekt(FILM)
        row=next(bewegung.zuordnen(c,zeilen(0,1),handlung.struktur(p)))
        self.assertEqual((row["szene"],row["nach"],row["voraus"]),(0,0,[]))

    def test_rede_in_feld(self):
        for text in ("Mira asks Kai","Mira replies loudly","Ein Trick!",'She smiles “Hi”'):
            self.assertTrue(bewegung.unbrauchbar(text,[],["ein trick"]))

    def test_thinking_fallback(self):
        c=Mock(modell="qwen3:8b")
        c.json_chat.side_effect=[OllamaAntwortFehler("length"),dict(bogen="Test"),
                                 dict(regie=[dict(nr=1),dict(nr=2)]),dict(regie=[dict(nr=3)])]
        self.assertEqual(dynamik.planen(projekt(FILM),c,dict(vram_gb=8),Mock())["bogen"],"Test")
        self.assertFalse(c.json_chat.call_args_list[1].kwargs["denken"])
