"""Test B: echte Montage und Prüfung, simulierte Modellantworten."""
import unittest
from unittest.mock import Mock
import handlung, kontinuitaet, planer, dialogplan
from test_dialogplan import projekt, antwort, formular
from test_dynamik import bauen

SZENE="""1. Mira und Kai stehen still.
Kai: Schau!
Mira: Was?
Kai: Na das!
2. Der Vorhang fällt."""
def aktion(i,en,zeile=0,szene=1):
    return dict(id=f"B{i}",en=en,text=f"Aktion {i}",szene=szene,nach=zeile,typ="Aktion",
                zeit="solo",pflicht=True,voraus=[f"B{i-1}"] if i>1 else [])

def fall():
    p=projekt(SZENE)
    p.update(beat_script=SZENE,beats=[aktion(1,"Mira lifts both arms"),aktion(2,"Kai blinks",1),
        aktion(3,"Mira turns around",2),aktion(4,"Kai jumps",3),aktion(5,"The curtain falls",0,2)])
    handlung.pruefen(p)
    handlung.budget(p)
    return p

class Handlung(unittest.TestCase):
    def test_takte(self):
        p=fall()
        t=bauen(p,[dict(nr=1,kamera="slow zoom"),dict(nr=2)])
        wort=["lifts both arms","Schau!","Kai blinks","Was?","Mira turns around","Na das!","Kai jumps","The curtain falls"]
        self.assertEqual(sorted(wort,key=t.index),wort)
        self.assertNotIn("B1",t)
        self.assertIn("locked-off",t)
        def rot(text):
            return [w for w in kontinuitaet.bericht(p,1,text)["hinweise"] if w["stufe"]=="rot"]
        self.assertFalse(rot(t))
        self.assertIn("B3",str(rot(t.replace("Mira turns around",""))))
        self.assertTrue(rot(t.replace("Kai blinks","Mira turns around").replace("Mira turns around.","Kai blinks.",1).replace("Mira turns around.","")))
        self.assertTrue(rot(t.replace("Kai jumps. The curtain falls","The curtain falls. Kai jumps")))

    def test_doppelt_fehlt_zyklus_optional(self):
        for k,v in [("id","B2"),("voraus",["B9"]),("voraus",["B3"]),("pflicht",False),("nach",4),("en",""),("szene",0)]:
            p=fall()
            p["beats"][0][k]=v
            with self.assertRaises(ValueError):
                handlung.pruefen(p)
        p=fall()
        p["szenen"]+="!"
        with self.assertRaises(ValueError):
            handlung.pruefen(p)

    def test_zwei_clips(self):
        p=fall()
        d=p["dialog_plan"]["1"]
        p.update(dialog_plan={"1":d[:2],"2":d[2:]},fenster=[dict(index=i,duration_frames=240) for i in [1,2]])
        handlung.budget(p)
        self.assertEqual([x["clip"] for x in p["beat_plan"]],[1,1,1,2,2])
        dialogplan.entwurf(p,antwort(p))
        p.update(dialogplan.pruefen(p,formular(p)))
        a,b=[planer.kurzfilm_nachbearbeiten({},p,f)["video_prompt"] for f in p["fenster"]]
        self.assertIn("Mira turns around",a)
        self.assertNotIn("Mira turns around",b)
        self.assertIn("Kai jumps",b)

    def test_zeit(self):
        p=fall()
        self.assertFalse(handlung.zeit([dict(a,zeit="parallel") for a in p["beats"]],[],5)[0])
        info,rot=handlung.zeit(p["beats"],[],5)
        self.assertFalse(rot)
        self.assertIn("B2",info)
        self.assertTrue(handlung.zeit([],p["dialog_plan"]["1"],1)[1])

    def test_original(self):
        p=fall()
        p["idee_original"]="x"*1600+" Ende"
        m=Mock()
        m.json_chat.return_value=dict(actions=[dict(text="Versuch",typ="Versuch",en="Mira tries",voraus="",szene=0,nach=0,zeit="solo")])
        p["beats"]=handlung.vorschlag(m,p)
        self.assertIn("x Ende",m.json_chat.call_args_list[0].args[1])
        with self.assertRaises(ValueError):
            handlung.pruefen(p)

    def test_aufteilung_mit_aufloesung(self):
        p=fall()
        p["fenster"]=[dict(index=i,duration_frames=144) for i in [1,2]]
        verteilung=handlung.verteilen(p,handlung.struktur(p),p["fenster"])
        p["dialog_plan"]={str(i):ds for i,ds in verteilung.items()}
        handlung.budget(p)
        self.assertEqual(len(p["beat_plan"]),5)
        self.assertEqual(p["beat_plan"][-1]["clip"],2)
        self.assertEqual([x["text"] for ds in verteilung.values() for x in ds],["Schau!","Was?","Na das!"])

    def test_freigabe(self):
        from mcp_client import MaestroFehler
        p=fall()
        t=bauen(p,[dict(nr=1),dict(nr=2)])
        p["prompts"]=[dict(video_prompt=t)]
        kontinuitaet.pruefe_freigabe(p)
        p["prompts"][0]["video_prompt"]=t.replace("The curtain falls","")
        with self.assertRaises(MaestroFehler):
            kontinuitaet.pruefe_freigabe(p)
        p["prompts"][0]["video_prompt"]=t
        p["fenster"][0]["end_seconds"]=1
        with self.assertRaises(MaestroFehler):
            kontinuitaet.pruefe_freigabe(p)

    def test_freiwillig(self):
        p=fall()
        p["beats"][-1]["pflicht"]=False
        t=bauen(p,[dict(nr=1),dict(nr=2)])
        w=kontinuitaet.bericht(p,1,t.replace("The curtain falls",""))["hinweise"]
        self.assertEqual([x["stufe"] for x in w if "B5" in x["text"]],["gelb"])
