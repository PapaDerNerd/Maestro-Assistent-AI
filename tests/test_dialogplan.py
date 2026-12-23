"""Echte Prompt-Erzeugung, simulierte Planerantworten. Keine GPU oder Cloud nötig."""
import json
from pathlib import Path
import unittest
from unittest.mock import patch, Mock

import dialogplan
import drehbuch
import kontinuitaet
import planer
import planung
import requisiten

BAR=Path(__file__).with_name("tom_drehbuch.txt").read_text(encoding="utf-8")
MARKT="""1. Bernd steht hinter der Theke am Glühweinstand und hebt das Lebkuchenherz. Dino steht vor der Theke.
Bernd: Für dich!
2. Dino nimmt das Lebkuchenherz.
Dino: Danke!"""
BECHER="""1. Bernd steht hinter der Theke, hebt den einzigen roten Glühweinbecher und lächelt Dino an.
Bernd: Einen Glühwein, kleiner Dino?
2. Dino plustert sich auf und zeigt auf sich.
Dino: Klein? Ich bin ein T-Rex!
3. Bernd reicht ihm den Becher über die Theke. Dino nimmt ihn mit beiden Ärmchen.
Bernd: Dann zahlst du auch wie ein Großer!"""
SOFA="""1. Lisa sitzt auf dem Sofa und hält das Buch. Jan steht neben dem Sofa.
Lisa: Hier!
2. Jan nimmt das Buch.
Jan: Danke!"""


def projekt(s,format_="9:16"):
    ds=[d for sz in drehbuch.zerlegen(s) for d in sz["dialoge"]]
    return dict(name="Test",art="kurzfilm",szenen=s,format=format_,hybrid=True,briefing="",
                bilder=[dict(label=n,rolle="character") for n in dict.fromkeys(d["name"] for d in ds)],
                fenster=[dict(index=1,start_seconds=0,end_seconds=10)],_kontext={"context_id":"ctx"},
                dialog_plan={"1":ds})


def antwort(p):
    z=json.loads(dialogplan.auftrag(p).split("\n",1)[1])["response"]
    for x in z["requisiten"]:
        x["en"]={"Zuckerstange":"red-and-white striped candy cane","Glühweinbecher":"red mug",
                 "Lebkuchenherz":"gingerbread heart"}.get(x["de"],"")
    for x in z["positionen"]:
        x["en"]={"Bar":"bar","Glühweinstand":"mulled wine stall"}.get(x["anker"],"")
    return z


def formular(p):
    return dict(p["konzept"],positionen=[x["wert"] for x in p["positionsliste"]])


class HybridTest(unittest.TestCase):
    def test_vier_drehbuecher_in_beiden_formaten(self):
        for s,ort,ding,hier,dort in [
                (BAR,"Bar","red-and-white striped candy cane","Tom is at the bar","Mallemaus is at the bar"),
                (BECHER,"Weihnachtsmarkt","red mug","Bernd stands behind the counter","Dino stands in front of the counter"),
                (MARKT,"Weihnachtsmarkt draußen","gingerbread heart","Bernd stands behind the counter","Dino stands in front of the counter"),
                (SOFA,"Wohnzimmer","book","Lisa is already seated on the sofa","Jan stands beside the sofa")]:
            for fmt in ("9:16","16:9"):
                with self.subTest(ding=ding,format=fmt):
                    p=projekt(s,fmt)
                    p["bilder"].append(dict(rolle="scene",label=ort))
                    if s==BECHER:
                        p["briefing"]="Regieentscheidungen\nDino steht vor der Theke."
                    z=antwort(p)
                    self.assertNotIn("shots",z)
                    dialogplan.entwurf(p,z)
                    p.update(dialogplan.pruefen(p,formular(p)))
                    self.assertEqual(list(p["requisit_namen"].values()),[ding])
                    self.assertFalse(antwort(p)["requisiten"])
                    t=planer.kurzfilm_nachbearbeiten({"shots":[{"beschreibung":"Lisa dances."}],
                        "aktionen":[{"nr":1,"aktion":"Tom jumps."}]},p,p["fenster"][0])["video_prompt"]
                    self.assertNotRegex(t,r"leans|dances|jumps")
                    self.assertEqual("Stagger the characters" in t,fmt=="9:16")
                    if s==SOFA:
                        self.assertNotIn("counter",t)
                    if s==MARKT:
                        self.assertIn("Soft outdoor breeze",t)
                    ds=p["dialog_plan"]["1"]
                    self.assertEqual(t.count("Final state:"),1 if s in (BECHER,MARKT) else len(ds))
                    self.assertEqual(t.count("moves "),len(ds))
                    self.assertEqual(len(planer.takttexte(t)),len(ds))
                    for sh,d in zip(planer.takttexte(t),ds):
                        self.assertIn(d["text"],sh)
                        self.assertIn("Only "+d["name"],sh)
                    for wert in (hier,dort):
                        self.assertIn(wert,planer.takttexte(t)[0])
                        if s != BAR:
                            self.assertEqual(t.count(wert),1)
                    self.assertIn("the single "+ding,t.rsplit("Final state:",1)[1])
                    self.assertIn(ds[0]["name"]+" hands the single "+ding+" to "+ds[1]["name"],t)
                    self.assertFalse(kontinuitaet.bericht(p,1,t)["hinweise"])

    def test_rueckfrage_und_ungueltige_position(self):
        p=projekt(BECHER)
        q=dialogplan.fragen(p)
        self.assertEqual(len(q),1)
        self.assertIn("Dino",q[0]["frage"])
        self.assertTrue(q[0]["optionen"])
        z=antwort(p)
        for x in z["positionen"]:
            x["en"]="counter and then runs away"
        dialogplan.entwurf(p,z)
        # B6: Vorschlag gegenüber der Figur hinter der Theke. Leer bleibt ungültig.
        self.assertEqual((p["positionsliste"][1]["wert"],p["positionsliste"][1]["vorschlag"]),("in front of the counter",True))
        k=formular(p)
        k["positionen"][1]=""
        with self.assertRaises(ValueError):
            dialogplan.pruefen(p,k)
        p["briefing"]="Regieentscheidungen\n"+q[0]["optionen"][0]
        self.assertEqual(dialogplan.fragen(p),[])
        dialogplan.entwurf(p,antwort(p))
        k=formular(p)
        k["positionen"][1]="at the counter. Tom dances"
        with self.assertRaises(ValueError):
            dialogplan.pruefen(p,k)

    def test_neuer_anker(self):
        p=projekt(MARKT.replace("hinter der Theke am","am"))
        dialogplan.entwurf(p,antwort(p))
        self.assertEqual(p["positionsliste"][0]["wert"],"at the mulled wine stall")
        self.assertEqual(p["positionsliste"][1]["wert"],"in front of the counter")

    def test_planer_bis_zur_pruefung(self):
        for ziel in ("ollama","claude","gemini","chatgpt"):
            p=projekt(MARKT)
            client=Mock()
            client.modell="qwen3:8b"
            client.json_chat.side_effect=[antwort(p),dict(bogen="Übergabe"),dict(regie=[dict(nr=1),dict(nr=2)])]
            with patch.object(planung.schutz,"ollama_pruefen"),patch.object(planung,"AKTUELL",p),patch.object(planung,"ollama",return_value=client), \
                 patch.object(planer,"projekt_speichern"),patch.object(planung,"_vorbereiten_sicher") as prepare:
                if ziel=="ollama":
                    planung.konzept_entwerfen(p)
                else:
                    planung.kopierauftraege(p,ziel)
                    planung.claude_uebernehmen(json.dumps(antwort(p)),ziel)
                self.assertEqual(p["status"],"konzept_wartet")
                prepare.assert_not_called()
                planung.prompts_schreiben(formular(p))
                prepare.assert_called_once()
                self.assertEqual(client.json_chat.call_count,3 if ziel=="ollama" else 0)
                p["prepared_id"]="old"
                p["prompts"][0]["video_prompt"]+=" User edit. <d>gingerbread heart</d>"
                planung.erneut_pruefen([],dict(projekt="Test",de="Lebkuchenherz",alt="gingerbread heart",neu="iced gingerbread heart"))
                t=p["prompts"][0]["video_prompt"]
                self.assertIn("the single iced gingerbread heart",t)
                self.assertTrue(t.endswith("User edit. <d>gingerbread heart</d>"))
                self.assertIsNone(p["prepared_id"])
                self.assertEqual(client.json_chat.call_count,3 if ziel=="ollama" else 0)

    def test_loeschen_und_doppelte_namen_sperren(self):
        p=projekt(MARKT)
        z=antwort(p)
        z["requisiten"].append(dict(de="Vase",en="white vase"))
        dialogplan.entwurf(p,z)
        self.assertNotIn("Vase",p["requisit_namen"])
        for falsch in ([],["Lebkuchenherz = a single gingerbread heart. Tom dances"],
                       ["Lebkuchenherz = a single cake","Lebkuchenherz = a single cake"]):
            with self.assertRaises(ValueError):
                dialogplan.pruefen(p,dict(formular(p),motive=falsch))

    def test_einmal_pro_projekt_auch_nach_laden(self):
        import tempfile
        p=projekt(MARKT)
        dialogplan.entwurf(p,antwort(p))
        k=formular(p)
        k["motive"]=["Lebkuchenherz = a single iced gingerbread heart"]
        p.update(dialogplan.pruefen(p,k))
        with tempfile.TemporaryDirectory() as root,patch.object(planer,"PROJEKTE",Path(root)):
            planer.projekt_speichern(p)
            neu=planer.projekt_laden(p["name"])
            self.assertEqual(neu["requisit_namen"],{"Lebkuchenherz":"iced gingerbread heart"})
            self.assertFalse(antwort(neu)["requisiten"])


import test_assistent


class SchrittSechsTest(test_assistent.Basis):
    def test_externe_antwort_erfordert_pruefung(self):
        p=self.projekt(**projekt(MARKT),status="claude_wartet",prompts=[],clips_anzeige=[])
        planung.kopierauftraege(p,"chatgpt")
        with patch.object(planung,"_vorbereiten_sicher") as prepare:
            self.senden("/api/claude_antwort",dict(ziel="chatgpt",text=json.dumps(antwort(p))))
            self.assertFalse(self.warte_aufgabe()["fehler"])
            self.assertEqual(p["status"],"konzept_wartet")
            falsch=formular(p)
            falsch["positionen"][0]=""
            self.senden("/api/konzept_uebernehmen",dict(konzept=falsch),400)
            prepare.assert_not_called()
            self.senden("/api/konzept_uebernehmen",dict(konzept=formular(p)))
            self.assertFalse(self.warte_aufgabe()["fehler"])
            prepare.assert_called_once()
            self.assertIn("Bernd hands the single gingerbread heart to Dino",p["prompts"][0]["video_prompt"])
            self.assertFalse(self.maestro.aufrufe)
