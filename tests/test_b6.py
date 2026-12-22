"""Test B6: Handlungsliste ohne Handarbeit. Die Modellantworten stammen vom echten qwen3:8b (22.12.2026)."""
import json
import re
import unittest
from pathlib import Path

import handlung
import handlung_chat
import kontinuitaet
import kurzregie
import planer
import dialogplan
import steckbrief
from test_dialogplan import BECHER, antwort, formular, projekt

DB = json.loads(Path(__file__).with_name("qwen_b6.json").read_text(encoding="utf-8"))
GASSE = """1. Batman und Harley Quinn in einer Gasse. Harley hebt beide Ärmchen und versucht grinsend, Batman den Mittelfinger zu zeigen – mit Minifigur-Händen, was nicht klappt
Batman: "Was wird das?"
2. Batman schaut auf ihre Hände. Harley schaut auf ihre Hände, wühlt in ihren Taschen, wirft einige Dinge weg, zieht eine passende Ersatzhand heraus und tauscht sie aus
3. Harley zeigt stolz den Mittelfinger
Harley (frech): "So fatman, nimm das!"
4. Konfetti regnet, eine Figur seilt sich ab und zieht Harley nach oben"""
NAMEN = ["Batman", "Harley Quinn"]


class Modell:
    def __init__(self, db=DB):
        self.db, self.fragen = db, []

    def json_chat(self, system, user, schema, **kw):
        d = json.loads(user)
        self.fragen.append(d)
        for anfang, note, a in self.db:
            if d["scene"].startswith(anfang) and note == ("note" in d):
                return {k: v for k, v in a.items() if k in d["clauses"]}
        return {}


class TestB6(unittest.TestCase):
    def test_zerlegung_verliert_nichts(self):
        for text, soll in [
                ("Tom und Mia sitzen auf dem Sofa und lachen. Mia steht auf, geht zur Tür und öffnet sie.",
                 ["Tom und Mia sitzen auf dem Sofa", "Tom und Mia lachen", "Mia steht auf", "Mia geht zur Tür", "Mia öffnet sie"]),
                ("Mia trägt einen Hut, einen Schal und einen Mantel.", ["Mia trägt einen Hut, einen Schal und einen Mantel"]),
                ("Tom opens the box, looks inside and laughs.", ["Tom opens the box", "Tom looks inside", "Tom laughs"])]:
            with self.subTest(text=text):
                self.assertEqual([t for t, _ in kurzregie.mit_subjekt(kurzregie.teilsaetze(text, ["Tom", "Mia"]), ["Tom", "Mia"])], soll)

    def test_gasse(self):
        m = Modell()
        p = dict(szenen=GASSE, namen=NAMEN)
        liste, ruhend = kurzregie.planen(m, p)
        handlung.pruefen(dict(p, beats=liste), entwurf=True)
        self.assertEqual(len(m.fragen), 5)   # eine Frage je Szene, eine Nachfrage
        self.assertEqual(ruhend, ["Batman und Harley Quinn in einer Gasse"])
        en = [a["en"] for a in liste]
        self.assertEqual([a["szene"] for a in liste], [1]*3+[2]*6+[3]+[4]*3)
        self.assertIn("Batman looks at her hands", en)          # Modell hatte die Figuren vertauscht
        self.assertEqual(en[2], "Harley Quinn's hand stays closed")
        self.assertEqual(liste[2]["voraus"], ["B2"])
        self.assertTrue(liste[8]["zustand"])
        self.assertTrue(liste[11]["gast"])
        self.assertTrue(liste[12]["ortwechsel"])
        self.assertFalse([e for e in en if "Harley" in e and "Harley Quinn" not in e])

    def test_kleingeschriebene_figuren(self):
        n = ["harley", "batman"]
        self.assertEqual(kurzregie.namen_angleichen("Harley Quinn raises both arms at Batman", n), "harley raises both arms at batman")
        self.assertEqual(kurzregie.namen_angleichen("Rose lifts a rose", ["Rose"]), "Rose lifts a rose")
        p = dict(szenen=GASSE.replace("Harley Quinn", "Harley"), namen=n)
        db = [[z.replace("Harley Quinn", "Harley"), note, {k: dict(v, actions=[a.replace("Harley Quinn", "Harley") for a in v["actions"]],
               result=v["result"].replace("Harley Quinn", "Harley")) for k, v in e.items()}] for z, note, e in DB]
        liste, _ = kurzregie.planen(Modell(db), p)
        self.assertEqual(liste[0]["en"], "harley raises both arms")
        self.assertTrue(all(a["en"] for a in liste))
        handlung.pruefen(dict(p, beats=liste), entwurf=True)

    def test_dritte_figur(self):
        self.assertEqual([t for t, _ in kurzregie.mit_subjekt(kurzregie.teilsaetze("Joker seilt sich ab und zieht Harley nach oben. Dann hebt Batman den Arm und lacht.",
                         ["Harley", "Batman"]), ["Harley", "Batman"])][:2], ["Joker seilt sich ab", "Joker zieht Harley nach oben"])

    def test_korrektur_bleibt(self):
        p = dict(szenen=GASSE, namen=NAMEN)
        liste, _ = kurzregie.planen(Modell(), p)
        liste[0]["en"] = "Harley Quinn waves"
        m = Modell()
        neu, _ = kurzregie.planen(m, dict(p, szenen=GASSE.replace("Was wird das?", "Was soll das?"), beats=liste))
        self.assertEqual((neu[0]["en"], m.fragen), ("Harley Quinn waves", []))
        m = Modell()
        kurzregie.planen(m, dict(p, namen=["Batman", "Harley"], beats=liste))
        self.assertTrue(m.fragen)

    def test_offene_zeile(self):
        liste, _ = kurzregie.planen(Modell([]), dict(szenen="1. Tom öffnet die Tür.\nTom: Hallo", namen=["Tom"]))
        self.assertEqual((liste[0]["en"], liste[0]["offen"]), ("", ["en"]))
        self.assertEqual(kurzregie.planen(Modell([]), dict(szenen="1. Küche.\nTom: Hallo", namen=["Tom"]))[0], [])

    def test_becher_bis_freigabe(self):
        p = projekt(BECHER)
        p["briefing"] = "Regieentscheidungen\nDino steht vor der Theke."
        liste, _ = kurzregie.planen(Modell(), dict(p, namen=["Bernd", "Dino"]))
        self.assertIn("Dino points at his own chest", [a["en"] for a in liste])
        p.update(beats=liste, beat_script=BECHER, beat_required=True)
        handlung.pruefen(p)
        handlung.budget(p)
        dialogplan.entwurf(p, antwort(p))
        p.update(dialogplan.pruefen(p, formular(p)))
        t = planer.kurzfilm_nachbearbeiten({}, p, p["fenster"][0])["video_prompt"]
        p["prompts"] = [dict(video_prompt=t)]
        self.assertEqual(len(re.findall("hands the single red mug to Dino, who takes it with both tiny arms", t)), 1)
        self.assertEqual(t.count("Final state:"), 1)
        self.assertNotRegex(t, r"\bcup\b|glühwein mug")
        kontinuitaet.pruefe_freigabe(p, zeit_ok=handlung.stand(p))

    def test_beweglich_ist_nicht_fest(self):
        g = [dict(name=n, aussehen="a plain thing") for n in ("Ersatzhand", "red neon sign")]
        p = dict(szenen=GASSE, gegenstaende=g)
        self.assertEqual(len(steckbrief.gegenstaende(p)), 2)
        self.assertEqual([x["name"] for x in steckbrief.gegenstaende(dict(p, beats=[dict(en="")]))], ["red neon sign"])

    def test_chat_tolerant(self):
        p = dict(szenen=GASSE, namen=NAMEN)
        zeile = dict(id="B1", text="winkt", en="Batman waves", szene="1", typ="Geste", ziel=None, sekunden="1,5", extra="x")
        aus = handlung_chat.lesen(dict(p, antwort=json.dumps(dict(beats=[zeile, dict(zeile, id="B2", szene=0)]))))
        self.assertEqual([a["szene"] for a in aus], [1, 0])
        self.assertEqual((aus[0]["ziel"], aus[0]["sekunden"], "extra" in aus[0]), ("", 1.5, False))

    def test_zeit_geeicht(self):
        liste, _ = kurzregie.planen(Modell(), dict(szenen=BECHER, namen=["Bernd", "Dino"]))
        rede = [d for s in handlung.struktur(dict(szenen=BECHER, namen=["Bernd", "Dino"])) for d in s["dialoge"]]
        self.assertEqual(handlung.zeit(liste, rede, 10), ("", False))   # lief als Video in 10 s

    def test_theke_verdeckt_hose(self):
        look = "red knit sweater, dark green apron, blue denim jeans, brown lace-up work boots, red Santa hat"
        p = dict(bilder=[dict(label="Bernd", rolle="character", steckbrief=look), dict(label="Dino", rolle="character", steckbrief="blue scales, clawed feet")])
        text = ("[Shot 1] At 00:00.000, From outside, the same fixed counter hides the lower body of Bernd inside while Dino remains "
                "outside. Bernd smiles. Dino nods.")
        fertig = steckbrief.alles_einfuegen(text, p)
        self.assertIn("Bernd (red knit sweater, dark green apron, red Santa hat)", fertig)
        self.assertIn("Dino (blue scales, clawed feet)", fertig)
        self.assertEqual(steckbrief.alles_einfuegen(fertig, p), fertig)
        self.assertIn("work boots", steckbrief.alles_einfuegen("[Shot 1] At 00:00.000, Bernd walks.", p))

    def test_bude_statt_theke_gewaehlt(self):
        p = projekt(BECHER)
        p["bilder"].append(dict(label="markt", rolle="scene", steckbrief="A Christmas market square, featuring a wooden mulled wine stall and a carousel."))
        a = antwort(p)
        a["orte"] = [dict(quelle="wooden mulled wine stall", en="wooden mulled wine stall")]
        dialogplan.entwurf(p, a)
        self.assertEqual(p["ortsbezug"], "inside the mulled wine stall")
        soll = dialogplan.pruefen(p, formular(p))["standorte"]
        k = dict(formular(p), ortsbezug="mulled wine stall")
        k["positionen"] = [w.replace("counter", "mulled wine stall") for w in k["positionen"]]
        neu = dialogplan.pruefen(p, k)
        self.assertEqual((neu["standorte"], neu["ortsbezug"]), (soll, "inside the mulled wine stall"))
        with self.assertRaisesRegex(ValueError, "Glühweinbecher"):
            dialogplan.pruefen(p, dict(formular(p), motive=["Glühweinbecher = a single "]))

    def test_name_automatisch(self):
        import eingaben_en
        from unittest.mock import Mock
        eingaben_en._CACHE.clear()
        m = Mock()
        m.json_chat.return_value = dict(english_translation="a Glühwein cup")
        self.assertEqual(eingaben_en.motive(m, ["Glühweinbecher = a single ", "Hut = a single red hat"]),
                         ["Glühweinbecher = a single mulled wine cup", "Hut = a single red hat"])

    def test_offene_front_und_aermchen(self):
        p = projekt(BECHER)
        p["bilder"].append(dict(label="markt", rolle="scene", steckbrief="A wooden mulled wine stall at a snow-dusted Christmas market at night, "
            "with an open serving front, an empty wooden counter, a warmly lit wooden interior, a garland with fairy lights and a Christmas tree behind it"))
        p["bilder"][0]["steckbrief"] = "red knit sweater, blue jeans"
        p["requisit_namen"] = {"Ärmchen": "arm"}
        a = antwort(p)
        a["requisiten"].append(dict(de="Ärmchen", en="arm"))
        dialogplan.entwurf(p, a)
        self.assertEqual(p["ortsbezug"], "inside the mulled wine stall")
        self.assertEqual(p["requisit_namen"], {"Glühweinbecher": "red mug"})
        p.update(dialogplan.pruefen(p, formular(p)))
        t = planer.kurzfilm_nachbearbeiten({}, p, p["fenster"][0])["video_prompt"]
        t = steckbrief.alles_einfuegen(t, p)
        self.assertIn("inside the mulled wine stall, behind its wooden counter", t)
        self.assertNotRegex(t.split("Scene (")[0], "jeans")
        self.assertNotIn("open serving front stays", t)
        self.assertNotIn("on the empty", t)

    def test_ortsbild_ohne_person(self):
        import tempfile
        import werkstatt
        from unittest.mock import Mock, patch
        with tempfile.TemporaryDirectory() as d:
            bild = Path(d) / "Bude.png"
            bild.write_bytes(b"\x89PNG\r\n\x1a\n" + b"\0" * 8 + (529).to_bytes(4, "big") + (941).to_bytes(4, "big"))
            with patch.object(werkstatt, "_check"), patch.object(werkstatt.planer, "hochladen", return_value="x"), \
                    patch.object(werkstatt, "_vorbereiten", side_effect=lambda m, a, body, t, z, i: dict(body=body)) as v:
                with patch.object(werkstatt.prompt_sprache, "pruefen", return_value=[]):
                    def check(o, c, a): c["prompt_de"] = ""
                    with patch.object(werkstatt, "_check", side_effect=check):
                        r = werkstatt.bild_pruefen(Mock(), Mock(), {}, str(bild), "Remove the urns and the lanterns from the counter", "leer", True, ort=True)
        self.assertNotRegex(r["anweisung"], r"person|standing|Full body|studio")
        self.assertIn("Remove the urns", r["anweisung"])
        self.assertIn("No people.", r["anweisung"])
        self.assertEqual(r["body"]["resolution"], "576x1024")

    def test_orte_deutsch_und_kurz(self):
        import eingaben_en
        from unittest.mock import Mock, patch
        eingaben_en._CACHE.clear()
        text = "narrow alley between tall buildings, brick walls, rough texture, near trash bin black plastic, metal fire escapes"
        p = projekt(BECHER)
        p["bilder"].append(dict(label="gasse", rolle="scene", steckbrief=text))
        o = dialogplan.ortsvorschlaege(p, dict(orte=[dict(quelle=x.strip(), en=x.strip()) for x in text.split(",")]))
        self.assertEqual([x["en"] for x in o], ["narrow alley between tall buildings", "brick walls", "metal fire escapes"])
        m = Mock()
        m.json_chat.return_value = {"1": "schmale Gasse zwischen Hochhäusern", "2": "Backsteinmauern", "3": ""}
        q = dict(ortsvorschlaege=o, positionsliste=[dict(auswahl=[dict(en="brick walls", de="brick walls"), dict(en="counter", de="Theke")])])
        with patch.object(eingaben_en.sprache, "englisch", return_value=True):
            eingaben_en.deutsche_namen(m, q)
        self.assertFalse(m.json_chat.called)
        with patch.object(eingaben_en.sprache, "englisch", return_value=False):
            eingaben_en.deutsche_namen(m, q)
        self.assertEqual([x["de"] for x in o], ["Schmale Gasse zwischen Hochhäusern", "Backsteinmauern", "metal fire escapes"])
        self.assertEqual([x["de"] for x in q["positionsliste"][0]["auswahl"]], ["Backsteinmauern", "Theke"])
        self.assertEqual(o[1]["en"], "brick walls")

    def test_nebenfigur_und_uebergang(self):
        import kulisse
        import planung
        from unittest.mock import Mock
        p = dict(bilder=[dict(label="harley", rolle="character", steckbrief="pigtails")], szenen="1. harley steht.",
                 beats=[dict(en="Confetti falls"), dict(en="Joker lowers himself", gast=True), dict(en="A figure descends", gast=True)])
        self.assertEqual(steckbrief.nebenfiguren_konzept(p), [("Joker", "")])
        p["nebenfiguren"] = {"Joker": "lego minifigure, green hair, purple suit"}
        self.assertIn("Joker = lego minifigure, green hair, purple suit", steckbrief.alles_einfuegen("[Shot 1] At 00:00.000, Joker waves.", p))
        a = "[Shot 1] At 00:00.000, Harley waves. Final state: harley is in the foreground, batman is in the background."
        for start, fehlt in [("Batman is in the background. Harley is in the foreground.", False), ("Harley sits.", True)]:
            self.assertEqual(planung.clip_details(p, "[Shot 1] At 00:00.000, " + start, a)["anschluss"], fehlt)
        m = Mock()
        leer = dict(lage="left", haltung="")
        m.json_chat.return_value = dict(ortsplan=[], gegenstaende=[dict(leer, name=n, aussehen="old") for n in ("brick wall", "window", "bronze statue", "garbage bag")])
        r = kulisse.vorschlag(dict(aktion="script", szenen="x"), None, lambda: m, None)
        self.assertEqual([g["name"] for g in r["gegenstaende"]], ["bronze statue"])

    def test_keine_erfundene_bar(self):
        import briefing
        from unittest.mock import Mock
        ort = dict(label="gasse", rolle="scene", steckbrief="narrow alley, brick walls, metal fire escapes")
        text = "Harley ärgert Batman. Die Story bleibt im Bar-Setting, wo Harley sich wohl fühlt. Wichtig ist eine Bartheke. Barfuß ist niemand."
        m = Mock()
        m.json_chat.return_value = dict(briefing=text)
        d = dict(art="kurzfilm", szenen="1. Harley und Batman stehen in einer Gasse.", orte=[ort], figuren=[])
        self.assertEqual(briefing.mit_ollama(m, d)["briefing"], "Harley ärgert Batman. Barfuß ist niemand.")
        self.assertIn("narrow alley", m.json_chat.call_args.args[1])
        self.assertIn("Bar-Setting", briefing.ohne_erfundene_orte(text, dict(d, szenen="1. Harley steht an der Bar.")))
        p = dict(szenen=d["szenen"], briefing=text, bilder=[dict(label=n, rolle="character") for n in ("Harley", "Batman")] + [ort])
        self.assertNotIn("Bar", str(dialogplan.fragen(p)))
        p["briefing"] = text + "\nRegieentscheidungen\nHarley steht vor der Bar."
        self.assertIn("Bar", dialogplan.kontext(p))

    def test_deutsche_angaben(self):
        import eingaben_en
        from unittest.mock import Mock
        from ollama_client import OllamaFehler
        eingaben_en._CACHE.clear()
        m = Mock()
        m.json_chat.return_value = dict(english_translation="behind the counter")
        k = dict(ortsbezug="", positionen=["hinter der Theke", "in front of the counter", "im Hintergrund", "hinter der Theke"])
        eingaben_en.konzept(m, k)
        self.assertEqual(k["positionen"], ["behind the counter", "in front of the counter", "in the background", "behind the counter"])
        self.assertEqual(m.json_chat.call_count, 1)
        m.json_chat.return_value = dict(english_translation="the red cape and a sword")
        b = [dict(ausruestung="roter Umhang und ein Schwert"), dict(ausruestung="")]
        eingaben_en.besetzung(m, b)
        self.assertEqual(b[0]["ausruestung"], "the red cape and a sword")
        m.json_chat.return_value = dict(english_translation="Rucksack für die Schule")
        with self.assertRaises(ValueError):
            eingaben_en.phrase(m, "equipment", "Rucksack für die Schule")
        for text, antwort, soll in [("Sportplatz", "The location is: Sports field.", "sports field"),
                                    ("Glühweinbude am Markt", "The location is: Glühwein stand at the market.", "mulled wine stand at the market"),
                                    ("Hamburg", "The filming location is: Hamburg.", "Hamburg"), ("Glühweinstand", "", "mulled wine stall")]:
            m.json_chat.return_value = dict(english_translation=antwort)
            self.assertEqual(eingaben_en.phrase(m, "place", text), soll)
        m.json_chat.side_effect = OllamaFehler("aus")
        self.assertEqual(eingaben_en.phrase(m, "equipment", "silver helmet"), "silver helmet")
        with self.assertRaises(OllamaFehler):
            eingaben_en.phrase(m, "place", "Bude für Glühwein")


class SperrfensterRendernTest(unittest.TestCase):
    def _lauf(self, antwort):
        import render
        from unittest import mock
        maestro = mock.Mock(); maestro.aufruf.return_value = {"result": antwort}
        with mock.patch.dict(render.TEST, {"status": "rendert", "job_id": "j1", "start": 0}, clear=True), \
                mock.patch.object(render, "mcp", return_value=maestro), \
                mock.patch.object(render.schutz, "_op_id", return_value="stop"), \
                mock.patch.object(render.lernzeit, "job"), mock.patch.object(render.protokoll, "eintragen"):
            try:
                render.test_abbrechen()
            except render.MaestroFehler:
                pass
            return dict(render.TEST), maestro.aufruf.call_args

    def test_testclip_abbrechen(self):
        stand, aufruf = self._lauf({"cancelled": True})
        self.assertEqual(stand["status"], "fehler")
        self.assertEqual(aufruf.args[1]["path_params"], {"pid": "j1"})

    def test_maestro_lehnt_ab(self):
        self.assertEqual(self._lauf({"cancelled": False})[0]["status"], "rendert")

    def test_ohne_render_kein_abbruch(self):
        import render
        from unittest import mock
        with mock.patch.dict(render.TEST, {}, clear=True), self.assertRaises(render.MaestroFehler):
            render.test_abbrechen()

    def test_aussehen_ohne_verneintes_beispiel(self):
        import steckbrief
        self.assertNotIn("Santa", steckbrief.nebenfigur_anweisung("joker", "grüne Haare", ["batman"])[0])


class GastUndFinaleTest(unittest.TestCase):
    """Befunde aus dem Batman-Testclip vom 22.12.2026, 21:58 Uhr."""
    SZENE = ("Die Kamera fährt zurück und zeigt die Gasse. Joker steht oben auf einem Steg und lacht. "
             "Harley schwebt nach oben aus dem Bild.")

    def _liste(self):
        class M:
            def json_chat(self, system, user, schema, **kw):
                if user.startswith("Phrase"):
                    return {"english_translation": "Joker stands on top of a platform"}
                d = {"lacht": "Joker laughs", "schwebt": "Harley floats upward out of the frame"}
                return {i: dict(actions=[next(v for k, v in d.items() if k in t)], type="action", result="")
                        for i, t in json.loads(user)["clauses"].items()}
        return kurzregie.planen(M(), dict(szenen=self.SZENE, namen=["harley", "batman"]))[0]

    def test_platz_kamera_und_abgang(self):
        liste = self._liste()
        self.assertEqual([a["en"] for a in liste], [
            "The view pulls back smoothly to a wide shot of the whole scene", "Joker stands on top of a platform",
            "Joker laughs", "harley floats upward out of the frame"])
        self.assertEqual([a["gast"] for a in liste], [False, True, True, False])
        self.assertTrue(liste[0]["kamera"])
        self.assertTrue(liste[3]["abwesend"])

    def test_gast_braucht_aussehen(self):
        p = dict(beats=self._liste(), bilder=[dict(label="harley", rolle="character")])
        self.assertEqual(steckbrief.gaeste_ohne_aussehen(p, "Joker laughs."), ["Joker"])
        self.assertEqual(steckbrief.gaeste_ohne_aussehen(p, "Harley laughs."), [])
        p["nebenfiguren"] = {"joker": "A single minifigure with green hair"}
        self.assertEqual(steckbrief.gaeste_ohne_aussehen(p, "Joker laughs."), [])

    def test_dinge_sind_keine_gaeste(self):
        for text, en in [("Konfetti regnet", "Confetti falls"), ("Ein Hund bellt", "A dog barks"), ("Smoke rises", "Smoke rises")]:
            self.assertEqual(steckbrief.gast_name(dict(gast=True, text=text, en=en)), "")

    def test_tausch_nennt_ersatzteil(self):
        liste = [dict(en="harley pulls out a prosthetic hand with the middle finger"),
                 dict(en="harley swaps her hand", merkmal="hand", zustand="harley wears the replacement hand")]
        kurzregie._ersatzteile(liste)
        self.assertEqual(liste[1]["zustand"], "harley wears the prosthetic hand with a raised middle finger")
        self.assertIn("pulls off her own hand", liste[1]["en"])

    def test_ersatzhand_im_folgeclip(self):
        liste = [dict(en="harley pulls out a skin-colored spare hand with a middle finger"),
                 dict(en="harley swaps her hand", merkmal="hand", zustand="x"),
                 dict(en="harley points her middle finger at batman")]
        kurzregie._ersatzteile(liste)
        self.assertEqual(liste[2]["en"], "harley holds up the skin-colored spare hand with a raised middle finger toward batman, "
                                         "her other hand is empty")
        look = {"harley": "red jacket; white gloves", "batman": "black gloves"}
        folge = "Harley wears the spare hand. Harley says <d>x</d> Final state: harley wears the spare hand."
        self.assertEqual(steckbrief.sichtbare_kleidung(folge, look),
                         {"harley": "red jacket; one white glove on the other hand", "batman": "black gloves"})
        self.assertEqual(steckbrief.sichtbare_kleidung("Harley waves. <d>x</d> Final state: harley wears the spare hand.", look), look)

    def test_tausch_behaelt_beschreibung(self):
        for en, ding in [
                ("harley pulls out a skin-colored replacement hand with an outstretched middle finger",
                 "skin-colored replacement hand with an outstretched middle finger"),
                ("harley pulls a yellow spare hand with a middle finger out of her pocket", "yellow spare hand with a raised middle finger"),
                ("harley takes the spare hand from her pocket", "spare hand")]:
            with self.subTest(en=en):
                liste = [dict(en=en), dict(en="harley swaps her hand", merkmal="hand", zustand="x")]
                kurzregie._ersatzteile(liste)
                self.assertEqual(liste[1]["zustand"], "harley wears the " + ding)


class FesteSeitenTest(unittest.TestCase):
    def test_seiten_bleiben_in_jedem_clip_gleich(self):
        import requisiten
        p = dict(beats=[1], szenen="1. Tom winkt.\nTom: Das ist links!", bilder=[dict(label=n, rolle="character") for n in ("Tom", "Mia")])
        soll = "Tom is on the left side of the frame, Mia is on the right side"
        self.assertEqual(requisiten.feste_seiten(p, ["Mia is in the background", "Tom is in the foreground"]), soll)
        self.assertEqual(requisiten.feste_seiten(p, ["Mia is in the foreground", "Tom is in the background"]), soll)
        self.assertEqual(requisiten.feste_seiten(p, ["Mia is behind the counter", "Tom is in the foreground"]), "")
        lage = ["Mia is in the background", "Tom is in the foreground"]
        andersrum = "Mia is on the left side of the frame, Tom is on the right side"
        frage = "Kameravorschläge\n1. Tom links\nRegieentscheidungen\nWo im Bild soll {0} sein? (optional) — {0} "
        for extra in (dict(szenen="1. Tom steht rechts."), dict(briefing=frage.format("Tom") + "steht rechts"),
                      dict(briefing=frage.format("Mia") + "links im Bild"),
                      dict(briefing=frage.format("Mia") + "steht links\nTom steht rechts", szenen="1. Tom steht links."),
                      dict(antworten="Mia is on the left side of the frame")):
            with self.subTest(extra=extra):
                self.assertEqual(requisiten.feste_seiten(dict(p, **extra), lage), andersrum)
        for unklar in ("1. Tom schaut. Ein Hund kommt von links.", "1. Tom steht links. Mia steht links."):
            self.assertEqual(requisiten.feste_seiten(dict(p, szenen=unklar), lage), "")
        self.assertEqual(requisiten.feste_seiten(dict(p, szenen="1. Tom hebt den rechten Arm."), lage), soll)
        self.assertEqual(requisiten.feste_seiten(dict(p, beats=[]), ["Mia is in the background", "Tom is in the foreground"]), "")


if __name__ == "__main__":
    unittest.main()
