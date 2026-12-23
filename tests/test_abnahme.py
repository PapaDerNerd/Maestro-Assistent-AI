"""Integration ohne persönliche Medien, echtes Modell oder Renderfreigabe."""
import json
from pathlib import Path
import tempfile
import unittest
from unittest.mock import patch, Mock

import drehbuch
import planer
import planung
import pruefung
import steckbrief


class Stimme(unittest.TestCase):
    def test_kopie_und_neuplanung(self):
        with tempfile.TemporaryDirectory() as tmp, patch.object(planer,"PROJEKTE",Path(tmp)), \
                patch.object(planung,"AKTUELL",{}),patch.object(planung,"melden"), \
                patch.object(planung,"mcp") as mcp,patch.object(planer,"hochladen",return_value="asset"):
            wav=Path(tmp)/"Bernd.wav"
            wav.write_bytes(b"mock")
            bild=dict(label="Bernd",rolle="character",pfad="bernd.png",stimme=str(wav))
            form=dict(name="Alt",besetzung={"bernd.png":bild})
            basis=json.dumps(form)
            f=dict(index=1,start_seconds=0,end_seconds=10)
            planung.AKTUELL.update(name="Alt",art="kurzfilm",briefing="",formularstand=basis,
                bilder=[bild],fenster=[f],dialog_plan={"1":[dict(name="Bernd",text="Hallo!")]})
            planung.variante(dict(name="Kopie",daten=form,basis=basis),True)
            gespeichert=planer.eingaben_laden("Kopie")
            p=planer.projekt_laden("Kopie")
            self.assertEqual(p["bilder"][0]["stimme"],str(wav))
            self.assertEqual(gespeichert["besetzung"]["bernd.png"]["stimme"],str(wav))
            p["bilder"]=list(gespeichert["besetzung"].values())
            mcp.return_value.aufruf.return_value=dict(context_id="ctx")
            planung.kontext_holen(p)
            refs=mcp.return_value.aufruf.call_args.args[1]["body"]["references"]
            self.assertEqual(refs[-1]["audio_intent"],"voice")
            self.assertEqual(refs[-1]["character_name"],"Bernd")
            c=planer.kurzfilm_nachbearbeiten({},p,f)
            self.assertIn("Bernd (S1) says in the voice referenced from <Audio 1>",c["video_prompt"])
            wav.unlink()
            planung.kontext_holen(p)
            self.assertEqual(p["stimmen_audio"],{})
            self.assertNotIn("<Audio 1>",planer.kurzfilm_nachbearbeiten({},p,f)["video_prompt"])

    def test_warnungen(self):
        p=dict(art="kurzfilm",bilder=[dict(label="A",stimme="a.wav")],
               dialog_plan={"1":[dict(name="A"),dict(name="B"),dict(name="A")]},
               prompts=[dict(video_prompt="A (S1) says in the voice referenced from <Audio 1>, <d>Hi</d> B (S2) says, <d>Hello</d> A (S1) says in the voice referenced from <Audio 2>, <d>Bye</d>")])
        self.assertEqual([x["status"] for x in drehbuch.stimmstatus(p)],["file","auto"])
        p["bilder"]=[]
        self.assertEqual([x["status"] for x in drehbuch.stimmstatus(p)],["tag","auto"])
        p["stimmen_audio"]={"a":1}
        self.assertEqual([x["status"] for x in drehbuch.stimmstatus(p)],["ok","auto","tag"])


class Abnahme(unittest.TestCase):
    def test_a_zeit_und_ort(self):
        from test_dialogplan import BECHER,projekt,antwort,formular
        import dialogplan, kontinuitaet
        for dauer in (10,10.125):
            for ende in ("",", sein stolzes Grinsen friert ein"):
                p=projekt(BECHER.replace("beiden Ärmchen.","beiden Ärmchen"+ende+"."))
                p["fenster"][0]["end_seconds"]=dauer
                p["briefing"]="Regieentscheidungen\nDino steht vor der Theke."
                p["bilder"].append(dict(rolle="scene",label="Weihnachtsmarkt",steckbrief="A Christmas market with a wooden mulled wine stall with a wooden counter."))
                p["stimmen_audio"]={"bernd":1}
                dialogplan.entwurf(p,antwort(p))
                p.update(dialogplan.pruefen(p,formular(p)))
                p["ortsbezug"]="inside the "+p["ortsbezug"]
                clip=planer.kurzfilm_nachbearbeiten({},p,p["fenster"][0])
                t=pruefung.korrigieren(clip["video_prompt"],["person","nebenfigur","paar","saetze"],None,planer.namen(p),dauer=999)["prompt"]
                t=steckbrief.alles_einfuegen(t,dict(p,stil=dict(look="animation3d")))
                self.assertIn("stylized 3D animated film",t)
                self.assertEqual(t.count("behind its wooden counter"),1)
                for i,zeit in enumerate(["00:00.000","00:03.300","00:06.300"],1):
                    self.assertIn(f"[Shot 1] At {zeit}," if i==1 else f"At {zeit}, without a cut,",t)
                self.assertEqual(t.count("<Audio 1>"),2)
                self.assertEqual(t.count("stays fixed between Bernd and Dino"),1)
                self.assertIn("inside the wooden mulled wine stall, behind its wooden counter",t)
                self.assertIn("rests on the wooden counter",t)
                self.assertFalse([w for w in kontinuitaet.bericht(p,1,t)["hinweise"] if w["stufe"]=="rot"])
                p["prompts"]=[clip]
                self.assertEqual([x["name"] for x in drehbuch.stimmstatus(p) if x["status"]!="ok"],["Dino"])

    def test_b_kiosk(self):
        from test_dialogplan import BECHER,projekt,antwort,formular
        import dialogplan, kontinuitaet
        s=BECHER.replace("den einzigen roten Glühweinbecher","das einzige Lebkuchenherz").replace(
            "Einen Glühwein","Ein Lebkuchenherz").replace("den Becher","das Lebkuchenherz").replace("nimmt ihn","nimmt es")
        p=projekt(s)
        p["briefing"]="Regieentscheidungen\nDino steht vor der Theke."
        p["bilder"].append(dict(rolle="scene",label="Park",steckbrief="A park with a wooden kiosk with a wooden counter."))
        p["stimmen_audio"]={"bernd":1}
        dialogplan.entwurf(p,antwort(p))
        p.update(dialogplan.pruefen(p,dict(formular(p),ortsbezug="inside the wooden kiosk")))
        t=planer.kurzfilm_nachbearbeiten({},p,p["fenster"][0])["video_prompt"]
        t=pruefung.doppelte_weg(t,t)[0]
        t=steckbrief.alles_einfuegen(t,dict(p,stil=dict(look="animation3d")))
        self.assertIn("stylized 3D animated film",t)
        self.assertEqual(t.count("inside the wooden kiosk, behind its wooden counter"),1)
        self.assertEqual(t.count("stays fixed between Bernd and Dino"),1)
        self.assertEqual(t.count("<Audio 1>"),2)
        self.assertIn("the single gingerbread heart",t)
        self.assertEqual(t.count("hides the lower body of Bernd inside while Dino remains outside"),1)
        self.assertIn("In silence, Bernd hands the single gingerbread heart",planer.takttexte(t)[2])
        self.assertEqual(t.count("<d>"),3)
        self.assertFalse([w for w in kontinuitaet.bericht(p,1,t)["hinweise"] if w["stufe"]=="rot"])

        self.assertIn("the same medium two-shot",t)
        self.assertNotIn("serving window",t)
        p["bilder"][-1]["steckbrief"]="A wooden kiosk with solid side walls and a single serving window above a wooden counter."
        t=planer.kurzfilm_nachbearbeiten({},p,p["fenster"][0])["video_prompt"]
        t=pruefung.doppelte_weg(t,t)[0]
        self.assertEqual(t.count("Static locked-off camera"),1)
        self.assertEqual(t.count("without a cut,"),2)
        self.assertIn("through the window to Dino",t)
        self.assertIn("before anyone speaks",t)
        self.assertEqual(t.count("Bernd is visible only through the serving window above the wooden counter, facing Dino outside"),1)
        self.assertEqual(t.count("<d>"),3)
        self.assertEqual(t.count("<Audio 1>"),2)
        self.assertFalse([w for w in kontinuitaet.bericht(p,1,t)["hinweise"] if w["stufe"]=="rot"])

    def test_fenster_nicht_erfinden(self):
        import dialogplan
        for profil in ("A hut without a serving window.","A hut with a closed service window.","A stand with a sales window that remains shut.","An open booth."):
            p=dict(ortsbezug="inside the hut",bilder=[dict(rolle="scene",label="Ort",steckbrief=profil)])
            _,r=dialogplan.verankern(p,dict(Lia="stands behind the counter",Kai="is in front of the counter"))
            self.assertNotIn("visible only through"," ".join(r))

    def test_b_aussenansicht(self):
        import dialogplan
        p=dict(bilder=[dict(rolle="scene",label="Ort",steckbrief="A wooden winter market stall with snow-covered roof, decorated with garlands and lights; It has a counter, shelves with jars, and hanging lanterns.")])
        self.assertEqual(dialogplan.ortsbezug(p,"counter"),("","counter"))
        p["ortsbezug"]="inside the wooden winter market stall"
        _,regeln=dialogplan.verankern(p,dict(Lia="stands behind the counter",Kai="is in front of the counter"))
        self.assertIn("hides the lower body of Lia inside while Kai remains outside",regeln[0])
        _,glas=dialogplan.verankern(p,dict(Lia="stands behind the glass wall",Kai="is in front of the glass wall"))
        self.assertNotIn("hides"," ".join(glas))

    def test_a_ortsbild_ohne_theke(self):
        from test_dialogplan import BECHER,projekt,antwort,formular
        import dialogplan
        p=projekt(BECHER)
        p["briefing"]="Regieentscheidungen\nDino steht vor der Theke."
        p["bilder"].append(dict(rolle="scene",label="Figur 3",steckbrief=(
            "A snow-covered Christmas market square at night, featuring a wooden mulled wine stall, "
            "a lit carousel, and half-timbered buildings with glowing windows.")))
        p["stimmen_audio"]={"bernd":1}
        a=antwort(p)
        a["requisiten"][0]["en"]="red wine glass"
        dialogplan.entwurf(p,a)
        # Die Theke gehört automatisch zur Bude, nicht zum Marktplatz.
        self.assertEqual(p["ortsbezug"],"inside the mulled wine stall")
        k=formular(p)
        with self.assertRaisesRegex(ValueError,"Barriere|barrier"):
            dialogplan.pruefen(p,dict(k,ortsbezug=""))
        k.update(ortsbezug="inside the wooden mulled wine stall",motive=["Glühweinbecher = a single red mug"])
        p.update(dialogplan.pruefen(p,k))
        t=planer.kurzfilm_nachbearbeiten({},p,p["fenster"][0])["video_prompt"]
        t=pruefung.doppelte_weg(t)[0]
        self.assertEqual(t.count("built into the front of the wooden mulled wine stall"),1)
        self.assertNotIn("wine glass",t)
        self.assertIn("lifts the single red mug in silence.",t)
        self.assertIn("waits silently.",t)
        self.assertEqual(t.count("<d>"),3)
        self.assertEqual(t.count("<Audio 1>"),2)
        self.assertIn("00:03.300",t)
        self.assertIn("00:06.300",t)

    def test_andere_barriere(self):
        import dialogplan
        p=dict(bilder=[dict(label="Gallery",rolle="scene",steckbrief="A modern gallery with a glass partition.")])
        wo,regeln=dialogplan.verankern(p,dict(Lia="stands behind the partition",Kai="sits in front of the partition"))
        self.assertEqual(wo["Lia"],"stands behind the glass partition of the modern gallery")
        self.assertIn("between Lia and Kai",regeln[0])
        self.assertFalse(dialogplan.verankern(p,dict(Lia="stands behind the partition",Kai="sits on the sofa"))[1])
