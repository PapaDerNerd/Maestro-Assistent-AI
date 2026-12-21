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
        self.assertNotIn("exclaims",t)
        self.assertIn("whispers softly",t)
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


class TestfassungD(unittest.TestCase):
    def test_spiel_mit_und_ohne_probe(self):
        for stimmen in (True, False):
            p, t = build(EMOTIONAL)
            if not stimmen:
                p["stimmen_audio"] = {}
                for bild in p["bilder"]:
                    bild.pop("stimme", None)
                t = re.sub(r" in the voice referenced from <Audio \d+>", "", t)
            alt = t.replace("whispers softly", "says in a whisper").replace(
                "says indignantly", "exclaims indignantly")
            for text in (t, alt):
                self.assertEqual(drehbuch.dialog_check(p, 1, text), [])
                p["prompts"] = [{"video_prompt": text}]
                self.assertEqual([x["status"] for x in drehbuch.stimmstatus(p)],
                                 ["ok" if stimmen else "auto"] * 2)
            self.assertTrue(drehbuch.dialog_check(p, 1, t.replace("Dino (S2)", "Bernd (S2)")))
            for verb in ("whispers softly", "says indignantly"):
                with self.assertRaises(ValueError):
                    nachdreh.nachbearbeiten(t.replace(verb, "says"), t, "9:16", ["Bernd", "Dino"])

    def test_einzelne_fluesterzeile(self):
        text = "Kim (S1) whispers softly, lips barely parted, <d>[German] Hallo!</d>"
        with self.assertRaises(ValueError):
            nachdreh.nachbearbeiten(text.replace("whispers softly", "says"), text, "9:16", ["Kim"])

    def test_h3_fenster_und_datenschutz(self):
        import galerie
        import tempfile
        traces = [
            {"stage": "prepared", "compiled_prompt": "Entwurf"},
            {"stage": "runtime", "window_index": 1, "compiled_prompt": "A",
             "voice_scope": {"voice_total": 2, "voice_kept": 1, "voice_omitted": 1},
             "dialogue_bindings": [{"name": "Kim", "local_speaker": "S1", "audio_label": "Audio 1",
                                    "binding_status": "bound", "reference_id": "privat"}]},
            {"stage": "runtime", "window_index": 2, "compiled_prompt": "B",
             "voice_scope": {"voice_total": 0}, "encoded_references": [{"waveform_sha256": "privat"}]}]
        with tempfile.TemporaryDirectory() as folder:
            cfg = {"ausgabe_ordner": folder}
            mp4 = Path(folder) / "clip.mp4"
            mp4.touch()
            meta = mp4.with_suffix(".meta.json")
            meta.write_text(json.dumps({"model_details": {"h3_reference_handoffs": traces}}))
            r = galerie.promptbericht(cfg, mp4.name)
            self.assertEqual(r["quelle"], "JSON")
            self.assertEqual([f["prompt"] for f in r["fenster"]], ["A", "B"])
            self.assertEqual(r["fenster"][0]["voice_omitted"], 1)
            self.assertEqual(r["fenster"][1]["voice_total"], 0)
            self.assertNotIn("privat", str(r))
            with patch.object(galerie, "_mp4_kommentar", return_value={"prompt": "original", "h3_reference_handoffs": traces[1:2]}):
                r = galerie.promptbericht(cfg, mp4.name)
                self.assertEqual((r["prompt"], r["quelle"], len(r["fenster"])), ("original", "MP4", 1))
            meta.write_text("{")
            self.assertEqual(galerie.promptbericht(cfg, mp4.name), {"prompt": ""})

    def test_kein_doppeltes_fenster(self):
        import render
        p, t = build(EMOTIONAL)
        p["prompts"] = [{"video_prompt": t}]
        with patch.object(render, "AKTUELL", p), patch.object(render, "TEST", {}), \
             patch.object(render.schutz, "maestro_pruefen"), patch.object(render, "mcp") as client, \
             patch.object(render, "kontext_holen", return_value={}), \
             patch.object(planer, "fenster_aus_kontext", return_value=[{}, {}]):
            with self.assertRaisesRegex(render.MaestroFehler, "Zeitfenster"):
                render.testlauf_vorbereiten(1, False)
            client.return_value.aufruf.assert_not_called()

    def test_kein_kuerzen_bei_dialog(self):
        import render
        p, t = build(EMOTIONAL)
        p["prompts"] = [{"video_prompt": t}]
        with patch.object(render, "AKTUELL", p), patch.object(render, "TEST", {"status": "wartet_auf_ok"}), \
             patch.object(render, "kontext_holen") as kontext:
            with self.assertRaises(render.MaestroFehler):
                render.testlauf_vorbereiten(1, True)
            kontext.assert_not_called()
            self.assertFalse(render.TEST)


class TestfassungF(unittest.TestCase):
    def test_kurz_ohne_verlust(self):
        p,t = build(EMOTIONAL)
        self.assertLess(len(t),len(build(BECHER)[1]))
        for s in ("Only the tagged lines", "look at each other", "Vertical 9:16",
                  "Stagger the characters"):
            self.assertEqual(t.count(s),1,s)
        self.assertNotRegex(t,r"waits silently|in silence|In silence|While talking|Upright vertical")
        self.assertEqual(t.count("Final state:"),3)
        self.assertIn("Dino holds the single red mug",t)
        self.assertIn("Bernd has empty hands",t)
        self.assertIn("before speaking", t)
        self.assertIn("through the window to Dino", t)
        import kontinuitaet
        self.assertFalse([w for w in kontinuitaet.bericht(p,1,t)["hinweise"] if w["stufe"]=="rot"])

    def test_raum_in_jedem_shot(self):
        p,t=build(EMOTIONAL)
        for shot in re.split(r"\[Shot \d+\] At [\d:.]+, ", t)[1:]:
            self.assertTrue(shot.startswith("Bernd stands inside the wooden mulled wine stall"))
            vor,ende=shot.split("Final state:")
            for teil in (vor,ende):
                self.assertIn("behind its wooden counter",teil)
                self.assertIn("Dino stands in front of the wooden counter",teil)
            self.assertIn("stays visible in every shot",vor)
        self.assertIn("No other people are visible in the background",t)
        self.assertEqual(t.count("breathy, unvoiced"),1)
        self.assertIn("Bernd uses a very quiet",t.split("[Shot 3]")[1])
        p["nebenfiguren"]={"Lea":"red coat"}
        self.assertNotIn("No other people",planer.kurzfilm_nachbearbeiten({},p,p["fenster"][0])["video_prompt"])

    def test_eigene_regie_und_echte_warnungen(self):
        import pruefung
        _,t=build(EMOTIONAL)
        def regeln(prompt):
            return {w["regel"] for w in pruefung.pruefen(prompt,10.125,"9:16",["Bernd","Dino"])}
        beide={"nebeneinander","stimmen"}
        self.assertFalse(regeln(t) & beide)
        self.assertTrue(beide <= regeln(t+" They stand side by side. Background whispers."))

    def test_durchgehende_kamera(self):
        import requisiten
        p,t=build(EMOTIONAL)
        self.assertEqual(t.count(requisiten.FESTE_KAMERA),1)
        self.assertNotIn("The camera stays steady",t)
        p["fenster"][0]["end_seconds"]=9.416666666666666
        def prompt():
            return planer.kurzfilm_nachbearbeiten({},p,p["fenster"][0])["video_prompt"]
        self.assertEqual(re.findall(r"At [0-9:.]+",prompt()),
                         ["At 00:00.000","At 00:03.000","At 00:05.800"])
        for w in ({"camera":"slow zoom"},{"transition":"hard cut"},{"camera":"slow pan"}):
            p["baukasten"]={"basis":w}
            self.assertNotIn(requisiten.FESTE_KAMERA,prompt())
            if "camera" in w:
                self.assertIn(w["camera"].capitalize(),prompt())
        p["baukasten"]={"basis":{"camera":"static camera"}}
        self.assertIn(requisiten.FESTE_KAMERA,prompt())
        p["standorte"]["1"]["2"]["Dino"]="stands beside the door"
        self.assertNotIn(requisiten.FESTE_KAMERA,prompt())

    def test_andere_szene(self):
        from test_dialogplan import SOFA
        p,t=build(SOFA.replace("Lisa:", "Lisa (flüsternd):"))
        self.assertIn("Lisa uses a very quiet",t)
        self.assertNotIn("counter",t)
        for shot in t.split("[Shot ")[1:]:
            self.assertIn("sofa",shot.split("Only Lisa")[0].lower())
        self.assertNotIn("breathy",build(SOFA)[1])

    def test_grundriss_und_bewegung(self):
        import steckbrief
        p,t=build(EMOTIONAL)
        p["ortsplan"]=[dict(ding="clock",lage="above the door")]
        def voll(text):
            return steckbrief.alles_einfuegen(text,p)
        self.assertNotIn(steckbrief.PLAN_SATZ,voll(t))
        self.assertNotIn(steckbrief.PLAN_SATZ,voll(t.replace("Klein?","He walks away?")))
        self.assertIn(steckbrief.PLAN_SATZ,voll(t+" Dino walks away."))
        p["standorte"]["1"]["2"]["Dino"]="stands beside the door"
        self.assertIn(steckbrief.PLAN_SATZ,voll(t))
        neu=planer.kurzfilm_nachbearbeiten({},p,p["fenster"][0])["video_prompt"]
        self.assertIn("Dino stands beside the door",neu.split("[Shot 2]")[1].split("Final state:")[0])

    @unittest.skipUnless(shutil.which("node"),"Node")
    def test_tokens(self):
        html=Path("static/index.html").read_text(encoding="utf-8")
        js=html[html.index("function h3Schaetzung"):html.index("function warnHtml")]
        subprocess.run(["node","-e",js+"""
const assert=require('assert/strict');
assert.equal(h3Schaetzung(''),0);
assert.equal(h3Schaetzung("[Shot 1] Tom's T-Rex!"),17);
function uiText(de,en){return de}
let box={style:{}};
tokenStand(box,"Dino ".repeat(812),true);
assert.equal(box.style.color,'');
tokenStand(box,"Dino ".repeat(814),true);
assert.ok(box.style.color);
assert.ok(box.textContent.includes('1026'));
"""], check=True)
