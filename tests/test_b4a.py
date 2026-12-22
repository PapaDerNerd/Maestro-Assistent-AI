"""Abnahme ohne Render. Die Liste ist von Hand bestätigt, Modellantworten simuliert."""
import unittest
from copy import deepcopy

import dialogplan, handlung, kontinuitaet, planer, steckbrief
from mcp_client import MaestroFehler
from test_dialogplan import BECHER, projekt, antwort, formular
from test_handlung import aktion
from test_dynamik import bauen


def montage(script,rows,anzahl):
    p=projekt(script)
    p.update(beats=rows,beat_script=script,fenster=[dict(index=i+1,duration_frames=240) for i in range(anzahl)])
    s=handlung.struktur(p)
    p["dialog_plan"]={str(i):d for i,d in handlung.verteilen(p,s,p["fenster"]).items()}
    handlung.pruefen(p)
    handlung.budget(p)
    dialogplan.entwurf(p,dict(antwort(p),regie=[dict(nr=i+1) for i in range(len(s))]))
    p.update(dialogplan.pruefen(p,formular(p)))
    p["prompts"]=[planer.kurzfilm_nachbearbeiten({},p,f) for f in p["fenster"]]
    steckbrief.uebergaben_alle(p["prompts"],p)
    return p


class Abnahme(unittest.TestCase):
    def test_tausch(self):
        script="""1. Harley versucht die Geste. Die starren Hände scheitern.
Batman: Was wird das?
Harley: Ich zeige dir meinen Mittelfinger, Ratman!
2. Batman deutet auf ihre Hände. Harley sucht und tauscht die eigene Hand.
Batman: Hast du deine Hände angeschaut?
3. Harley zeigt die Geste.
Harley: So Fatman, nimm das!
4. Konfetti fällt. Joker rettet Harley."""
        rows=[aktion(i,*r) for i,r in enumerate([
            ("Harley lifts both arms",0,1),("Harley attempts the gesture",0,1),
            ("The rigid claws stay shut",0,1),("Batman points at her hands",0,2),
            ("Harley checks her hands",1,2),("Harley searches her pockets",1,2),
            ("Harley finds a replacement hand",1,2),("Harley swaps her own hand",1,2),
            ("Harley shows the gesture",0,3),("Confetti falls",0,4),
            ("Joker lifts Harley on a rope",0,4)],1)]
        state="Harley wears the replacement hand"
        rows[7].update(figur="Harley",merkmal="hand",zustand=state)
        rows[-1]["gast"]=True
        p=montage(script,rows,5)
        clips=[c["video_prompt"] for c in p["prompts"]]
        self.assertNotIn(state,"".join(clips[:2]))
        self.assertIn(state,clips[2].split("Final state:")[-1])
        for t in clips[3:]:
            self.assertIn(state,t.split("Final state:")[0])
        kontinuitaet.pruefe_freigabe(p)
        p["prompts"][3]["video_prompt"]=clips[3].replace(state,"",1)
        with self.assertRaises(MaestroFehler):
            kontinuitaet.pruefe_freigabe(p)

    def test_becher(self):
        p=projekt(BECHER)
        p["briefing"]="Regieentscheidungen\nDino steht vor der Theke."
        rows=[aktion(i,t,0,s) for i,(t,s) in enumerate([
            ("Bernd lifts the red mug with his right hand",1),("Dino puffs up",2),
            ("Dino points at himself",2),("Bernd passes the mug to Dino",3)],1)]
        p.update(beats=rows,beat_script=BECHER)
        handlung.budget(p)
        t=bauen(p,[dict(nr=i) for i in range(1,4)])
        self.assertEqual(t.count("lifts"),1)
        self.assertEqual(t.count("hands the single red mug"),1)
        self.assertNotIn("passes",t)
        self.assertEqual(t.count("points at"),1)
        p["prompts"]=[dict(video_prompt=t)]
        kontinuitaet.pruefe_freigabe(p)
        falsch=t.replace("Final state:", "Dino drops the mug. Final state:",1)
        self.assertTrue(any(w["stufe"]=="rot" for w in kontinuitaet.bericht(p,1,falsch)["hinweise"]))
        rows.append(aktion(5,"Dino drops the mug",1,3))
        with self.assertRaisesRegex(MaestroFehler,"B5"):
            kontinuitaet.pruefe_freigabe(p)
        rows[-1]["zu"]="on the floor"
        self.assertIn("rests on the floor",bauen(p,[dict(nr=i) for i in range(1,4)]))

    def test_zeit(self):
        rows=[aktion(1,"Mira waves")]
        self.assertTrue(handlung.zeit(rows,[],1.5)[0])
        self.assertFalse(handlung.zeit(rows,[],1.5)[1])
        self.assertTrue(handlung.zeit(rows,[],1)[1])
        rows[0]["sekunden"]=16
        p=montage("1. Mira winkt.\nMira: Hallo!",rows,1)
        ok=handlung.stand(p)
        kontinuitaet.pruefe_freigabe(p,zeit_ok=ok)
        for key in ["beats","dauer","prompts"]:
            q=deepcopy(p)
            if key=="dauer":
                q[key]=25
            elif key=="beats":
                q[key][0]["text"]="Winken"
            else:
                q[key][0]["video_prompt"]+=" "
            with self.assertRaises(MaestroFehler):
                kontinuitaet.pruefe_freigabe(q,zeit_ok=ok)
        p["fenster"][0]["duration_frames"]=1
        with self.assertRaises(MaestroFehler):
            kontinuitaet.pruefe_freigabe(p,zeit_ok=handlung.stand(p))

    def test_abwesend(self):
        rows=[dict(aktion(1,"Mira exits"),figur="Mira",abwesend=True),aktion(2,"Kai waves",0,2)]
        p=montage("1. Mira geht.\nMira: Tschüss!\n2. Kai winkt.\nKai: Bis bald!",rows,2)
        text=p["prompts"][1]["video_prompt"]
        self.assertNotIn("Mira",text)
        self.assertNotIn("absent",text.lower())
        kontinuitaet.pruefe_freigabe(p)
