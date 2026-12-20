import json
from pathlib import Path
import tempfile
import unittest
from unittest.mock import patch

import lernzeit as l
import planer
import zustand


class LernzeitTest(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        for mock in (patch.object(planer, "STATS_DATEI", Path(tmp.name)/"alt.json"),
                     patch.object(l, "rechner", return_value=dict(gpu="RTX 4060",cpu="Intel",vram_gb=8,ram_gb=32)),
                     patch.object(l, "geraet", return_value="GPU")):
            mock.start()
            self.addCleanup(mock.stop)
        self.addCleanup(l.ende,False)

    def test_schwellen_und_ausreisser(self):
        self.assertEqual(l.schaetzen([]), {"n":0})
        self.assertEqual(l.schaetzen([12]),dict(n=1,sek=12))
        self.assertEqual(l.schaetzen([11,12,13,800]),dict(n=3,sek=12))
        self.assertNotIn("von",l.schaetzen([10]*9))
        r = l.schaetzen(list(range(10,20))+[500])
        self.assertEqual((r["n"],r["sek"],r["von"],r["bis"]),(10,14.5,11,18))

    def test_aufwand_und_datenschutz(self):
        body=dict(briefing="Privates Drehbuch",bilder=[dict(pfad="GeheimesBild.png",rolle="character")],
                  szenen="1. Tom winkt.",bildanalyse=True)
        p=l.profil("ki_regie",body)
        l.merken(p,15)
        self.assertEqual(l.prognose(p)["n"],1)
        for feld,wert in dict(gpu="RTX 5090",ram=64,geraet="CPU",bildmodell="anderes",bilder=3,pixel=["320x240"]).items():
            self.assertEqual(l.prognose(dict(p,**{feld:wert}))["n"],0)
        self.assertNotEqual(p,l.profil("ki_regie",dict(body,briefing="Z"*501)))
        self.assertNotEqual(p,l.profil("ki_regie",dict(body,bildanalyse=False)))
        self.assertNotRegex(l.datei().read_text(encoding="utf-8"),"Privates|Geheimes|Tom")

    def test_kaltstart_und_geraet(self):
        with patch.object(l,"geraet",return_value="cold"):
            l.anfang("/api/prompt_sprache",dict(prompt="Text"),"abc")
            p=l.profil("prompt_sprache",dict(prompt="Text"))
        self.assertEqual(l.stand("abc")["n"],0)
        self.assertFalse(l.stand("def"))
        l.modell_aktiv(p["modell"])
        l._lokal.lauf["start"]-=4
        l.ende(True)
        self.assertEqual(l.prognose(p)["n"],1)
        self.assertEqual(l.prognose(dict(p,geraet="CPU"))["n"],0)
        self.assertEqual(l.prognose(l.profil("prompt_sprache",dict(prompt="Text")))["n"],0)

    def test_auftrag_und_reset(self):
        l.anfang("/api/pruefen",dict(clips=[]),"id")
        lauf=l.uebergeben("pruefen")
        l.ende(True)
        self.assertFalse(l.statistik())
        l.fortsetzen(lauf)
        lauf["start"]-=3
        self.assertGreaterEqual(l.stand("")["laufzeit"],3)
        l.ende(False)
        self.assertFalse(l.statistik())
        l.merken(dict(art="plan"),2)
        l.merken(dict(art="plan"),3)
        l.anfang("/api/ki_regie",{},"aktuell")
        l._lokal.lauf["start"]-=5
        l.reset()
        l.ende(True)
        self.assertFalse(l.statistik())
        self.assertEqual(json.loads(l.datei().read_text()),[])
        self.assertFalse(Path(str(l.datei())+".bak").exists())

    def test_render_und_bild(self):
        p=l.video(dict(modell="H3",frames=240,bilder=[{}],aufloesung="1280x704"))
        for ok in (False,True):
            l.start_job("job",p)
            with patch.object(l.time,"monotonic",return_value=l._jobs["job"][1]+600):
                l.job("job",ok)
                l.job("job",True)
        self.assertEqual(l.prognose(p),dict(n=1,sek=600))
        for k,v in dict(frames=120,refs=3,refiner=True,aufloesung="960x544",modell="B").items():
            self.assertEqual(l.prognose(dict(p,**{k:v}))["n"],0)
        b=l.bildprofil("image.generate",dict(model_type="Flux"),{},dict(resolution="640x640"))
        self.assertEqual((b["modell"],b["aufloesung"]),("Flux","640x640"))
        self.assertFalse(l.prognose(b)["n"])
        l.start_job("bild",b)
        self.assertIn("laufzeit",l.job("bild"))
        l.job("bild",False)

    def test_ungueltige_datei(self):
        l.datei().write_text("{kaputt",encoding="utf-8")
        self.assertEqual(l.statistik(),[])
        l.merken(dict(art="plan"),5)
        self.assertEqual(l.statistik()[0]["n"],1)
