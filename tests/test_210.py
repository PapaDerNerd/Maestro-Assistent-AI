"""2.1.0 – echte Prompt-Erzeugung, simulierte Planerantworten, ohne Render."""
import hashlib
import json
from pathlib import Path
import re
import shutil
import subprocess
import unittest
from unittest.mock import patch

import briefing
import claude_bruecke
import drehbuch
import nachdreh
import planung
from test_dialogplan import BECHER, BAR, projekt, antwort, formular
import dialogplan
import planer


def build(s):
    p = projekt(s)
    if "Bernd" in s:
        p["briefing"] = "Regieentscheidungen\nDino steht vor der Theke."
        p["bilder"].append(dict(rolle="scene", label="Markt",
                                steckbrief="A wooden mulled wine stall with a serving window above a wooden counter."))
        p["stimmen_audio"] = {"bernd": 2, "dino": 1}
    dialogplan.entwurf(p, antwort(p))
    k = formular(p)
    if "Bernd" in s:
        k["ortsbezug"] = "inside the wooden mulled wine stall"
    p.update(dialogplan.pruefen(p, k))
    return p, planer.kurzfilm_nachbearbeiten({}, p, p["fenster"][0])["video_prompt"]


EMOTIONAL = BECHER.replace("Bernd:", "Bernd (frech):",1).replace(
    "Dino:","Dino (empört):").replace("Bernd:","Bernd (flüsternd):")


class DialogTest(unittest.TestCase):
    def test_neutral_bytes_200(self):
        # SHA-256 der in v2.0.0 erzeugten UTF-8-Prompts, inkl. Satzzeichen und Leerzeichen.
        for script, digest in [
            (BECHER,"b060debea20b505d8d847ee0f75dbb2527c68fba33e9f3d149528a0e28adc4b6"),
            (BAR,"13373d32bb6212df1bab7bd1ae5c168002bf3bf970e1d83c21272eac82f9f11d")]:
            neutral = re.sub(r"(?m)^(Bernd|Dino|Tom|Mallemaus):",r"\1 (neutral):",script)
            self.assertNotEqual(script,neutral)
            original = build(script)[1].encode()
            self.assertEqual(hashlib.sha256(original).hexdigest(),digest)
            self.assertEqual(build(neutral)[1].encode(),original)

    def test_dialog_takt_und_stimmen(self):
        p,t = build(EMOTIONAL)
        alt,vorher = build(BECHER)
        for regex in (r"\[Shot \d+\] At [\d:.]+",r"<d>.*?</d>",r"Only \w+ moves .*?closed\."):
            self.assertEqual(re.findall(regex,t),re.findall(regex,vorher))
        self.assertEqual(re.findall(r"At [0-9:.]+", t),
                         ["At 00:00.000", "At 00:03.300", "At 00:06.300"])
        self.assertIn("says cheekily",t)
        self.assertIn("says indignantly",t)
        self.assertIn("says in a whisper",t)
        self.assertEqual(drehbuch.sprechdauer(p["dialog_plan"]["1"]),drehbuch.sprechdauer(alt["dialog_plan"]["1"]))
        self.assertEqual(drehbuch.dialog_check(p,1,t),[])
        self.assertEqual(drehbuch.dialog_check(p,1,vorher),[])
        self.assertTrue(drehbuch.dialog_check(p,1,t.replace("Klein?","Ja?")))
        p["prompts"]=[dict(video_prompt=t)]
        self.assertEqual([x["status"] for x in drehbuch.stimmstatus(p)],["ok","ok"])

    def test_pronomen(self):
        for pronomen,gaze in [("his","his"),("her","her"),("","Kim's")]:
            for emo in drehbuch.EMOTIONEN:
                d = drehbuch.zerlegen(f'Kim ({emo}): Hallo!')[0]["dialoge"][0]
                t = drehbuch.als_h3(d,"S1","German",1,pronomen)
                self.assertIn("<d>[German] Hallo!</d>",t)
                self.assertNotIn("their",t)
                if emo=="traurig":
                    self.assertIn("lowering "+gaze+" gaze",t)
                self.assertFalse(drehbuch.dialog_check(dict(dialog_plan={"1":[d]}),1,t))

    def test_eine_emotion(self):
        for zeile in ["Tom (frech, traurig): Hallo","Tom (frech) (traurig): Hallo","Tom (egal): Hi"]:
            with self.assertRaises(ValueError):
                drehbuch.zerlegen(zeile)

    def test_kopien_und_nachdreh(self):
        p,t=build(EMOTIONAL)
        planung.kopierauftraege(p,"chatgpt")
        for anbieter,auftrag in p["konzept_auftraege"].items():
            self.assertIn("Dino (empört): Klein?",auftrag)
            nd=nachdreh.ki_auftrag(t,"Besseres Licht","9:16",nachdreh.figuren_info(p,0),anbieter)
            self.assertIn("Bernd (flüsternd): Dann",nd)
        self.assertIn("says cheekily",nachdreh.nachbearbeiten(t,t,"9:16",["Bernd","Dino"]))
        for neu in (t.replace("cheekily","calmly"),t.replace("Dino (S2)","Bernd (S2)")):
            with self.assertRaises(ValueError):
                nachdreh.nachbearbeiten(neu,t,"9:16",["Bernd","Dino"])
            with self.assertRaises(ValueError):
                nachdreh.nachbearbeiten(neu,t,"9:16",None)


@patch("sprache.englisch",return_value=False)
class JsonTest(unittest.TestCase):
    def test_kombiniert(self,_):
        raw = 'Hier ist die Antwort.\n{„clips“: [/*x*/ {“titel”: “Hallo”, // Rest\n"nr":1,},],} Ende {"clips":[]}'
        self.assertEqual(claude_bruecke.antwort_lesen(raw),{"clips":[dict(titel="Hallo",nr=1)]})

    def test_mehrere_kommas(self,_):
        raw = 'Antwort {“kamera”: [“close”,, “wide”,],, «dauer»: 10,}'
        self.assertEqual(claude_bruecke.json_lesen(raw),dict(kamera=["close","wide"],dauer=10))

    def test_zeichen_bleiben(self,_):
        wert='https://a/b#c {x} ,} „Toll“ // /* */ "Ha!"'
        raw='Vorab\n' + json.dumps({"text":wert},ensure_ascii=False)[:-1]+',\n} nachher'
        self.assertEqual(claude_bruecke.json_lesen(raw)["text"],wert)

    def test_abbruch(self,_):
        for s in ['{"briefing":"Hier ist die lange Fortsetzung des Textes','{"clips":[{"t":"ok"}', '{"clips":[']:
            for fn in (claude_bruecke.json_lesen,briefing.antwort_lesen):
                with self.assertRaisesRegex(ValueError,"Feld .*weiter"):
                    fn(s)

    def test_feld(self,_):
        with self.assertRaisesRegex(ValueError,r"Zeile 3, Spalte \d+ · Feld kamera"):
            claude_bruecke.json_lesen('ChatGPT\n{\n"kamera": ? }')


class EasyTest(unittest.TestCase):
    @unittest.skipUnless(shutil.which("node"),"Node.js fehlt")
    def test_regeln(self):
        html=(Path(__file__).parents[1]/"static"/"index.html").read_text(encoding="utf-8")
        js=html[html.index("const EMOTIONEN ="):html.index("function szenenInfo()")]
        js+=html[html.index("var ollamaDa;"):html.index("async function chatStatus")]
        js+=r'''
const assert=require("node:assert/strict"), EASY={aktiv:true};
const select=()=>({options:[{value:'ollama'},{value:'chatgpt'}],dataset:{},value:'chatgpt',onchange(){}});
const el={planerWahl:select(),regieZiel:select(),planerAuto:{},c_externe_chats:{checked:false}}, $=k=>el[k];
const document={body:{classList:{toggle(){}}}},projektArt=()=>'kurzfilm',uiText=x=>x;
const db=drehbuchZerlegen("1. Dino steht da.\nDino (empört): Klein?",["dino"]);
assert.equal(db.dialoge[0].text,"Klein?");
assert.equal(db.dialoge[0].emotion,"empört");
assert.equal(sprecherErsetzen("Dino (empört): Klein?","Dino","Max"),"Max (empört): Klein?");
ollamaDa=true;chatOptionen(db);
assert.equal(el.planerWahl.value,"ollama");assert(el.regieZiel.options[1].disabled);
el.c_externe_chats.checked=true;chatOptionen(db);
assert(!el.regieZiel.options[1].disabled);assert(el.planerWahl.disabled);
chatOptionen({dialoge:[],szenen:["Tom übergibt das Buch."]});assert(el.planerWahl.disabled);
chatOptionen({dialoge:[],szenen:["Tom liest."]});assert.equal(el.planerWahl.value,"chatgpt");
ollamaDa=false;chatOptionen(db);assert(!el.planerWahl.disabled);
EASY.aktiv=false;ollamaDa=true;el.c_externe_chats.checked=false;chatOptionen(db);
assert(!el.regieZiel.options[1].disabled);assert.equal(el.planerWahl.value,"chatgpt");
'''
        subprocess.run(["node","-e",js],check=True)
