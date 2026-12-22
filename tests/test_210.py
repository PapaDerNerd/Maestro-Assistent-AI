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


def build(s, schnitt=False):
    p = projekt(s)
    if schnitt:
        p["baukasten"]={"basis":{"transition":"hard cut"}}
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
            original = build(script, schnitt=True)[1].encode()
            self.assertEqual(hashlib.sha256(original).hexdigest(),digest)
            self.assertEqual(build(neutral, schnitt=True)[1].encode(),original)
            self.assertEqual(build(neutral)[1], build(script)[1])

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
const beatWahl=()=>{};const el={beatZiel:select(),planerWahl:select(),regieZiel:select(),planerAuto:{},c_externe_chats:{checked:false}}, $=k=>el[k];
const document={body:{classList:{toggle(){}}}},projektArt=()=>'kurzfilm',uiText=x=>x;
const db=drehbuchZerlegen("1. Dino steht da.\nDino (empört): Klein?",["dino"]);
assert.equal(db.dialoge[0].text,"Klein?");
assert.equal(db.dialoge[0].emotion,"empört");
assert.equal(sprecherErsetzen("Dino (empört): Klein?","Dino","Max"),"Max (empört): Klein?");
ollamaDa=true;chatOptionen(db);
assert.equal(el.planerWahl.value,"ollama");assert(el.regieZiel.options[1].disabled);assert(el.beatZiel.options[1].disabled);
el.c_externe_chats.checked=true;chatOptionen(db);
assert(!el.regieZiel.options[1].disabled);assert(!el.beatZiel.options[1].disabled);assert(el.planerWahl.disabled);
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
        self.assertEqual(t.count("Final state:"),1)
        self.assertIn("Dino holds the single red mug",t)
        self.assertIn("Bernd has empty hands",t)
        self.assertIn("before speaking", t)
        self.assertIn("through the window to Dino", t)
        import kontinuitaet
        self.assertFalse([w for w in kontinuitaet.bericht(p,1,t)["hinweise"] if w["stufe"]=="rot"])

    def test_raum_nur_am_anfang(self):
        p,t=build(EMOTIONAL)
        for ort in ("behind its wooden counter","Dino stands in front of the wooden counter","stays visible in every shot"):
            self.assertIn(ort,planer.takttexte(t)[0])
            self.assertEqual(t.count(ort),1)
        self.assertIn("same medium two-shot for the whole video",t)
        self.assertNotIn("no zoom",t)
        self.assertIn("No other people are visible in the background",t)
        self.assertEqual(t.count("breathy, unvoiced"),1)
        self.assertIn("Bernd uses a very quiet",planer.takttexte(t)[2])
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
        self.assertIn("sofa",planer.takttexte(t)[0].lower())
        self.assertNotIn("sofa",planer.takttexte(t)[1].lower())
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


class TestH2(unittest.TestCase):
    def setUp(self):
        self.p,_ = build(EMOTIONAL)
        self.p["stimmen_audio"] = {}
        f = self.p["fenster"][0]
        f["end_seconds"] = 226/24
        self.t = planer.kurzfilm_nachbearbeiten({},self.p,f)["video_prompt"]

    def test_takte_und_besitz(self):
        import kontinuitaet, pruefung, render, steckbrief
        t = self.t
        self.assertEqual(t.count("[Shot "), 1)
        self.assertIn("Static locked-off camera",pruefung.doppelte_weg(t,t)[0])
        self.assertEqual([m[0] for m in planer.taktmarken(t)], [
            "[Shot 1] At 00:00.000,", "At 00:03.000, without a cut,", "At 00:05.800, without a cut,"])
        self.assertEqual(planer.prompt_zeiten_saeubern(t),t)
        self.assertEqual(pruefung.korrigieren(t,["zeit"])["prompt"],t)
        self.assertFalse([w for w in pruefung.pruefen(t,226/24) if w["stufe"]=="rot"])
        self.assertFalse(drehbuch.dialog_check(self.p,1,t))
        report = kontinuitaet.bericht(self.p,1,t)
        self.assertEqual([z["nr"] for z in report["zustaende"]],[1,2,3])
        self.assertFalse([w for w in report["hinweise"] if w["stufe"]=="rot"])
        for z,name in zip(report["zustaende"],["Bernd","Bernd","Dino"]):
            self.assertIn(name+" holds the single red mug", z["ende"])
        falsch = t.replace("Dino holds the single red mug","Bernd holds the single red mug")
        self.assertTrue(any(w["stufe"]=="rot" for w in kontinuitaet.bericht(self.p,1,falsch)["hinweise"]))
        self.assertFalse(steckbrief.letzter_endzustand(t.rsplit("Final state:",1)[0]))
        kurz,weg=render.prompt_kuerzen(t,6)
        self.assertEqual(len(weg),1)
        self.assertEqual(kurz.count("<d>"),2)

    def test_falsche_zeiten(self):
        import pruefung
        for zeit in ("00:02.500","00:03.000","00:12.000","00:60.000","5.8s"):
            falsch=self.t.replace("00:05.800",zeit)
            self.assertTrue(any(w["regel"]=="zeit" and w["stufe"]=="rot" for w in pruefung.pruefen(falsch,9.417)),zeit)
        self.assertTrue(drehbuch.dialog_check(self.p,1,self.t.replace("At 00:03.000, without a cut,", "")))
        self.assertEqual(len(planer.taktmarken(self.t.replace("Klein?","At 00:04.000, without a cut,"))),3)

    def test_kennungen_im_export(self):
        t = ("subject_definitions: <Subject 1> is Dino, whose face ... <Subject 2> is Bernd, whose face ... "
             "detailed_description: "+self.t.replace("Bernd (S1)", "Bernd <Subject 2> (S1)").replace("Dino (S2)", "Dino <Subject 1> (S2)"))
        self.assertFalse(drehbuch.dialog_check(self.p,1,t))
        self.assertTrue(drehbuch.dialog_check(self.p,1,t.replace("Dino <Subject 1>", "Dino <Subject 2>")))

    def test_nachdreh_behaelt_takte(self):
        for t in (self.t,build(BECHER)[1]):
            auftrag = nachdreh.ki_auftrag(t,"Lighting","9:16","","chatgpt")
            self.assertNotIn("[Shot 2]",auftrag)
            self.assertIn("without a cut,",auftrag)
            self.assertEqual(nachdreh.ki_antwort_lesen(json.dumps({"video_prompt":t}),t,"9:16",None)["prompt"],t)
            m = planer.taktmarken(t)[1][0]
            for neu in (t.replace(m,"[Shot 2] "+m.split(",")[0]+","),t.replace(m,""),t.replace(m,"At 00:04.000, without a cut,"),t.replace("Dino (S2)","Bernd (S2)")):
                with self.assertRaises(ValueError):
                    nachdreh.nachbearbeiten(neu,t,"9:16",None)

class TestI(unittest.TestCase):
    def test_gefaess(self):
        for wert in ("single red wine glass", "red wineglass", "red glass"):
            p=projekt(BECHER)
            a=antwort(p)
            a["requisiten"][0]["en"]=wert
            dialogplan.entwurf(p,a)
            self.assertEqual(p["requisit_namen"]["Glühweinbecher"],"red mug")
            p["requisit_namen"]["Glühweinbecher"]="blue cup"
            dialogplan.entwurf(p,a)
            self.assertEqual(p["requisit_namen"]["Glühweinbecher"],"blue cup")

    def test_kompakt(self):
        import kontinuitaet
        for script in (BECHER,EMOTIONAL):
            p,t=build(script)
            def rot(text):
                return [w for w in kontinuitaet.bericht(p,1,text)["hinweise"] if w["stufe"]=="rot"]
            self.assertFalse(rot(t))
            self.assertTrue(rot(t.replace("Bernd then lifts","Dino then lifts")))
            self.assertTrue(rot(t.split("Final state:")[0]))
            self.assertTrue(rot(t.replace("Bernd hands","Bernd sees").replace("takes it","sees it")))
            self.assertFalse(rot(t.replace("Dino holds","Dino in front of the counter holding")))

    def test_manuelle_marktfassung(self):
        import kontinuitaet, pruefung
        p,_=build(EMOTIONAL)
        p["stimmen_audio"]={}
        t=Path(__file__).with_name("test_i_markt.txt").read_text(encoding="utf-8").strip()
        self.assertFalse(drehbuch.dialog_check(p,1,t))
        self.assertFalse(kontinuitaet.bericht(p,1,t)["hinweise"])
        self.assertFalse(pruefung.pruefen(t,10.125,"9:16",["Bernd","Dino"]))
        self.assertEqual(planer.prompt_zeiten_saeubern(t),t)
        self.assertTrue(drehbuch.dialog_check(p,1,t.replace("Bernd (S1) whispers","Dino (S2) whispers")))

class TestIUI(unittest.TestCase):
    def test_ausrichtung(self):
        import pruefung
        for nein in ('never side by side','not standing side-by-side','never  side by side'):
            t = 'Keep depth, '+nein+'.'
            self.assertFalse(any(w['regel']=='nebeneinander' for w in pruefung.pruefen(t,10,'9:16')))
            self.assertEqual(' '.join(t.split()),pruefung.korrigieren(t,['nebeneinander'])['prompt'])
            beide = t+' They stand side by side.'
            self.assertTrue(any(w['regel']=='nebeneinander' for w in pruefung.pruefen(beide,10,'9:16')))
            self.assertEqual(pruefung.korrigieren(beide,['nebeneinander'])['prompt'].count('side by side'),t.count('side by side'))

    def test_fluestern(self):
        import pruefung
        t = 'Bernd (S1) whispers softly, lips barely parted, <d>[German] Dann zahlst du auch wie ein Großer!</d>'
        for dialog in (t,t.replace(' softly',''),t.replace('softly','quietly')):
            self.assertFalse(any(w['regel']=='stimmen' for w in pruefung.pruefen(dialog)))
            mix = 'Background whispers. '+dialog
            self.assertTrue(any(w['regel']=='stimmen' for w in pruefung.pruefen(mix)))
            self.assertIn(dialog,pruefung.korrigieren(mix,['stimmen'])['prompt'])

    def test_mundbewegung(self):
        import pruefung
        t = 'Opening state (continues from the previous clip): Bernd and Dino at the stall. Only Dino moves his mouth for this line.'
        self.assertFalse(pruefung.seiten_fehlen(t,['Bernd','Dino']))
        self.assertTrue(pruefung.seiten_fehlen(t+' Dino moves forward.',['Bernd','Dino']))
