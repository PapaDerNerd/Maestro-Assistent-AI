"""Automatische Tests fuer den Maestro Assistenten.

Laufen ohne Maestro und ohne Ollama: Beide werden simuliert (FakeMaestro / FakeOllama).
Alle Daten (Projekte, Darsteller, Ausgabeordner) liegen in einem Temp-Ordner, echte Projekte bleiben unberuehrt.

Starten:  python tests/test_assistent.py      (oder TESTS.bat)
"""
from __future__ import annotations

import json
import os
import re
import shutil
import subprocess
import sys
import tempfile
import threading
import time
import unittest
import urllib.error
import urllib.parse
import urllib.request


def _token() -> str:
    import zustand
    return zustand.TOKEN
from http.server import ThreadingHTTPServer
from pathlib import Path

BASIS = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(BASIS))
os.environ["MAESTRO_ASSISTENT_TEST"] = "1"

import aktualisieren  # noqa: E402
import app  # noqa: E402  (Server-Modul)
import protokoll  # noqa: E402
import claude_bruecke  # noqa: E402
import nachdreh  # noqa: E402
import planer  # noqa: E402
import pruefung  # noqa: E402
import schnitt  # noqa: E402
from mcp_client import MaestroFehler  # noqa: E402


# ------------------------------------------------------------------ Hilfen
def eigene_module():
    """Alle geladenen Module des Assistenten (damit Patches ueberall greifen, egal wie app.py aufgeteilt ist)."""
    return [m for m in list(sys.modules.values())
            if getattr(m, "__file__", None) and Path(m.__file__).resolve().parent == BASIS]


def setze_ueberall(name: str, wert) -> None:
    for m in eigene_module():
        if hasattr(m, name):
            setattr(m, name, wert)


def wert(name: str):
    for m in eigene_module():
        if hasattr(m, name):
            return getattr(m, name)
    raise AttributeError(name)


def ffmpeg() -> str | None:
    """ffmpeg aus dem PATH oder – auf dem Maestro-PC – aus Pinokio (wie der Assistent es selbst findet)."""
    gefunden = shutil.which("ffmpeg")
    if gefunden:
        return gefunden
    try:
        import einblendung
        import zustand
        return einblendung.ffmpeg_finden(zustand.config_laden())
    except Exception:
        return None


def ffprobe() -> str | None:
    f = ffmpeg()
    if not f:
        return None
    kandidat = Path(f).with_name(Path(f).name.replace("ffmpeg", "ffprobe"))
    return str(kandidat) if kandidat.exists() else shutil.which("ffprobe")


class FakeMaestro:
    client_id = ""
    app_ordner = ""

    def __init__(self):
        self.aufrufe: list[tuple[str, dict]] = []
        self.antworten: dict = {}
        self.fehler: dict = {}

    def aufruf(self, name, argumente=None, timeout=600):
        argumente = argumente or {}
        self.aufrufe.append((name, argumente))
        f = self.fehler.get(name)
        if callable(f):
            f = f(argumente)
        if f:
            raise MaestroFehler(f)
        a = self.antworten.get(name)
        return a(argumente) if callable(a) else (a if a is not None else {})

    def namen(self):
        return [n for n, _ in self.aufrufe]

    def stoppen(self):
        pass

    def starten(self):
        return {"serverInfo": {"name": "maestro-fake"}}


class FakeOllama:
    def __init__(self):
        self.antwort = {"video_prompt": "[Shot 1] MrMc stands. Final state: x.", "prompt_de": "geändert"}

    def entladen(self):
        pass

    def erreichbar(self):
        return True

    def json_chat(self, system, nutzer, schema, **k):
        return dict(self.antwort)


class FakeBildOllama:
    modell = "qwen3-vl:8b-instruct"

    def __init__(self):
        self.info = {"installiert": True, "sehen": True}
        self.antwort = {"look": "short platinum-blond hair; royal-blue glossy puffer vest; silver cargo pants", "unsicher": ""}
        self.bilder, self.entladen_n = [], 0

    def modell_info(self):
        return dict(self.info)

    def bild_json_chat(self, system, nutzer, bilder, schema, **k):
        self.bilder.append(bilder)
        self.system = system
        return dict(self.antwort)

    def entladen(self):
        self.entladen_n += 1


# ------------------------------------------------------------------ Grundgeruest
class Basis(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.tmp = Path(tempfile.mkdtemp(prefix="ma_test_"))
        (cls.tmp / "ausgabe").mkdir()
        planer.PROJEKTE = cls.tmp / "projekte"
        planer.PRESETS = cls.tmp / "presets"
        planer.DARSTELLER = cls.tmp / "darsteller.json"
        planer.CACHE_DATEI = cls.tmp / "daten" / "uploads.json"
        planer.STATS_DATEI = cls.tmp / "daten" / "renderzeiten.json"
        setze_ueberall("CONFIG_DATEI", cls.tmp / "config.json")
        cfg = wert("CONFIG")
        cfg.update(ausgabe_ordner=str(cls.tmp / "ausgabe"), medien_ordner=str(cls.tmp / "medien"),
                   ffmpeg_pfad=ffmpeg() or "", client_id="test")
        cls.server = ThreadingHTTPServer(("127.0.0.1", 0), app.Handler)
        cls.port = cls.server.server_address[1]
        threading.Thread(target=cls.server.serve_forever, daemon=True).start()

    @classmethod
    def tearDownClass(cls):
        cls.server.shutdown()
        cls.server.server_close()
        shutil.rmtree(cls.tmp, ignore_errors=True)

    def setUp(self):
        self.maestro = FakeMaestro()
        self.ollama = FakeOllama()
        setze_ueberall("mcp", lambda: self.maestro)
        setze_ueberall("ollama", lambda: self.ollama)
        self.warte_aufgabe()
        wert("AKTUELL").clear()

    # HTTP
    def holen(self, pfad):
        with urllib.request.urlopen(f"http://127.0.0.1:{self.port}{pfad}", timeout=30) as r:
            daten = r.read()
            return json.loads(daten) if r.headers.get("Content-Type", "").startswith("application/json") else daten

    def senden(self, pfad, body=None, erwarte=200):
        req = urllib.request.Request(f"http://127.0.0.1:{self.port}{pfad}", data=json.dumps(body or {}).encode(),
                                     headers={"Content-Type": "application/json", "X-MA-Token": _token()}, method="POST")
        try:
            with urllib.request.urlopen(req, timeout=60) as r:
                code, daten = r.status, r.read()
        except urllib.error.HTTPError as e:
            code, daten = e.code, e.read()
            e.close()
        if erwarte is not None:
            self.assertEqual(code, erwarte, f"{pfad} -> {code}: {daten[:300]!r}")
        try:
            return json.loads(daten)
        except ValueError:
            return {"_roh": daten}

    def warte_aufgabe(self, max_s=120) -> dict:
        aufgabe = wert("AUFGABE")
        ende = time.time() + max_s
        while aufgabe.get("laeuft") and time.time() < ende:
            time.sleep(0.05)
        return dict(aufgabe)

    def projekt(self, **extra):
        p = {"name": "Testprojekt", "art": "musikvideo", "format": "16:9",
             "bilder": [{"label": "MrMcRap", "rolle": "character", "beschreibung": "silver bomber jacket"},
                        {"label": "Cyntia", "rolle": "character"}, {"label": "Halle", "rolle": "scene"}],
             "fenster": [{"index": i + 1, "start_seconds": i * 3, "end_seconds": i * 3 + 3} for i in range(3)],
             "prompts": [{"video_prompt": f"[Shot 1] MrMcRap and Cyntia on stage, clip {i + 1}."} for i in range(3)],
             "clips_anzeige": [{"nr": i + 1, "label": f"Titel {i + 1}", "zeit": f"{i*3}-{i*3+3} s"} for i in range(3)]}
        p.update(extra)
        wert("AKTUELL").clear()
        wert("AKTUELL").update(p)
        return wert("AKTUELL")


# ------------------------------------------------------------------ Oberflaeche & Grundfunktionen
class OberflaecheTest(Basis):
    def test_ai_variante(self):
        import github_update
        import zustand
        self.assertIn("<title>Maestro Assistent AI</title>", self.holen("/").decode())
        self.assertEqual(zustand.STANDARD_CONFIG["port"], 8766)
        self.assertEqual(github_update.REPO, "PapaDerNerd/Maestro-Assistent-AI")

    def test_client_befehl_nicht_als_id_speichern(self):
        vorher = wert("CONFIG")["client_id"]
        self.senden("/api/config", {"client_id": "python maestro_mcp.py --client x"}, 400)
        self.assertEqual(wert("CONFIG")["client_id"], vorher)

    def test_startseite(self):
        html = self.holen("/").decode("utf-8")
        self.assertIn("MAESTRO ASSISTENT".lower(), html.lower())

    def test_config_und_version(self):
        cfg = self.holen("/api/config")
        self.assertEqual(cfg["version"], wert("VERSION"))

    def test_versionsliste_passt(self):
        text = (BASIS / "static" / "versionen.js").read_text(encoding="utf-8")
        erste = re.search(r'version:\s*"([\d.]+)"', text).group(1)
        self.assertEqual(erste, wert("VERSION"), "versionen.js und VERSION in der App stimmen nicht ueberein")

    def test_icon_wird_ausgeliefert(self):
        for name, typ in (("icon.svg", "image/svg+xml"), ("icon-192.png", "image/png"), ("icon.ico", "image/x-icon")):
            with urllib.request.urlopen(f"http://127.0.0.1:{self.port}/static/{name}", timeout=30) as r:
                self.assertEqual(r.headers.get("Content-Type"), typ)
                self.assertGreater(len(r.read()), 500)
        html = self.holen("/").decode("utf-8")
        self.assertIn('rel="icon"', html)
        bat = (Path(__file__).resolve().parent.parent / "Desktop-Verknuepfung.bat").read_text()
        self.assertIn("static\\icon.ico", bat)

    def test_alle_elemente_vor_dem_skript(self):
        """Elemente hinter dem Hauptskript existieren beim Start noch nicht -> $('id') waere null."""
        import zustand
        html = (zustand.STATIC / "index.html").read_text(encoding="utf-8")
        start = html.index("<script>")
        nach = re.findall(r'id="([^"]+)"', html[html.index("</script>", start):])
        self.assertEqual(nach, [], f"Elemente nach dem Skript: {nach}")
        skript = html[start:html.index("</script>", start)]
        vorhanden = set(re.findall(r'id="([^"]+)"', html[:start]))
        # $('id') ausserhalb von Funktionen wird sofort ausgefuehrt: jede feste ID muss im HTML stehen
        fehlend = sorted({i for i in re.findall(r"\$\('([A-Za-z0-9_]+)'\)", skript)} - vorhanden
                         - set(re.findall(r"id=\\?[\"']([A-Za-z0-9_]+)", skript)))
        self.assertEqual(fehlend, [], f"Unbekannte Element-IDs: {fehlend}")

    def test_sperre_bis_zur_letzten_aufgabe(self):
        node = shutil.which("node")
        if not node:
            self.skipTest("node nicht installiert")
        js = (BASIS / "static" / "arbeit.js").read_text(encoding="utf-8")
        datei = self.tmp / "arbeit.cjs"
        datei.write_text("""
const assert = require('node:assert/strict');
const dialog = {
  open:false, showModal(){this.open=true}, close(){this.open=false},
  querySelector(){return {}}, addEventListener(){}
};
const document = {getElementById:()=>dialog}, window = dialog, uiText = de=>de;
const setTimeout = fn=>queueMicrotask(fn);
let status=0, starts=0;
async function anfrage(path){
  if(path==='/api/aufgabe'){
    assert(dialog.open);
    if(++status===1) throw Error('offline');
    return {art:'pruefen',laeuft:status===2,fehler:status===3?'Fehler':''};
  }
  if(path==='/api/pruefen') starts++;
  if(path==='/api/ki_regie') throw Error('Fehler');
  if(path==='/api/rendern' || path==='/api/prompt_check') assert(!dialog.open);
}
""" + js + """
(async()=>{
  let end;
  const first = arbeit.mit('plan',()=>new Promise(ok=>end=ok));
  await assert.rejects(arbeit.api('/api/ki_regie',{}),/Fehler/);
  assert(dialog.open);
  end(); await first;
  assert(!dialog.open);
  const a = await arbeit.api('/api/pruefen',{});
  assert.equal(a.fehler,'Fehler');
  assert.equal(starts,1);
  assert(!dialog.open);
  await arbeit.api('/api/rendern',{});
  await arbeit.api('/api/prompt_check',{});
})().catch(e=>{console.error(e);process.exit(1)});
""", encoding="utf-8")
        r = subprocess.run([node, str(datei)], capture_output=True, timeout=10)
        self.assertEqual(r.returncode, 0, r.stderr)

    def test_javascript_syntax(self):
        node = shutil.which("node")
        if not node:
            self.skipTest("node nicht installiert")
        html = (BASIS / "static" / "index.html").read_text(encoding="utf-8")
        js = "\n".join(re.findall(r"<script>(.*?)</script>", html, re.S))
        datei = self.tmp / "t.js"
        datei.write_text(js, encoding="utf-8")
        for d in (datei, BASIS / "static" / "versionen.js"):
            r = subprocess.run([node, "--check", str(d)], capture_output=True, text=True)
            self.assertEqual(r.returncode, 0, r.stderr)

    def test_post_ohne_json_kennung(self):
        """Windows bricht die Verbindung ab, wenn der Server den Anfrage-Inhalt nicht liest (WinError 10053)."""
        req = urllib.request.Request(f"http://127.0.0.1:{self.port}/api/prompt_check",
                                     data=json.dumps({"prompt": "[Shot 1] Test."}).encode(), method="POST",
                                     headers={"X-MA-Token": _token()})
        with urllib.request.urlopen(req, timeout=30) as r:
            self.assertEqual(r.status, 200)
            self.assertIsInstance(json.loads(r.read()), list)

    def test_unbekannte_route(self):
        self.senden("/api/gibt_es_nicht", erwarte=404)

    def test_alle_routen_erreichbar(self):
        """Jede Route antwortet (nicht 404) – wichtig beim Aufteilen von app.py."""
        harmlos = ["/api/prompt_check", "/api/prompt_fix", "/api/eingaben_laden", "/api/projekt_laden",
                   "/api/test_status", "/api/nachdreh/verwerfen", "/api/nachdreh/ki_antwort",
                   "/api/nachdreh/ki_auftrag", "/api/nachdreh/prompt", "/api/darsteller_loeschen",
                   "/api/galerie_loeschen", "/api/claude_antwort", "/api/rendern", "/api/nachdreh/starten",
                   "/api/einblenden", "/api/song_abschnitte", "/api/test_starten", "/api/nachdreh/pruefen",
                   "/api/konzept_uebernehmen", "/api/drehbuch_umschreiben", "/api/verbinden"]
        for pfad in harmlos:
            self.senden(pfad, {}, erwarte=None)
            self.warte_aufgabe()
            # absichtlich OHNE JSON-Kennung (wie manche Programme senden) – der Server muss trotzdem sauber antworten
            req = urllib.request.Request(f"http://127.0.0.1:{self.port}{pfad}", data=b"{}", method="POST",
                                         headers={"X-MA-Token": _token()})
            try:
                urllib.request.urlopen(req, timeout=30).close()
            except urllib.error.HTTPError as e:
                e.close()
                # 404 mit JSON = Route da, nur Inhalt nicht gefunden; 404 ohne JSON = Route fehlt
                if e.code == 404:
                    self.assertIn("json", e.headers.get("Content-Type", ""), f"Route fehlt: {pfad}")
            self.warte_aufgabe()
        for pfad in ["/api/projekte", "/api/eingaben", "/api/darsteller", "/api/aufgabe", "/api/galerie",
                     "/api/nachdreh/status"]:
            self.holen(pfad)

    def test_config_speichern(self):
        self.assertFalse(self.holen("/api/config")["externe_chats"])
        self.senden("/api/config", {"vram_gb": "8", "ollama_modell": "qwen3:8b", "externe_chats": True})
        gespeichert = json.loads((self.tmp / "config.json").read_text(encoding="utf-8"))
        self.assertEqual(gespeichert["vram_gb"], 8)
        self.assertIs(gespeichert["externe_chats"], True)


# ------------------------------------------------------------------ Prompt-Pruefung
class PromptTest(Basis):
    def test_abgeschnittener_name(self):
        self.projekt()
        w = self.senden("/api/prompt_check", {"prompt": "MrMc and Cyntia each appear exactly once.", "dauer": 10})
        regeln = [x["regel"] for x in w]
        self.assertIn("name", regeln)
        fix = self.senden("/api/prompt_fix", {"prompt": "MrMc waves. Cyn smiles.", "regeln": ["name"]})
        self.assertIn("MrMcRap waves", fix["prompt"])
        self.assertIn("Cyntia smiles", fix["prompt"])

    def test_kein_fehlalarm(self):
        funde = pruefung.namen_stellen("[Shot 1] Wide shot of the Halle. MrMcRap sings, Cyntia dances. Mic check.",
                                       ["MrMcRap", "Cyntia"])
        self.assertEqual(funde, [])

    def test_fremde_zeitangaben(self):
        sauber = planer.prompt_zeiten_saeubern("[Shot 1] Start. [Shot 2] At 00:05.000, she waves. At 7.0s he jumps.")
        self.assertIn("[Shot 2] At 00:05.000", sauber)
        self.assertNotIn("At 7.0s", sauber)

    def test_ki_antwort_lesen(self):
        text = 'Gern:\n```json\n{"video_prompt": "[Shot 1] MrMc runs. At 7.0s stop.", "prompt_de": "x",}\n```'
        erg = nachdreh.ki_antwort_lesen(text, "alt", "16:9", ["MrMcRap"])
        self.assertIn("MrMcRap runs", erg["prompt"])
        self.assertNotIn("7.0s", erg["prompt"])
        with self.assertRaises(ValueError):
            claude_bruecke.antwort_lesen('{"x": 1}')


# ------------------------------------------------------------------ Briefing-Vorschlag
class PromptSpracheTest(Basis):
    def test_dialog_unabhaengig_von_oberflaeche(self):
        import drehbuch
        from unittest.mock import patch
        for ui in ("de", "en"):
            with patch.dict(wert("CONFIG"), sprache=ui):
                for worte, tag in [("Hallo!", "German"), ("Klein?", "German"), ("Small?", "English"),
                                   ("Ich bin ein T-Rex!", "German"), ("Hello!", "English")]:
                    self.assertEqual(drehbuch.sprache(worte), tag)
                dialoge = [dict(name="Bernd", text="Hallo!"), dict(name="Dino", text="Small?")]
                p = dict(art="kurzfilm", dialog_plan={"1": dialoge}, dialogsprache="auto")
                f = dict(index=1, start_seconds=0, end_seconds=10)
                def bauen():
                    return planer.kurzfilm_nachbearbeiten({"shots":[{"beschreibung":"Dino smiles."}]},p,f)["video_prompt"]
                auto = bauen()
                self.assertIn("<d>[German] Hallo!</d>", auto)
                self.assertIn("<d>[English] Small?</d>", auto)
                self.assertFalse(drehbuch.dialog_check(p,1,auto))
                p["dialogsprache"] = "de"
                fest = bauen()
                self.assertIn("<d>[German] Small?</d>", fest)
                self.assertEqual(drehbuch.dialog_check(p,1,fest)[0]["regel"],"dialogsprache")
                p["dialogsprache"] = "en"
                self.assertIn("<d>[English] Hallo!</d>", bauen())
        self.assertTrue(drehbuch.sprachwarnungen({}, "<d>[English] Oh!</d>"))

    def test_uebersetzung_mit_marken(self):
        import prompt_sprache as ps
        def chat(system, nutzer, *args, **kwargs):
            texte = json.loads(nutzer)
            self.assertNotIn("Klein?", nutzer)
            woerter = {"hebt den Becher.":"lifts the mug.", "lifts the mug.":"hebt den Becher.",
                       "The mug rests.":"Der Becher ruht.", "says,":"sagt,", "A red mug.":"Ein roter Becher."}
            return {"texte":[woerter[t] for t in texte]}
        self.ollama.json_chat = chat
        p = dict(video_prompt="[Shot 1] Bernd hebt den Becher. [Shot 2] At 00:04.500, Dino (S1) says, <d>[German] Klein?</d> Final state: The mug rests.",
                 image_prompt="A red mug.",prompt_de="Kurzfassung")
        self.assertFalse(ps.pruefen(self.ollama,p,["Bernd","Dino"]))
        self.assertIn("Bernd lifts the mug.",p["video_prompt"])
        self.assertIn("Bernd hebt den Becher.",p["prompt_de"])
        self.assertIn("Endzustand: Der Becher ruht.",p["prompt_de"])
        self.assertEqual(p["image_de"],"Ein roter Becher.")
        for k in ("video_prompt","prompt_de"):
            self.assertIn("[Shot 2] At 00:04.500, Dino (S1)",p[k])
            self.assertIn("<d>[German] Klein?</d>",p[k])

    def test_unvollstaendig_und_cache(self):
        import prompt_sprache as ps
        p = dict(video_prompt="A man stands. The dog runs.",prompt_de="Alte Fassung")
        self.ollama.antwort = {"texte":["Ein Mann steht."]}
        self.assertFalse(ps.pruefen(self.ollama,p))
        self.assertEqual(p["prompt_de"],"")
        self.ollama.antwort = {"texte":["Ein Mann steht.","Der Hund rennt."]}
        ps.pruefen(self.ollama,p)
        self.ollama.antwort = {}
        ps.pruefen(self.ollama,p)
        self.assertEqual(p["prompt_de"],"Ein Mann steht. Der Hund rennt.")
        p["video_prompt"] = "A bird flies."
        ps.pruefen(self.ollama,p)
        self.assertEqual(p["prompt_de"],"")

    def test_sperre_vor_maestro(self):
        import planung
        f = dict(index=1,id="clip1",start_seconds=0,end_seconds=10)
        for feld in ("video_prompt","image_prompt"):
            clip = {"video_prompt":"[Shot 1] Dino walks.",feld:"Dino steht hinter der Theke."}
            p = self.projekt(fenster=[f],prompts=[clip],prepared_id="alt")
            planung.vorbereiten(p, {"timeline":{"plan_schema":{"image_prompt_required":True}}}, [f], [clip])
            self.assertIsNone(p["prepared_id"])
            self.assertIn(feld,p["clips_anzeige"][0]["sprachfehler"])
            self.assertNotIn("prepare_authored_generation",self.maestro.namen())

    def test_kein_englisch_im_dialog_erzwungen(self):
        import prompt_sprache as ps
        self.assertFalse(ps.deutsch("[Shot 1] Jürgen waves. <d>[German] Die Tür ist zu.</d>",["Jürgen"]))
        self.assertTrue(ps.deutsch("The sun sets. Kamera fährt auf die Theke zu."))
        self.ollama.antwort = {"texte":["A cup. <d>Extra</d>"]}
        self.senden("/api/prompt_sprache", {"prompt":"Ein Becher."}, 400)


class Prompt141Test(Basis):
    def test_bild_nur_nach_schema(self):
        import planer, claude_bruecke
        for aktiv in (False, True, False):
            k = {"timeline": {"plan_schema": {"image_prompt_required": aktiv}}}
            for system in (planer.SYSTEM_PROMPT, planer.SYSTEM_KURZFILM):
                def chat(auftrag, nutzer, schema, **options):
                    self.assertEqual("image_prompt" in auftrag, aktiv)
                    self.assertEqual("image_prompt" in schema["properties"], aktiv)
                    self.assertEqual("image_prompt" in schema["required"], aktiv)
                    return {"image_prompt":"A cup.", "shots":[{"beschreibung":"A cup."}]}
                self.ollama.json_chat = chat
                self.assertEqual("image_prompt" in planer._regie_antwort(self.ollama,k,system,""), aktiv)
            for funktion in (claude_bruecke.auftrag_bauen, claude_bruecke.auftrag_gemini):
                auftrag = funktion({"art":"kurzfilm","name":"Dino","briefing":"Test","dauer":10},k,[])
                self.assertEqual("image_prompt" in auftrag, aktiv)

    def test_altes_bild_blockiert_nicht(self):
        import planung
        f = dict(index=1,id="c1",start_seconds=0,end_seconds=10,start_frame=0,end_frame=239,
                 duration_frames=240,reference_ids=["dino"])
        clip = {"video_prompt":"[Shot 1] Dino walks.", "image_prompt":"Er steht hinter der Theke."}
        p = self.projekt(fenster=[f],prompts=[clip],bilder=[])
        self.maestro.antworten["prepare_authored_generation"] = {"prepared_id":"geprueft"}
        planung.vorbereiten(p, {"context_id":"K"}, [f], [clip])
        self.assertEqual(p["prepared_id"],"geprueft")
        self.assertEqual(p["plan"]["clips"][0]["reference_ids"],["dino"])
        self.assertNotIn("image_prompt",p["plan"]["clips"][0])
        self.assertFalse(p["clips_anzeige"][0]["image_prompt"])
        self.assertNotIn("submit_authored_generation",self.maestro.namen())

    def test_gluehwein_und_dialog(self):
        import prompt_sprache as ps
        dialog = "<d>[German] Einen Glühwein, kleiner Dino?</d>"
        p = {"video_prompt":"[Shot 1] A wooden Glühwein stall in München. Bernd (S1) says, "+dialog}
        self.assertFalse(ps.pruefen(self.ollama,p,["Bernd","Dino"]))
        self.assertIn("A wooden mulled wine stall in München.",p["video_prompt"])
        self.assertIn(dialog,p["video_prompt"])
        self.assertTrue(ps.deutsch("Die Tür öffnet sich."))

    def test_gezielter_neuversuch(self):
        import prompt_sprache as ps
        anfragen = []
        def chat(system, nutzer, schema, **options):
            if "into English" in system:
                anfragen.append(json.loads(nutzer))
                if len(anfragen)==1:
                    return {"texte":["lifts the cup.","steht hinter der Theke."]}
                return {"texte":["stands behind the counter."]}
            return {}
        self.ollama.json_chat = chat
        p = {"video_prompt":"Bernd hebt den Becher. Dino steht hinter der Theke. <d>[German] Klein?</d>"}
        self.assertFalse(ps.pruefen(self.ollama,p,["Dino","Bernd"]))
        self.assertEqual(anfragen[1],["steht hinter der Theke."])
        self.assertIn("Bernd lifts the cup. Dino stands behind the counter.",p["video_prompt"])

    def test_sprachstelle_ohne_rede(self):
        import prompt_sprache as ps
        p = {"video_prompt":"Dino steht hinter der Theke. <d>[German] Klein?</d>"}
        self.assertEqual(ps.pruefen(self.ollama,p,["Dino"]),["video_prompt"])
        self.assertEqual(p["sprachstellen"]["video_prompt"],["steht","hinter","der","Theke"])

    def test_cheerful_ist_keine_stimme(self):
        import pruefung
        text = "[Shot 1] A cheerful scene. Soundscape: cheerful holiday music and a single bell."
        self.assertFalse(any(w["regel"]=="lachen" for w in pruefung.pruefen(text)))
        self.assertIn("cheerful holiday music",pruefung.korrigieren(text,["lachen"])["prompt"])
        self.assertTrue(any(w["regel"]=="lachen" for w in pruefung.pruefen(text+" People cheering.")))

    def test_becher_und_letzter_shot(self):
        import planung
        text = "[Shot 1] Bernd lifts a single red mulled wine cup. FINAL STATE: Dino holds the cup, Bernd has empty hands"
        c = planung.clip_details({},text,"")
        self.assertEqual(c["requisiten"],["cup"])
        self.assertEqual(c["ende"],"Dino holds the cup, Bernd has empty hands")
        self.assertFalse(planung.clip_details({}, text+". [Shot 2] Dino smiles.","")["ende"])
        self.assertFalse(planung.clip_details({}, "<d>Final state: a mug.</d> Soundscape: a cup clinks.","")["requisiten"])


class Release142Test(Basis):
    def test_dialogtakt(self):
        p = dict(format="9:16", dialog_plan={"1":[dict(name="Bernd",text="Einen Glühwein?"),
                                                  dict(name="Dino",text="Ich bin ein T-Rex!")]})
        r = dict(shots=[dict(beschreibung="Bernd smiles.", endzustand="Bernd holds the cup"),
                        dict(beschreibung="Dino puffs up.", danach="Dino takes the cup.",
                             endzustand="Dino holds the cup and Bernd has empty hands")],
                 soundscape="Soft wind, carousel music, glasses clinking.")
        t = planer.kurzfilm_nachbearbeiten(r,p,dict(index=1,duration_frames=240))["video_prompt"]
        self.assertRegex(t,r"^\[Shot 1\].*Bernd \(S1\).*Einen Glühwein\?.*Final state: Bernd.*\[Shot 2\] At 00:\d\d\.\d{3},.*Dino \(S2\).*T-Rex!.*Dino takes.*Final state: Dino")
        self.assertEqual(t.count("Final state:"),2)
        self.assertNotRegex(t.replace("no music",""),"music|clink")
        import steckbrief
        self.assertFalse(steckbrief.gruppe_im_prompt(t,{}))
        self.assertTrue(steckbrief.gruppe_im_prompt("A crowd of dancers.",{}))

    def test_position(self):
        import konzept, planung
        p = dict(art="kurzfilm",szenen="1. Bernd steht hinter der Theke, hebt den einzigen roten Glühweinbecher.\n2. Dino greift nach dem Becher.")
        k = dict(motive=["Dino mit Armmuskeln","Glas: Tisch → Bar"])
        self.assertEqual(konzept.requisiten(k,p)["motive"],["roter Glühweinbecher: Theke → Bernds Hand"])
        p["briefing"]="Dino übernimmt den Becher sichtbar, Bernds Hände sind danach leer."
        self.assertEqual(konzept.requisiten(k,p)["motive"],["roter Glühweinbecher: Theke → Bernds Hand → Dinos Hände"])
        for t in ("never holds a microphone", "no microphone", "without a microphone"):
            self.assertEqual(planung.clip_details({},t+" and lifts a cup.","")["requisiten"],["cup"])

    def test_kopie_look(self):
        import stil
        form = dict(name="A",stil='{"look":"anime"}',besetzung={"a":{"label":"Dino"}})
        basis = json.dumps(form)
        rest = "Dino. <d>[German] Hallo!</d> Final state: here. [Shot 2] At 00:04.500, Dino smiles."
        text = "[Shot 1] "+stil.satz(form)+rest
        p = self.projekt(name="A",formularstand=basis,konzept={"look":"Test"},job_id="alt",prepared_id="alt",
                         plan={"context_id":"alt","clips":[dict(video_prompt=text)]},
                         prompts=[dict(video_prompt=text)],clips_anzeige=[dict(video_prompt=text,nr=1)])
        planer.projekt_speichern(p)
        d = self.senden("/api/duplizieren",dict(name="B",basis=basis,daten=form))
        self.assertEqual(d["status"],"ungeprueft")
        self.assertFalse({"job_id","prepared_id"} & set(d))
        self.assertNotIn("context_id",planer.projekt_laden("B")["plan"])
        self.assertEqual(planer.projekt_laden("A")["prepared_id"],"alt")
        self.assertEqual(planer.eingaben_laden("B")["besetzung"],form["besetzung"])
        self.assertEqual(d["konzept"],{"look":"Test"})
        neu = dict(form,name="B",stil='{"look":"retro"}')
        r = self.senden("/api/look",dict(basis=d["formularstand"],daten=neu))
        self.assertEqual(r["prompts"][0]["video_prompt"],"[Shot 1] "+stil.satz(neu)+rest)
        self.senden("/api/duplizieren",dict(name="A",basis=r["formularstand"],daten=neu),400)
        self.senden("/api/look",dict(basis=r["formularstand"],daten=dict(neu,format="9:16")),400)
        self.assertFalse(self.maestro.aufrufe)

    def test_neue_pruefung(self):
        import planung
        from unittest.mock import patch
        text = "[Shot 1] Dino walks. Final state: Dino stands."
        f = dict(id="c1", index=1, start_frame=0, end_frame=240, duration_frames=240)
        p = self.projekt(_wortgetreu=True, prompts=[dict(video_prompt=text)], fenster=[f], status="ungeprueft")
        self.maestro.antworten["prepare_authored_generation"] = {"prepared_id":"neu"}
        with patch.object(planung, "kontext_holen",return_value=dict(context_id="neu",timeline={"windows":[f]})):
            planung.erneut_pruefen([])
        self.assertEqual(p["status"],"wartet_auf_ok")
        self.assertEqual(p["plan"]["clips"][0]["video_prompt"],text)
        self.assertEqual(self.maestro.namen(),["prepare_authored_generation"])

    def test_extern(self):
        for ziel in ("chatgpt","claude","gemini"):
            d = dict(ziel=ziel,art="kurzfilm",szenen="1. Dino winkt.\nDino: Hallo!",bildanalyse=True,
                     bilder=[dict(label="Dino",rolle="character",pfad="privat.png")])
            r = self.senden("/api/ki_regie",d)
            self.assertNotIn("privat.png",r["auftrag"])
            d["extern"] = '{"fragen":"","widersprueche":"","kamera":[],"drehbuch":"Ersatz"}'
            r = self.senden("/api/ki_regie",d)
            self.assertIn(d["szenen"],r["drehbuch"])
            self.assertNotIn("Ersatz",r["drehbuch"])

    def test_sprache_seed(self):
        import prompt_sprache
        from unittest.mock import patch
        self.assertIn("−1",planer.director_seed({"seed":-1}))
        self.assertEqual("7",planer.director_seed({"seed":7}))
        p = dict(video_prompt="He lifts the Becher stolz. <d>[German] Becher stolz.</d>")
        with patch.object(prompt_sprache,"uebersetzen",side_effect=[ValueError(), "OK"]) as f:
            prompt_sprache.pruefen(None,p)
            self.assertEqual(f.call_count,2)
            self.assertEqual(p["prompt_de"],"OK")
        self.assertEqual(p["video_prompt"],"He lifts the cup proudly. <d>[German] Becher stolz.</d>")


class Kontinuitaet1411Test(Basis):
    def setUp(self):
        super().setUp()
        import drehbuch
        self.s = ("1. Bernd steht hinter der Theke, hebt den einzigen roten Glühweinbecher und lächelt Dino an.\n"
                  "Bernd: Einen Glühwein, kleiner Dino?\n2. Dino zeigt auf sich.\nDino: Klein? Ich bin ein T-Rex!\n"
                  "3. Bernd reicht ihm den Becher über die Theke. Dino nimmt ihn mit beiden Ärmchen.\n"
                  "Bernd: Dann zahlst du auch wie ein Großer!")
        self.ds = [s["dialoge"][0] for s in drehbuch.zerlegen(self.s,["Dino","Bernd"])]
        self.p = self.projekt(art="kurzfilm",szenen=self.s,dialog_plan={"1":self.ds},
                             bilder=[dict(label=n,rolle="character",mikro="kein") for n in ("Dino","Bernd")])
        self.p["requisit_namen"]={"Glühweinbecher":"cup"}
        self.text = ("[Shot 1] Bernd lifts the single cup. Final state: Bernd holds the cup. "
                     "[Shot 2] At 00:02.531, Dino points at himself. Final state: Bernd holds the cup. "
                     "[Shot 3] At 00:05.695, Dino takes the cup. Final state: Bernd has empty hands, Dino holds the cup.")

    def test_soll(self):
        import kontinuitaet as ko
        self.assertEqual(ko.verlauf(self.p,1),[{"cup":"Bernd"},{"cup":"Bernd"},{"cup":"Dino"}])
        self.assertEqual(ko.bericht(self.p,1,self.text)["hinweise"],[])
        neu=self.text.replace("Bernd holds the cup","the cup in Dino’s right hand",1)
        w=ko.bericht(self.p,1,neu)["hinweise"]
        self.assertTrue(any(x["stufe"]=="rot" and "Bernd" in x["text"] for x in w))
        self.assertTrue(any("Shot 2" in x["text"] for x in w))

    def test_glass_und_bank(self):
        import kontinuitaet as ko, planung
        falsch="[Shot 1] Dino sits on a bench. <d>[German] glass</d> Final state: Dino holds the glass."
        self.assertEqual(planung.clip_details({},falsch,"")["requisiten"],["glass"])
        self.assertEqual(planung.clip_details({},"A glass door. Blue glasses.","")["requisiten"],[])
        w=ko.bericht(self.p,1,falsch)["hinweise"]
        self.assertTrue(any(x["fund"]=="bench" for x in w))
        self.assertTrue(any(x["fund"]=="glass" for x in w))
        self.assertIn("<d>[German] glass</d> Final state: Dino holds the cup.",ko.normalisieren(self.p,falsch))
        self.assertEqual(ko.normalisieren(self.p,"A glass door."),"A glass door.")
        self.p["briefing"]="Eine Bank und ein Glas."
        self.assertEqual(ko.normalisieren(self.p,falsch),falsch)
        self.assertFalse(any(x["fund"]=="bench" for x in ko.bericht(self.p,1,falsch)["hinweise"]))

    def test_freigabe(self):
        import planung, render
        self.p.update(status="wartet_auf_ok",prepared_id="alt",prompts=[dict(video_prompt=self.text.replace("Bernd holds","Dino holds",1))])
        with self.assertRaises(MaestroFehler):
            render.rendern("alt")
        with self.assertRaises(MaestroFehler):
            render.testlauf_vorbereiten(1,False)
        planung._fertig_pruefen(self.p,{},[dict(index=1,id="c1")],self.p["prompts"])
        self.assertFalse(self.p["prepared_id"])
        self.assertEqual(self.p["status"],"abgelehnt")
        self.assertFalse(self.maestro.aufrufe)

    def test_zwei_clips(self):
        import kontinuitaet as ko
        self.p["dialog_plan"]={"1":self.ds[:2],"2":self.ds[2:]}
        self.assertEqual(ko.verlauf(self.p,2),[dict(cup="Dino")])
        w=ko.bericht(self.p,2,"[Shot 1] Dino holds the cup. Final state: Dino holds the cup.",
                     "[Shot 1] Final state: Bernd holds the cup.")["hinweise"]
        self.assertTrue(w)

    def test_kamera(self):
        import kontinuitaet as ko
        t="[Shot 1] The camera pans left. Dino waves. [Shot 2] At 00:03.123, The camera zooms in. Dino smiles. Final state: Dino sits."
        neu=ko.kamera_beruhigen(self.p,t)
        self.assertEqual(neu,t.replace("The camera zooms in. ",""))
        self.p["briefing"]="Zweite Kamerafahrt und Zoom."
        self.assertEqual(ko.kamera_beruhigen(self.p,t),t)

    def test_endzustand_de(self):
        import kontinuitaet as ko
        r=ko.bericht(self.p,1,self.text,de="[Shot 1] Final state: Bernd hält den Becher.")
        self.assertEqual(r["zustaende"][0]["de"],"Bernd hält den Becher")
        self.assertEqual(r["zustaende"][-1]["kurz"],"Glühweinbecher → Dino")

    def test_dialog_unveraendert(self):
        import pruefung
        rede="Dino (S1) says in the voice referenced from <Audio 1>, <d>[German] Hallo!</d>"
        lang="[Shot 1] "+("Dino waves his tiny arm. "*8)+rede+" Final state: Dino sits."
        def kurz(t,d):
            self.assertNotRegex(t,r"Audio|Hallo|Shot|says|Final state|⟦")
            return "Dino waves."
        neu,fehler=pruefung.ki_kuerzen(lang,10,kurz)
        self.assertFalse(fehler)
        self.assertIn(rede,neu)
        self.assertTrue(neu.endswith("Final state: Dino sits."))


class Auftraege1461Test(Basis):
    def setUp(self):
        super().setUp()
        self.p=self.projekt(art="kurzfilm",format="9:16",szenen="1. Alex winkt.\nAlex: Hallo!",
            bilder=[dict(label="Alex",rolle="character",pfad="alex.png",pronomen="her",mikro="kein"),
                    dict(label="Bar",rolle="scene",steckbrief="warm bar")],
            baukasten=dict(basis=dict(light="warm light")),fenster=[dict(index=1,start_seconds=0,end_seconds=10)],
            _kontext={})

    def auftraege(self):
        import planung
        planung.kopierauftraege(self.p,"chatgpt")
        return list(self.p["konzept_auftraege"].values())

    def test_ortston_im_antwortformat(self):
        import claude_bruecke as cb
        for ort,ton in [("Kneipe","Warm bar room ambience"),("Weihnachtsmarkt","Soft outdoor breeze"),
                        ("Strand","Gentle waves on the shore"),("Atelier","Subtle natural ambience of the specified location")]:
            self.p["bilder"]=[dict(rolle="scene",label=ort)]
            for t in self.auftraege():
                beispiel = cb.antwort_lesen(t.split("```json")[-1])
                self.assertEqual(beispiel["clips"][0]["soundscape"],ton)
        self.assertEqual(planer.ortston(dict(briefing="Tom am Strand")),"Gentle waves on the shore")

    def test_formate(self):
        import claude_bruecke as cb
        for format_ in ("16:9","4:3","9:16","3:4","1:1"):
            self.p["format"]=format_
            for t in self.auftraege():
                self.assertEqual("stagger upright" in t,format_ in ("9:16","3:4"))
                self.assertEqual("next to each other" in t,format_ in ("16:9","4:3"))
                self.assertLess(len(t),7500)
                self.assertIn("\nscene_settings:",t)
                self.assertIn("\nPROPS, LOCATION",t)
                self.assertEqual(t.count("HANDS:"),1)
                self.assertEqual(t.count("POSTURE HANDOVER:"),1)
                self.assertEqual(t.count("ERROR PREVENTION:"),1)
                self.assertNotRegex(t,r"FEHLERVORBEUGUNG|HALTUNG|HÄNDE|quiet room tone|MICROPHONE RULE|NO MICROPHONES")
                self.assertEqual(t.count(cb.MOTIV),2)
                clip=cb.antwort_lesen(t.split("```json")[-1])["clips"][0]
                self.assertIn("bar",clip["soundscape"])
                for shot in clip["shots"]:
                    self.assertIn("endzustand",shot)
                    self.assertNotIn("Final state",shot["beschreibung"])

    def test_musik(self):
        import ki_regie
        self.p.update(art="musikvideo",liedtext="[Instrumental]",szenen="",song="a.wav")
        for t in self.auftraege():
            self.assertNotRegex(t.lower(),r"spoken|dialog|\blips\b|soundscape|microphone|endzustand")
        d=ki_regie.kopieren(self.p)["auftrag"]
        self.assertNotIn("dialog",d.lower())
        antwort={k:"OK" for k in ki_regie.PLAN["required"]}
        antwort.update(pruefung={k:"OK" for k in ki_regie.BEREICHE if k!="dialog"},shots=[],rueckfragen=[])
        self.assertTrue(ki_regie.kopieren(dict(self.p,extern=json.dumps(antwort)))["pruefung"])
        self.p.update(liedtext="We sing together")
        for t in self.auftraege():
            self.assertIn("NO MICROPHONES",t)
        self.p.update(liedtext="")
        self.p["bilder"][0]["mikro"]="hand"
        for t in self.auftraege():
            self.assertIn("MICROPHONE RULE",t)

    def test_pronomen(self):
        import ki_regie,nachdreh
        d=ki_regie.kopieren(self.p)["auftrag"]
        self.assertNotIn("tiny arms",d)
        self.assertIn("every handoff across furniture",d)
        self.assertEqual(json.loads(d.split("Project data:\n")[1])["referenzen"][0]["pronomen"],"her")
        for t in self.auftraege()+[nachdreh.ki_auftrag("Test","","9:16",nachdreh.figuren_info(self.p),"chatgpt")]:
            self.assertIn("possessive pronoun: her",t)
        self.senden("/api/besetzung_aktualisieren",dict(bilder=[dict(pfad="alex.png",pronomen="their")]))
        self.assertIn("pronoun: their",self.auftraege()[0])
        self.senden("/api/darsteller_speichern",dict(bild="alex.png",name="Alex",pronomen="their"))
        self.assertTrue(any(x.get("pronomen")=="their" for x in planer.darsteller_liste()))

    def test_nebenfigur(self):
        for art,wort in [("kurzfilm","short film"),("musikvideo","music video")]:
            self.p["art"]=art
            t=self.senden("/api/nebenfiguren",dict(name="Lea",vorschlag=True,ziel="chatgpt"))["auftrag"]
            self.assertEqual(t.count(wort),2)


class Dialog146Test(Basis):
    def setUp(self):
        super().setUp()
        import drehbuch, konzept
        self.f=dict(index=1,id="c1",start_seconds=0,end_seconds=10)
        self.s=self.datei("tom_drehbuch")
        self.p=self.projekt(art="kurzfilm",format="9:16",szenen=self.s,fenster=[self.f],
            bilder=[dict(label=n,rolle="character") for n in ("Tom","Mallemaus")]+[dict(label="Bar",rolle="scene")],
            dialog_plan={"1":[d for s in drehbuch.zerlegen(self.s) for d in s["dialoge"]]})
        self.p["requisit_namen"]={"Zuckerstange":"red-and-white striped candy cane"}
        self.p["konzept"]=konzept.requisiten(dict(motive=["Zuckerstange = a single red-white striped stick: Tom → Mallemaus"]),self.p)
        self.ding="red-and-white striped candy cane"
        self.t=planer.kurzfilm_nachbearbeiten(dict(shots=[dict(beschreibung="Wide shot of a pink stick.")]),self.p,self.f)["video_prompt"]

    def datei(self,name):
        return Path(__file__).with_name(name+".txt").read_text(encoding="utf-8").strip()

    def test_bar(self):
        import kontinuitaet, pruefung, drehbuch
        self.assertIn(self.ding,self.p["konzept"]["motive"][0])
        self.assertEqual(drehbuch.zerlegen(self.s),drehbuch.zerlegen(self.datei("tom_altexport")))
        ref=self.datei("tom_mallemaus")
        self.assertEqual(pruefung.korrigieren(ref)["prompt"],ref)
        for t in (self.t,ref):
            self.assertEqual(self.senden("/api/prompt_check",dict(nr=1,prompt=t,dauer=10)),[])
            self.assertEqual(t.count("Final state:"),2)
            self.assertEqual(t.count("everyone else stays quiet"),1)
            self.assertNotRegex(t.lower(),r"wide shot|stick\b|side by side")
            for phrase in ("medium close framing from the waist up","Tom steps up",
                           "look at each other in three-quarter profile, not at the camera","Only Tom moves his mouth",
                           "Tom holds the single "+self.ding,"Only Mallemaus moves her mouth",
                           "Mallemaus holds the single "+self.ding+" with its end in her mouth","bar room ambience","no music"):
                self.assertIn(phrase.lower(),t.lower())
            self.assertLess(t.rindex("</d>"),t.index("burst out laughing"))
            self.assertLess(t.index("burst out laughing"),t.index("puts the end"))
        self.assertNotIn("leans",self.t)
        self.assertEqual(kontinuitaet.anzeige(self.p,self.ding+" <d>candy cane</d>"),"Zuckerstange <d>candy cane</d>")

    def test_folgezeit_und_haende(self):
        import requisiten
        eins,zwei=self.t.split("[Shot 2]")
        self.assertIn("Mallemaus has empty hands",eins.split("Final state:")[1])
        self.assertIn("Tom and Mallemaus burst out laughing",zwei)
        self.assertIn("Tom has empty hands",zwei)
        self.assertTrue(zwei.startswith(" At 00:04.400,"),zwei)
        self.p["bilder"][1]["mikro"]="hand"
        self.assertNotIn("Mallemaus has empty hands",requisiten.geruest(self.p,1,[],10)[0]["beschreibung"])
        kurz=requisiten.geruest(self.p,1,[],3)
        self.assertAlmostEqual(kurz[1]["start_sek"],3*7/12)
        self.p["szenen"]=self.s.rsplit("\n",1)[0]
        self.assertAlmostEqual(requisiten.geruest(self.p,1,[],10)[1]["start_sek"],5.4)

    def test_planer_vergleich(self):
        import claude_bruecke, zustand
        from unittest.mock import patch
        self.p.update(status="claude_wartet")
        with patch.object(zustand,"AKTUELL",self.p):
            self.assertTrue(zustand.oeffentliches_projekt()["kompakt_hinweis"])
        with patch.object(zustand,"AKTUELL",dict(status="claude_wartet",art="musikvideo",fenster=[self.f])):
            self.assertFalse(zustand.oeffentliches_projekt()["kompakt_hinweis"])
        for i,ziel in enumerate(("ollama","claude","gemini","chatgpt")):
            p=dict(self.p,planer=ziel,briefing="")
            c=dict(nr=1,label=ziel,idee=ziel,prompt_de=ziel,soundscape=ziel,
                   aktionen=[dict(nr=n,aktion="Tom touches his chin "+ziel+".") for n in range(1,4)],
                   shots=[dict(start_sek=i,beschreibung="Camera pans toward "+ziel+".",danach=ziel,endzustand=ziel) for _ in range(2)])
            if i:
                a=claude_bruecke.uebernehmen(p,[self.f],dict(konzept={},clips=[c]))[0][0]
            else:
                with patch.object(planer,"_regie_antwort",return_value=c):
                    a=planer.prompt_schreiben(None,{},p,self.f,None,1)
            self.assertEqual(a["video_prompt"].encode(),self.t.encode())
            self.assertEqual(a["label"],ziel)
            self.assertEqual(a["prompt_de"],ziel)

    def test_stumm(self):
        import kontinuitaet
        t=self.t.replace("Tom and Mallemaus burst","Final state: Mallemaus holds the single "+self.ding+". [Shot 3] At 00:08.000, Tom and Mallemaus burst")
        self.assertIn("[Shot 3]",t)
        self.assertEqual(kontinuitaet.bericht(self.p,1,t)["hinweise"],[])
        self.p["szenen"]=self.s.rsplit("\n",1)[0]
        self.assertTrue(any(w["stufe"]=="rot" for w in kontinuitaet.bericht(self.p,1,t)["hinweise"]))

    def test_weitere_stumme_zeilen(self):
        p=dict(self.p,szenen="1. Tom winkt.\n2. Tom nickt.\nTom: Ja!\n3. Mallemaus dreht sich langsam um.",
               dialog_plan={"1":[dict(name="Tom",text="Ja!")]},konzept={})
        t=planer.kurzfilm_nachbearbeiten(dict(aktionen=[dict(nr=3,aktion="Mallemaus slowly turns around.")]),p,self.f)["video_prompt"]
        self.assertLess(t.index("Tom waves"),t.index("Tom nods"))
        self.assertLess(t.index("Ja!"),t.index("Mallemaus slowly turns around"))

    def test_alter_stick(self):
        import planung, requisiten
        alt="red-white striped stick"
        self.p["requisit_namen"]={"Zuckerstange":alt}
        self.p["prompts"]=[dict(video_prompt=self.t.replace(self.ding,alt))]
        self.assertEqual(requisiten.promptnamen(self.p)["Zuckerstange"],alt)
        planung.umbenennen(self.p,dict(projekt=self.p["name"],de="Zuckerstange",alt=alt,neu=self.ding))
        self.assertEqual(self.p["prompts"][0]["video_prompt"],self.t)

    def test_umbenennen(self):
        import planung, kontinuitaet
        from unittest.mock import patch
        self.p.update(prompts=[dict(video_prompt=self.t,image_prompt="A single "+self.ding)],prepared_id="stale")
        w=dict(projekt=self.p["name"],de="Zuckerstange",alt=self.ding,neu="blue candy cane")
        text=self.t+" My own edit. <d>"+self.ding+"</d>"
        with patch.object(planung,"_vorbereiten_sicher") as pruefen:
            planung.erneut_pruefen([dict(nr=1,video_prompt=text)],w)
            pruefen.assert_called_once()
        self.assertIsNone(self.p["prepared_id"])
        neu=self.p["prompts"][0]
        self.assertEqual(neu["video_prompt"],self.t.replace(self.ding,w["neu"])+" My own edit. <d>"+self.ding+"</d>")
        self.assertEqual(neu["image_prompt"],"A single blue candy cane")
        self.assertIn("blue candy cane: Tom → Mallemaus",self.p["konzept"]["motive"][0])
        self.assertEqual(kontinuitaet.bericht(self.p,1,neu["video_prompt"])["hinweise"],[])
        with self.assertRaises(ValueError):
            planung.umbenennen(self.p,w)

    def test_auswahl(self):
        self.p["bilder"][0]["pronomen"]="their"
        self.p["baukasten"]=dict(basis=dict(framing="wide shot",sound="background music"))
        t=planer.kurzfilm_nachbearbeiten({},self.p,self.f)["video_prompt"]
        self.assertIn("Only Tom moves their mouth",t)
        self.assertIn("Wide shot",t)
        self.assertNotIn("no music",t)


class Drehbuch1421Test(Basis):
    def setUp(self):
        super().setUp()
        self.f = dict(index=1,id="c1",start_seconds=0,end_seconds=10)
        self.cane = "red-and-white striped candy cane"
        self.s = ("1. Tom hebt die einzige rot-weiß gestreifte Zuckerstange vom Tisch.\nTom: Für dich!\n"
                  "2. Mallemaus lächelt.\nMallemaus: Danke!\n"
                  "3. Tom gibt Mallemaus die Zuckerstange. Mallemaus nimmt sie.")
        self.p = self.projekt(art="kurzfilm",szenen=self.s,fenster=[self.f],
            bilder=[dict(label=n,rolle="character") for n in ("Tom","Mallemaus")],
            konzept=dict(motive=["Zuckerstange = a single "+self.cane+": Tisch → Tom → Mallemaus"]))
        self.p["dialog_plan"]={"1":[dict(name="Tom",text="Für dich!"),dict(name="Mallemaus",text="Danke!")]}

    def _beispiele(self):
        import drehbuch
        bernd = ("1. Bernd steht hinter der Theke, hebt den einzigen roten Glühweinbecher und lächelt Dino an.\n"
                 "Bernd: Einen Glühwein, kleiner Dino?\n2. Dino plustert sich auf und zeigt auf sich.\n"
                 "Dino: Klein? Ich bin ein T-Rex!\n3. Bernd reicht ihm den Becher über die Theke. "
                 "Dino nimmt ihn mit beiden Ärmchen, sein stolzes Grinsen friert ein.\n"
                 "Bernd: Dann zahlst du auch wie ein Großer!")
        for s,rollen,ding,motive in [(bernd,["Bernd","Dino"],"red mug",[]),
                                     (self.s,["Tom","Mallemaus"],self.cane,self.p["konzept"]["motive"])]:
            ds=[d for z in drehbuch.zerlegen(s,rollen) for d in z["dialoge"]]
            p=self.projekt(art="kurzfilm",szenen=s,fenster=[self.f],format="9:16",
                           bilder=[dict(label=n,rolle="character") for n in rollen],
                           dialog_plan={"1":ds},stimmen_audio={rollen[0].lower():1},
                           konzept=dict(motive=motive),stil=dict(look="realistisch"))
            if s==bernd:
                p["requisit_namen"]={"Glühweinbecher":ding}
            yield p,ds,ding

    def test_referenzpruefung(self):
        import pruefung
        for p,ds,ding in self._beispiele():
            prompt=(Path(__file__).parent / ("bernd_dino.txt" if ding=="red mug" else "tom_tisch.txt")).read_text(encoding="utf-8").strip()
            self.assertEqual(self.senden("/api/prompt_check",dict(nr=1,prompt=prompt,dauer=10)),[])
            self.assertEqual(pruefung.korrigieren(prompt)["prompt"],prompt)
            falsch=prompt.replace(ds[0]["text"],"Zusatz!")
            self.assertTrue(any(w["stufe"]=="rot" for w in self.senden("/api/prompt_check",dict(nr=1,prompt=falsch,dauer=10))))

    def test_ein_block_zu_dialogshots(self):
        import steckbrief, planung, prompt_sprache, claude_bruecke
        from unittest.mock import patch
        from copy import deepcopy
        for p,ds,ding in self._beispiele():
            block=dict(shots=[dict(beschreibung="Die Kamera schwenkt. Tom lifts a bottle. A lamp shines. Final state: Two bags.")],
                       soundscape="A guitar plays.",video_prompt="Falscher Ersatz.")
            p["briefing"]=p["szenen"]
            with patch.object(planer,"_regie_antwort",return_value=deepcopy(block)):
                t=planer.prompt_schreiben(None,{},p,self.f,"",1)["video_prompt"]
            kopie,_=claude_bruecke.uebernehmen(deepcopy(p),[self.f],dict(konzept=p["konzept"],clips=[dict(block,nr=1)]))
            self.assertEqual(kopie[0]["video_prompt"],t)
            t=steckbrief.alles_einfuegen(t,p)
            self.assertEqual(planer.prompt_zeiten_saeubern(t),t)
            self.assertTrue(t.startswith("[Shot 1] At 00:00.000, "))
            teile=planer.takttexte(t)
            self.assertEqual(len(teile),len(ds))
            for i,(teil,d) in enumerate(zip(teile,ds),1):
                self.assertRegex(planer.taktmarken(t)[i-1][0],rf"^(?:\[Shot {i}\] At |At [\d:.]+, without a cut,)")
                self.assertEqual(teil.count("Only "+d["name"]+" moves "+("her" if d["name"]=="Mallemaus" else "his")+" mouth"),1)
                if i < len(ds) and "without a cut," in t:
                    self.assertNotIn("Final state:",teil)
                    continue
                self.assertEqual(teil.count("Final state:"),1)
                self.assertLess(teil.index(d["text"]+"</d>"),teil.index("Final state:"))
                self.assertIn("the single "+ding,teil.split("Final state:")[1])
            self.assertEqual(t.count("everyone else stays quiet"),1)
            self.assertTrue(t.endswith("everyone else stays quiet."))
            self.assertFalse(prompt_sprache.deutsch(t,planer.namen(p)))
            self.assertNotRegex(t.replace("the single "+ding,""),r"\b(cup|glass|mug|cane|bottle|lamp|bags|guitar|Kamera|schwenkt)\b")
            self.assertEqual(planung.clip_details(p,t,"")["requisiten"],[ding])
            self.assertEqual(self.senden("/api/prompt_check",dict(nr=1,prompt=t,dauer=10)),[])
            self.assertIn("voice referenced from <Audio 1>",t)

    def test_stumme_uebergabe_und_musik(self):
        import requisiten
        p=dict(self.p,szenen="1. Tom gibt Mallemaus die Zuckerstange.",dialog_plan={},
               konzept=dict(motive=["Zuckerstange = a single candy cane: Tom → Mallemaus"]))
        self.assertTrue(requisiten.kompakt(p))
        t=planer.kurzfilm_nachbearbeiten(dict(shots=[dict(beschreibung="The camera zooms past a guitar.")]),p,self.f)["video_prompt"]
        self.assertIn("Tom hands the single candy cane to Mallemaus",t)
        self.assertNotRegex(t,"guitar|zooms|<d>")
        self.assertFalse(requisiten.kompakt(dict(art="musikvideo",liedtext="Tom: Für dich!")))
        self.assertIn("zooms",planer.h3_prompt_bauen(dict(shots=[dict(beschreibung="The camera zooms in.")]),10,False))

    def test_zuckerstange(self):
        import kontinuitaet as ko, planung
        falsch = dict(shots=[dict(beschreibung="Tom takes a second candy cane."),
                             dict(beschreibung="Mallemaus prepares to take the candy cane. Final state: Mallemaus holds it.")])
        text = planer.kurzfilm_nachbearbeiten(falsch,self.p,self.f)["video_prompt"]
        self.assertEqual(text.count("Final state:"),1)
        self.assertLess(text.index("Danke!"),text.index("Tom hands"))
        self.assertEqual(text.count("<d>"),2)
        self.assertNotIn("prepares",text)
        self.assertIn("Tom hands the single "+self.cane+" to Mallemaus",text)
        self.assertEqual(ko.bericht(self.p,1,text)["hinweise"],[])
        self.assertIn(self.cane,planung.clip_details(self.p,text,"")["requisiten"])
        for bad in [text.replace("Tom then lifts","Tom lifts a second candy cane and lifts"),
                    text.replace("Tom then lifts","Mallemaus then lifts",1),
                    text.replace("Tom hands the single "+self.cane+" to Mallemaus","Tom smiles"),
                    text.replace("Tom then lifts the single "+self.cane,"Tom then lifts the candy",1)]:
            self.assertTrue(any(w["stufe"]=="rot" for w in ko.bericht(self.p,1,bad)["hinweise"]),bad)

    def test_beliebiger_name(self):
        import kontinuitaet as ko
        self.p["szenen"]=self.s.replace("Zuckerstange","Spieluhr")
        self.p["konzept"]["motive"]=["Spieluhr = a single silver music box: Tisch → Tom → Mallemaus"]
        self.assertEqual(ko.verlauf(self.p,1),[{"silver music box":n} for n in ["Tom","Mallemaus"]])

    def test_bernd(self):
        import kontinuitaet as ko
        s=("1. Bernd steht hinter der Theke, hebt den einzigen roten Glühweinbecher und lächelt Dino an.\n"
           "Bernd: Einen Glühwein, kleiner Dino?\n2. Dino plustert sich auf und zeigt auf sich.\n"
           "Dino: Klein? Ich bin ein T-Rex!\n3. Bernd reicht ihm den Becher über die Theke. "
           "Dino nimmt ihn mit beiden Ärmchen.\nBernd: Dann zahlst du auch wie ein Großer!")
        import drehbuch
        p=dict(szenen=s,bilder=[dict(label=n,rolle="character") for n in ("Dino","Bernd")],
               dialog_plan={"1":[x["dialoge"][0] for x in drehbuch.zerlegen(s)]})
        p["requisit_namen"]={"Glühweinbecher":"red mug"}
        t=planer.kurzfilm_nachbearbeiten(dict(shots=[{},dict(beschreibung="Dino takes the cup."),{}]),p,self.f)["video_prompt"]
        self.assertEqual(t.count("Final state:"),3)
        self.assertEqual(t.count("Bernd holds the single red mug"),2)
        self.assertIn("Initially the single red mug rests on the counter. Bernd pauses with empty hands. Bernd then lifts the single red mug",t)
        self.assertNotIn("Dino stands in front of the counter",t)
        self.assertIn("Dino points at his own chest",t)
        self.assertEqual(t.count("moves his mouth for this line"),3)
        self.assertEqual(t.count("<d>"),3)
        self.assertIn("Bernd has empty hands, Dino holds the single red mug",t)
        self.assertNotIn("Dino takes",t)
        self.assertEqual(ko.bericht(p,1,t)["hinweise"],[])
        self.assertEqual(ko.anzeige(p,"Glas <d>Glas</d>"),"Glühweinbecher <d>Glas</d>")

    def test_konflikt(self):
        import baukasten
        p=dict(art="kurzfilm",bilder=[dict(rolle="scene",label="Ort",steckbrief="it is night in every shot, snowfall")])
        for feld,wahl in [("time","daytime"),("weather","rain")]:
            p["baukasten"]=dict(basis={feld:wahl})
            self.assertIn("Ort",baukasten.konflikt(p))
            self.assertIn("Ort",self.senden("/api/plan",p,erwarte=400)["fehler"])
        p["baukasten"]=dict(basis=dict(time="night",weather="snow"))
        self.assertFalse(baukasten.konflikt(p))

    def test_drei_auftraege(self):
        import planung
        from unittest.mock import patch
        with patch.object(planung,"kontext_holen",return_value=dict(context_id="ctx")), \
             patch.object(planer,"fenster_aus_kontext",return_value=[self.f]), \
             patch.object(planung.schutz,"maestro_pruefen"):
            planung.plan_erstellen(dict(self.p,planer="claude",briefing="Film",dauer=10))
        a=self.p["konzept_auftraege"]
        self.assertEqual(set(a),{"gemini","claude","chatgpt"})
        self.assertIn("Hallo ChatGPT!",a["chatgpt"])
        self.assertNotEqual(a["gemini"],a["claude"])


class Baukasten1420Test(unittest.TestCase):
    def setUp(self):
        self.p = dict(art="kurzfilm", szenen="1. Bernd winkt.\n2. Dino lacht.", briefing="Schnee", bilder=[],
                      baukasten=dict(basis=dict(time="night",camera="static camera",sound="no background sound"),
                        szenen=[dict(nr=2,text="Dino lacht.",werte=dict(camera="slow pan",sound="background music",time=""))]))

    def test_vererbung(self):
        import baukasten
        d = baukasten.daten(self.p)
        self.assertEqual(baukasten.effektiv(d,1)["time"], "night")
        self.assertEqual(baukasten.effektiv(d,2)["time"], "")
        self.assertEqual(baukasten.effektiv(d,2)["camera"], "slow pan")
        for p in (dict(self.p,art="musikvideo"), dict(self.p,szenen="1. A\n2. B")):
            self.assertNotIn("slow pan", baukasten.anweisung(p))
            self.assertIn("night", baukasten.anweisung(p))

    def test_auswahl(self):
        import baukasten
        self.assertEqual(baukasten.anweisung({}), "")
        self.assertEqual(baukasten.daten(dict(baukasten=[1])), {})
        self.p["baukasten"]["basis"].update(pfad="privat",light="x\n"+"y"*300,positions=[])
        self.p["baukasten"]["szenen"].extend([None,dict(nr=True),dict(nr=0),{}])
        d = baukasten.daten(self.p)["defaults"]
        self.assertNotIn("pfad", d)
        self.assertNotIn("positions", d)
        self.assertEqual(d["light"], "x "+"y"*218)

    def test_ton_und_kamera(self):
        import planer, kontinuitaet
        self.assertIn("No background sound",planer._kurzer_ton("Music",self.p,"1"))
        self.assertEqual("Music",planer._kurzer_ton("Music",self.p,"2"))
        self.assertTrue(kontinuitaet.kamera_geplant(self.p))

    def test_planung(self):
        import planer, briefing, claude_bruecke
        for text in [planer.figuren_text(self.p), briefing._daten_text(self.p),
                     claude_bruecke.auftrag_bauen(self.p,{},[]),claude_bruecke.auftrag_gemini(self.p,{},[])]:
            self.assertIn("slow pan", text)
            self.assertIn("static camera", text)


class Regie1410Test(Basis):
    def setUp(self):
        super().setUp()
        import ki_regie
        self.skript = ("1. Bernd hebt den einzigen Becher.\nBernd: Einen Glühwein, kleiner Dino?\n"
                       "2. Dino zeigt auf sich.\nDino: Klein? Ich bin ein T-Rex!\n"
                       "3. Bernd reicht Dino den Becher über die Theke.\nBernd: Dann zahlst du auch wie ein Großer!")
        self.daten = dict(art="kurzfilm", dauer=10, szenen=self.skript,
                          briefing=self.skript+"\n\nKameravorschläge\n1. Nahaufnahme\n2. Nahaufnahme",
                          bilder=[dict(label=n, rolle="character",pfad="lokal.png") for n in ("Bernd","Dino")])
        self.antwort = dict(fragen="", widersprueche="", kamera=["close","close","medium"],
            pruefung={k:"OK" for k in ki_regie.BEREICHE},
            rueckfragen=[dict(frage="Reichweite?",optionen=["Theke niedriger","Bernd beugt sich"])],
            shots=[dict(kamera=k,bewegung="ruhig",grund="Gestik",endzustand="Position "+str(i))
                   for i,k in enumerate(["close","close","medium"])])

    def test_baukasten(self):
        self.daten["baukasten"] = dict(basis=dict(time="night"),szenen=[
            dict(nr=2,text="Dino zeigt auf sich.",werte=dict(light="warm light"))])
        for ziel in ("chatgpt","gemini","claude"):
            auftrag = self.senden("/api/ki_regie",dict(self.daten,ziel=ziel))["auftrag"]
            self.assertIn("warm light",auftrag)
            self.assertEqual(auftrag.count("Dino zeigt auf sich."),1)
        self.antwort["rueckfragen"] = [dict(frage=f, optionen=["A","B"], feld=k, szene=n, konflikt=c)
            for f,k,n,c in [("Wann?","time",0,False),("Licht?","light",2,False),
                             ("Licht am Anfang?","light",1,False),("Konflikt?","time",1,True)]]
        self.ollama.antwort = self.antwort
        lokal = self.senden("/api/ki_regie",self.daten)
        kopie = self.senden("/api/ki_regie",dict(self.daten,ziel="chatgpt",extern=json.dumps(self.antwort)))
        self.assertEqual(lokal,kopie)
        self.assertEqual([q["frage"] for q in lokal["rueckfragen"][:2]],["Licht am Anfang?","Konflikt?"])
        self.assertEqual(len(lokal["rueckfragen"]),4)

    def test_auftrag_einmal(self):
        for ziel in ("chatgpt","gemini","claude"):
            r = self.senden("/api/ki_regie",dict(self.daten,ziel=ziel,entwurf=self.skript))
            self.assertEqual(r["auftrag"].count("Einen Glühwein"),1)
            self.assertNotIn("Nahaufnahme",r["auftrag"])
            self.assertNotIn("lokal.png",r["auftrag"])
            self.assertIn("rueckfragen",r["auftrag"])
            self.assertIn("referenzen",r["auftrag"])

    def test_uebernahme(self):
        self.ollama.antwort = self.antwort
        lokal = self.senden("/api/ki_regie",self.daten)
        kopie = self.senden("/api/ki_regie",dict(self.daten,ziel="chatgpt",extern=json.dumps(self.antwort)))
        self.assertEqual(lokal,kopie)
        self.assertEqual([s["sprecher"] for s in lokal["shots"]],["Bernd","Dino","Bernd"])
        self.assertGreater(lokal["sprechzeit"],4)
        self.assertEqual(len(lokal["pruefung"]),8)
        self.assertNotIn("Theke niedriger",lokal["drehbuch"])
        self.assertIn("Position 2",lokal["drehbuch"])
        self.assertTrue(lokal["drehbuch"].startswith(self.skript))
        self.assertFalse(self.maestro.aufrufe)
        self.assertFalse(wert("AKTUELL"))

    def test_antworten(self):
        self.ollama.antwort = dict(self.antwort, rueckfragen=[])
        r = self.senden("/api/ki_regie",dict(self.daten,antworten="Bernd beugt sich. Bernd steht hinter der Theke. Dino steht vor der Theke."))
        self.assertIn("Bernd beugt sich",r["drehbuch"])
        self.assertEqual(r["rueckfragen"],[])

    def test_abweichende_shots(self):
        for k,v in (("shots",[]),("kamera",["wide"]),("rueckfragen",[dict(frage="Test",optionen=["a","a"])])):
            self.ollama.antwort = dict(self.antwort,**{k:v})
            self.senden("/api/ki_regie",self.daten,400)
        self.assertFalse(self.maestro.aufrufe)

    def test_zwei_sprecher_eine_szene(self):
        self.ollama.antwort = dict(self.antwort, kamera=["wide"],shots=self.antwort["shots"][:2])
        r=self.senden("/api/ki_regie",dict(self.daten,szenen="1. Beide warten.\nBernd: Ja?\nDino: Ja!"))
        self.assertEqual([s["szene"] for s in r["shots"]],[1,1])

    def test_musik(self):
        self.ollama.antwort = dict(self.antwort,stimmung="warm",handlung="Abend",
                                    briefing="Am Markt",regieplan="Weit")
        r=self.senden("/api/ki_regie",dict(art="musikvideo",song="song.mp3"))
        self.assertIn("requisiten",r["pruefung"])
        self.assertEqual(r["rueckfragen"],self.antwort["rueckfragen"])


class RegieTest(Basis):
    def test_bild_retry(self):
        from unittest.mock import patch
        from ollama_client import OllamaFehler
        vision = FakeBildOllama()
        e = OllamaFehler("x"*400+"ENDE")
        with patch("routen_projekt.ollama_bild",return_value=vision), patch.object(
                vision,"bild_json_chat",side_effect=[e,dict(sichtbar="Tom",requisiten="",unsicher=""),e,e]) as f:
            d = dict(self.daten,bildanalyse=True)
            self.assertEqual(self.senden("/api/ki_regie",d)["bilder"][0]["sichtbar"],"Tom")
            self.assertIn("ENDE",self.senden("/api/ki_regie",d,400)["fehler"])
            self.assertEqual(f.call_count,4)

    def setUp(self):
        super().setUp()
        self.ollama.antwort = dict(stimmung="ruhig", handlung="Tom sitzt", regieplan="Totale",
                                   briefing="Tom auf dem Sofa", widersprueche="", fragen="")
        self.bild = self.tmp / "medien" / "Tom.png"
        self.bild.parent.mkdir(exist_ok=True)
        self.bild.write_bytes(b"test")
        self.daten = dict(art="musikvideo", liedtext="[Intro] Sofa", abschnitte=[dict(start=1, ende=8)],
                          bilder=[dict(label="Tom", rolle="character", pfad=str(self.bild))])

    def test_bild_und_text(self):
        from unittest.mock import patch
        vision = FakeBildOllama()
        vision.antwort = dict(sichtbar="Tom", requisiten="Tasse", unsicher="")
        with patch("routen_projekt.ollama_bild", return_value=vision), patch.object(
                self.ollama, "json_chat", wraps=self.ollama.json_chat) as chat:
            r = self.senden("/api/ki_regie", dict(self.daten, bildanalyse=True, antworten="Bleibt sitzen"))
            eingabe = json.loads(chat.call_args.args[1])
            self.assertEqual(eingabe["referenzen"][0]["requisiten"], "Tasse")
            self.assertEqual(eingabe["abschnitte"], self.daten["abschnitte"])
            self.assertEqual(eingabe["antworten"], "Bleibt sitzen")
            self.assertNotIn(str(self.bild), chat.call_args.args[1])
            self.assertEqual(len(vision.bilder), 1)
            self.assertEqual(vision.entladen_n, 1)
            self.assertEqual(r["briefing"], "Tom auf dem Sofa")
            self.assertFalse(wert("AKTUELL"))

    def test_ohne_bildfreigabe(self):
        self.daten["bilder"][0]["pfad"] = "nicht-vorhanden.png"
        self.daten["bilder"] *= 2
        r = self.senden("/api/ki_regie", self.daten)
        self.assertEqual(r["fragen"].count("?"), 2)

    def test_pfad_und_adresse(self):
        self.daten["bilder"][0]["pfad"] = str(self.tmp / "privat.png")
        self.senden("/api/ki_regie", dict(self.daten, bildanalyse=True), 400)
        self.ollama.url = "https://example.org"
        self.senden("/api/ki_regie", self.daten, 400)

    def test_render_sperre(self):
        wert("AKTUELL")["status"] = "rendert"
        self.senden("/api/ki_regie", self.daten, 409)

    def test_fehler_gibt_sperre_frei(self):
        self.ollama.antwort = {}
        self.senden("/api/ki_regie", self.daten, 400)
        self.senden("/api/ki_regie", self.daten, 400)


    DINO = """1. Bernd steht hinter der Theke, hebt den einzigen roten Glühweinbecher und lächelt Dino an.
Bernd: Einen Glühwein, kleiner Dino?
2. Dino plustert sich empört auf, antwortet und greift dann stolz mit seinen winzigen Ärmchen nach dem Becher.
Dino: Klein? Ich bin ein T-Rex!"""

    def test_drehbuch_vorrang(self):
        self.ollama.antwort = dict(kamera=["medium", "reverse", "Rechnung"], fragen="", widersprueche="",
                                   briefing="Dann zahlst du auch wie ein Großer!", handlung="Dino zahlt.")
        r = self.senden("/api/ki_regie", dict(art="kurzfilm", szenen=self.DINO,
                        bilder=[dict(label="Dino", rolle="character")], briefing="Dino bezahlt."))
        self.assertTrue(r["drehbuch"].startswith(self.DINO))
        self.assertIn("Bernd", r["widersprueche"])
        for wort in ("zahl", "Rechnung", "Großer"):
            self.assertNotIn(wort, r["drehbuch"])

    def test_dialog_ohne_bild_bis_zum_prompt(self):
        import drehbuch
        struktur = drehbuch.zerlegen(self.DINO, ["Dino"])
        self.assertEqual(len(struktur), 2)
        f = dict(index=1, start_seconds=0, end_seconds=10)
        dialoge, _ = drehbuch.verteilen(struktur, [f])
        p = dict(bilder=[dict(label="Dino", rolle="character")], szenen=self.DINO,
                 fenster=[f], dialog_plan={"1": dialoge[1]})
        ki = dict(shots=[dict(beschreibung="Bernd lifts the mug. Final state: Bernd holds it.", dialog_text="Extra"),
                         dict(start_sek=5, beschreibung="Dino reacts. <d>Extra</d> Final state: Dino reaches.")],
                  soundscape="wind, laughter, <d>Extra</d>")
        prompt = planer.kurzfilm_nachbearbeiten(ki, p, f)["video_prompt"]
        self.assertEqual(prompt.count("<d>"), 2)
        self.assertNotIn("Extra", prompt)
        self.assertNotIn("laughter", prompt)
        a, b = prompt.split("[Shot 2]")
        self.assertIn("Bernd (S1) says, <d>[German] Einen Glühwein, kleiner Dino?</d>", a)
        self.assertLess(a.index("Bernd (S1)"), a.index("Final state:"))
        self.assertIn("Dino (S2) says, <d>[German] Klein? Ich bin ein T-Rex!</d>", b)
        self.assertIn("Only Dino moves", b)

    def test_regiehinweise_keine_sprecher(self):
        import drehbuch
        sz = drehbuch.zerlegen("1. Bernd sieht die Kamera.\nKamera: Nahaufnahme\nText: Ende")
        self.assertFalse(any(s["dialoge"] for s in sz))
        s = drehbuch.zerlegen("1. Bernd steht still.\nBernd: Hallo!\nDino: Hallo!", ["Dino"])
        self.assertEqual([d["name"] for d in s[0]["dialoge"]], ["Bernd", "Dino"])


class BriefingTest(Basis):
    SONG = {"art": "musikvideo", "format": "16:9", "name": "Euro Power", "style": "eurodance, 90s",
            "liedtext": "[Intro]\nPump up the power\n[Chorus]\nWe got the power, feel the fire tonight",
            "figuren": [{"label": "MrMcRap", "beschreibung": "silver jacket"}], "orte": [{"label": "Halle"}]}

    def test_ollama(self):
        self.ollama.antwort = {"briefing": "- Eine verlassene Halle erwacht im Neonlicht.\n- MrMcRap führt durch die Nacht, "
                                           "Cyntia tanzt; Höhepunkt im Refrain.", "titel_idee": "Power Night"}
        r = self.senden("/api/briefing_vorschlag", {**self.SONG, "ziel": "ollama"})
        self.assertTrue(r["briefing"].startswith("Eine verlassene Halle"), r)   # Aufzaehlungszeichen entfernt
        self.assertEqual(r["titel_idee"], "Power Night")

    def test_claude_auftrag_und_antwort(self):
        r = self.senden("/api/briefing_vorschlag", {**self.SONG, "ziel": "claude"})
        self.assertIn("We got the power", r["auftrag"])
        self.assertIn("MrMcRap", r["auftrag"])
        self.assertIn("EIN Hauptschauplatz", r["auftrag"])
        antwort = 'Gern!\n```json\n{"briefing": "Eine leere Industriehalle wird zur Bühne: Nebel, Neon, zwei Performer.", "titel_idee": "X",}\n```'
        b = self.senden("/api/briefing_antwort", {"text": antwort})
        self.assertIn("Industriehalle", b["briefing"])
        # Klartext ohne JSON wird auch akzeptiert
        b2 = self.senden("/api/briefing_antwort", {"text": "Eine leere Industriehalle wird zur Bühne, Neon und Nebel überall."})
        self.assertIn("Neon", b2["briefing"])

    def test_ohne_songtext(self):
        r = self.senden("/api/briefing_vorschlag", {"art": "musikvideo", "ziel": "gemini"}, erwarte=400)
        self.assertIn("Liedtext", r["fehler"])


# ------------------------------------------------------------------ Figuren-Steckbrief
class SteckbriefTest(Basis):
    LOOK = "short spiky platinum-blond hair, dark sunglasses; royal-blue puffer vest. Silver cargo pants"

    def _mit_steckbrief(self, **extra):
        p = self.projekt(**extra)
        p["bilder"][0]["steckbrief"] = self.LOOK
        return p

    def test_ort_und_kein_mikro_in_jedem_clip(self):
        import steckbrief
        p = self._mit_steckbrief()
        for b in p["bilder"]:
            if b["rolle"] == "character":
                b["mikro"] = "kein"
        p["bilder"][2]["steckbrief"] = "monumental abandoned industrial warehouse. raw concrete walls, steel roof trusses"
        e = steckbrief.alles_einfuegen("[Shot 1] MrMcRap raps. Final state: x.", p)
        self.assertIn(steckbrief.MARKE_ORT + " Halle = monumental abandoned industrial warehouse; raw concrete walls", e)
        self.assertIn("no microphones and no microphone stands anywhere", e)
        self.assertNotIn("empty hands", e)
        self.assertIn("never holds or sings into a microphone", e)
        self.assertLess(e.index(steckbrief.MARKE), e.index(steckbrief.MARKE_ORT))   # Figuren zuerst, dann Ort
        self.assertEqual(steckbrief.alles_einfuegen(e, p), e)                        # nicht doppelt
        self.assertEqual(steckbrief._alten_satz_weg(e).strip(), "[Shot 1] MrMcRap raps. Final state: x.")
        # eingefuegte Saetze loesen selbst keine Warnungen aus, ein echtes Mikro im Text schon
        w = self.senden("/api/prompt_check", {"prompt": e})
        self.assertNotIn("mikro", [x["regel"] for x in w])
        w = self.senden("/api/prompt_check", {"prompt": e.replace("MrMcRap raps.", "MrMcRap grabs the microphone and raps.")})
        self.assertIn("mikro", [x["regel"] for x in w])
        self.assertIn("NO MICROPHONES", planer.figuren_text(p))

    def test_besetzung_ins_offene_projekt(self):
        p = self.projekt(job_id="PB")
        p["bilder"][0]["pfad"] = "C:/x/MrMcRap2.png"
        r = self.senden("/api/besetzung_aktualisieren", {"bilder": [{"pfad": "C:/x/MrMcRap2.png", "mikro": "kein",
                                                                     "steckbrief": "short blond hair"}]})
        self.assertEqual(len(r["geaendert"]), 2)
        self.assertEqual(wert("AKTUELL")["bilder"][0]["mikro"], "kein")
        self.senden("/api/besetzung_aktualisieren", {"bilder": [{"pfad": "C:/x/MrMcRap2.png", "mikro": "quatsch"}]})
        self.assertEqual(wert("AKTUELL")["bilder"][0]["mikro"], "kein")
        self.assertEqual(wert("AKTUELL")["bilder"][0]["steckbrief"], "short blond hair")   # fehlendes Feld bleibt

    def test_eigenes_mikro_nicht_weitergeben(self):
        p = self.projekt()
        p["bilder"][0]["mikro"] = "hand"
        w = self.senden("/api/prompt_check", {"prompt": "[Shot 1] MrMcRap hands the microphone to Cyntia."})
        self.assertIn("mikro", [x["regel"] for x in w])
        w = self.senden("/api/prompt_check", {"prompt": "[Shot 1] MrMcRap raps into his microphone."})
        self.assertNotIn("mikro", [x["regel"] for x in w])

    def test_geraet_ohne_ausrichtung(self):
        self.projekt()
        w = self.senden("/api/prompt_check", {"prompt": "[Shot 1] MrMcRap plays a black synthesizer on a stand."})
        self.assertIn("ausrichtung", [x["regel"] for x in w])
        w = self.senden("/api/prompt_check", {"prompt": "[Shot 1] MrMcRap plays a black synthesizer on a stand, "
                                                        "its keys facing him; the camera sees its back panel."})
        self.assertNotIn("ausrichtung", [x["regel"] for x in w])

    def test_ort_aus_konzept_wird_uebersetzt(self):
        import planung, steckbrief
        p = self.projekt(konzept={"orte": ["Halle: verlassene Industriehalle mit Betonwänden und Nebel"]})
        self.assertEqual(steckbrief.orte_ohne_steckbrief(p), [("Halle", "verlassene Industriehalle mit Betonwänden und Nebel")])
        self.ollama.antwort = {"ort": "abandoned industrial warehouse with concrete walls and fog"}
        prompts = [{"video_prompt": "[Shot 1] MrMcRap raps. Final state: x."}]
        try:
            planung.vorbereiten(p, {}, p["fenster"][:1], prompts)
        except Exception:
            pass   # Maestro-Teil ist hier egal – es geht ums Einfuegen vorher
        self.assertEqual(p["orte_auto"]["Halle"], "abandoned industrial warehouse with concrete walls and fog")
        self.assertIn("Halle = abandoned industrial warehouse", prompts[0]["video_prompt"])

    def test_einfuegen_nur_fuer_vorkommende_figuren_und_wiederholbar(self):
        import steckbrief
        briefe = {"MrMcRap": self.LOOK, "Cyntia": "long crimped ponytail"}
        p = "[Shot 1] MrMcRap raps on stage. [Shot 2] At 00:05.000, the crowd cheers. Final state: x."
        e = steckbrief.einfuegen(p, briefe)
        self.assertTrue(e.startswith("[Shot 1] " + steckbrief.MARKE + " MrMcRap ("), e)
        self.assertNotIn("Cyntia", e)
        self.assertEqual(steckbrief.einfuegen(e, briefe), e)
        self.assertIn("[Shot 2] At 00:05.000", e)

    def test_prompt_check_warnt_bei_anderer_kleidung(self):
        self._mit_steckbrief()
        w = self.senden("/api/prompt_check", {"prompt": "[Shot 1] MrMcRap, wearing a red leather jacket, waves."})
        self.assertIn("outfit", [x["regel"] for x in w])
        w2 = self.senden("/api/prompt_check", {"prompt": "[Shot 1] MrMcRap waves the single silver microphone."})
        self.assertNotIn("outfit", [x["regel"] for x in w2])

    def _bild(self):
        medien = Path(wert("CONFIG")["medien_ordner"])
        medien.mkdir(parents=True, exist_ok=True)
        bild = medien / "MrMcRap2.png"
        bild.write_bytes(b"\x89PNG\r\n\x1a\nTEST")
        fake = FakeBildOllama()
        setze_ueberall("ollama_bild", lambda: fake)
        return bild, fake

    def test_steckbrief_aus_bild_ollama(self):
        bild, fake = self._bild()
        r = self.senden("/api/steckbrief_aus_bild", {"pfad": str(bild), "name": "MrMcRap", "ziel": "ollama"})
        self.assertIn("royal-blue glossy puffer vest", r["look"])
        self.assertEqual(len(fake.bilder), 1)
        self.assertTrue(fake.bilder[0][0])            # Bild als base64 mitgeschickt
        self.assertIn("turnaround", fake.system)       # Regel: mehrere Ansichten = eine Person
        self.assertEqual(fake.entladen_n, 1)           # Grafikspeicher wieder frei

    def test_steckbrief_aus_bild_ohne_modell(self):
        bild, fake = self._bild()
        fake.info = {"installiert": False, "sehen": None}
        r = self.senden("/api/steckbrief_aus_bild", {"pfad": str(bild), "ziel": "ollama"}, erwarte=500)
        self.assertIn("ollama pull qwen3-vl:8b-instruct", r["fehler"])
        fake.info = {"installiert": True, "sehen": False}
        r = self.senden("/api/steckbrief_aus_bild", {"pfad": str(bild), "ziel": "ollama"}, erwarte=500)
        self.assertIn("keine Bilder sehen", r["fehler"])
        self.assertEqual(fake.bilder, [])

    def test_projektart_in_bildauftraegen(self):
        bild, _ = self._bild()
        for art,typ,falsch in [("kurzfilm","short film","music video"),("musikvideo","music video","short film")]:
            p = self.projekt(art=art,bilder=[dict(label="Ort",rolle="scene",pfad=str(bild))])
            for ziel in ("claude","gemini","chatgpt"):
                plan = self.senden("/api/ortsplan",dict(vorschlag=True,ziel=ziel))
                self.assertIn("Project type: "+typ,plan["auftrag"])
                self.assertNotIn(falsch,plan["auftrag"])
                for ort in (False,True):
                    # Schritt 3 kann schon ein neues Formular vor dem ersten Plan anzeigen.
                    neu = "musikvideo" if p["art"]=="kurzfilm" else "kurzfilm"
                    r = self.senden("/api/steckbrief_aus_bild",dict(pfad=str(bild),ziel=ziel,ort=ort,art=neu))
                    self.assertIn("Project type: "+falsch,r["auftrag"])
                    self.assertNotIn(typ,r["auftrag"])
                    self.assertNotIn("KI-Musikvideo",r["auftrag"])

    def test_steckbrief_aus_bild_bruecke(self):
        bild, _ = self._bild()
        r = self.senden("/api/steckbrief_aus_bild", {"pfad": str(bild), "name": "MrMcRap", "ziel": "gemini"})
        self.assertIn("MrMcRap2.png", r["auftrag"])
        self.assertIn("gemini.google.com", r["url"])
        a = self.senden("/api/steckbrief_antwort",
                        {"text": "Hier ist der Steckbrief:\n\n`short platinum-blond hair, silver cargo pants`\nHinweis: Schuhe verdeckt"})
        self.assertEqual(a["unsicher"], "Schuhe verdeckt")
        self.assertIn("silver cargo pants", a["look"])
        self.senden("/api/steckbrief_aus_bild", {"pfad": str(bild) + "x", "ziel": "claude"}, erwarte=404)

    def test_uebersetzen_und_bibliothek(self):
        self.ollama.antwort = {"look": "short platinum-blond hair, blue puffer vest, silver cargo pants"}
        r = self.senden("/api/steckbrief_uebersetzen", {"text": "kurze platinblonde Haare, blaue Steppweste, silberne Cargohose"})
        self.assertEqual(r["look"], "short platinum-blond hair, blue puffer vest, silver cargo pants")
        liste = self.senden("/api/darsteller_speichern", {"name": "MrMcRap", "bild": "x.png", "steckbrief": r["look"]})
        self.assertEqual([d for d in liste if d["name"] == "MrMcRap"][0]["steckbrief"], r["look"])

    def test_nachdreh_bekommt_steckbrief(self):
        self._mit_steckbrief(job_id="P1")
        NachdrehTest._maestro_vorbereiten(self)
        self.senden("/api/nachdreh/pruefen", {"clip_index": 0})
        self.senden("/api/nachdreh/starten", {"bestaetigt": True, "kategorie": "other",
                                              "problem": "Outfit falsch im ganzen Clip", "prompt": "[Shot 1] MrMcRap dances."})
        polish = [x for n, x in self.maestro.aufrufe if n == "polish_take"][0]
        self.assertIn("royal-blue puffer vest", polish["body"]["prompt"])

    def test_planer_kennen_steckbrief(self):
        import planer as pl
        p = self._mit_steckbrief()
        self.assertIn("FIXED LOOK", pl.figuren_text(p))
        self.assertIn("FIXED LOOK", nachdreh.figuren_info(p))


# ------------------------------------------------------------------ Werkstatt: Bild bearbeiten
class BildBearbeitenTest(Basis):
    def _png(self, pfad, b, h):
        import struct
        import zlib
        roh = b"".join(b"\x00" + b"\x80" * (b * 3) for _ in range(h))
        def chunk(t, d):
            return struct.pack(">I", len(d)) + t + d + struct.pack(">I", zlib.crc32(t + d) & 0xffffffff)
        pfad.write_bytes(b"\x89PNG\r\n\x1a\n" + chunk(b"IHDR", struct.pack(">IIBBBBB", b, h, 8, 2, 0, 0, 0))
                         + chunk(b"IDAT", zlib.compress(roh)) + chunk(b"IEND", b""))

    def test_jpeg_mit_viel_vorspann(self):
        """KI-Bilder: ueber 64 KB Herkunftsdaten vor der Groesse -> frueher quadratisch mit grauen Balken (25.12.2026)."""
        import werkstatt
        bild = self.tmp / "buehne.jpeg"
        def teil(marke, daten):
            return bytes([0xFF, marke]) + (len(daten) + 2).to_bytes(2, "big") + daten
        # Vorspann enthaelt selbst eine Groessenmarke (Vorschaubild), die nicht zaehlen darf
        falle = teil(0xC0, b"\x08\x00\x10\x00\x10\x03")
        kopf = b"\xff\xd8" + teil(0xEB, falle + b"x" * 65000) + teil(0xEB, b"y" * 21000)
        bild.write_bytes(kopf + teil(0xC0, b"\x08\x05\xe8\x0a\x80\x03") + b"\xff\xda")
        self.assertEqual(werkstatt.bildgroesse(bild), (2688, 1512))
        self.assertEqual(werkstatt.zielaufloesung((2688, 1512)), "1024x576")
        bild.write_bytes(kopf + b"\xff\xda")
        self.assertIsNone(werkstatt.bildgroesse(bild))
        bild.write_bytes(kopf[:500])
        self.assertIsNone(werkstatt.bildgroesse(bild))

    def test_einsetzen_ins_ortsbild_behaelt_format(self):
        import bildgen
        bild = self.tmp / "ort.png"
        self._png(bild, 1536, 1024)
        gesehen = {}
        class M:
            def aufruf(self, name, arg, timeout=0):
                gesehen.update(arg["body"])
                raise MaestroFehler("Ende des Tests")
        alt = bildgen.planer.hochladen
        bildgen.planer.hochladen = lambda mcp, pfad, melden=None: "asset-1"
        try:
            bildgen._lauf(M(), "ort", "Add a lamp", str(bild), self.tmp / "neu.png", self.tmp, lambda *a: None)
        finally:
            bildgen.planer.hochladen = alt
        self.assertEqual((gesehen["workflow"], gesehen["resolution"]), ("image.edit", "1008x672"))

    def test_turnaround_behaelt_layout_und_format(self):
        import werkstatt
        bild = self.tmp / "turnaround.png"
        self._png(bild, 1536, 1024)
        self.assertEqual(werkstatt.bildgroesse(bild), (1536, 1024))
        self.assertEqual(werkstatt.zielaufloesung((1536, 1024)), "1008x672")   # genau 3:2, kein grauer Rand
        self.ollama.antwort = {"area": "clothing", "new": "a colourful 90s rave tracksuit jacket and baggy pants"}
        self.maestro.antworten.update({"get_creation_context": {"context_id": "C1", "model_type": "flux2_klein_9b"},
                                       "prepare_authored_generation": {"prepared_id": "P1"}})
        setze_ueberall("hochladen", lambda mcp, pfad, melden=None: "asset-1")
        import planer as pl
        alt = pl.hochladen
        pl.hochladen = lambda mcp, pfad, melden=None: "asset-1"
        try:
            erg = werkstatt.bild_pruefen(self.maestro, self.ollama, wert("CONFIG"), str(bild), "neues 90er Outfit", "Neu", True)
        finally:
            pl.hochladen = alt
        anw = erg["anweisung"]
        self.assertIn("change only the clothing", anw)
        self.assertIn("same multi-view layout", anw)
        self.assertNotIn("Full body visible", anw)
        body = [x for n, x in self.maestro.aufrufe if n == "get_creation_context"][0]["body"]
        self.assertEqual(body["resolution"], "1008x672")
        self.assertEqual(body["params"]["video_prompt_type"], "KI", "Ohne KI ignoriert FLUX das Ausgangsbild")


class Maestro43Test(Basis):
    """v1.14.0: Self Refiner, Maestro-Rejoin, Kandinsky (nur simuliert)."""

    def test_self_refiner_im_kontext(self):
        import planung, planer as pl
        alt = pl.hochladen
        pl.hochladen = lambda mcp, pfad, melden=None: "asset"
        self.maestro.antworten["get_creation_context"] = {"context_id": "C1"}
        try:
            for an in (False, True):
                p = self.projekt(art="kurzfilm", bilder=[], self_refiner=an, modell="h3_omni_pruned", briefing="Test")
                planung.kontext_holen(p)
                body = [x for n, x in self.maestro.aufrufe if n == "get_creation_context"][-1]["body"]
                self.assertEqual("video_self_refiner" in body["params"], an)
            self.maestro.fehler["get_creation_context"] = "unknown param video_self_refiner"
            with self.assertRaises(planung.MaestroFehler) as e:
                planung.kontext_holen(p)
            self.assertIn("Self Refiner", str(e.exception))
        finally:
            pl.hochladen = alt

    def test_maestro_rejoin(self):
        import nachbearbeitung, schutz
        schutz._OPS.pop("api.post_director_pipelines_by_pid_rejoin", None)
        p = self.projekt(job_id="PJ1")
        self.maestro.antworten["execute_operation"] = {"result": {"filename": "F:/out/PJ1_joined.mp4"}}
        nachbearbeitung.maestro_rejoin()
        op = [a for n, a in self.maestro.aufrufe if n == "execute_operation"][-1]
        self.assertEqual(op["operation_id"], "api.post_director_pipelines_by_pid_rejoin")
        self.assertEqual(op["path_params"], {"pid": "PJ1"})
        self.assertNotIn("body", op)
        self.assertEqual(wert("AKTUELL")["maestro_rejoins"][-1]["datei"], "PJ1_joined.mp4")
        wert("AKTUELL")["verwaist"] = True
        with self.assertRaises(nachbearbeitung.MaestroFehler):
            nachbearbeitung.maestro_rejoin()
        wert("AKTUELL")["verwaist"] = False
        self.maestro.fehler["execute_operation"] = "binary transfers are not supported"
        with self.assertRaises(nachbearbeitung.MaestroFehler) as e:
            nachbearbeitung.maestro_rejoin()
        self.assertIn("4.3.0", str(e.exception))

    def test_kandinsky_als_methode(self):
        import export
        o = export.optionen_pruefen({"hochskalieren": "kandinsky_video_2x"})
        self.assertEqual(o["hochskalieren"], "kandinsky_video_2x")
        html = (BASIS / "static" / "index.html").read_text(encoding="utf-8")
        self.assertIn('value="kandinsky_video_2x"', html)
        self.assertIn('id="rejoinKnopf"', html)
        self.assertLess(html.index('id="selfRefiner"'), html.index("<script>"))


class Layout115Test(Basis):
    """v1.15.0: Jede ID nur einmal, jede vom Skript benutzte ID existiert; Kurzstand fuer die Kopfzeile."""

    def test_ids_eindeutig_und_vorhanden(self):
        import collections
        html = (BASIS / "static" / "index.html").read_text(encoding="utf-8")
        i = html.index('<script src="/static/versionen.js">')
        ids = re.findall(r'\sid="([^"]+)"', html[:i])
        doppelt = [k for k, c in collections.Counter(ids).items() if c > 1]
        self.assertEqual(doppelt, [], "Doppelte IDs – ein Knopf waere wirkungslos")
        benutzt = set(re.findall(r"\$\('([A-Za-z0-9_]+)'\)", html[i:]))
        dynamisch = {"wsDl", "reiheOk", "reiheStart", "benchOk", "benchStart"}      # werden erst vom Skript erzeugt
        self.assertEqual(sorted(benutzt - set(ids) - dynamisch), [])
        for knopf in ("cfgSpeichernKnopf", "speichernKnopf", "planKnopf", "renderKnopf", "unterreiter", "projektKopf"):
            self.assertIn(f'id="{knopf}"', html)

    def test_arbeitsanzeige_beim_neuladen(self):
        aufgabe = wert("AUFGABE")
        vorher = aufgabe.copy()
        self.addCleanup(aufgabe.update, vorher)
        for art in ("analyse", "prompts", "plan", "pruefen", "test"):
            aufgabe.update(art=art, laeuft=True)
            self.assertEqual(self.holen("/api/stand")["arbeit"], art)
            aufgabe.update(laeuft=False, fehler="Testfehler")
            self.assertEqual(self.holen("/api/stand")["arbeit"], "")

    def test_lernwerte_nur_bestaetigt_loeschen(self):
        import lernzeit
        lernzeit.merken({"art":"plan","gpu":"Test 145"},42)
        self.senden("/api/zeitstatistik/reset",{},erwarte=400)
        self.assertTrue(any(z["sek"]==42 for z in self.holen("/api/zeitstatistik")))
        self.senden("/api/zeitstatistik/reset",{"bestaetigt":True})
        self.assertEqual(self.holen("/api/zeitstatistik"),[])

    def test_stand_fuer_kopfzeile(self):
        self.projekt(name="Shockwave", status="wartet_auf_ok", exporte=[{"video": "a.mp4"}])
        r = self.holen("/api/stand")
        self.assertEqual((r["name"], r["status_de"], r["clips"], r["exporte"]), ("Shockwave", "wartet auf Freigabe", 3, 1))


class GrafikTest(Basis):
    """v1.16.0: Wellenform, Clip-Vorschaubild, Zeitleisten-Daten (mit echtem ffmpeg, falls vorhanden)."""

    def _clips(self, pid, fehlt=()):
        aus = self.tmp / "ausgabe"
        for i in range(3):
            if i in fehlt:
                continue
            subprocess.run([ffmpeg(), "-loglevel", "error", "-y", "-f", "lavfi", "-i", "testsrc=size=160x90:rate=12",
                            "-t", "2", "-pix_fmt", "yuv420p", str(aus / f"{pid}_c{i}.mp4")], check=True)
            (aus / f"{pid}_c{i}.meta.json").write_text(json.dumps(
                {"director_pipeline_id": pid, "director_artifact_kind": "clip", "director_clip_index": i}))
        return aus

    def test_wellenform_und_zwischenspeicher(self):
        if not ffmpeg():
            self.skipTest("ffmpeg nicht installiert")
        import grafik
        song = self.tmp / "song.wav"
        subprocess.run([ffmpeg(), "-loglevel", "error", "-y", "-f", "lavfi", "-i", "sine=f=220:d=3", str(song)], check=True)
        w = grafik.wellenform(wert("CONFIG"), song, punkte=50)
        self.assertAlmostEqual(w["dauer"], 3.0, delta=0.1)
        self.assertEqual(len(w["spitzen"]), 50)
        self.assertEqual(max(w["spitzen"]), 1.0)
        self.assertEqual(grafik.wellenform(wert("CONFIG"), song, punkte=50), w)      # aus dem Zwischenspeicher

    def test_zeitleiste_waehrend_des_renderns(self):
        if not ffmpeg():
            self.skipTest("ffmpeg nicht installiert")
        self._clips("ZL1", fehlt=(2,))                     # Clip 3 noch nicht fertig: darf nicht stoeren
        self.projekt(job_id="ZL1", art="kurzfilm",
                     clips_anzeige=[{"nr": i + 1, "label": f"T{i}", "abschnitt": "Refrain" if i else "Intro"} for i in range(3)])
        d = self.holen("/api/zeitleiste")
        self.assertEqual(d["dateien"], {"1": "ZL1_c0.mp4", "2": "ZL1_c1.mp4"})
        self.assertEqual([c["abschnitt"] for c in d["clips"]], ["Intro", "Refrain", "Refrain"])
        self.assertEqual((d["clips"][1]["start"], d["clips"][1]["ende"]), (3.0, 6.0))
        self.assertIsNone(d["welle"])                       # Kurzfilm: kein Song
        bild = self.holen("/api/clipbild?name=ZL1_c0.mp4")
        self.assertTrue(bild[:3] == b"\xff\xd8\xff", "JPG erwartet")

    def test_originale_tolerant(self):
        import schnitt
        aus = self.tmp / "ausgabe"
        (aus / "T_c1.mp4").write_bytes(b"x")
        (aus / "T_c1.meta.json").write_text(json.dumps({"director_pipeline_id": "T", "director_artifact_kind": "clip",
                                                        "director_clip_index": 1}))
        self.assertEqual(schnitt.originale({"job_id": "T"}, aus), {1: "T_c1.mp4"})
        with self.assertRaises(MaestroFehler):           # lokale_clips bleibt streng
            schnitt.lokale_clips({"job_id": "T", "fenster": [{}, {}]}, aus)


class TestVarianteTest(Basis):
    """v1.16.1: Testlauf mit eigener Aufloesung, Self Refiner und festem Seed."""

    def test_variante_im_kontext(self):
        import render, planer as pl
        alt, alt_plan = pl.hochladen, pl.plan_bauen
        pl.hochladen = lambda mcp, pfad, melden=None: "asset"
        pl.plan_bauen = lambda kontext, tf, prompts: {"clips": prompts}
        self.maestro.antworten["get_creation_context"] = {"context_id": "C1", "timeline": {"windows": [
            {"id": "w1", "index": 1, "start_seconds": 0, "end_seconds": 5, "duration_frames": 120}]}}
        self.maestro.antworten["prepare_authored_generation"] = {"prepared_id": "P1"}
        try:
            self.projekt(bilder=[], briefing="Test", prompts=[{"video_prompt": "[Shot 1] Tom sings. Final state: Tom stands."}],
                         fenster=[{"index": 1, "start_seconds": 0, "end_seconds": 5}], modell="minimax_h3_ref2va_fused_turbo")
            render.testlauf_vorbereiten(1, False, "1152x640", True, 4242)
            body = [x for n, x in self.maestro.aufrufe if n == "get_creation_context"][-1]["body"]
            self.assertEqual(body["resolution"], "1152x640")
            self.assertEqual(body["params"]["video_self_refiner"], 1)
            self.assertNotIn("seed", body["params"])        # Director wuerfelt selbst (seed=-1 fest)
            self.assertEqual(render.TEST["variante"], {"aufloesung": "1152x640", "self_refiner": True, "seed": None, "dauer": 5.0})
            render.testlauf_vorbereiten(1, False)                       # ohne Angaben: wie bisher kleinste Aufloesung
            body = [x for n, x in self.maestro.aufrufe if n == "get_creation_context"][-1]["body"]
            self.assertNotIn("seed", body["params"])
            self.assertNotIn("video_self_refiner", body["params"])
        finally:
            pl.hochladen, pl.plan_bauen = alt, alt_plan


class TestlaufNebenfigurenTest(Basis):
    """v1.21.3: Der Testlauf setzt wie der Nachdreh Nebenfiguren (mit Gruppen-Unschaerfe) frisch in den Prompt ein."""

    def test_nebenfiguren_im_test(self):
        import render, planer as pl, steckbrief as sb
        alt, alt_plan = pl.hochladen, pl.plan_bauen
        pl.hochladen = lambda mcp, pfad, melden=None: "asset"
        gesendet = []
        pl.plan_bauen = lambda kontext, tf, prompts: gesendet.append(prompts) or {"clips": prompts}
        self.maestro.antworten["get_creation_context"] = {"context_id": "C1", "timeline": {"windows": [
            {"id": "w1", "index": 1, "start_seconds": 0, "end_seconds": 10, "duration_frames": 240}]}}
        self.maestro.antworten["prepare_authored_generation"] = {"prepared_id": "P1"}
        try:
            self.projekt(bilder=[], briefing="Party", fenster=[{"index": 1, "start_seconds": 0, "end_seconds": 10}],
                         prompts=[{"video_prompt": "[Shot 1] Wide shot: Tom welcomes the Party Friends at the door. Final state: all inside."}],
                         nebenfiguren={"Party Friends": "eight adults in knitted sweaters and jeans, no Santa hats"},
                         modell="minimax_h3_ref2va_fused_turbo")
            render.testlauf_vorbereiten(1, False, "960x544", True)
            prompt = gesendet[-1][0]["video_prompt"]
            self.assertIn(sb.MARKE_NEBEN, prompt)
            self.assertIn("no Santa hats", prompt)
            self.assertIn(sb.MARKE_NEBEN, render.TEST["prompt"])
            self.assertTrue(any(z[0] == "Feste Beschreibungen" for z in render.TEST["tabelle"]))
        finally:
            pl.hochladen, pl.plan_bauen = alt, alt_plan


class SeitenUndTischTest(unittest.TestCase):
    """v1.26.0: Bildseiten zwischen Clips, Sitzen im Tisch, Einschub beim Schnitt."""
    N = ["Raven", "Viktor"]

    def test_seiten_erkannt(self):
        import pruefung
        s = pruefung.seiten("Viktor stands just inside the arched doorway on the left side of the frame; "
                            "Raven stands on the right side of the frame. The mirror hangs on the right", self.N)
        self.assertEqual(s, {"Viktor": "left", "Raven": "right"})
        self.assertEqual(pruefung.seiten("Raven on the left nearest the candelabra, Viktor on her right", self.N),
                         {"Raven": "left", "Viktor": "right"})

    def test_seiten_sprung(self):
        import pruefung
        p = ("Inside the hall. Opening state (continues from the previous clip): Viktor on the left side of the frame; "
             "Raven on the right side of the frame. Raven stands at the fireplace on the left side of the frame. [Shot 2] x.")
        self.assertEqual(pruefung.seiten_sprung(p, self.N), "Raven")
        self.assertEqual(pruefung.seiten_sprung(p.replace("stands at", "walks across to the other side to"), self.N), "")
        self.assertIn("seite", [w["regel"] for w in pruefung.vorbeugung(p, self.N)])

    def test_seiten_fehlen(self):
        import pruefung
        p = ("Inside. Opening state (continues from the previous clip): Raven at the table looking at Viktor; Viktor in the "
             "doorway. Viktor walks toward Raven at the table. [Shot 2] x.")
        self.assertTrue(pruefung.seiten_fehlen(p, self.N))
        self.assertFalse(pruefung.seiten_fehlen(p.replace("walks toward Raven", "walks on the left toward Raven"), self.N))

    def test_tisch_warnung_und_korrektur(self):
        import pruefung
        p = "Inside. Raven and Viktor sit side by side on the same bench at the table. [Shot 2] x."
        self.assertIn("tisch", [w["regel"] for w in pruefung.vorbeugung(p, self.N)])
        neu = pruefung.korrigieren(p, ["tisch"])["prompt"]
        self.assertIn("never passing through the table", neu)
        self.assertNotIn("tisch", [w["regel"] for w in pruefung.vorbeugung(neu, self.N)])

    def test_feste_moebel_in_allen_clips(self):
        import steckbrief as sb
        p = {"orte_auto": {"Halle": "stone hall with a long wooden table", "Strand": "beach"}}
        pr = [{"video_prompt": "[Shot 1] Inside the Halle. Raven stands. [Shot 2] x."},
              {"video_prompt": "[Shot 1] Inside the Halle. Both sit on the bench at the table. [Shot 2] x."},
              {"video_prompt": "[Shot 1] Inside the Strand. Raven walks. [Shot 2] x."}]
        self.assertTrue(sb.moebel_alle(pr, p))
        sb.moebel_alle(pr, p)   # idempotent
        self.assertEqual(pr[0]["video_prompt"].count(sb.MARKE_MOEBEL), 1)
        self.assertIn("bench", pr[0]["video_prompt"])
        self.assertNotIn(sb.MARKE_MOEBEL, pr[2]["video_prompt"])

    def test_ort_aus_bild_und_einzelner_baum(self):
        import steckbrief as sb
        p = {"orte_auto": {"Markt (fest)": "links der Stand mit Theke und Lichterketten, hinten der große Christbaum"},
             "bilder": [{"rolle": "scene", "label": "Markt", "steckbrief": "Snowy night market square with a tall lit Christmas tree."}]}
        self.assertEqual(list(sb.orte(p)), ["Markt"])
        p["orte_auto"]["Bar"] = "Eine Bar mit der Theke links und den Hockern rechts"
        satz = sb.szenen_satz("A wide shot of the stall.", sb.orte(p))
        self.assertIn("Snowy night market", satz)
        self.assertNotIn("Theke", satz)
        self.assertEqual(sb.einzelstuecke("a single small decorated fir tree at the counter; a single candelabra"),
                         ["small decorated fir tree", "candelabra"])

    def test_seiten_relativ_und_tischende(self):
        import pruefung
        n = ["Michael"]
        self.assertEqual(pruefung.seiten("Michael stands at the left end of the table on the right side of the frame", n),
                         {"Michael": "right"})
        self.assertEqual(pruefung.seiten("Michael at the table, his left arm around one friend on his left", n), {})
        self.assertNotIn("ablegen", [w["regel"] for w in pruefung.vorbeugung(
            "[Shot 1] Michael puts his left arm around the shoulders of a friend on the bench. [Shot 2] x.", n)])

    def test_fluss_ausschnitt_und_bewegung(self):
        import steckbrief as sb, pruefung
        vorher = "[Shot 1] Michael at the table. [Shot 2] At 00:05.000, the camera pushes in to a close-up. Final state: Michael walking left across the square."
        p = {"bilder": [{"rolle": "character", "label": "Michael", "steckbrief": "red cap"}]}
        jetzt = sb.uebergabe_einfuegen("[Shot 1] Wide shot. Michael stands at the stall. [Shot 2] x.", vorher, p)
        self.assertIn("the previous clip ended on a close-up", jetzt)
        regeln = [w["fund"] for w in pruefung.fluss(jetzt)]
        self.assertEqual(len(regeln), 2)   # Ausschnitt-Sprung + abgerissene Bewegung
        flies = sb.uebergabe_einfuegen("[Shot 1] Close-up. Michael, still walking left, grins. [Shot 2] x.", vorher, p)
        self.assertEqual(pruefung.fluss(flies), [])
        self.assertEqual(pruefung.fluss(jetzt.replace("[Shot 1] ", "[Shot 1] Cut: ")), [])

    def test_gesang_und_figur_einzeln(self):
        import steckbrief as sb
        p = {"art": "musikvideo", "bilder": [{"rolle": "character", "label": "Michael", "steckbrief": "red cap"}],
             "ausrichtung": {"zeilen": [{"start": 2.0, "ende": 6.0, "sicher": True}]}}
        pr = [{"video_prompt": "[Shot 1] Michael walks to the table. Final state: Michael at the table. [Shot 2] x."},
              {"video_prompt": "[Shot 1] Michael sings softly. Final state: y. [Shot 2] x."},
              {"video_prompt": "[Shot 1] Michael waits. Final state: z. [Shot 2] x."}]
        fenster = [{"start_seconds": 0, "end_seconds": 9}, {"start_seconds": 0, "end_seconds": 9}, {"start_seconds": 9, "end_seconds": 18}]
        self.assertEqual(sb.gesang_alle(pr, fenster, p), [1])
        self.assertEqual(sb.gesang_alle(pr, fenster, p), [1])   # idempotent
        self.assertEqual(pr[0]["video_prompt"].count(sb.MARKE_GESANG), 1)
        self.assertIn("Lip-sync: Michael sings", pr[0]["video_prompt"])
        self.assertEqual(sb.einzelstuecke("the single life-size painted wooden Santa Claus figure at the stall"),
                         ["life-size painted wooden Santa Claus figure"])

    def test_neue_vorbeugung_1_27_6(self):
        import pruefung, steckbrief as sb
        regeln = lambda p: [w["regel"] for w in pruefung.vorbeugung(p, ["Michael"])]
        self.assertIn("figur_echt", regeln("[Shot 1] A single life-size painted wooden Santa Claus figure stands at the stall. [Shot 2] x."))
        self.assertNotIn("figur_echt", regeln("[Shot 1] A single life-size carved wooden Santa Claus statue on a round wooden base. [Shot 2] x."))
        self.assertIn("verneint", regeln("[Shot 1] A statue, clearly a decoration and not a person. [Shot 2] x."))
        self.assertIn("seite_relativ", regeln("[Shot 1] Michael hugs the Santa figure on his right. [Shot 2] x."))
        self.assertNotIn("seite_relativ", regeln("[Shot 1] Michael hugs one friend on his left. [Shot 2] x."))
        self.assertIn("small clusters", sb.neben_satz("the guests cheer", {"guests": "eight adults in coats"}))

    def test_vorbeugung_1_28(self):
        import pruefung, steckbrief as sb
        regeln = lambda p: [w["regel"] for w in pruefung.vorbeugung(p, ["Michael"])]
        self.assertIn("verneint", regeln("[Shot 1] Friends stand around, never in a line. [Shot 2] x."))
        self.assertIn("form", regeln("[Shot 1] Michael leans on the wooden standing table. [Shot 2] x."))
        self.assertNotIn("form", regeln("[Shot 1] Michael leans on the round wooden standing table. [Shot 2] x."))
        p = "[Shot 1] Scene (identical in every clip): Markt = square with wooden standing tables. Michael at the standing table. [Shot 2] x."
        self.assertIn("mehrzahl", regeln(p))
        statue = "[Shot 1] A single life-size carved wooden Santa Claus statue on a round wooden base at the stall. [Shot 2] x."
        self.assertIn("figur_aussehen", regeln(statue))
        self.assertIn("lage", regeln(statue))
        self.assertNotIn("lage", regeln(statue.replace("at the stall", "on the left side of the frame")))
        self.assertEqual(sb.licht_satz("Snowy night market"), "it is night in every shot and the sky stays dark")
        pr = [{"video_prompt": "[Shot 1] Inside the Markt. Michael at the standing table. [Shot 2] x."}]
        sb.moebel_alle(pr, {"orte_auto": {"Markt": "square with wooden standing tables"}})
        self.assertIn("round high wooden table", pr[0]["video_prompt"])

    def test_nebenfigur_mit_artikel(self):
        import steckbrief as sb
        satz = sb.neben_satz("the blurred Market Friends throw their arms up", {"the Market Friends": "eight adults in coats"})
        self.assertIn("the Market Friends = eight adults", satz)

    def test_studio_anfang_und_zeitlupe(self):
        import anfang
        weiss, ort = bytes([235]) * (48 * 27), bytes([60, 70, 80]) * (48 * 9)
        bilder = [weiss] * 25 + [ort] * 26
        b = anfang.bewerten(bilder)
        self.assertEqual((b["art"], b["bis"]), ("studio", 2.5))
        self.assertIsNone(anfang.bewerten([ort] * 51))
        self.assertIn("minterpolate", anfang.filter_text({**b, "schnitt_danach": 8.0}))
        self.assertIn("tpad", anfang.filter_text({**b, "schnitt_danach": 3.5}))   # zu langsam -> Standbild
        self.assertIn("tpad", anfang.filter_text(b))

    def test_song_abschnitte_aus_liedtext(self):
        import grafik
        z = [("Verse 1", 36, 60), ("Chorus 1", 61, 90), ("Verse 2", 105, 130), ("Chorus 3", 131, 160)]
        p = {"ausrichtung": {"zeilen": [{"abschnitt": a, "typ": a.split()[0], "start": s, "ende": e, "sicher": True} for a, s, e in z]},
             "suno": {"abschnitte": [{"name": "Chorus 3", "tag": "Final Chorus", "typ": "Chorus"}]}}
        ab = grafik.song_abschnitte(p, 170)
        self.assertEqual([a["name"] for a in ab], ["Intro", "Verse 1", "Chorus 1", "Instrumental", "Verse 2", "Final Chorus", "Outro"])
        self.assertEqual(ab[0]["start"], 0.0)
        self.assertEqual(ab[-1]["ende"], 170)
        self.assertEqual(grafik.song_abschnitte({**p, "ausschnitt": [[0, 60]]}, 170), [])

    def test_einschub_nur_fuer_gemessene_fassung(self):
        import nachbearbeitung
        clips = [{"nr": 22, "datei": Path("a.mp4"), "dauer": 10.0}, {"nr": 23, "datei": Path("b.mp4"), "dauer": 10.0}]
        pr = {"einschuebe": {"22": {"ab": 7.0, "quelle": 21, "quelle_ab": 3.6, "fuer_datei": "b.mp4"}}}
        self.assertEqual(nachbearbeitung.einschuebe_setzen(pr, clips, lambda *a: None), 1)
        self.assertEqual(clips[1]["einschub"]["datei"], Path("a.mp4"))
        clips[1].pop("einschub")
        pr["einschuebe"]["22"]["fuer_datei"] = "andere.mp4"
        self.assertEqual(nachbearbeitung.einschuebe_setzen(pr, clips, lambda *a: None), 0)
        self.assertNotIn("einschub", clips[1])


class Bildmodell143Test(Basis):
    def setUp(self):
        super().setUp()
        self.klein = "flux2_klein_9b"
        self.qwen = "qwen_image_edit_plus2_20B"
        self.nunchaku = "qwen_image_edit_plus_20B_nunchaku_r128_"
        self.angebot = [self.klein, "flux2_klein_4b", "z_image", self.nunchaku+"int4",
                        self.nunchaku+"fp4", "qwen_image_edit_2511_20B_fp8_lightning_4step",
                        "flux2_dev", "flux2_dev_nvfp4", "qwen_image_2512_20B", "flux_krea",
                        "flux_dev_kontext", self.qwen, "qwen_image_edit_20B_gguf_q4_k_m"]

    def tipp(self, vram=8, ram=32, gpu="NVIDIA GeForce RTX 4060", ziel="image.generate", ids=None, lokal=()):
        import hardware
        modelle = [dict(model_type=k, name=k, workflows=[ziel], is_downloaded=k in lokal)
                   for k in (self.angebot if ids is None else ids)]
        return hardware.bildempfehlung(dict(gpu=gpu,ram_gb=ram,vram_gb=vram),ziel,modelle)

    def test_grenzen(self):
        for vram, stufe, erzeugen, bearbeiten in [
                (6,"Einstieg",self.klein,self.klein),(9.9,"Einstieg",self.klein,self.klein),
                (10,"Mittel",self.klein,self.klein),(13.9,"Mittel",self.klein,self.klein),
                (14,"Stark","qwen_image_2512_20B",self.qwen),(21.9,"Stark","qwen_image_2512_20B",self.qwen),
                (22,"Sehr stark","flux2_dev",self.qwen)]:
            for ziel, erwartet in [("image.generate",erzeugen),("image.edit",bearbeiten)]:
                tipp=self.tipp(vram,ziel=ziel)
                self.assertEqual((tipp["stufe"],tipp["empfohlen"]),(stufe,erwartet))
                self.assertNotEqual(tipp["alternative"],erwartet)
                self.assertFalse(tipp["getestet"])

    def test_hardware(self):
        self.assertTrue(self.tipp()["getestet"])
        self.assertTrue(self.tipp()["auslagerung"])
        for gpu in ("", "unbekannt", "AMD Radeon RX 7900"):
            self.assertFalse(self.tipp(gpu=gpu))
        for vram in (0,5.9,None,"defekt"):
            self.assertFalse(self.tipp(vram))
        self.assertFalse(self.tipp(gpu="RTX 3060")["getestet"])
        self.assertFalse(self.tipp(ram=64)["getestet"])

    def test_blackwell(self):
        for gpu in ("RTX 2080 Ti","RTX 3090","RTX 4090","RTX A5000","RTX 5000 Ada Generation"):
            self.assertEqual(self.tipp(24,gpu=gpu)["empfohlen"],"flux2_dev")
            self.assertNotIn("nvfp4",self.tipp(24,gpu=gpu).get("alternative",""))
            self.assertEqual(self.tipp(gpu=gpu,ziel="image.edit")["alternative"],self.nunchaku+"int4")
            self.assertNotIn("empfohlen",self.tipp(24,gpu=gpu,ids=["flux2_dev_nvfp4"]))
        self.assertEqual(self.tipp(32,gpu="NVIDIA GeForce RTX 5090")["empfohlen"],"flux2_dev_nvfp4")
        self.assertEqual(self.tipp(gpu="RTX 5060 Laptop GPU",ziel="image.edit")["alternative"],self.nunchaku+"fp4")

    def test_ram(self):
        for ram in (None,16,31.9):
            for vram in (8,12,16,24):
                for ziel in ("image.generate","image.edit"):
                    tipp=self.tipp(vram,ram,"RTX 5090",ziel)
                    for key in ("empfohlen","alternative"):
                        mid=tipp.get(key,"")
                        self.assertFalse(mid.startswith("flux2_dev"))
                        self.assertTrue("20B" not in mid or "int4" in mid or "gguf_q4" in mid)
        self.assertEqual(self.tipp(12,ziel="image.edit")["alternative"],"qwen_image_edit_2511_20B_fp8_lightning_4step")

    def test_installation(self):
        tipp=self.tipp(lokal=["z_image"])
        self.assertEqual(tipp["empfohlen"],"z_image")
        self.assertFalse(tipp["getestet"])
        self.assertTrue(tipp["alternative_getestet"])
        self.assertEqual(self.tipp(16,ids=[self.klein])["empfohlen"],self.klein)
        self.assertNotIn("empfohlen",self.tipp(ids=[]))
        self.assertNotIn("empfohlen",self.tipp(ids=["fibo","krea2","flux3_klein","hidream","ming","neues_modell"]))

    def test_werkstatt(self):
        from unittest.mock import patch
        modelle=[dict(model_type=k,name=n,is_downloaded=True,workflows=[w])
                 for k,n,w in [(self.klein,"Flux (Gated)","image.generate"),
                               ("z_image","Z-Image Turbo (Experimental)","image.generate"),
                               ("flux2_klein_4b","Flux 4B","image.generate"),
                               (self.nunchaku+"int4","Qwen INT4","image.edit")]]
        self.maestro.antworten["get_creation_defaults"]={"models":modelle}
        with patch("benchmark.hardware",return_value=dict(gpu="RTX 4060",vram_gb=8,ram_gb=32)):
            r=self.senden("/api/werkstatt/faehigkeiten")
        f={x["id"]:x for x in r["funktionen"]}
        self.assertEqual(f["image.generate"]["empfohlen"],"flux2_klein_4b")
        self.assertEqual(len(f["image.generate"]["installiert"]),3)
        self.assertIsNone(f["image.generate"]["alternative"])
        self.assertEqual(f["image.edit"]["empfohlen"],self.nunchaku+"int4")
        self.assertEqual(f["audio.speech"]["empfohlen"],"qwen3_tts_voicedesign")
        self.assertEqual(self.maestro.namen(),["get_creation_defaults"])


class HardwareEmpfehlungTest(unittest.TestCase):
    def test_stufen(self):
        import hardware as hwm
        self.assertEqual(hwm.empfehlung({"gpu": "RTX 4060", "vram_gb": 8, "ram_gb": 32})["stufe"], "Einstieg")
        self.assertEqual(hwm.empfehlung({"gpu": "RTX 4060", "vram_gb": 8, "ram_gb": 32})["werte"]["ollama_modell"], "qwen3:8b")
        self.assertEqual(hwm.empfehlung({"gpu": "RTX 4070", "vram_gb": 12, "ram_gb": 32})["werte"]["ollama_modell"], "qwen3:14b")
        self.assertTrue(hwm.empfehlung({"gpu": "RTX 4080", "vram_gb": 16, "ram_gb": 64})["werte"]["self_refiner_standard"])
        self.assertEqual(hwm.empfehlung({"gpu": "RTX 4090", "vram_gb": 24, "ram_gb": 64})["werte"]["ollama_modell"], "qwen3:30b")
        self.assertEqual(hwm.empfehlung({"gpu": "unbekannt", "vram_gb": 0, "ram_gb": 16})["stufe"], "Nicht geeignet")
        v = hwm.vergleich({"ollama_modell": "qwen3:8b", "whisper_modell": "large-v3-turbo", "vram_gb": 8, "ram_gb": 32,
                           "self_refiner_standard": False}, hwm.empfehlung({"gpu": "RTX 4060", "vram_gb": 8, "ram_gb": 32}))
        self.assertFalse(any(z["anders"] for z in v))
        self.assertTrue(hwm.ist_installiert("qwen3:8b", ["qwen3:8b"]))
        v = hwm.vergleich({"ollama_modell": "qwen3:8b", "whisper_modell": "large-v3-turbo", "vram_gb": 8, "ram_gb": 32,
                           "self_refiner_standard": False}, hwm.empfehlung({"gpu": "RTX 4060", "vram_gb": 8, "ram_gb": 32}))
        self.assertFalse(any(z["anders"] for z in v))   # staerkeres Whisper wird nicht zurueckgestuft


class FehlervorbeugungTest(unittest.TestCase):
    def test_anfang_schnitt_und_ruhe(self):
        import anfang
        n = anfang.B * anfang.H
        leer = [bytes([90]) * n] * 10
        szene = [bytes([(i * 7 + k) % 200 for i in range(n)]) for k in range(26)]
        self.assertEqual(anfang.bewerten(leer + szene)["art"], "schnitt")
        self.assertIsNone(anfang.bewerten(szene + szene[-1:] * 10))

    def test_vorbeugung(self):
        import pruefung as p
        r = lambda t: [w["regel"] for w in p.pruefen(t, 10, "16:9", ["Raven", "Viktor"])]
        self.assertIn("spur", r("[Shot 1] Viktor walks in, dark red earth clinging to his soles. Final state: x."))
        self.assertIn("spiegel", r("[Shot 1] The reflection shows Raven and Viktor. Final state: x."))
        self.assertIn("ablegen", r("[Shot 1] Raven lays the rose on the floor. Final state: x."))
        self.assertNotIn("spur", r("[Shot 1] Red clay clings to his soles, the floor itself stays clean. Final state: x."))
        neu = p.korrigieren("[Shot 1] Viktor walks in, mud on his boots. Final state: x.", ["spur"])["prompt"]
        self.assertIn("the floor itself stays clean", neu)

    def test_einzelstuecke(self):
        import steckbrief as sb
        self.assertEqual(sb.einzelstuecke("holds a single heavy black iron candelabra and a single rose; a single gold mirror"),
                         ["candelabra", "mirror"])


class NachdrehVorlageTest(unittest.TestCase):
    def test_vorlage(self):
        import nachdreh
        p = {"nachdreh_vorlagen": {"4": {"prompt": "[Shot 1] neu", "problem": "Lehmspur"}, "5": {"prompt": " "}}}
        self.assertEqual(nachdreh.vorlage(p, 4)["problem"], "Lehmspur")
        self.assertEqual(nachdreh.vorlage(p, 5), {})
        self.assertEqual(nachdreh.vorlage({}, 1), {})


class HaltungUebergabeTest(unittest.TestCase):
    PROJ = {"bilder": [{"label": "Raven", "rolle": "character", "steckbrief": "long black hair"},
                       {"label": "Viktor", "rolle": "character", "steckbrief": "goatee"},
                       {"label": "Halleruhig", "rolle": "scene", "steckbrief": "stone hall"},
                       {"label": "Kapelle", "rolle": "scene", "steckbrief": "chapel ruin"}]}

    def test_uebergabe_gleicher_ort(self):
        import steckbrief as sb
        p = [{"video_prompt": "[Shot 1] Inside the Halleruhig. Raven and Viktor sit down. Final state: Raven and Viktor seated at the table."},
             {"video_prompt": "[Shot 1] Inside the Halleruhig. Close-up of their hands. Final state: both seated, hands touching; props unchanged."},
             {"video_prompt": "[Shot 1] Inside the Kapelle. Raven and Viktor walk in. Final state: both stand."}]
        for x in p:
            x["video_prompt"] = sb.alles_einfuegen(x["video_prompt"], self.PROJ)
        self.assertEqual(sb.uebergaben_alle(p, self.PROJ), 1)
        self.assertIn("Opening state (continues from the previous clip): Raven and Viktor seated at the table.", p[1]["video_prompt"])
        self.assertNotIn("Opening state", p[2]["video_prompt"])      # Ortswechsel = Schnitt
        vorher = [x["video_prompt"] for x in p]
        sb.uebergaben_alle(p, self.PROJ)
        self.assertEqual(vorher, [x["video_prompt"] for x in p])     # idempotent

    def test_haltung_sprung(self):
        import pruefung as pr
        t = "[Shot 1] Opening state (continues from the previous clip): both seated at the table. Raven walks to the mirror. Final state: x."
        self.assertEqual(pr.haltung_sprung(t), "walks")
        self.assertEqual(pr.haltung_sprung(t.replace("Raven walks", "Raven rises and walks")), "")


class PlanAbgelaufenTest(unittest.TestCase):
    def test_erkennung(self):
        import render
        self.assertTrue(render.PLAN_WEG.search('{"detail": "Prepared plan is unavailable or expired; prepare a new revision before submitting."}'))
        self.assertFalse(render.PLAN_WEG.search("Connection reset by peer"))


class HaendeTest(unittest.TestCase):
    def test_hand_konflikt(self):
        import pruefung as p
        self.assertEqual(p.hand_konflikt("Raven holds a rose in her left hand. They stand hand in hand.")["art"], "unklar")
        self.assertEqual(p.hand_konflikt("The rose in her left hand; her left hand holds Viktor's right hand.")["art"], "gleich")
        self.assertIsNone(p.hand_konflikt("The rose in her right hand (outer hand); her left hand holds Viktor's right hand; hand in hand."))
        self.assertIsNone(p.hand_konflikt("Raven holds a rose in her left hand and smiles."))


class PaarTest(unittest.TestCase):
    def test_couple_wird_zu_namen(self):
        import pruefung as p
        t = "[Shot 1] Raven and Tom stand in the ruin. The couple slowly embraces, a couple of petals fall. Final state: the couple's hands touch."
        w = [x for x in p.pruefen(t, 10, "16:9", ["Raven", "Tom"]) if x["regel"] == "paar"]
        self.assertTrue(w and w[0]["korrigierbar"])
        neu = p.korrigieren(t, ["paar"], None, ["Raven", "Tom"])["prompt"]
        self.assertIn("Raven and Tom slowly embrace,", neu)
        self.assertIn("Raven and Tom's hands", neu)
        self.assertIn("a couple of petals", neu)

    def test_drei_figuren_nicht_automatisch(self):
        import pruefung as p
        w = [x for x in p.pruefen("The couple dances.", 10, "16:9", ["A", "B", "C"]) if x["regel"] == "paar"]
        self.assertTrue(w and not w[0]["korrigierbar"])


class NebenfigurenGenauTest(unittest.TestCase):
    """v1.21.4: Gruppen mit genauer Zahl, Einzelne/Tiere mit „A single …“, Zahl geht an Ollama."""

    def test_zahl_und_einzeln(self):
        import steckbrief as sb
        p = {"prompts": [{"video_prompt": "Chris welcomes a lively group of eight Party Friends."},
                         {"video_prompt": "The 8 Party Friends dance."}, {"video_prompt": "two Party Friends clap"}]}
        self.assertEqual(sb.gruppen_anzahl(p, "Party Friends"), 8)
        self.assertEqual(sb.gruppen_anzahl({"prompts": []}, "Party Friends", "Zehn beste Freunde"), 0)
        self.assertEqual(sb._einzeln_sichern("Ginger Tabby Cat", "A small ginger tabby cat"), "A single small ginger tabby cat")
        self.assertEqual(sb._einzeln_sichern("Auntie", "older aunt"), "A single older aunt")
        self.assertEqual(sb._einzeln_sichern("Party Friends", "Eight adults in sweaters"), "Eight adults in sweaters")
        self.assertEqual(sb._einzeln_sichern("Cat", "A single cat"), "A single cat")

    def test_zahl_an_ollama(self):
        import steckbrief as sb
        gesehen = []

        class O:
            def json_chat(self, system, nutzer, schema, **k):
                gesehen.append(system)
                return {"aussehen": "Eight adults, four men and four women, in knit sweaters"}
        t = sb.nebenfigur_uebersetzen(O(), "Party Friends", "Gruppe bester Freunde", ["Chris"], 8)
        self.assertIn("exactly 8 people", gesehen[-1])
        self.assertIn("hat or accessory", gesehen[-1])
        self.assertTrue(t.startswith("Eight adults"))


class NamenMehrteiligTest(unittest.TestCase):
    """v1.16.3: mehrteilige Figurennamen werden nicht mehr fuer abgeschnitten gehalten und nicht verdoppelt."""

    def test_mehrteiliger_name(self):
        import pruefung
        n = ["Chris Santa ohne Brille"]
        p = "[Shot 1] Medium shot of Chris Santa ohne Brille dancing. Final state: Chris Santa ohne Brille stands."
        self.assertEqual(pruefung.namen_stellen(p, n), [])
        self.assertEqual(pruefung.namen_reparieren(p, n)[0], p)

    def test_verdoppelt_aufraeumen(self):
        import pruefung
        n = ["Chris Santa ohne Brille"]
        kaputt = "Shot of Chris Santa ohne Brille Santa ohne Brille Santa ohne Brille in the room, Chris waves."
        sauber, k = pruefung.namen_entdoppeln(kaputt, n)
        self.assertEqual(sauber, "Shot of Chris Santa ohne Brille in the room, Chris waves.")
        self.assertEqual(k, 1)
        repariert = pruefung.namen_reparieren(kaputt, n)[0]
        self.assertEqual(repariert, "Shot of Chris Santa ohne Brille in the room, Chris Santa ohne Brille waves.")
        self.assertEqual(pruefung.namen_reparieren(repariert, n)[0], repariert)      # bleibt stabil

    def test_einteiliger_name_wie_bisher(self):
        import pruefung
        self.assertEqual(pruefung.namen_reparieren("MrMc sings.", ["MrMcRap"])[0], "MrMcRap sings.")


class BildNachtraeglichTest(Basis):
    """v1.16.4: Ortsbild in einen fertigen Plan aufnehmen."""

    def test_ort_hinzufuegen(self):
        bild = self.tmp / "Loft.png"
        bild.write_bytes(b"x")
        self.projekt(prompts=[{"video_prompt": "[Shot 1] Chris dances. Final state: Chris stands."}])
        r = self.senden("/api/bild_hinzufuegen", {"pfad": str(bild), "rolle": "scene", "label": "Loft",
                                                  "steckbrief": "a spacious industrial loft with an open kitchen"})
        self.assertTrue(r["ok"])
        import steckbrief
        self.assertEqual(steckbrief.orte(wert("AKTUELL")), {"Loft": "a spacious industrial loft with an open kitchen"})
        neu = steckbrief.alles_einfuegen(wert("AKTUELL")["prompts"][0]["video_prompt"], wert("AKTUELL"))
        self.assertIn("Scene (identical in every clip): Loft = a spacious industrial loft", neu)
        r = self.senden("/api/bild_hinzufuegen", {"pfad": str(bild), "rolle": "scene", "label": "Loft"})   # zweimal: kein Doppel
        self.assertEqual(sum(1 for b in r["bilder"] if b["label"] == "Loft"), 1)
        self.assertIn("fehler", self.senden("/api/bild_hinzufuegen", {"pfad": str(self.tmp / "fehlt.png")}, erwarte=400))

    def test_ort_auch_in_eingaben(self):
        """v1.19.0: das nachtraeglich aufgenommene Bild steht auch in den Formulareingaben (Besetzung)."""
        import planer as pl
        bild = self.tmp / "Loft.png"
        bild.write_bytes(b"x")
        self.projekt(name="Xmas", prompts=[{"video_prompt": "[Shot 1] Chris dances. Final state: Chris stands."}])
        pl.eingaben_speichern("Xmas", {"name": "Xmas", "besetzung": {"chris.png": {"label": "Chris", "rolle": "character"}}})
        self.senden("/api/bild_hinzufuegen", {"pfad": str(bild), "rolle": "scene", "label": "Loft", "steckbrief": "loft"})
        bes = pl.eingaben_laden("Xmas")["besetzung"]
        self.assertEqual(bes[str(bild)]["rolle"], "scene")
        self.assertIn("chris.png", bes)


# ------------------------------------------------------------------ Rendern
class RenderTest(Basis):
    def test_freigabe_an_gezeigte_fassung_gebunden(self):
        self.projekt(prepared_id="NEU", status="wartet_auf_ok")
        self.senden("/api/rendern", {"bestaetigt": True, "prepared_id": "ALT"})
        a = self.warte_aufgabe()
        self.assertIn("geändert", a["fehler"])
        self.assertNotIn("submit_authored_generation", self.maestro.namen())

    def test_ohne_freigabe_kein_render(self):
        self.projekt(prepared_id="NEU", status="wartet_auf_ok")
        self.senden("/api/rendern", {"prepared_id": "NEU"}, erwarte=400)

    def test_zeitueberschreitung_fragt_nach(self):
        self.projekt(prepared_id="NEU", status="wartet_auf_ok", request_submit="submit-ALT")
        self.maestro.fehler["submit_authored_generation"] = "Zeitueberschreitung beim Warten"
        self.maestro.antworten["get_submission"] = {"job_id": "J1"}
        setze_ueberall("time", _ZeitOhneSchlaf())
        try:
            self.senden("/api/rendern", {"bestaetigt": True, "prepared_id": "NEU"})
            a = self.warte_aufgabe()
        finally:
            setze_ueberall("time", time)
        self.assertEqual(a["fehler"], "")
        nachfrage = [x for n, x in self.maestro.aufrufe if n == "get_submission"]
        self.assertEqual(nachfrage[0]["request_id"], "submit-NEU")
        self.assertEqual(wert("AKTUELL")["job_id"], "J1")


class _ZeitOhneSchlaf:
    def __getattr__(self, name):
        return getattr(time, name)

    @staticmethod
    def sleep(_):
        pass


# ------------------------------------------------------------------ Nachdreh
class NachdrehTest(Basis):
    def _maestro_vorbereiten(self):
        clips = [{"video_filename": f"clip{i + 1}.mp4", "video_prompt": "subject_definitions Subject 1 is character, who"}
                 for i in range(3)]
        self.maestro.antworten.update({
            "execute_operation": {"result": {"status": "completed", "clips": clips}},
            "inspect_take": lambda a: {"review_id": "R-" + a["body"]["asset"]["filename"]},
            "record_take_review": {"ok": True},
            "create_polish_budget": {"budget_id": "B1"},
            "polish_take": {"job_id": "N1"},
            "get_job": {"status": "completed", "output_files": ["F:\\out\\neu3.mp4"]},
        })

    def test_ablauf_pruefen_starten_fertig_verwerfen(self):
        self.projekt(job_id="P1", status="fertig")
        self._maestro_vorbereiten()
        pr = self.senden("/api/nachdreh/pruefen", {"clip_index": 2})
        self.assertIn("MrMcRap", pr["prompt"], "Eigener Prompt mit Namen statt Maestros Fassung")
        self.assertEqual(pr["budget"]["clip_benutzt"], 0)
        self.senden("/api/nachdreh/starten", {"bestaetigt": True, "kategorie": "other",
                                              "problem": "Cyntia trägt falsche Kleidung", "prompt": "[Shot 1] MrMcRap neu."})
        polish = [x for n, x in self.maestro.aufrufe if n == "polish_take"][0]
        self.assertEqual(polish["body"]["clip_index"], 2)
        st = self.holen("/api/nachdreh/status")
        self.assertEqual(st["phase"], "fertig")
        self.assertEqual(st["clip"], 3)
        # erneut pruefen: neueste Fassung + zuletzt benutzter Prompt + Budget zaehlt
        pr2 = self.senden("/api/nachdreh/pruefen", {"clip_index": 2})
        self.assertEqual(pr2["datei"], "neu3.mp4")
        self.assertEqual(pr2["prompt"], "[Shot 1] MrMcRap neu.")
        self.assertEqual(pr2["budget"]["clip_benutzt"], 1)
        self.senden("/api/nachdreh/verwerfen", {})
        self.assertEqual(wert("AKTUELL")["nachdreh"]["status"], "verworfen")

    def test_budget_aufgebraucht(self):
        self.projekt(job_id="P1", nachdreh_verlauf=[{"job_id": f"j{i}", "clip_index": 0, "status": "fertig"} for i in range(3)])
        self._maestro_vorbereiten()
        antwort = self.senden("/api/nachdreh/pruefen", {"clip_index": 0}, erwarte=409)
        self.assertIn("3×", antwort["fehler"])
        self.senden("/api/nachdreh/freigeben", {}, erwarte=400)
        wert("AKTUELL")["polish_budget_id"] = "ALT"
        self.senden("/api/nachdreh/freigeben", {"bestaetigt": True})
        self.assertEqual([], [n for n, _ in self.maestro.aufrufe if n in ("polish_take", "create_polish_budget")])
        self.assertEqual(self.senden("/api/nachdreh/pruefen", {"clip_index": 0})["budget"]["gesamt_benutzt"], 0)
        self.senden("/api/nachdreh/starten", {"bestaetigt": True, "kategorie": "other", "problem": "Cyntia trägt falsche Kleidung",
                                              "prompt": "[Shot 1] MrMcRap neu."})
        self.assertEqual("B1", [x for n, x in self.maestro.aufrufe if n == "polish_take"][0]["body"]["budget_id"])

    def test_ki_auftrag_enthaelt_regeln(self):
        self.projekt(job_id="P1")
        self._maestro_vorbereiten()
        self.senden("/api/nachdreh/pruefen", {"clip_index": 0})
        r = self.senden("/api/nachdreh/ki_auftrag", {"problem": "Falsche Kleidung bei Cyntia", "ziel": "gemini"})
        self.assertIn("STRICT RULES", r["auftrag"])
        self.assertIn("silver bomber jacket", r["auftrag"])
        self.assertIn("gemini", r["url"])


# ------------------------------------------------------------------ v1.17.0
class V117Test(Basis):
    """Nebenfiguren mit festem Aussehen, Nachdreh-Reihe, gelernte Zeiten."""

    def _christmas(self, **extra):
        return self.projekt(
            bilder=[{"label": "Chris", "rolle": "character", "steckbrief": "red Santa jacket, crown t-shirt"}],
            konzept={"figuren": [{"name": "Chris", "beschreibung": "Gastgeber"},
                                 {"name": "Party Friends", "beschreibung": "Freunde in Winterkleidung"}]},
            prompts=[{"video_prompt": "[Shot 1] Chris dances while Party Friends cheer. Final state: all dance."},
                     {"video_prompt": "[Shot 1] Chris cooks alone, no other people. Final state: Chris cooks."},
                     {"video_prompt": "[Shot 1] Chris waves at the guests. Final state: Chris waves."}], **extra)

    def test_nebenfiguren_vorschlag_speichern_einfuegen(self):
        import steckbrief
        self._christmas()
        self.ollama.antwort = {"aussehen": "eight adults in knit sweaters (green, grey) and jeans"}
        r = self.senden("/api/nebenfiguren", {"name": "Party Friends", "vorschlag": True})
        self.assertIn("knit sweaters", r["aussehen"])
        liste = self.senden("/api/nebenfiguren", {"name": "Party Friends", "aussehen": r["aussehen"]})["liste"]
        eintrag = [n for n in liste if n["name"] == "Party Friends"][0]
        self.assertEqual((eintrag["quelle"], eintrag["clips"]), ("eigen", [1]))
        self.assertNotIn("Chris", [n["name"] for n in liste], "Hauptfigur ist keine Nebenfigur")
        p = wert("AKTUELL")
        eins = steckbrief.alles_einfuegen(p["prompts"][0]["video_prompt"], p)
        self.assertIn("Other people (identical in every clip): Party Friends = eight adults in knit sweaters", eins)
        self.assertIn("only Chris wears the outfit", eins)
        self.assertEqual(steckbrief.alles_einfuegen(eins, p), eins, "idempotent")
        self.assertLess(eins.index("Fixed look"), eins.index("Other people"))
        zwei = steckbrief.alles_einfuegen(p["prompts"][1]["video_prompt"], p)
        self.assertNotIn("Other people", zwei, "nur in Clips, in denen die Nebenfigur vorkommt")
        self.senden("/api/nebenfiguren", {"name": "Chris", "aussehen": "x"}, erwarte=400)

    def test_nebenfiguren_automatisch_beim_nachdreh(self):
        self._christmas(job_id="P1", status="fertig")
        NachdrehTest._maestro_vorbereiten(self)
        self.ollama.antwort = {"aussehen": "eight adults in plain winter sweaters and jeans"}
        self.senden("/api/nachdreh/pruefen", {"clip_index": 0})
        self.senden("/api/nachdreh/starten", {"bestaetigt": True, "kategorie": "subject_identity",
                                              "problem": "Gäste tragen das Outfit von Chris",
                                              "prompt": "[Shot 1] Chris dances while Party Friends cheer."})
        polish = [x for n, x in self.maestro.aufrufe if n == "polish_take"][0]
        self.assertIn("Party Friends = eight adults in plain winter sweaters", polish["body"]["prompt"])
        self.assertIn("Party Friends", wert("AKTUELL")["nebenfiguren_auto"])

    def test_promptcheck_gruppe_ohne_aussehen(self):
        import pruefung as pc
        regeln = lambda t, neben=None: [w["regel"] for w in pc.pruefen(t, nebenfiguren=neben or {})]
        self.assertIn("nebenfigur", regeln("[Shot 1] Chris waves at the guests. Final state: Chris waves."))
        self.assertNotIn("nebenfigur", regeln("[Shot 1] Chris cooks, no other people. Final state: Chris cooks."))
        self.assertNotIn("nebenfigur", regeln("[Shot 1] Chris and the Party Friends dance. Final state: x.",
                                               {"Party Friends": "eight adults in sweaters"}))

    def test_nachdreh_reihe(self):
        self.projekt(job_id="P1", status="fertig", self_refiner=True)
        NachdrehTest._maestro_vorbereiten(self)
        plan = self.senden("/api/nachdreh/reihe_pruefen", {"clips": [3, 1, 3, 9]})
        self.assertEqual(plan["gehen"], [1, 3])
        self.assertTrue(plan["ohne_refiner"])
        self.senden("/api/nachdreh/reihe", {"bestaetigt": True, "clips": [1, 3], "problem": "kurz"}, erwarte=400)
        self.senden("/api/nachdreh/reihe", {"clips": [1, 3], "problem": "Gäste tragen das Outfit"}, erwarte=400)
        setze_ueberall("time", _ZeitOhneSchlaf())
        try:
            self.senden("/api/nachdreh/reihe", {"bestaetigt": True, "clips": [1, 3], "kategorie": "subject_identity",
                                                "problem": "Gäste tragen das Outfit der Hauptfigur", "uebernehmen": False})
            a = self.warte_aufgabe()
        finally:
            setze_ueberall("time", time)
        self.assertEqual(a["fehler"], "")
        polish = [x["body"]["clip_index"] for n, x in self.maestro.aufrufe if n == "polish_take"]
        self.assertEqual(polish, [0, 2])
        verlauf = wert("AKTUELL")["nachdreh_verlauf"]
        self.assertEqual([(v["clip_index"], v["status"]) for v in verlauf], [(0, "fertig"), (2, "fertig")])
        self.assertNotIn("_reihe", wert("AKTUELL"))
        self.assertIn("2 von 2", " ".join(a["log"]))

    def test_nachdreh_speicher_voll(self):
        """Test R: Speicher voll -> Vorlage bleibt erhalten, die Reihe hält an."""
        import nachdreh
        import schutz
        self.projekt(job_id="P1", status="fertig")
        NachdrehTest._maestro_vorbereiten(self)
        text = ("[Shot 1] Medium shot of Chris on the stage. Chris sings. Final state: Chris stands on the stage.")
        wert("AKTUELL")["nachdreh_vorlagen"] = {"0": {"prompt": text, "problem": "Chris geigt beim Singen", "fertig": True}}
        def los():
            setze_ueberall("time", _ZeitOhneSchlaf())
            try:
                self.senden("/api/nachdreh/reihe", {"bestaetigt": True, "clips": [1, 3], "uebernehmen": False,
                                                    "problem": "Singen und Spielen passen nicht zum Song"})
                return " ".join(self.warte_aufgabe()["log"])
            finally:
                setze_ueberall("time", time)
        alt_status, alt_frei = nachdreh.status, schutz.speicher_frei
        roh = "The generation of the video has encountered an error: it is likely that you have insufficient VRAM"
        nachdreh.status = lambda mcp, job: {"status": "failed", "meldung": "", "fehler": nachdreh.fehler_erklaeren(roh),
                                            "dateien": [], "fortschritt": None}
        try:
            log = los()
            anzahl = lambda: len([1 for n, _ in self.maestro.aufrufe if n == "polish_take"])
            self.assertEqual(anzahl(), 1)
            self.assertIn("Nicht gestartet: Clip 3", log)
            self.assertIn("Speicher", log.replace("speicher", "Speicher"))
            self.assertEqual(wert("AKTUELL")["nachdreh_vorlagen"]["0"]["prompt"], text)
            def voll(mcp, *a, **k):
                raise schutz.SpeicherFehler("Ein anderes Programm belegt den Grafikspeicher")
            schutz.speicher_frei = voll
            log = los()
            self.assertEqual(anzahl(), 1)
            self.assertIn("Nicht gestartet: Clip 3", log)
            self.assertIn("0", wert("AKTUELL")["nachdreh_vorlagen"])
        finally:
            nachdreh.status, schutz.speicher_frei = alt_status, alt_frei

    def test_reihe_stand(self):
        import nachbearbeitung as nb
        self.projekt(job_id="P1", status="fertig")
        akt = wert("AKTUELL")
        self.assertIsNone(nb.reihe_stand())
        akt["_reihe"] = {"clips": [1, 3], "fertig": [], "fehler": [], "aktuell": 1}
        beide = nb.reihe_stand()
        akt["_reihe"]["fertig"] = [1]
        einer = nb.reihe_stand()
        self.assertEqual((beide["offen"], einer["offen"]), (2, 1))
        self.assertGreater(beide["rest_sek"], einer["rest_sek"])
        akt["nachdreh_verlauf"] = [{"job_id": "a", "clip_index": 0, "status": "fertig", "dateien": ["neu.mp4"], "vorher_datei": "alt.mp4"}]
        self.assertEqual(nb.reihe_stand()["dateien"], {"1": {"neu": "neu.mp4", "vorher": "alt.mp4"}})
        akt["_reihe"]["fehler"] = [3]
        self.assertEqual((nb.reihe_stand()["offen"], nb.reihe_stand()["rest_sek"]), (0, 0))
        akt.pop("_reihe")

    def test_speicher_frei(self):
        import schutz
        class M:
            def __init__(self, belegt, gesamt, geladen=False):
                self.st = {"gpu": {"vram_used_gb": belegt, "vram_total_gb": gesamt}, "model": {"loaded": geladen}}
            def aufruf(self, *a, **k):
                return self.st
        for m in (M(1.3, 8), M(7.5, 8, True), M(15, 24), M(1.2, 6), M(0, 0)):
            schutz.speicher_frei(m, pause=0)
        for m in (M(5, 8), M(21, 24), M(4, 6)):
            with self.assertRaises(schutz.SpeicherFehler):
                schutz.speicher_frei(m, pause=0)

    def test_gruppen_unscharf(self):
        import steckbrief as sb
        import pruefung as pc
        neben = {"Party Friends": "eight adults in knit sweaters and jeans", "Auntie": "older woman with two braids"}
        self.assertTrue(sb.ist_gruppe("Party Friends", neben["Party Friends"]))
        self.assertFalse(sb.ist_gruppe("Auntie", neben["Auntie"]))
        satz = sb.neben_satz("[Shot 1] Auntie and the Party Friends cheer.", neben, ["Chris"])
        self.assertIn("Party Friends = eight adults in knit sweaters and jeans, in wide shots they stay in the softly "
                      "blurred background", satz)
        self.assertNotIn("Auntie = older woman with two braids, in wide", satz)
        regeln = lambda t: [w["regel"] for w in pc.pruefen(t, nebenfiguren=neben)]
        self.assertIn("gruppe_scharf", regeln("[Shot 1] Wide shot of the loft as the Party Friends dance. Final state: x."))
        self.assertNotIn("gruppe_scharf", regeln("[Shot 1] Wide shot of Chris, the Party Friends softly out of focus "
                                                 "behind him. Final state: x."))
        self.assertNotIn("gruppe_scharf", regeln("[Shot 1] Medium shot of the Party Friends laughing. Final state: x."))
        self.assertTrue(sb.gruppe_im_prompt("[Shot 1] Chris greets the guests.", {}))
        self.assertFalse(sb.gruppe_im_prompt("[Shot 1] Chris cooks, no other people.", {}))

    def test_easy_modus_teile_vorhanden(self):
        """v1.18.0: jedes Element, das der Easy-Modus umhaengt, gibt es genau einmal; Seite und Nav-Knopf existieren."""
        html = (BASIS / "static" / "index.html").read_text(encoding="utf-8")
        teile = set(re.findall(r"'([A-Za-z]+)'", " ".join(re.findall(r"teile:\[([^\]]*)\]", html))))
        self.assertGreaterEqual(len(teile), 15)
        for t in teile:
            self.assertEqual(len(re.findall(r'id="%s"' % t, html)), 1, t)
        self.assertIn('id="easy"', html)
        self.assertIn('data-seite="easy"', html)
        self.assertLess(html.index('id="easy"'), html.index("<script>"))

    def test_zeiten_lernen(self):
        import zeiten
        alt = zeiten.DATEI
        zeiten.DATEI = self.tmp / "zeiten.json"
        try:
            s = zeiten.schaetzen("flashvsr2", 251.2)
            self.assertEqual(s["quelle"], "erfahrung")
            self.assertAlmostEqual(s["sek"] / 60, 312, delta=5)
            self.assertEqual(zeiten.abschnitte(251.2), 19)
            self.assertGreater(zeiten.zeitlimit("flashvsr2", 600), 6 * 3600)
            zeiten.merken("flashvsr2", 100, 5000)
            zeiten.merken("flashvsr2", 100, 6000)
            s = zeiten.schaetzen("flashvsr2", 100)
            self.assertEqual((s["quelle"], s["basis"]), ("gelernt", 2))
            self.assertIn("aus 2 eigenen Läufen", zeiten.text("flashvsr2", 100))
        finally:
            zeiten.DATEI = alt


# ------------------------------------------------------------------ v1.19.0
class BenchmarkTest(Basis):
    """Benchmark: vorbereiten ohne Render, nur mit passender Freigabe starten, Bericht ohne Pfade."""

    def test_benchmark_ablauf(self):
        import benchmark, planer as pl, export, galerie, render
        alt = (pl.hochladen, pl.plan_bauen, export.hochskalieren, export.exportieren, galerie.neue_videos,
               render._pipeline_status, benchmark.hardware, benchmark.DATEI)
        pl.hochladen = lambda mcp, pfad, melden=None: "asset"
        pl.plan_bauen = lambda kontext, tf, prompts: {"clips": prompts}
        bild = self.tmp / "Charaktere" / "person.png"
        bild.parent.mkdir(parents=True, exist_ok=True)
        bild.write_bytes(b"png")
        self.maestro.antworten["get_creation_context"] = {"context_id": "C1", "timeline": {"windows": [
            {"id": "w1", "index": 1, "start_seconds": 0, "end_seconds": 10, "duration_frames": 240}]}}
        self.maestro.antworten["prepare_authored_generation"] = {"prepared_id": "P1"}
        self.maestro.antworten["submit_authored_generation"] = {"job_id": "J1"}
        render._pipeline_status = lambda pid: {"status": "completed"}
        galerie.neue_videos = lambda cfg, seit: ["bench_clip.mp4", "bench_multiclip.mp4"]
        aufrufe = []
        export.hochskalieren = lambda mcp, name, methode, melden, **kw: aufrufe.append(("hoch", name, kw)) or "bench_up.mp4"
        export.exportieren = lambda cfg, projekt, ordner, o, mcp=None, melden=print: aufrufe.append(("export", o["quelle"])) or {}
        benchmark.hardware = lambda: {"gpu": "RTX 4060", "vram_gb": 8, "treiber": "1.0", "cpu": "i5", "ram_gb": 32,
                                      "system": "Windows 11", "maestro": "4.3.1", "assistent": "1.19.0"}
        benchmark.DATEI = self.tmp / "benchmark.json"
        setze_ueberall("time", _ZeitOhneSchlaf())
        try:
            self.senden("/api/benchmark/pruefen", {"bild": str(bild)})
            self.warte_aufgabe()
            st = self.holen("/api/benchmark")
            self.assertEqual(st["status"], "wartet_auf_ok")
            self.assertNotIn("submit_authored_generation", [n for n, _ in self.maestro.aufrufe], "prüfen rendert nichts")
            ctx = [x["body"] for n, x in self.maestro.aufrufe if n == "get_creation_context"]
            self.assertEqual([c.get("params", {}).get("video_self_refiner") for c in ctx], [None, 1])
            self.assertEqual({c["resolution"] for c in ctx}, {"960x544"})
            self.senden("/api/benchmark/starten", {"prepared_ids": st["prepared_ids"]}, erwarte=400)
            self.senden("/api/benchmark/starten", {"bestaetigt": True, "prepared_ids": ["x", "y"]}, erwarte=409)
            self.senden("/api/benchmark/starten", {"bestaetigt": True, "prepared_ids": st["prepared_ids"]})
            a = self.warte_aufgabe()
            self.assertEqual(a["fehler"], "")
            self.assertEqual(len([n for n, _ in self.maestro.aufrufe if n == "submit_authored_generation"]), 2)
            self.assertEqual(aufrufe[0][:2], ("hoch", "bench_clip.mp4"))
            self.assertEqual(aufrufe[1], ("export", "bench_up.mp4"))
            st = self.holen("/api/benchmark")
            self.assertEqual(st["status"], "fertig")
            self.assertIn("GPU: RTX 4060 (8 GB VRAM)", st["bericht"])
            self.assertNotIn(str(self.tmp), st["bericht"], "keine Pfade im Bericht")
            self.assertNotIn("person.png", st["bericht"])
            self.assertEqual(len(st["verlauf"]), 1)
            self.assertIn("Spitze je Test", st["bericht"])
        finally:
            setze_ueberall("time", time)
            (pl.hochladen, pl.plan_bauen, export.hochskalieren, export.exportieren, galerie.neue_videos,
             render._pipeline_status, benchmark.hardware, benchmark.DATEI) = alt

    def test_v1193_getrennt_und_faktor(self):
        import benchmark, planer as pl, zeiten
        alt = (benchmark.DATEI, pl.STATS_DATEI, zeiten.DATEI)
        benchmark.DATEI = self.tmp / "daten" / "benchmark.json"
        zeiten.DATEI = self.tmp / "daten" / "zeiten.json"
        pl.STATS_DATEI = self.tmp / "daten" / "renderzeiten.json"
        benchmark.DATEI.parent.mkdir(parents=True, exist_ok=True)
        try:
            self.assertEqual(zeiten.refiner_faktor(), (1.55, False))
            pl._json_speichern(pl.STATS_DATEI, [
                {"datum": "2026-12-07T20:00:00", "sek_pro_frame": 1.7, "frames": 240},
                {"datum": "2026-12-08T20:46:30", "sek_pro_frame": 1.16, "frames": 243},   # Benchmark A
                {"datum": "2026-12-08T22:30:00", "sek_pro_frame": 1.8, "frames": 240}])
            e = {"datum": "08.12.2026 21:08", "hardware": {}, "sek": {"a": 282, "b": 412, "c": 761, "d": 7},
                 "ram_max": 99, "vram_max": 7.3, "spitze": {"a": {"ram": 97, "vram": 7.1}, "c": {"ram": 99, "vram": 7.3}}}
            benchmark.DATEI.write_text(json.dumps([e]), encoding="utf-8")
            self.assertEqual(benchmark.stats_bereinigen(), 1)
            self.assertEqual([x["frames"] for x in pl._json_laden(pl.STATS_DATEI, [])], [240, 240])
            self.assertEqual(benchmark.stats_bereinigen(), 0, "nur einmal")
            f, gemessen = zeiten.refiner_faktor()
            self.assertTrue(gemessen)
            self.assertAlmostEqual(f, 1.46, places=2)
            self.assertIn("46 %", zeiten.refiner_text())
            b = benchmark.bericht(e)
            self.assertIn("Self Refiner: +46 %", b)
            self.assertIn("A RAM 97 %", b)
            self.assertIn("C RAM 99 %", b)
        finally:
            benchmark.DATEI, pl.STATS_DATEI, zeiten.DATEI = alt

    def test_laufzeit_endet(self):
        import render
        p = {"status": "fertig", "job_start": 1000.0, "job_ende": 4600.0}
        self.assertEqual(render._ende(p, "completed", []), 4600.0)
        self.assertGreater(render._ende({"status": "rendert"}, "running", []), 1e9)


# ------------------------------------------------------------------ v1.20 Sprache
class SpracheTest(Basis):
    """Englisch-Modus: die KI schreibt Nutzertexte englisch, Dialog-Sprachangaben bleiben, Deutsch unveraendert."""

    def _mit(self, sprache_wert):
        cfg = wert("CONFIG")
        alt = cfg.get("sprache")
        cfg["sprache"] = sprache_wert
        return cfg, alt

    def test_einstellung(self):
        import sprache
        self.assertEqual(sprache.aktiv("en"), "en")
        self.assertEqual(sprache.aktiv("de"), "de")
        self.assertIn(sprache.aktiv("auto"), ("de", "en"))
        cfg, alt = self._mit("auto")
        try:
            self.senden("/api/config", {"sprache": "en"})
            c = self.holen("/api/config")
            self.assertEqual((c["sprache"], c["sprache_aktiv"]), ("en", "en"))
            self.senden("/api/config", {"sprache": "klingonisch"})
            self.assertEqual(self.holen("/api/config")["sprache"], "auto")
        finally:
            cfg["sprache"] = alt or "auto"

    def test_ki_anweisungen(self):
        import sprache, konzept, ollama_client, drehbuch, briefing, planer as pl
        gesendet = []
        o = ollama_client.Ollama("http://x", "m")
        o._post = lambda pfad, daten, timeout=600: gesendet.append(daten) or {"message": {"content": "{}"}}
        dialog = drehbuch.als_h3({"name": "Tom", "text": "Ich bin da"})
        cfg, alt = self._mit("en")
        try:
            o.json_chat(konzept.SYSTEM_MUSIK, "Clip 1: " + dialog, {"type": "object"})
            sys_en, nutzer_en = (m["content"] for m in gesendet[-1]["messages"])
            self.assertIn("Schreibe auf Englisch", sys_en)
            self.assertNotIn("auf Deutsch", sys_en)
            self.assertIn("<d>[German] Ich bin da.</d>", nutzer_en, "Dialog-Sprache bleibt")
            self.assertIn("short English title", sprache.fuer_ki("label: short German title"))
            a = briefing.auftrag({"art": "musikvideo", "liedtext": "x" * 40, "figuren": [{"label": "Tom"}]}, "claude")
            self.assertIn("Englisch", a["auftrag"])
            self.assertTrue(a["auftrag"].startswith(sprache.KOPF_EN), "englischer Hinweis vor dem Auftrag")
            self.assertNotIn("BRIEFING (Deutsch)", a["auftrag"])
            cfg["sprache"] = "de"
            o.json_chat(konzept.SYSTEM_MUSIK, "x", {"type": "object"})
            self.assertIn("Schreibe auf Deutsch", gesendet[-1]["messages"][0]["content"])
        finally:
            cfg["sprache"] = alt or "auto"

    def test_alle_ersetzungen_greifen(self):
        """Jede Ersetzung muss im Code noch vorkommen – sonst wurde ein KI-Text umformuliert und der Englisch-Modus greift dort nicht."""
        import sprache
        quellen = "".join(p.read_text(encoding="utf-8") for p in Path(sprache.__file__).parent.glob("*.py")
                          if p.name != "sprache.py")
        for alt, _ in sprache.ANTWORT_EN:
            self.assertIn(alt, quellen, alt)


class OberflaecheEnglischTest(unittest.TestCase):
    """v1.21: Jeder Text der Seite hat eine englische Fassung; Woerterbuch und Muster sind gueltig."""
    BASIS = Path(__file__).resolve().parent.parent

    def setUp(self):
        if not (self.BASIS / "werkzeuge" / "texte_finden.py").exists():
            self.skipTest("werkzeuge/ fehlt (kommt mit dem naechsten Update)")
        sys.path.insert(0, str(self.BASIS / "werkzeuge"))

    def test_seite_uebersetzt(self):
        import texte_finden, en_bauen
        html = (self.BASIS / "static" / "index.html").read_text(encoding="utf-8")
        d = en_bauen.laden()
        fehlt = sorted({t for z, t in texte_finden.finden(self.BASIS / "static" / "index.html") if t not in d})
        self.assertEqual(fehlt, [], "Ohne englische Fassung (werkzeuge/uebersetzung_seite.tsv):\n" + "\n".join(fehlt[:30]))
        js = (self.BASIS / "static" / "sprache" / "en_seite.js").read_text(encoding="utf-8")
        gebaut = json.loads(js[js.index("{}, ") + 4:js.rindex(");")])
        self.assertEqual(gebaut, d, "en_seite.js passt nicht zur TSV – neu bauen: python werkzeuge/en_bauen.py")

    def test_server_meldungen_uebersetzt(self):
        """v1.21.2: Jede Meldung des Servers (Fortschritt, Fehler, Tabellen) hat eine englische Fassung."""
        import py_texte, en_bauen, tempfile
        d = {de for de, _ in en_bauen.server_laden()} | {z.split("\t", 1)[0].replace("\\n", "\n")
             for z in en_bauen.QUELLE_SERVER.read_text(encoding="utf-8").splitlines() if "\t" in z}
        fehlt = [s for _, _, s in py_texte.ui_texte(self.BASIS) if s not in d]
        self.assertEqual(fehlt, [], "Ohne englische Fassung (werkzeuge/uebersetzung_server.tsv):\n" + "\n".join(fehlt[:30]))
        alt = en_bauen.ZIEL_SERVER
        with tempfile.TemporaryDirectory() as t:
            en_bauen.ZIEL_SERVER = Path(t) / "en_server.js"
            try:
                en_bauen.server_bauen()
                self.assertEqual(en_bauen.ZIEL_SERVER.read_text(encoding="utf-8"), alt.read_text(encoding="utf-8"),
                                 "en_server.js neu bauen: python werkzeuge/en_bauen.py")
            finally:
                en_bauen.ZIEL_SERVER = alt

    def test_sprecher_ersetzen(self):
        import subprocess
        node = shutil.which("node")
        if not node:
            self.skipTest("node nicht installiert")
        html = (self.BASIS / "static" / "index.html").read_text(encoding="utf-8")
        code = html[html.index("const SPRECHER_ZEILE"):html.index("function szenenInfo()")]
        code += r"""
const assert = require("node:assert/strict");
const text = "1. Bernd sieht Dino.\nBernd: Hallo!\nDnio: Dnio sagt hallo!\nText: Ende";
const db = drehbuchZerlegen(text, ["dino"]);
assert.deepEqual(db.fremde, ["Bernd"]);
assert.deepEqual(db.unklar, ["Dnio"]);
const neu = sprecherErsetzen(text,"Dnio","Dino");
assert.equal(neu,text.replace("Dnio:", "Dino:"));
assert.equal(drehbuchZerlegen(neu, ["dino"]).dialoge.length,2);
assert.equal(sprecherErsetzen("Dnio fragt: Dnio?", "Dnio","Dino"),"Dino fragt: Dnio?");
"""
        r = subprocess.run([node, "-e", code], capture_output=True, text=True)
        self.assertEqual(r.returncode, 0, r.stderr)

    def test_skripte_gueltig(self):
        import shutil, subprocess
        node = shutil.which("node")
        if not node:
            self.skipTest("node nicht installiert")
        s = self.BASIS / "static"
        code = ("global.window = {}; " + "".join(f"require({json.dumps(str(s / f))});" for f in
                ("sprache/en_seite.js", "sprache/en_skript.js", "sprache/en_server.js"))
                + "let n = 0; for (const [m] of window.SPR_MUSTER) { new RegExp('^' + m + '$'); n++; }"
                  "if (n < 20) throw new Error('zu wenige Muster');"
                  "for (const [k, v] of Object.entries(window.SPR_EN)) if (typeof v !== 'string') throw new Error(k);")
        r = subprocess.run([node, "-e", code], capture_output=True, text=True)
        self.assertEqual(r.returncode, 0, r.stderr)
        r = subprocess.run([node, "--check", str(s / "baukasten.js")], capture_output=True, text=True)
        self.assertEqual(r.returncode, 0, r.stderr)
        r = subprocess.run([node, "--check", str(s / "sprache.js")], capture_output=True, text=True)
        self.assertEqual(r.returncode, 0, r.stderr)


# ------------------------------------------------------------------ Galerie & Schnitt
class GalerieSchnittTest(Basis):
    def test_referenzbild_loeschen(self):
        medien = Path(wert("CONFIG")["medien_ordner"])
        (medien / "Bilder").mkdir(parents=True, exist_ok=True)
        bild = medien / "Bilder" / "falsch.png"
        bild.write_bytes(b"x")
        self.assertIn(str(bild), self.holen("/api/dateien")["bilder"])
        erg = self.senden("/api/bild_loeschen", {"pfad": str(bild)})
        self.assertTrue(erg.get("ok"))
        self.assertFalse(bild.exists())
        self.assertNotIn(str(bild), self.holen("/api/dateien")["bilder"])
        fremd = self.tmp / "fremd.png"
        fremd.write_bytes(b"x")
        self.assertIn("fehler", self.senden("/api/bild_loeschen", {"pfad": str(fremd)}, erwarte=403))
        self.assertTrue(fremd.exists())

    def _datei(self, name, meta):
        (self.tmp / "ausgabe" / name).write_bytes(b"x")
        (self.tmp / "ausgabe" / (Path(name).stem + ".meta.json")).write_text(json.dumps(meta), encoding="utf-8")

    def test_originalprompt_mp4(self):
        def box(typ, payload):
            return (8 + len(payload)).to_bytes(4, "big") + typ + payload
        text = 'Tom says, <d>[German] Schöne Grüße!</d>'
        data = json.dumps({"prompt": text, "seed": 123}, ensure_ascii=False).encode()
        atom = box(b"data", bytes(8) + data)
        for typ in (b"\xa9cmt", b"ilst", b"meta", b"udta", b"moov"):
            atom = box(typ, (bytes(4) if typ == b"meta" else b"") + atom)
        self._datei("probe.mp4", {"prompt": "Anderer Text"})
        datei = self.tmp / "ausgabe" / "probe.mp4"
        datei.write_bytes(box(b"mdat", b"abc") + atom)
        url = "/api/renderprompt?name=probe.mp4"
        self.assertEqual(self.holen(url), {"prompt": text})
        for kaputt in [atom[:-1], bytes(8), b"", box(b"mdat", atom)]:
            datei.write_bytes(kaputt)
            self.assertEqual(self.holen(url), {"prompt": ""})
        self.assertEqual(self.holen("/api/renderprompt?name=../probe.mp4"), {"prompt": ""})

    def test_galerie_clipnummern(self):
        self.projekt(job_id="PG")
        planer.projekt_speichern(wert("AKTUELL"))
        self._datei("g_a.mp4", {"director_pipeline_id": "PG", "director_artifact_kind": "clip", "director_clip_index": 1})
        dateien = {d["name"]: d for d in self.holen("/api/galerie")["dateien"]}
        self.assertEqual(dateien["g_a.mp4"]["clip_nr"], 2)
        self.assertEqual(dateien["g_a.mp4"]["clip_titel"], "Titel 2")

    def test_zusammenschneiden_mit_blende(self):
        if not ffmpeg():
            self.skipTest("ffmpeg nicht installiert")
        aus = self.tmp / "ausgabe"
        for i, (gr, fps) in enumerate([("960x544", 24), ("962x540", 25), ("960x544", 24)]):
            subprocess.run([ffmpeg(), "-loglevel", "error", "-y", "-f", "lavfi", "-i", f"testsrc=size={gr}:rate={fps}",
                            "-t", "3.3", "-c:v", "libx264", str(aus / f"s{i}.mp4")], check=True)
        song = self.tmp / "song.mp3"
        subprocess.run([ffmpeg(), "-loglevel", "error", "-y", "-f", "lavfi", "-i", "sine=f=220", "-t", "9", str(song)], check=True)
        p = self.projekt(job_id="PS", song=str(song), einstellungen={"resolution": "960x544"})
        clips = schnitt.clip_liste(p, [{"video_filename": f"s{i}.mp4"} for i in range(3)], aus)
        ziel = schnitt.zusammenschneiden(wert("CONFIG"), p, clips, aus, lambda t: None, "blende", 0.5)
        if not ffprobe():
            self.skipTest("ffprobe nicht gefunden")
        dauer = float(subprocess.run([ffprobe(), "-v", "error", "-show_entries", "format=duration", "-of", "csv=p=0",
                                      str(ziel)], capture_output=True, text=True).stdout.strip() or 0)
        self.assertAlmostEqual(dauer, 9.0, delta=0.15)
        meta = json.loads(ziel.with_suffix(".meta.json").read_text(encoding="utf-8"))
        self.assertEqual(meta["director_artifact_kind"], "joined")


class GegenstaendeTest(unittest.TestCase):
    """v1.29.0: feste Gegenstaende (Statue), Einmal-Nennung, Partner ohne Namen, ungenaue Lage."""
    VOLL = ("a single life-size carved wooden Santa Claus statue on a round wooden base, with a rosy painted face, "
            "a full white carved beard, a red painted coat with white trim, black painted boots and empty hands")

    def _prompts(self):
        return [{"video_prompt": f"[Shot 1] The stall stands on the left side of the frame and {self.VOLL} stands on the "
                                 "cobblestones at the stall's right front corner. Michael walks in. Final state: Michael in the "
                                 "center; the Santa statue at the stall's right front corner."},
                {"video_prompt": "[Shot 1] Opening state (continues from the previous clip): Michael in the center; the Santa "
                                 f"statue at the stall's right front corner. The stall with {self.VOLL.replace('a single', 'the single')} "
                                 "at its corner. Michael puts his left arm around the shoulders of one Market Friend. "
                                 "Final state: Michael, his left arm around one Market Friend."}]

    def test_vorschlag_und_fester_satz(self):
        import steckbrief as sb
        v = sb.gegenstaende_vorschlagen(self._prompts())
        self.assertEqual(len(v), 1)
        self.assertEqual(v[0]["name"], "the Santa statue")
        self.assertIn("right front corner", v[0]["lage"])
        self.assertIn("arms resting straight down", v[0]["haltung"])
        projekt = {"bilder": [], "gegenstaende": v}
        neu = sb.alles_einfuegen(self._prompts()[1]["video_prompt"], projekt)
        self.assertIn(sb.MARKE_DINGE, neu)
        rest = sb._alten_satz_weg(neu)
        self.assertNotIn("rosy painted face", rest, "volle Beschreibung nur im festen Satz")
        self.assertNotIn("at its corner", rest, "vage Lage hinter dem Namen entfernt")
        self.assertEqual(neu.count("rosy painted face"), 1)
        self.assertEqual(sb.alles_einfuegen(neu, projekt), neu, "idempotent")

    def test_pruefungen(self):
        import pruefung, steckbrief as sb
        p = self._prompts()[1]["video_prompt"]
        regeln = {w["regel"]: w for w in pruefung.vorbeugung(p, ["Michael"])}
        self.assertIn("partner", regeln)
        self.assertEqual(regeln["partner"]["stufe"], "rot", "Partner ohne Namen im Endzustand -> rot")
        self.assertIn("lage_ungenau", regeln)
        self.assertIn("ding_doppelt", regeln)
        fest = sb.alles_einfuegen(p, {"bilder": [], "gegenstaende": sb.gegenstaende_vorschlagen(self._prompts())})
        regeln = {w["regel"] for w in pruefung.vorbeugung(fest, ["Michael"])}
        self.assertNotIn("lage_ungenau", regeln)
        self.assertNotIn("ding_doppelt", regeln)
        mit_name = p.replace("one Market Friend", "Jonas")
        self.assertNotIn("partner", {w["regel"] for w in pruefung.vorbeugung(mit_name, ["Michael", "Jonas"])})

    def test_bild_prompts(self):
        import steckbrief as sb, bildgen
        g = sb.gegenstaende_vorschlagen(self._prompts())[0]
        self.assertIn("plain light grey studio background", sb.gegenstand_bild_prompt(g))
        o = bildgen.ortsbild_prompt(g)
        self.assertIn("right front corner", o)
        self.assertIn("Only one addition", o)
        self.assertFalse(sb.ist_deutsch(o))


class GegenstaendeApiTest(Basis):
    def test_speichern_bild_erzeugen_uebernehmen(self):
        import planer as pl
        alt = pl.hochladen
        pl.hochladen = lambda mcp, pfad, melden=None: "asset:x"
        try:
            self.projekt(bilder=[{"label": "Markt", "rolle": "scene", "pfad": str(self.tmp / "markt.png")}])
            (self.tmp / "markt.png").write_bytes(b"png")
            r = self.senden("/api/gegenstaende", {"liste": [{"name": "Santa statue", "aussehen": "a single carved wooden Santa Claus statue on a round base",
                                                             "lage": "at the stall's right front corner"}]})
            self.assertEqual(r["liste"][0]["name"], "the Santa statue")
            self.senden("/api/gegenstaende", {"liste": [{"name": "x", "aussehen": "eine Holzfigur mit Bart und rotem Mantel"}]}, erwarte=400)
            self.senden("/api/bild_erzeugen", {"art": "gegenstand", "name": "the Santa statue"}, erwarte=400)   # ohne Bestaetigung
            fertig = self.tmp / "ausgabe" / "santa_out.png"
            fertig.write_bytes(b"bild")
            self.maestro.antworten.update({"get_creation_context": {"context_id": "C"}, "prepare_authored_generation": {"prepared_id": "P"},
                                           "submit_authored_generation": {"job_id": "J"},
                                           "get_job": {"status": "completed", "output_files": ["santa_out.png"]}})
            self.senden("/api/bild_erzeugen", {"art": "gegenstand", "name": "the Santa statue", "bestaetigt": True})
            for _ in range(40):
                z = self.holen("/api/bild_erzeugen")
                if not z["laeuft"]:
                    break
                time.sleep(0.5)
            self.assertEqual(z["status"], "fertig", z)
            self.assertTrue(Path(z["datei"]).is_file())
            kontext = [a for n, a in self.maestro.aufrufe if n == "get_creation_context"][-1]
            self.assertEqual(kontext["body"]["workflow"], "image.generate")
            r = self.senden("/api/bild_uebernehmen", {})
            self.assertEqual(r["liste"][0]["bild"], z["datei"])
            wert("AKTUELL")["status"] = "rendert"
            self.senden("/api/bild_erzeugen", {"art": "ortsbild", "name": "the Santa statue", "quelle": str(self.tmp / "markt.png"),
                                               "bestaetigt": True}, erwarte=409)
        finally:
            pl.hochladen = alt


class OrtsplanTest(unittest.TestCase):
    """v1.30.0: fester Ortsplan, Seiten angleichen, Requisiten-Verwechslung."""
    PLAN = [{"ding": "the carousel", "lage": "to the left of the stall, in the left background"},
            {"ding": "the tall Christmas tree", "lage": "in the right background"}]

    def test_angleichen_und_satz(self):
        import steckbrief as sb
        p = ("[Shot 1] Michael at the table. The camera pulls back: the carousel glows in the right background and the "
             "tall Christmas tree shines on the left. Final state: Michael, the stall's right front corner on the right side.")
        k = sb.seiten_konflikte(p, self.PLAN)
        self.assertEqual({d for _, d, _ in k}, {"the carousel", "the tall Christmas tree"})
        neu, n = sb.seiten_angleichen(p, self.PLAN)
        self.assertEqual(n, 2)
        self.assertIn("carousel glows in the left background", neu)
        self.assertIn("Christmas tree shines on the right", neu)
        self.assertIn("stall's right front corner on the right side", neu, "fremde Seitenangabe unveraendert")
        projekt = {"bilder": [{"label": "Markt", "rolle": "scene", "pfad": "x.png", "steckbrief": "snowy night market"}], "ortsplan": self.PLAN}
        fertig = sb.alles_einfuegen(p, projekt)
        self.assertIn(sb.PLAN_SATZ, fertig)
        self.assertIn("exists exactly once", fertig)
        self.assertEqual(sb.alles_einfuegen(fertig, projekt), fertig, "idempotent")
        self.assertEqual(sb.seiten_konflikte(fertig, self.PLAN), [])

    def test_uneinheitlich_und_pruefung(self):
        import steckbrief as sb, pruefung
        prompts = [{"video_prompt": "[Shot 1] The carousel turns in the left background."},
                   {"video_prompt": "[Shot 1] The carousel sparkles on the right."}]
        self.assertEqual(sb.seiten_uneinheitlich(prompts, ["carousel"]), {"carousel": {"left": [1], "right": [2]}})
        w = {x["regel"] for x in pruefung.pruefen(prompts[1]["video_prompt"], 5, "16:9", [], {}, ortsplan=self.PLAN)}
        self.assertIn("seite_plan", w)

    def test_beliebige_gegenstaende(self):
        import steckbrief as sb
        t = [{"video_prompt": "[Shot 1] A single red vintage convertible with chrome bumpers stands at the left edge of the frame. "
                              "Michael holds a single silver microphone. Final state: Michael."},
             {"video_prompt": "[Shot 1] The single red vintage convertible with chrome bumpers is parked on the left. A single "
                              "leather sofa stands against the back wall. A single green bottle in his right hand."}]
        namen = {v["name"]: v for v in sb.gegenstaende_vorschlagen(t)}
        self.assertIn("the convertible", namen)
        self.assertEqual(namen["the convertible"]["lage"], "stands at the left edge of the frame")
        self.assertIn("the leather sofa", namen)
        self.assertFalse(any("microphone" in n or "bottle" in n for n in namen), "Requisiten in der Hand wandern mit")

    def test_requisit(self):
        import steckbrief as sb
        pr = "Michael holds a single red ceramic mug with a white star pattern."
        self.assertEqual(sb.requisit_verwechslung(pr, {"g": "each holding a plain brown ceramic mug"}), "")
        self.assertTrue(sb.requisit_verwechslung(pr, {"g": "each holding a red mug"}))


class ExportTest(Basis):
    """Export v1.13.0: Format, Lautheit, Vorschaubild, Hochskalieren ueber Maestro (simuliert)."""

    def _video(self, name, groesse="320x180", sek=2):
        aus = self.tmp / "ausgabe"
        subprocess.run([ffmpeg(), "-loglevel", "error", "-y", "-f", "lavfi", "-i", f"testsrc=size={groesse}:rate=24",
                        "-f", "lavfi", "-i", "sine=f=440:sample_rate=48000", "-t", str(sek), "-c:v", "libx264",
                        "-pix_fmt", "yuv420p", "-c:a", "aac", "-shortest", str(aus / name)], check=True)
        return aus / name

    def test_filter_groessen(self):
        import export
        self.assertEqual(export.filter_bauen("original", "", 960, 544, False)[1:], (960, 544))
        self.assertEqual(export.filter_bauen("original", "", 1920, 1088, True)[1:], (1920, 1080))
        self.assertEqual(export.filter_bauen("shorts", "ausschnitt", 960, 544, False)[1:], (1080, 1920))
        self.assertIn("boxblur", export.filter_bauen("shorts", "unschaerfe", 960, 544, False)[0])
        o = export.optionen_pruefen({"format": "quatsch", "hochskalieren": "rm -rf", "quelle": "../../x.mp4"})
        self.assertEqual((o["format"], o["hochskalieren"], o["quelle"]), ("original", "aus", "x.mp4"))

    def test_quellen_schnitt_und_maestro_gesamtvideo(self):
        import export
        p = self.projekt(job_id="PX", schnitte=[{"datei": "mein_schnitt.mp4"}])
        aus = self.tmp / "ausgabe"
        (aus / "mein_schnitt.mp4").write_bytes(b"x")
        (aus / "maestro_ganz.mp4").write_bytes(b"x")
        (aus / "maestro_ganz.meta.json").write_text(json.dumps({"director_pipeline_id": "PX", "director_artifact_kind": "joined"}))
        (aus / "fremd.mp4").write_bytes(b"x")
        (aus / "fremd.meta.json").write_text(json.dumps({"director_pipeline_id": "ANDERS", "director_artifact_kind": "joined"}))
        self.assertEqual(export.quellen(p, aus), ["mein_schnitt.mp4", "maestro_ganz.mp4"])

    def test_export_shorts_mit_lautheit_und_vorschaubild(self):
        if not ffmpeg():
            self.skipTest("ffmpeg nicht installiert")
        import export
        quelle = self._video("ex_quelle.mp4")
        p = self.projekt(job_id="PE", name="Export Test", schnitte=[{"datei": quelle.name}])
        log = []
        erg = export.exportieren(wert("CONFIG"), p, quelle.parent, {"format": "shorts", "shorts_modus": "unschaerfe",
                                                                     "lautheit": True, "vorschaubild": True}, None, log.append)
        ziel = quelle.parent / erg["video"]
        info = export.video_info(ffmpeg(), ziel)
        self.assertEqual((info["breite"], info["hoehe"]), (1080, 1920))
        self.assertTrue(info["ton"])
        self.assertTrue((quelle.parent / erg["vorschaubild"]).is_file())
        meta = json.loads(ziel.with_suffix(".meta.json").read_text(encoding="utf-8"))
        self.assertEqual(meta["export"]["format"], "shorts")
        self.assertTrue(any("-14 LUFS" in t for t in log), log)
        # Galerie zeigt es als Export
        dateien = {d["name"]: d for d in self.holen("/api/galerie")["dateien"]}
        self.assertTrue(dateien[erg["video"]]["art"].startswith("Export · Shorts"))

    def test_hochskalieren_ueber_maestro(self):
        if not ffmpeg():
            self.skipTest("ffmpeg nicht installiert")
        import export
        quelle = self._video("hs_quelle.mp4", "480x272")
        self._video("hs_quelle_upscaled.mp4", "960x544")   # das "liefert" Maestro

        class FakeMCP:
            def __init__(self):
                self.aufrufe, self.n = [], 0

            def aufruf(self, name, args=None, timeout=0):
                self.aufrufe.append((name, args))
                if name == "list_operations":
                    return {"operations": [{"operation_id": "api.post_tools_upscale"}]}
                if name == "execute_operation" and args["operation_id"] == "api.post_tools_upscale":
                    return {"result": {"job_id": "up1", "status": "queued"}}
                if name == "get_job":      # Maestro fuehrt Werkzeug-Jobs evtl. nicht unter get_job
                    raise export.MaestroFehler("job not found")
                self.n += 1
                if self.n < 2:
                    return {"status": "running", "progress": 40, "message": "Upscaling..."}
                return {"status": "completed", "output_files": ["F:/x/outputs/hs_quelle_upscaled.mp4"]}
        m = FakeMCP()
        p = self.projekt(job_id="PH", schnitte=[{"datei": quelle.name}])
        erg = export.exportieren(wert("CONFIG"), p, quelle.parent, {"hochskalieren": "flashvsr2", "vorschaubild": False},
                                 m, lambda t: None)
        op = next(a for n, a in m.aufrufe if n == "execute_operation")
        self.assertTrue(any(n == "execute_operation" and a["operation_id"] == "api.get_status_by_job_id"
                            for n, a in m.aufrufe))
        self.assertEqual(op["operation_id"], "api.post_tools_upscale")
        self.assertEqual(op["body"], {"media_path": "hs_quelle.mp4", "media_type": "video", "method": "flashvsr2",
                                      "workspace": "default"})
        self.assertTrue(op["request_id"])
        self.assertEqual(erg["hochskaliert"], "hs_quelle_upscaled.mp4")
        info = export.video_info(ffmpeg(), quelle.parent / erg["video"])
        self.assertEqual((info["breite"], info["hoehe"]), (1920, 1080))

    def test_export_route_und_info(self):
        p = self.projekt(job_id="PR", schnitte=[])
        r = self.holen("/api/export/info")
        self.assertEqual(r["quellen"], [])
        self.assertIn("flashvsr2", r["hochskalieren"])
        self.senden("/api/export", {"format": "original"})
        for _ in range(50):
            a = self.holen("/api/aufgabe")
            if not a.get("laeuft"):
                break
            time.sleep(0.1)
        self.assertIn("Kein fertiges Video", a.get("fehler", ""))


class NeuinstallationTest(Basis):
    """v1.13.1: Nach Maestro-Neuinstallation kennt der neue Client alte Auftraege nicht mehr."""
    FEHLER = "Error executing tool get_job: No owned durable job receipt was found"

    def _clips_anlegen(self, pid, anzahl=3):
        aus = self.tmp / "ausgabe"
        for i in range(anzahl):
            (aus / f"{pid}_c{i}.mp4").write_bytes(b"x")
            (aus / f"{pid}_c{i}.meta.json").write_text(json.dumps(
                {"director_pipeline_id": pid, "director_artifact_kind": "clip", "director_clip_index": i}))
        (aus / f"{pid}_nd.mp4").write_bytes(b"x")          # Nachdreh-Fassung von Clip 2
        (aus / f"{pid}_nd.meta.json").write_text(json.dumps(
            {"director_pipeline_id": pid, "director_artifact_kind": "clip", "director_clip_index": 1}))
        return aus

    def test_verwaister_auftrag_haengt_nicht(self):
        p = self.projekt(job_id="ALT1", status="rendert", clips_anzeige=[{"nr": 1}, {"nr": 2}, {"nr": 3}],
                         nachdreh_verlauf=[{"clip_index": 1, "job_id": "nd1", "status": "fertig", "dateien": ["ALT1_nd.mp4"]}])
        self._clips_anlegen("ALT1")
        self.maestro.fehler["execute_operation"] = "not found"
        self.maestro.fehler["get_job"] = self.FEHLER
        j = self.holen("/api/job")
        self.assertEqual(j["status"], "verwaist")
        self.assertEqual(j["projekt_status"], "fertig")          # Oberflaeche hoert auf zu fragen
        self.assertEqual(j["ausgaben"], ["ALT1_c0.mp4", "ALT1_c1.mp4", "ALT1_c2.mp4"])   # Nachdreh ist kein Original
        self.assertEqual(j["fassungen"]["2"][0]["datei"], "ALT1_nd.mp4")
        self.assertTrue(wert("AKTUELL")["verwaist"])
        vorher = len(self.maestro.aufrufe)
        self.holen("/api/job")
        self.assertEqual(len(self.maestro.aufrufe), vorher)      # danach keine Maestro-Abfragen mehr
        r = self.senden("/api/nachdreh/pruefen", {"clip_index": 0}, erwarte=409)
        self.assertIn("früheren Maestro-Verbindung", r["fehler"])

    def test_kurzer_aussetzer_macht_nicht_verwaist(self):
        import render
        render.AUSFALL.clear(); render.HEILEN["zeit"] = 0
        self.projekt(job_id="LAUF1", status="rendert", job_start=time.time() - 3600, clips_anzeige=[{"nr": 1}])
        self.maestro.fehler["execute_operation"] = "timeout"
        self.maestro.fehler["get_job"] = self.FEHLER
        with self.assertRaises(render.MaestroFehler):
            render.job_status()
        self.assertFalse(wert("AKTUELL").get("verwaist"))
        self.assertEqual("rendert", wert("AKTUELL")["status"])
        render.AUSFALL["seit"] -= render.AUSFALL_GEDULD + 1     # antwortet zehn Minuten lang nicht
        self.assertEqual("verwaist", render.job_status()["status"])
        # Maestro ist wieder da: Verbindung heilt von selbst
        self.maestro.fehler.pop("execute_operation")
        self.maestro.antworten["execute_operation"] = {"result": {"status": "running", "progress": {"current_clip": 1, "total_clips": 1}}}
        self.assertEqual("running", render.job_status()["status"])
        self.assertEqual("rendert", wert("AKTUELL")["status"])

    def test_fassung_waehlen_und_lokal_schneiden(self):
        import schnitt
        p = self.projekt(job_id="ALT2", verwaist=True, fenster=[{}, {}, {}],
                         nachdreh_verlauf=[{"clip_index": 1, "job_id": "nd2", "status": "fertig", "dateien": ["ALT2_nd.mp4"]}])
        aus = self._clips_anlegen("ALT2")
        r = self.senden("/api/nachdreh/fassung", {"aktion": "uebernehmen", "job_id": "nd2"})
        self.assertEqual(r["fassungen"]["2"][0]["status"], "uebernommen")
        liste = schnitt.clip_liste(p, schnitt.lokale_clips(p, aus), aus)
        self.assertEqual([c["datei"].name for c in liste], ["ALT2_c0.mp4", "ALT2_nd.mp4", "ALT2_c2.mp4"])
        self.senden("/api/nachdreh/fassung", {"aktion": "original", "clip_index": 1})
        liste = schnitt.clip_liste(p, schnitt.lokale_clips(p, aus), aus)
        self.assertEqual(liste[1]["datei"].name, "ALT2_c1.mp4")
        # Original fehlt (Maestro hat es beim Nachdreh ersetzt) -> Nachdreh-Fassung springt ein
        (aus / "ALT2_c1.mp4").unlink()
        lokal = schnitt.lokale_clips(p, aus)
        self.assertEqual(lokal[1], {"video_filename": "ALT2_nd.mp4", "ersatz": True})
        (aus / "ALT2_c2.mp4").unlink()
        with self.assertRaises(schnitt.MaestroFehler):
            schnitt.lokale_clips(p, aus)

    def test_nachdreh_status_bei_altem_auftrag(self):
        self.projekt(job_id="ALT3", nachdreh={"job_id": "nd3", "clip_index": 0, "status": "rendert"},
                     nachdreh_verlauf=[{"job_id": "nd3", "clip_index": 0, "status": "rendert"}])
        self.maestro.fehler["get_job"] = self.FEHLER
        r = self.holen("/api/nachdreh/status")
        self.assertEqual(r["status"], "keiner")
        self.assertEqual(wert("AKTUELL")["nachdreh_verlauf"][0]["status"], "fehler")


# ------------------------------------------------------------------ Protokoll, Fehlerbehandlung, Update
class ProtokollTest(Basis):
    def test_nachdreh_landet_im_protokoll(self):
        self.projekt(job_id="P1", name="Protokollprojekt")
        NachdrehTest._maestro_vorbereiten(self)
        self.senden("/api/nachdreh/pruefen", {"clip_index": 1})
        self.senden("/api/nachdreh/starten", {"bestaetigt": True, "kategorie": "other",
                                              "problem": "Figur steht falsch im Bild", "prompt": "[Shot 1] MrMcRap."})
        self.holen("/api/nachdreh/status")
        r = self.holen("/api/protokoll")
        texte = [e["text"] for e in r["eintraege"]]
        self.assertTrue(any("Nachdreh Clip 2 gestartet" in t for t in texte), texte)
        self.assertTrue(any("Nachdreh Clip 2 fertig" in t for t in texte), texte)
        text = self.holen("/api/protokoll_text?name=Protokollprojekt").decode("utf-8")
        self.assertIn("Figur steht falsch", text)

    def test_unerwarteter_fehler_gibt_json(self):
        def kaputt():
            raise RuntimeError("absichtlich kaputt")
        self.maestro.starten = kaputt
        antwort = self.senden("/api/verbinden", {}, erwarte=500)
        self.assertIn("absichtlich kaputt", antwort["fehler"])


class UpdateTest(Basis):
    def _zip(self, dateien: dict, wurzel="MaestroAssistent/") -> bytes:
        import io
        import zipfile
        puffer = io.BytesIO()
        with zipfile.ZipFile(puffer, "w") as z:
            for name, inhalt in dateien.items():
                z.writestr(wurzel + name, inhalt)
        return puffer.getvalue()

    def test_einspielen_mit_sicherung(self):
        ziel = self.tmp / "installation"
        (ziel / "projekte" / "P").mkdir(parents=True)
        (ziel / "projekte" / "P" / "projekt.json").write_text('{"name": "P"}', encoding="utf-8")
        (ziel / "config.json").write_text('{"client_id": "geheim"}', encoding="utf-8")
        (ziel / "app.py").write_text('VERSION = "1.0.0"\n', encoding="utf-8")
        (ziel / "zustand.py").write_bytes(b'VERSION = "1.0.0"\n')
        vorher = int((ziel / "zustand.py").stat().st_mtime)
        alt_basis, alt_sich = aktualisieren.BASIS, aktualisieren.SICHERUNGEN
        aktualisieren.BASIS, aktualisieren.SICHERUNGEN = ziel, ziel / "sicherungen"
        try:
            roh = self._zip({"app.py": "# neu\n", "zustand.py": 'VERSION = "9.9.9"\n', "static/versionen.js": "x",
                             "config.json": '{"client_id": ""}', "projekte/P/projekt.json": "{}"})
            erg = aktualisieren.einspielen(roh, "1.0.0")
        finally:
            aktualisieren.BASIS, aktualisieren.SICHERUNGEN = alt_basis, alt_sich
        self.assertNotEqual(int((ziel / "zustand.py").stat().st_mtime), vorher)
        self.assertEqual(erg["neu"], "9.9.9")
        self.assertEqual((ziel / "app.py").read_text(encoding="utf-8"), "# neu\n")
        self.assertIn("geheim", (ziel / "config.json").read_text(encoding="utf-8"), "config.json darf nie überschrieben werden")
        self.assertEqual((ziel / "projekte" / "P" / "projekt.json").read_text(encoding="utf-8"), '{"name": "P"}')
        import zipfile
        with zipfile.ZipFile(ziel / "sicherungen" / erg["sicherung"]) as z:
            self.assertIn("projekte/P/projekt.json", z.namelist())
            self.assertIn("config.json", z.namelist())

    def test_boese_zips_abgelehnt(self):
        with self.assertRaises(aktualisieren.UpdateFehler):
            aktualisieren.pruefen(b"kein zip")
        with self.assertRaises(aktualisieren.UpdateFehler):
            aktualisieren.pruefen(self._zip({"app.py": "x", "static/versionen.js": "x", "../boese.py": "x"}))
        with self.assertRaises(aktualisieren.UpdateFehler):
            aktualisieren.pruefen(self._zip({"readme.txt": "x"}))
        req = urllib.request.Request(f"http://127.0.0.1:{self.port}/api/update?bestaetigt=1", data=b"kaputt",
                                     headers={"Content-Type": "application/zip", "X-MA-Token": _token()}, method="POST")
        with self.assertRaises(urllib.error.HTTPError) as fehler:
            urllib.request.urlopen(req, timeout=30)
        self.assertEqual(fehler.exception.code, 400)
        fehler.exception.close()


class SchutzTest(Basis):
    """v1.31.0: Fremde Webseiten duerfen den lokalen Assistenten nicht steuern."""
    def _post(self, pfad, kopf, daten=b"{}"):
        req = urllib.request.Request(f"http://127.0.0.1:{self.port}{pfad}", data=daten, method="POST", headers=kopf)
        try:
            with urllib.request.urlopen(req, timeout=30) as r:
                return r.status, json.loads(r.read() or b"{}")
        except urllib.error.HTTPError as e:
            code, roh = e.code, e.read()
            e.close()
            return code, json.loads(roh or b"{}")

    def test_ohne_token_abgelehnt(self):
        code, d = self._post("/api/prompt_check", {"Content-Type": "text/plain"}, b'{"prompt": "[Shot 1] x"}')
        self.assertEqual((code, d.get("grund")), (403, "token"))
        code, d = self._post("/api/update?bestaetigt=1", {"Content-Type": "text/plain"}, b"PK...")
        self.assertEqual(code, 403, "Update ohne Token")

    def test_fremde_herkunft_und_host(self):
        code, d = self._post("/api/prompt_check", {"X-MA-Token": _token(), "Origin": "https://boese.example"})
        self.assertEqual((code, d.get("grund")), (403, "origin"))
        code, d = self._post("/api/prompt_check", {"X-MA-Token": _token(), "Host": "boese.example:8766"})
        self.assertEqual((code, d.get("grund")), (403, "host"))
        code, d = self._post("/api/prompt_check", {"X-MA-Token": _token(), "Origin": f"http://127.0.0.1:{self.port}"},
                             b'{"prompt": "[Shot 1] x"}')
        self.assertEqual(code, 200)

    def test_seite_enthaelt_token_und_update_braucht_bestaetigung(self):
        seite = self.holen("/").decode("utf-8")
        self.assertIn(f'<meta name="ma-token" content="{_token()}">', seite)
        code, d = self._post("/api/update", {"X-MA-Token": _token(), "Content-Type": "application/zip"}, b"PK")
        self.assertEqual(code, 400)
        self.assertIn("bestätigen", d.get("fehler", ""))


class SpeichernUndOberflaecheTest(unittest.TestCase):
    """v1.31.0: sicheres Speichern, CSS ohne Selbstverweise, Renderzeit in Stunden."""
    def test_atomar_mit_sicherung(self):
        import tempfile, planer
        with tempfile.TemporaryDirectory() as d:
            pfad = Path(d) / "projekt.json"
            planer._json_speichern(pfad, {"v": 1})
            planer._json_speichern(pfad, {"v": 2})
            self.assertEqual(planer._json_laden(pfad, None), {"v": 2})
            self.assertEqual(json.loads((Path(d) / "projekt.json.bak").read_text()), {"v": 1})
            self.assertEqual([x.name for x in Path(d).glob("*.tmp")], [])
            pfad.write_text('{"v": 3', encoding="utf-8")   # halb geschrieben (Absturz)
            self.assertEqual(planer._json_laden(pfad, None), {"v": 1}, "Rueckfall auf die Sicherung")

    def test_css_ohne_selbstverweis(self):
        html = (Path(__file__).resolve().parent.parent / "static" / "index.html").read_text(encoding="utf-8")
        self.assertEqual(re.findall(r"--([a-z0-9-]+):var\(--\1\)", html), [])

    def test_renderzeit_stunden(self):
        import planer
        alt = planer._json_laden
        planer._json_laden = lambda pfad, standard: [{"sek_pro_frame": 2.0}] if pfad == planer.STATS_DATEI else alt(pfad, standard)
        try:
            self.assertTrue(planer.renderzeit_schaetzen([{"duration_frames": 11940}]).startswith("ca. 6 Std. 38 Min."))
            self.assertTrue(planer.renderzeit_schaetzen([{"duration_frames": 600}]).startswith("ca. 20 Minuten"))
        finally:
            planer._json_laden = alt


class EinrichtungTest(Basis):
    """v1.32.0: Einrichtungs-Check und Diagnosebericht."""
    def test_check_und_bericht(self):
        r = self.holen("/api/einrichtung")
        ids = {p["id"] for p in r["punkte"]}
        for pflicht in ("maestro_ordner", "maestro_verbindung", "gpu", "ollama", "ffmpeg", "whisper"):
            self.assertIn(pflicht, ids)
        self.assertTrue(all(p["stufe"] in ("gruen", "gelb", "rot") for p in r["punkte"]))
        text = self.holen("/api/diagnose")["text"]
        self.assertIn("Diagnosebericht", text)
        self.assertNotIn("client_id", text)

    def test_sauber(self):
        import einrichtung, zustand
        alt = zustand.CONFIG.get("client_id")
        zustand.CONFIG["client_id"] = "geheim-1234-abcd"
        try:
            t = einrichtung._sauber(r"Fehler mit geheim-1234-abcd in C:\Users\mwrig\OneDrive\Musik\lied.mp3 und /home/max/x.json token=abc123")
        finally:
            zustand.CONFIG["client_id"] = alt
        self.assertNotIn("geheim", t)
        self.assertNotIn("mwrig", t)
        self.assertNotIn("max", t)
        self.assertIn("lied.mp3", t)
        self.assertNotIn("abc123", t)

    def test_vram_uebernehmen(self):
        import zustand
        self.senden("/api/vram_uebernehmen", {"wert": 12})
        self.assertEqual(zustand.CONFIG["vram_gb"], 12.0)
        self.senden("/api/vram_uebernehmen", {"wert": "x"}, erwarte=400)



# ------------------------------------------------------------------ Stil-Auswahl (v1.33.0)
class StilTest(Basis):
    STIL = {"genres": ["scifi", "action"], "look": "realistisch"}

    def test_auswahl_und_satz(self):
        import stil
        self.assertEqual(stil.auswahl({}), ([], ""))
        self.assertEqual(stil.satz({}), "")
        self.assertEqual(stil.auswahl({"stil": {"genres": ["scifi", "quatsch", "scifi", "action", "horror", "krimi"], "look": "x"}}),
                         (["scifi", "action", "horror"], ""))                               # max. 3, unbekannt raus
        self.assertEqual(stil.auswahl({"stil": json.dumps(self.STIL)}), (["scifi", "action"], "realistisch"))  # JSON-Text
        s = stil.satz({"stil": self.STIL})
        self.assertTrue(s.startswith(stil.MARKE_STIL + " science-fiction mood"), s)
        self.assertIn("photorealistic live-action", s)
        self.assertNotIn(". ", s.strip()[:-1])            # Satzende = Markenende (fuer _alten_satz_weg)
        self.assertEqual(stil.namen({"stil": self.STIL}), "🚀 Sci-Fi + 💥 Action · 📷 Realistisch")
        self.assertEqual(stil.namen({"stil": {"genres": ["komoedie"]}}, englisch=True), "😂 Comedy")
        for _, _, _, baustein in list(stil.GENRES.values()) + list(stil.LOOKS.values()):
            self.assertNotRegex(baustein, r"\b(night|day|sunset|room|street|table|lamp)\b")   # kein Ort/Licht/Requisit

    def test_in_jedem_clip_und_wiederholbar(self):
        import steckbrief
        p = self.projekt(stil=self.STIL)
        e = steckbrief.alles_einfuegen("[Shot 1] MrMcRap raps. Final state: x.", p)
        self.assertIn("Style (identical in every clip): science-fiction mood", e)
        self.assertEqual(steckbrief.alles_einfuegen(e, p), e)
        self.assertEqual(steckbrief._alten_satz_weg(e).strip(), "[Shot 1] MrMcRap raps. Final state: x.")
        p["stil"] = {}
        self.assertNotIn("Style (", steckbrief.alles_einfuegen(e, p))    # abgewaehlt -> Satz verschwindet
        self.assertIn("VISUAL STYLE", planer.figuren_text(self.projekt(stil=self.STIL)))
        self.assertNotIn("VISUAL STYLE", planer.figuren_text(self.projekt()))

    def test_vorbereiten_bereinigt_widerspruch(self):
        import planung
        p = self.projekt(stil={"genres": [], "look": "anime"})
        prompts = [{"video_prompt": "[Shot 1] A photorealistic, cinematic shot: MrMcRap raps. Final state: x."}]
        try:
            planung.vorbereiten(p, {}, p["fenster"][:1], prompts)
        except Exception:
            pass
        v = prompts[0]["video_prompt"]
        self.assertNotIn("photorealistic", v.lower())
        self.assertIn("2D anime style", v)
        self.assertIn("cinematic shot", v)

    def test_prompt_check_und_korrektur(self):
        self.projekt(stil={"genres": ["horror"], "look": "realistisch"})
        prompt = "[Shot 1] MrMcRap raps in a cartoon style, cel-shaded. Final state: x."
        w = self.senden("/api/prompt_check", {"prompt": prompt})
        self.assertIn("stil", [x["regel"] for x in w])
        r = self.senden("/api/prompt_fix", {"prompt": prompt, "regeln": ["stil"]})
        self.assertNotIn("cartoon", r["prompt"].lower())
        self.assertNotIn("cel", r["prompt"].lower())
        self.assertIn("MrMcRap raps", r["prompt"])
        self.assertNotIn("stil", [x["regel"] for x in r["warnungen"]])
        # der eingefuegte Stil-Satz selbst loest keine Warnung aus
        self.projekt(stil={"genres": [], "look": "anime"})
        import steckbrief
        e = steckbrief.alles_einfuegen("[Shot 1] MrMcRap raps. Final state: x.", wert("AKTUELL"))
        self.assertNotIn("stil", [x["regel"] for x in self.senden("/api/prompt_check", {"prompt": e})])

    def test_briefing_bekommt_stil(self):
        r = self.senden("/api/briefing_vorschlag", {**BriefingTest.SONG, "ziel": "claude", "stil": {"genres": ["fantasy"], "look": ""}})
        self.assertIn("GEWÜNSCHTER STIL", r["auftrag"])
        self.assertIn("Fantasy", r["auftrag"])
        r = self.senden("/api/briefing_vorschlag", {**BriefingTest.SONG, "ziel": "claude"})
        self.assertNotIn("GEWÜNSCHTER STIL", r["auftrag"])

    def test_oberflaeche_gleiche_ids(self):
        import stil
        html = (BASIS / "static" / "index.html").read_text(encoding="utf-8")
        for liste, quelle in (("STIL_GENRES", stil.GENRES), ("STIL_LOOKS", stil.LOOKS)):
            zeile = re.search(rf"const {liste} = (\[.*?\]);", html, re.S).group(1)
            self.assertEqual(re.findall(r"\['(\w+)'", zeile), [k for k in quelle if k not in stil.MUSIK], liste)   # Musikstile: test_test_241
        self.assertIn("teile:['kBaukasten','kTechnik','titelKlapp']", html)
        self.assertLess(html.index('id="kTechnik"'), html.index('id="feldStil"'))
        self.assertLess(html.index('id="mehrEinst"'), html.index('id="feldStil"'))   # 2.5.0: unter „Mehr Einstellungen“
        self.assertIn("'stil'", html.split("const FELDER")[1].split("];")[0])   # wird mit dem Projekt gespeichert


# ------------------------------------------------------------------ Update von GitHub, Import (v1.34.0)
class Pruefliste137Test(Basis):
    def test_download_neustart(self):
        import github_update as gh
        from io import BytesIO
        from unittest.mock import patch
        kurz, ok = BytesIO(b"ab"), BytesIO(b"abcd")
        kurz.headers = ok.headers = {"Content-Length": "4"}
        with patch("urllib.request.urlopen", side_effect=[urllib.error.URLError(ConnectionResetError(10054)), kurz, ok]), \
                patch("github_update.time.sleep") as pause:
            self.assertEqual(gh._holen(gh.API, 4), b"abcd")
            self.assertEqual(pause.call_count, 2)

    def test_download_abbruch(self):
        import github_update as gh
        from unittest.mock import patch
        with patch("urllib.request.urlopen", side_effect=TimeoutError()) as oeffnen, patch("github_update.time.sleep"):
            with self.assertRaises(gh.GithubFehler):
                gh._holen(gh.API, 10)
            self.assertEqual(oeffnen.call_count, 3)

    def test_dialoge(self):
        import drehbuch
        a = dict(name="Bernd", text="Einen Glühwein?")
        b = dict(name="Dino", text="Klein?")
        p = dict(art="kurzfilm", dialog_plan={"1": [a,b,a]})
        eins, zwei = drehbuch.als_h3(a,"S1","German",1), drehbuch.als_h3(b,"S2","German")
        prompt = " ".join((eins,zwei,eins))
        self.assertEqual(drehbuch.dialog_check(p,1,prompt), [])
        for fehler in (prompt.replace("Bernd","Dino"),prompt.replace("S2","S1"),prompt.replace("Klein?","Ja?"),
                       prompt.replace(zwei,""),prompt + zwei,zwei+" "+eins+" "+eins,prompt[:-2]):
            self.assertTrue(drehbuch.dialog_check(p,1,fehler), fehler)
        wert("AKTUELL").update(p)
        w = self.senden("/api/prompt_check",dict(nr="1", prompt=eins))
        self.assertTrue(any(x["regel"]=="dialog_abgleich" for x in w))

    def test_werkstatt_freigabe(self):
        import werkstatt, routen_system
        self.addCleanup(werkstatt.ZUSTAND.clear)
        werkstatt.ZUSTAND.clear()
        self.ollama.antwort = {"en":"A single red cup", "de":"Ein einziger roter Becher"}
        self.maestro.antworten.update(get_creation_context={"context_id":"K","model_type":"Test"},
                                     prepare_authored_generation={"prepared_id":"P"},
                                     submit_authored_generation={"job_id":"J"})
        z = self.senden("/api/werkstatt/neues_bild",dict(name="Becher", beschreibung="Ein roter Becher"))
        self.assertEqual(z["status"],"wartet_auf_ok")
        self.assertEqual(self.maestro.aufrufe[0][1]["body"]["workflow"],"image.generate")
        self.assertEqual(self.maestro.aufrufe[1][1]["plan"]["prompt"],self.ollama.antwort["en"])
        self.assertIn(["Deutsch", self.ollama.antwort["de"]],z["tabelle"])
        self.senden("/api/werkstatt/starten",dict(prepared_id="alt"),500)
        self.assertNotIn("submit_authored_generation",self.maestro.namen())
        self.senden("/api/werkstatt/starten",dict(prepared_id="P"))
        self.assertTrue(routen_system._update_gesperrt(None))
        self.assertEqual(self.maestro.aufrufe[-1][1]["request_id"],"submit-P")
        self.senden("/api/werkstatt/starten",dict(prepared_id="P"),500)
        self.assertEqual(self.maestro.namen().count("submit_authored_generation"),1)
        aus = self.tmp / "ausgabe" / "Bild.png"
        aus.write_bytes(b"bild")
        ziel = Path(z["ziel"])
        ziel.parent.mkdir(parents=True,exist_ok=True)
        ziel.write_bytes(b"alt")
        self.maestro.antworten["get_job"] = {"status":"completed","output_files":[str(aus)]}
        r = self.senden("/api/werkstatt/status",{})
        self.assertEqual(Path(r["datei"]).read_bytes(),b"bild")
        self.assertEqual(ziel.read_bytes(),b"alt")


class Ablauf140Test(unittest.TestCase):
    def test_anschluss_bernd_dino(self):
        import planung
        projekt = {"bilder": [{"label": "Bernd", "rolle": "character"}],
                   "gegenstaende": [{"name": "Becher", "aussehen": "a single red cup"}]}
        ende = "Bernd holds a single red cup"
        alt = "[Shot 1] Final state: " + ende + "."
        ok = planung.clip_details(projekt, "[Shot 1] " + ende + ". Final state: Dino holds the cup.", alt)
        self.assertFalse(ok["anschluss"])
        self.assertEqual(ok["figuren"], ["Bernd"])
        self.assertEqual(ok["requisiten"], ["Becher"])
        self.assertEqual(ok["ende"], "Dino holds the cup")
        self.assertTrue(planung.clip_details(projekt, alt, alt)["anschluss"])
        self.assertTrue(planung.clip_details(projekt, "[Shot 1] Dino turns. [Shot 2] " + ende, alt)["anschluss"])
        self.assertFalse(planung.clip_details(projekt, alt, "")["anschluss"])

    def test_schritte(self):
        html = (BASIS / "static" / "index.html").read_text(encoding="utf-8")
        teile = re.findall(r"teile:\[([^\]]*)\]", html)
        self.assertEqual(len(teile), 11)
        for nr, name in enumerate(["kArt", "musikExtras", "kBesetzung", "kKulisse", "kTechnik", "kRegie", "konzeptKarte",
                                   "kShotliste", "testKarte", "goBox", "ergebnisKarte"]):
            self.assertIn(name, teile[nr])
        profi = html.split('id="pruefung">')[1].split('id="freigabe">')[0]
        self.assertIn('id="testKarte"', profi)
        self.assertIn('id="clipTab"', profi)
        self.assertNotIn('id="okHaken"', profi)


class GithubUpdateTest(Basis):
    def setUp(self):
        super().setUp()
        import github_update
        self.gh = github_update
        self._alt = (github_update._holen, github_update.CACHE)
        github_update.CACHE = self.tmp / "update_check.json"
        if github_update.CACHE.exists():
            github_update.CACHE.unlink()
        self.zip = UpdateTest._zip(self, {"app.py": "# neu\n", "zustand.py": 'VERSION = "9.9.9"\n', "static/versionen.js": "x"})
        import hashlib
        self.release = {"tag_name": "v9.9.9", "name": "Maestro Assistent AI 9.9.9", "published_at": "2026-12-24T10:00:00Z",
                        "body": "Neu: alles", "html_url": "https://github.com/PapaDerNerd/Maestro-Assistent-AI/releases/tag/v9.9.9",
                        "assets": [{"name": "update-9.9.9.zip", "size": len(self.zip),
                                    "digest": "sha256:" + hashlib.sha256(self.zip).hexdigest(),
                                    "browser_download_url": "https://github.com/PapaDerNerd/Maestro-Assistent-AI/releases/download/v9.9.9/update-9.9.9.zip"}]}
        self.abrufe = []

        def holen(url, max_bytes):
            self.abrufe.append(url)
            if url == github_update.API:
                return json.dumps(self.release).encode()
            return self.zip
        github_update._holen = holen

    def tearDown(self):
        self.gh._holen, self.gh.CACHE = self._alt
        super().tearDown()

    def test_update_bei_testclip_gesperrt(self):
        import render
        from unittest.mock import patch
        with patch.dict(render.TEST, {"status": "rendert"}):
            self.senden("/api/update_github?erzwingen=1", {"bestaetigt": True, "version": "9.9.9"}, 409)
        self.assertEqual(self.abrufe, [])

    def test_ai_cache_ignoriert_altes_repository(self):
        self.gh._merken({"quelle": "PapaDerNerd/maestro-assistent", "geprueft": time.time(),
                         "version": "99.0.0"})
        self.assertEqual(self.gh.still_pruefen("1.35.2")["version"], "9.9.9")
        self.assertEqual(self.abrufe, ["https://api.github.com/repos/PapaDerNerd/Maestro-Assistent-AI/releases/latest"])

    def test_falscher_release_pfad(self):
        asset = self.release["assets"][0]
        asset["browser_download_url"] = asset["browser_download_url"].replace("/v9.9.9/", "/v8.0.0/")
        with self.assertRaises(self.gh.GithubFehler):
            self.gh.herunterladen("1.35.2", "9.9.9")
        self.assertEqual(self.abrufe, [self.gh.API])

    def test_fehlendes_release(self):
        from unittest.mock import patch
        self.gh._holen = self._alt[0]
        error = urllib.error.HTTPError(self.gh.API, 404, "Not Found", {}, None)
        with patch("urllib.request.urlopen", side_effect=error):
            self.assertTrue(self.gh.pruefen("1.35.2")["kein_release"])
            with self.assertRaises(self.gh.GithubFehler):
                self.gh.herunterladen("1.35.2", "9.9.9")
            with self.assertRaises(self.gh.GithubFehler):
                self.gh._holen(self.gh.DOWNLOAD_PRAEFIX + "missing.zip", 100)

    def test_pruefen_und_herunterladen(self):
        erg = self.gh.pruefen("1.34.0")
        self.assertTrue(erg["neu"])
        self.assertEqual((erg["version"], erg["datum"]), ("9.9.9", "2026-12-24"))
        self.assertEqual(len(erg["sha256"]), 64)
        self.assertEqual(self.gh.herunterladen("1.34.0", "9.9.9"), self.zip)
        self.assertFalse(self.gh.pruefen("9.9.9")["neu"])
        self.assertFalse(self.gh.pruefen("10.0.0")["neu"])
        self.assertTrue(self.gh.version_tupel("1.10.0") > self.gh.version_tupel("1.9.9"))

    def test_falsche_pruefsumme_oder_version(self):
        self.release["assets"][0]["digest"] = "sha256:" + "0" * 64
        with self.assertRaises(self.gh.GithubFehler) as f:
            self.gh.herunterladen("1.34.0", "9.9.9")
        self.assertIn("Prüfsumme stimmt nicht", str(f.exception))
        import hashlib
        self.release["assets"][0]["digest"] = "sha256:" + hashlib.sha256(self.zip).hexdigest()
        with self.assertRaises(self.gh.GithubFehler):
            self.gh.herunterladen("1.34.0", "9.9.8")             # inzwischen andere Version
        self.release["assets"][0].pop("digest")              # ohne digest: Pruefsumme aus dem Release-Text
        self.release["body"] = "SHA-256: " + hashlib.sha256(self.zip).hexdigest()
        self.assertEqual(self.gh.herunterladen("1.34.0", "9.9.9"), self.zip)
        self.release["body"] = "ohne Pruefsumme"
        erg = self.gh.pruefen("1.34.0")
        self.assertIn("keine Prüfsumme", erg["hinweis"])
        with self.assertRaises(self.gh.GithubFehler):
            self.gh.herunterladen("1.34.0", "9.9.9")
        self.release["assets"][0]["browser_download_url"] = "https://boese.example/update-9.9.9.zip"
        self.assertEqual(self.gh.pruefen("1.34.0").get("url"), "")   # nur Downloads aus diesem Repo

    def test_zip_mit_anderer_version(self):
        import hashlib
        self.zip = UpdateTest._zip(self, {"app.py": "x", "zustand.py": 'VERSION = "1.0.0"\n', "static/versionen.js": "x"})
        self.release["assets"][0]["digest"] = "sha256:" + hashlib.sha256(self.zip).hexdigest()
        with self.assertRaises(self.gh.GithubFehler):
            self.gh.herunterladen("0.9.0", "9.9.9")

    def test_still_einmal_am_tag(self):
        self.gh.still_pruefen("1.34.0")
        self.gh.still_pruefen("1.34.0")
        self.assertEqual(self.abrufe.count(self.gh.API), 1)
        self.assertFalse(self.gh.still_pruefen("9.9.9")["neu"])   # nach dem Update kein Hinweis mehr

    def test_routen(self):
        r = self.holen("/api/update_pruefen")
        self.assertTrue(r["neu"])
        self.assertEqual(r["version"], "9.9.9")
        r = self.senden("/api/update_github", {"version": "9.9.9"}, erwarte=400)       # ohne Bestaetigung
        self.assertIn("bestätigen", r["fehler"])
        self.release["assets"][0]["digest"] = "sha256:" + "1" * 64
        r = self.senden("/api/update_github", {"bestaetigt": True, "version": "9.9.9"}, erwarte=400)
        self.assertIn("Prüfsumme", r["fehler"])


class ImportTest(Basis):
    def _import(self, name, daten, erwarte=200):
        req = urllib.request.Request(f"http://127.0.0.1:{self.port}/api/import?name=" + urllib.parse.quote(name), data=daten,
                                     headers={"Content-Type": "application/octet-stream", "X-MA-Token": _token()}, method="POST")
        try:
            with urllib.request.urlopen(req, timeout=30) as r:
                self.assertEqual(r.status, erwarte)
                return json.loads(r.read())
        except urllib.error.HTTPError as e:
            self.assertEqual(e.code, erwarte)
            antwort = json.loads(e.read())
            e.close()
            return antwort

    def test_bilder_und_songs(self):
        import urllib.parse  # noqa: F401
        medien = Path(wert("CONFIG")["medien_ordner"])
        medien.mkdir(parents=True, exist_ok=True)
        r = self._import("..\\..\\Michael Xmas.png", b"\x89PNG bild")
        self.assertEqual(Path(r["pfad"]), medien / "Import" / "Michael Xmas.png")    # Pfadteile weg, nur Import/
        self.assertEqual((medien / "Import" / "Michael Xmas.png").read_bytes(), b"\x89PNG bild")
        r2 = self._import("Michael Xmas.png", b"anderes bild")
        self.assertEqual(r2["name"], "Michael Xmas_2.png")                            # nichts ueberschrieben
        self.assertEqual((medien / "Import" / "Michael Xmas.png").read_bytes(), b"\x89PNG bild")
        self.assertEqual(self._import("Song.mp3", b"ID3 musik")["name"], "Song.mp3")
        self.assertIn("Nur Bilder", self._import("virus.exe", b"MZ", erwarte=400)["fehler"])
        d = self.holen("/api/dateien")
        self.assertIn(str(medien / "Import" / "Michael Xmas_2.png"), d["bilder"])
        self.assertIn(str(medien / "Import" / "Song.mp3"), d["audio"])


# ------------------------------------------------------------------ Mehr automatisch korrigieren (v1.35.0)
class AutoKorrekturTest(Basis):
    FORMAT = ("Vertical 9:16 portrait frame: everything upright and correctly oriented, never rotated or sideways, people stand "
              "upright with heads at the top of the frame, level camera with no roll or tilt, subjects composed vertically with depth.")
    WEG = ("The camera follows Dino as he walks through the crowds, gently swaying the glühwein mug in his hand, capturing the "
           "atmosphere of Christmas, which envelops and enchants him.")

    def test_eigener_formatsatz_und_augen_keine_warnung(self):
        w = pruefung.pruefen(f"[Shot 1] Dino walks to the stall. {self.FORMAT} Final state: x.", 10, "9:16", ["Dino"], {})
        self.assertEqual([x["regel"] for x in w], [])
        w = pruefung.pruefen("[Shot 1] Dino tilts his head, his cyan eyes reflecting the warm light. Final state: x.", 10, "16:9", ["Dino"], {})
        self.assertNotIn("spiegel", [x["regel"] for x in w])
        w = pruefung.pruefen("[Shot 1] Dino sees himself reflected in the shop window. Final state: x.", 10, "16:9", ["Dino"], {})
        self.assertIn("spiegel", [x["regel"] for x in w])

    def test_personen_und_paar(self):
        neben = {"the Verkäufer": "a stout man with a grey beard and a red apron"}
        p = "[Shot 1] Dino walks through the crowds. The Verkäufer smiles at the two. Dino says, <d>[German] So viele people hier.</d> Final state: x."
        w = {x["regel"]: x for x in pruefung.pruefen(p, 10, "16:9", ["Dino"], {}, nebenfiguren=neben)}
        self.assertTrue(w["person"]["korrigierbar"])
        self.assertTrue(w["paar"]["korrigierbar"])
        r = pruefung.korrigieren(p, None, None, ["Dino"], nebenfiguren=neben, dauer=10)
        self.assertIn("walks through the softly out-of-focus surroundings", r["prompt"])
        self.assertIn("smiles at Dino and the Verkäufer", r["prompt"])
        self.assertIn("So viele people hier", r["prompt"])                       # Dialog bleibt unberuehrt
        # mit genau einer Gruppen-Nebenfigur wird deren Name eingesetzt, Verneinungen bleiben
        gruppe = {"the Market Friends": "a group of six friends in winter coats"}
        r = pruefung.korrigieren("[Shot 1] Dino laughs with the guests; no other people join. Final state: x.", None, None, ["Dino"],
                                 nebenfiguren=gruppe, dauer=10)
        self.assertIn("laughs with the Market Friends", r["prompt"])
        self.assertIn("no other people join", r["prompt"])

    def test_doppelte_saetze_auch_aus_dem_vorigen_clip(self):
        vorher = f"[Shot 1] Dino walks slowly through the market. {self.WEG} Final state: Dino stands at the stall."
        vorher_korr = pruefung.korrigieren(vorher, None, None, ["Dino"], dauer=10)["prompt"]
        p = f"[Shot 1] Dino stops at the stall. {self.WEG} Dino stops at the stall. Final state: x."
        for v in (vorher, vorher_korr):
            r = pruefung.korrigieren(p, None, None, ["Dino"], dauer=10, vorher=v)
            self.assertEqual(r["prompt"], "[Shot 1] Dino stops at the stall. Final state: x.", v[:20])

    def test_ki_kuerzt_nur_mit_festen_teilen(self):
        import steckbrief
        proj = self.projekt(stil={"genres": ["fantasy"], "look": ""})
        lang = steckbrief.alles_einfuegen("[Shot 1] " + " ".join(f"Dino does thing number {i} slowly here." for i in range(20))
                                          + " [Shot 2] At 00:05.000, Dino waves. Final state: Dino stands.", proj)

        def gut(text, dauer):
            self.assertNotRegex(text, r"⟦|\[Shot|Style \(|Final state:")
            return "Dino does two things."
        r = pruefung.korrigieren(lang, ["saetze"], None, ["Dino"], dauer=10, kuerzer=gut)
        self.assertEqual(r["offen"], [])
        self.assertIn("Dino does two things", r["prompt"])
        self.assertIn("[Shot 2] At 00:05.000,", r["prompt"])
        self.assertIn("Style (identical in every clip):", r["prompt"])
        self.assertIn("Final state: Dino stands.", r["prompt"])
        r = pruefung.korrigieren(lang, ["saetze"], None, ["Dino"], dauer=10, kuerzer=lambda t, d: "[Shot 3] Dino waves.")
        self.assertIn("feste Teile", r["offen"][0])                               # verworfen, Prompt unveraendert
        self.assertEqual(r["prompt"], pruefung._aufraeumen(lang))

    def test_oberflaeche(self):
        html = (BASIS / "static" / "index.html").read_text(encoding="utf-8")
        self.assertIn('id="alleKorrKnopf"', html)
        self.assertIn("vorher}", html)

if __name__ == "__main__":
    ergebnis = unittest.main(verbosity=2, exit=False).result
    sys.exit(0 if ergebnis.wasSuccessful() else 1)
