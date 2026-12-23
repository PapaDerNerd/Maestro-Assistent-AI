"""Simulierte Modellantworten, reale Promptmontage und Prüfungen."""
import json
import unittest
from unittest.mock import Mock
import dialogplan, dynamik, kontinuitaet, planer, konzept
from test_dialogplan import projekt, antwort, formular, BECHER, BAR

FILM="""1. Mira versucht vor Kai vergeblich zu schnippen und hebt beide Arme.
Kai: Was wird das?
Mira: Ein Trick!
2. Kai zeigt auf ihre Hände.
Kai: Schau hin!
3. Mira wechselt ihre Hand.
Mira: Jetzt!
4. Nia seilt Mira ab."""
REGIE=[dict(nr=1,vor="Mira lifts both arms and tries to snap in vain"),
       dict(nr=2,vor="Kai points at her hands"),
       dict(nr=3,vor="Mira swaps her own hand",nach="Mira grins"),
       dict(nr=4,vor="Nia lowers Mira on a rope",gast=True)]


def bauen(p,rows):
    dialogplan.entwurf(p,dict(antwort(p),regie=rows,bogen="Versuch und Erfolg"))
    k=formular(p)
    k["regie"]=p["dynamik"]["regie"]
    p.update(dialogplan.pruefen(p,k))
    return planer.kurzfilm_nachbearbeiten({},p,p["fenster"][0])["video_prompt"]


class RegieTest(unittest.TestCase):
    def test_pointe(self):
        p=projekt(FILM)
        text=bauen(p,REGIE)
        stellen=[text.index(x) for x in ["tries to snap","Was wird das","Ein Trick","points at her hands","Schau hin","swaps her own hand","Jetzt!","Mira grins","Nia lowers"]]
        self.assertEqual(stellen,sorted(stellen))
        self.assertNotIn("no other person",text.lower())
        self.assertEqual(text.count("<d>"),4)
        self.assertEqual(text.count("tries to snap"),1)
        self.assertFalse([w for w in kontinuitaet.bericht(p,1,text)["hinweise"] if "Mira" in w["text"]])
        self.assertTrue(any("Nia lowers" in w["text"] for w in kontinuitaet.bericht(p,1,text.replace("Nia lowers",""))["hinweise"]))

    def test_anbieter(self):
        p=projekt(FILM)
        data=json.loads(dialogplan.auftrag(p,regie=True).split("\n",1)[1])
        self.assertEqual(len(data["response"]["regie"]),4)
        self.assertIn("Nia",data["rows"][-1]["szene"])
        with self.assertRaises(ValueError):
            dynamik.lesen(p,dict(regie=[dict(nr=1,vor="<d>Fake</d>")]))
        with self.assertRaises(ValueError):
            dynamik.lesen(p,dict(regie=REGIE+REGIE))

    def test_ollama(self):
        p=projekt(FILM)
        client=Mock(modell="qwen3:8b")
        client.json_chat.side_effect=[dict(bogen="Trick"),dict(regie=REGIE[:2]),dict(regie=REGIE[2:]),dict(befund="Seil fehlt")]
        ergebnis=dynamik.planen(p,client,dict(vram_gb=8),Mock())
        self.assertTrue(client.json_chat.call_args_list[0].kwargs["denken"])
        self.assertEqual(len(ergebnis["regie"]),4)
        clips=[dict(video_prompt="[Shot 1] At 00:00.000, Mira waves.",warnungen=[])]
        dynamik.abgleich(p,clips,client,Mock())
        self.assertEqual(clips[0]["warnungen"][0]["text"],"Seil fehlt")
        self.assertEqual([dynamik.paketgroesse(g,m) for g,m in [(6,"4b"),(8,"8b"),(16,"14b"),(24,"30b"),(24,"4b")]], [1,2,4,6,1])

    def test_kamera(self):
        p=projekt(FILM)
        t=bauen(p,[dict(REGIE[0],kamera="slow pan"),*REGIE[1:]])
        self.assertNotIn("Slow pan",t)
        self.assertIn("locked-off",t)
        k=formular(p)
        k["regie"]=p["dynamik"]["regie"]
        k["regie"][0]["angenommen"]=True
        p.update(dialogplan.pruefen(p,k))
        t=planer.kurzfilm_nachbearbeiten({},p,p["fenster"][0])["video_prompt"]
        self.assertIn("Slow pan",t)
        self.assertNotIn("locked-off",t)

    def test_musik(self):
        c=Mock()
        c.json_chat.return_value={}
        konzept.erstellen(c,dict(art="musikvideo"),[dict(nr=1,zeit="0-5",suno_abschnitt="Chorus",
            maestro_abschnitt="",energie="high",zeilen=["Heute"],zeilen_geschaetzt=False,szene="")])
        for wort in ("Chorus","high","Heute","Spannungsbogen"):
            self.assertIn(wort,c.json_chat.call_args.args[1])

    def test_regression(self):
        for s in (BAR,BECHER):
            p=projekt(s)
            if s==BECHER:
                p["briefing"]="Regieentscheidungen\nDino steht vor der Theke."
            dialogplan.entwurf(p,antwort(p))
            p.update(dialogplan.pruefen(p,formular(p)))
            text=planer.kurzfilm_nachbearbeiten({},p,p["fenster"][0])["video_prompt"]
            self.assertEqual(text,bauen(p,[dict(nr=z["nr"]) for z in dynamik.zeilen(p)]))

    def test_schluss_nicht_abschneiden(self):
        import drehbuch
        c=Mock()
        c.json_chat.return_value=dict(szenen=[dict(beschreibung=s) for s in
            ("Versuch","Fehlschlag","Reaktion","Auflösung")])
        r=drehbuch.umschreiben(c,"Idee",[],10)
        self.assertIn("4. Auflösung",r["text"])
        self.assertTrue(r["warnungen"])

    def test_ausfall_einer_gruppe(self):
        c=Mock(modell="qwen3:8b")
        c.json_chat.side_effect=[dict(bogen="Trick"),dict(regie=REGIE[:2]),{},{}]
        rows=dynamik.planen(projekt(FILM),c,dict(vram_gb=8),Mock())["regie"]
        self.assertEqual(len(rows),4)
        self.assertEqual(rows[0]["vor"],REGIE[0]["vor"])
        self.assertTrue(rows[-1]["hinweis"])
