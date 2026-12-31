"""HTTP-Routen: Projekt planen, pruefen, rendern, speichern, Darsteller, Prompt-Check, Testlauf.

Teil des Maestro Assistenten (aus app.py ausgelagert in v1.9.0)."""
from __future__ import annotations

import steckbrief
import kulisse
import kontinuitaet

import briefing
import ki_regie
import render
from zustand import ARBEIT

import protokoll
from urllib.parse import parse_qs

import claude_bruecke
import re
import drehbuch
import planer
import stil
import pruefung as promptcheck
from mcp_client import MaestroFehler
from ollama_client import OllamaFehler
from pathlib import Path
from planung import SONG_ANALYSE, claude_uebernehmen, erneut_pruefen, konzept_neu, plan_erstellen, prompts_schreiben, song_analysieren
from render import rendern, testlauf_starten, testlauf_status, testlauf_vorbereiten
from zustand import AKTUELL, CONFIG, im_hintergrund, mcp, oeffentliches_projekt, ollama, ollama_bild
import bildgen
import galerie as galerie_ordner


NICHT = object()   # "Route gehoert nicht zu diesem Modul"


def nebenfiguren_liste() -> list[dict]:
    """Nebenfiguren fuer Seite 2: Name, Konzepttext, englisches Aussehen und woher es stammt."""
    konzept = dict(steckbrief.nebenfiguren_konzept(AKTUELL))
    eigen = AKTUELL.get("nebenfiguren") or {}
    auto = AKTUELL.get("nebenfiguren_auto") or {}
    namen = list(konzept) + [n for n in list(eigen) + list(auto) if n not in konzept]
    haupt = set(planer.namen(AKTUELL))
    clips = AKTUELL.get("prompts") or []
    aus = []
    for n in dict.fromkeys(namen):
        if n in haupt:
            continue
        in_clips = [i + 1 for i, p in enumerate(clips) if steckbrief._kommt_vor(n, (p or {}).get("video_prompt", ""))]
        aus.append({"name": n, "konzept": konzept.get(n, ""), "aussehen": eigen.get(n) or auto.get(n, ""),
                    "quelle": "eigen" if eigen.get(n) else ("auto" if auto.get(n) else ""), "clips": in_clips})
    return aus


def gegenstaende_liste() -> list[dict]:
    """v1.29.0: feste Gegenstaende fuer Seite 2 (mit Clips, in denen sie vorkommen)."""
    alle = steckbrief.gegenstaende(AKTUELL)
    clips = AKTUELL.get("prompts") or []
    aus = []
    for g in AKTUELL.get("gegenstaende") or []:
        if not isinstance(g, dict):
            continue
        voll = next((x for x in alle if x["name"] == g.get("name")), None)
        in_clips = [i + 1 for i, p in enumerate(clips) if voll and steckbrief._ding_kommt_vor(voll, (p or {}).get("video_prompt", ""), alle)]
        aus.append({"name": g.get("name", ""), "aussehen": g.get("aussehen", ""), "lage": g.get("lage", ""),
                    "haltung": g.get("haltung", ""), "bild": g.get("bild", ""), "clips": in_clips, "beweglich": bool(voll and voll.get("beweglich")),
                    "bild_da": bool(g.get("bild")) and Path(str(g.get("bild"))).is_file(),
                    "haltung_standard": steckbrief.HALTUNG_STANDARD.get(steckbrief.ding_hauptwort(g) if voll else "", "")})
    return aus


def _projekt_rendert() -> bool:
    return AKTUELL.get("status") == "rendert" or (AKTUELL.get("nachdreh") or {}).get("status") == "rendert"


_fortschritt = {}


def get(h, url):
    if url.path=="/api/handlung_status":
        return h._json(_fortschritt.copy())
    if url.path == "/api/gegenstaende":
        return h._json({"liste": gegenstaende_liste(), "abgelehnt": bool(AKTUELL.get("gegenstaende_abgelehnt"))})
    if url.path == "/api/ortsplan":   # v1.30.0
        ortsbild = next((b for b in AKTUELL.get("bilder") or [] if b.get("rolle") == "scene"), {})
        return h._json({"plan": AKTUELL.get("ortsplan") or [], "bild": ortsbild.get("pfad", ""), "ort": ortsbild.get("label", ""),
                        "veraltet": bool(AKTUELL.get("ortsplan") and AKTUELL.get("ortsplan_bild") not in ("", None, ortsbild.get("pfad"))),
                        "konflikte": [i + 1 for i, p in enumerate(AKTUELL.get("prompts") or [])
                                      if steckbrief.seiten_konflikte(p.get("video_prompt", ""), steckbrief.ortsplan(AKTUELL))]})
    if url.path == "/api/bild_erzeugen":
        import lernzeit
        return h._json(dict(bildgen.ZUSTAND,zeitprognose=lernzeit.job(bildgen.ZUSTAND.get("job_id"))))
    if url.path == "/api/nebenfiguren":
        return h._json({"liste": nebenfiguren_liste()})
    if url.path == "/api/protokoll":
        q = parse_qs(url.query)
        name = q.get("name", [""])[0] or AKTUELL.get("name", "")
        return h._json({"name": name, "arten": protokoll.ARTEN,
                        "eintraege": protokoll.lesen(name, int(q.get("anzahl", ["400"])[0]), q.get("art", [""])[0])})
    if url.path == "/api/protokoll_text":
        name = parse_qs(url.query).get("name", [""])[0] or AKTUELL.get("name", "")
        roh = protokoll.als_text(name).encode("utf-8")
        h.send_response(200)
        h.send_header("Content-Type", "text/plain; charset=utf-8")
        h.send_header("Content-Disposition", f'attachment; filename="protokoll_{planer.sicherer_name(name)}.txt"')
        h.send_header("Content-Length", str(len(roh)))
        h.end_headers()
        h.wfile.write(roh)
        return True
    if url.path == "/api/darsteller":
        return h._json(planer.darsteller_liste())
    if url.path == "/api/eingaben":
        return h._json(planer.eingaben_liste())
    if url.path == "/api/projekte":
        return h._json(planer.projekte_liste())
    if url.path == "/api/papierkorb":
        import papierkorb
        return h._json(papierkorb.liste())
    return NICHT


def post(h, url, body):
    if url.path == "/api/zufall":   # kleines Test-Drehbuch, ohne KI
        import zufall
        namen = body.get("figuren") if isinstance(body.get("figuren"), list) else []
        return h._json(zufall.wuerfeln([str(n) for n in namen], str(body.get("ort") or ""), body.get("sprache") == "en", str(body.get("zuletzt") or "")))
    if url.path in ("/api/helfer_auftrag", "/api/helfer_antwort"):   # freiwillige KI-Chats zum Kopieren
        import helfer
        if body.get("helfer") == "gegenlesen":   # Der Plan kann zu einem anderen Projekt gehören als das Formular
            body.update({k: AKTUELL.get(k) for k in ("art", "szenen", "briefing", "bilder")})
        try:
            return h._json({"auftrag": helfer.auftrag(body)} if url.path.endswith("_auftrag") else helfer.lesen(body))
        except (ValueError, TypeError, KeyError, AttributeError) as e:
            return h._json({"fehler": str(e)}, 400)
    if url.path == "/api/deutsch":   # deutsche Lesehilfe zu englischen Angaben
        texte = body.get("texte") if isinstance(body.get("texte"), list) else []
        # Während eines Renders oder einer Aufgabe gehört der Grafikspeicher Maestro
        frei = not (_projekt_rendert() or render.TEST.get("status") == "rendert") and ARBEIT.acquire(blocking=False)
        try:
            return h._json({"deutsch": kulisse.deutsch(texte, ollama() if frei else None)})
        except (OllamaFehler, OSError):
            return h._json({"deutsch": kulisse.deutsch(texte, None)})
        finally:
            if frei:
                ARBEIT.release()
    if url.path in ("/api/kulisse", "/api/ki_regie") or (url.path=="/api/handlung" and body.get("analyse")):
        if _projekt_rendert() or render.TEST.get("status") == "rendert" or not ARBEIT.acquire(blocking=False):
            return h._json({"fehler": "Bitte die laufende Aufgabe abwarten."}, 409)
        try:
            if url.path=="/api/handlung":
                import handlung, kurzregie
                def melden_aktion(i,n):
                    _fortschritt.update(i=i,n=n,token=body.get("fortschritt"))
                try:
                    if body.get("gruendlich"):
                        daten=dict(beats=handlung.vorschlag(ollama(),body,melden_aktion))
                    elif body.get("zeile"):
                        import requisiten
                        z=body["zeile"]
                        sz=handlung.struktur(body)
                        obj=requisiten.inventar(body)
                        neu=kurzregie.einzeln(ollama(),z["text"],sz[z["szene"]-1]["text"],z["szene"],body.get("namen") or [],
                            [handlung.drehbuch._rede_norm(d["text"]) for x in sz for d in x["dialoge"]],
                            {o.de:o.en for o in obj.values() if o.en and o.genannt(z["text"])})
                        daten=dict(zeile=dict(neu,id=z["id"],nach=z["nach"],voraus=z.get("voraus",[]),quelle=z.get("quelle") or "hand"))
                    else:
                        beats,ruhend=kurzregie.planen(ollama(),body,melden_aktion)
                        daten=dict(beats=beats,ruhend=ruhend)
                finally:
                    _fortschritt.clear()
            elif url.path == "/api/kulisse":
                daten = kulisse.vorschlag(body, CONFIG.get("medien_ordner"), ollama, ollama_bild)
            elif body.get("ziel") in claude_bruecke.ZIELE:
                daten = ki_regie.kopieren(body)
            else:
                daten = ki_regie.analysieren(body, ollama(), ollama_bild(), CONFIG)
            code = 200
        except (ValueError, OllamaFehler, OSError, TypeError, KeyError) as exc:
            daten, code = {"fehler": str(exc)}, 400
        finally:
            ARBEIT.release()
        # Erst antworten, wenn die nächste Anfrage die Sperre übernehmen kann.
        return h._json(daten, code)
    if url.path == "/api/steckbrief_uebersetzen":
        text = body.get("text", "")
        if body.get("ort"):
            look = steckbrief.ort_uebersetzen(ollama(), body.get("name", ""), text) or text
        else:
            look = steckbrief.uebersetzen(ollama(), text)   # immer: uebersetzt UND ordnet (Haare, Oberteil, Hose …)
        return h._json({"look": look, "hinweise": steckbrief.pruefen_text(look)})
    if url.path == "/api/steckbrief_aus_bild":
        ziel = body.get("ziel") or "ollama"
        try:
            if ziel == "ollama":
                erg = steckbrief.aus_bild(ollama_bild(), body.get("pfad", ""), body.get("name", ""), body.get("beschreibung", ""),
                                          ort=bool(body.get("ort")))
                protokoll.eintragen(AKTUELL, "info", f"Steckbrief aus Bild ({erg['bild']}, {erg['modell']}): {erg['look']}")
                return h._json({**erg, "hinweise": steckbrief.pruefen_text(erg["look"])})
            info = claude_bruecke.ZIELE.get(ziel, claude_bruecke.ZIELE["claude"])
            if not Path(body.get("pfad", "")).is_file():
                return h._json({"fehler": "Bild nicht gefunden."}, 404)
            return h._json({"auftrag": steckbrief.bild_auftrag(info["name"], body.get("pfad", ""), body.get("name", ""),
                                                               body.get("beschreibung", ""), ort=bool(body.get("ort")),
                                                               art=body.get("art") or AKTUELL.get("art")),
                            "url": info["url"], "name": info["name"]})
        except ValueError as e:
            return h._json({"fehler": str(e)}, 400)
    if url.path == "/api/ortsplan":   # v1.30.0: fester Ortsplan – speichern, aus dem Bild vorschlagen, Antwort lesen
        ortsbild = next((b for b in AKTUELL.get("bilder") or [] if b.get("rolle") == "scene"), {})
        pfad = str(ortsbild.get("pfad") or "")
        if body.get("vorschlag"):
            ziel = body.get("ziel") or "ollama"
            if not Path(pfad).is_file():
                return h._json({"fehler": "Ortsbild nicht gefunden."}, 404)
            if ziel == "ollama":
                if _projekt_rendert():
                    return h._json({"fehler": "Maestro rendert gerade – das Bildmodell braucht den Grafikspeicher, bitte danach."}, 409)
                try:
                    erg = steckbrief.ortsplan_aus_bild(ollama_bild(), pfad, ortsbild.get("label", ""))
                except Exception as e:
                    return h._json({"fehler": str(e)[:500]}, 400)
                return h._json(erg)
            info = claude_bruecke.ZIELE.get(ziel, claude_bruecke.ZIELE["claude"])
            return h._json({"auftrag": steckbrief.ortsplan_auftrag(info["name"], pfad, ortsbild.get("label", ""),
                                                                 art=AKTUELL.get("art")), **info, "bild": pfad})
        if body.get("antwort"):
            try:
                plan = steckbrief.ortsplan({"ortsplan": claude_bruecke.json_lesen(body["antwort"]).get("plan") or []})
            except ValueError as e:
                return h._json({"fehler":str(e)},400)
            if not plan:
                return h._json({"fehler": "Die Antwort enthält keinen Ortsplan – bitte den JSON-Block einfügen."}, 400)
            return h._json({"plan": plan[:8]})
        liste = body.get("plan")
        if not isinstance(liste, list) or len(liste) > 10:
            return h._json({"fehler": "Höchstens 10 Elemente im Ortsplan."}, 400)
        roh = [{"ding": planer.eine_zeile((e or {}).get("ding")), "lage": planer.eine_zeile((e or {}).get("lage"))}
               for e in liste if isinstance(e, dict) and (planer.eine_zeile(e.get("ding")) or planer.eine_zeile(e.get("lage")))]
        if any(not e["ding"] or not e["lage"] for e in roh):
            return h._json({"fehler": "Jedes Element braucht einen Namen und eine Lage."}, 400)
        if any(steckbrief.ist_deutsch(e["ding"] + " " + e["lage"]) for e in roh):
            return h._json({"fehler": "Ortsplan bitte auf Englisch (er kommt so in jeden Prompt)."}, 400)
        AKTUELL["ortsplan"] = steckbrief.ortsplan({"ortsplan": roh})
        AKTUELL["ortsplan_bild"] = pfad
        kulisse.korrektur(AKTUELL, "ortsplan")
        planer.projekt_speichern(AKTUELL)
        protokoll.eintragen(AKTUELL, "info", "Ortsplan: " + (steckbrief.plan_text(AKTUELL["ortsplan"]) or "keiner"))
        return h._json({"ok": True, "bild": pfad, "plan": AKTUELL["ortsplan"]})
    if url.path == "/api/gegenstaende":   # v1.29.0
        if body.get("vorschlag"):
            return h._json({"liste": steckbrief.gegenstaende_vorschlagen(AKTUELL.get("prompts") or [])})
        liste = body.get("liste")
        if not isinstance(liste, list) or len(liste) > 8:
            return h._json({"fehler": "Höchstens 8 feste Gegenstände."}, 400)
        neu = []
        for g in liste:
            g = g if isinstance(g, dict) else {}
            eintrag = {k: planer.eine_zeile(g.get(k)) for k in ("name", "aussehen", "lage", "haltung", "bild")}
            if not eintrag["name"] and not eintrag["aussehen"]:
                continue
            if not eintrag["name"] or not eintrag["aussehen"]:
                return h._json({"fehler": "Jeder Gegenstand braucht einen Namen und ein Aussehen."}, 400)
            if len(eintrag["aussehen"]) > steckbrief.MAX_LAENGE:
                return h._json({"fehler": f"Bitte kürzer (höchstens {steckbrief.MAX_LAENGE} Zeichen)."}, 400)
            if steckbrief.ist_deutsch(eintrag["aussehen"] + " " + eintrag["lage"] + " " + eintrag["haltung"]):
                return h._json({"fehler": "Aussehen, Lage und Haltung bitte auf Englisch (sie kommen so in jeden Prompt)."}, 400)
            if not re.match(r"(?i)the\b", eintrag["name"]):
                eintrag["name"] = "the " + eintrag["name"]
            neu.append(eintrag)
        if [g.get("bild") for g in AKTUELL.get("gegenstaende") or []] != [g["bild"] for g in neu]:
            AKTUELL.pop("_kontext", None)   # v1.29.1: Bild geaendert -> neue Referenzen
        weg = {g.get("name") for g in AKTUELL.get("gegenstaende") or []} - {g["name"] for g in neu}
        AKTUELL["gegenstaende_entfernt"] = sorted(set(AKTUELL.get("gegenstaende_entfernt") or []) | weg)   # v1.30.0
        AKTUELL["gegenstaende"] = neu
        kulisse.korrektur(AKTUELL, "gegenstaende")
        AKTUELL["gegenstaende_abgelehnt"] = not neu   # leer gespeichert = keinen Vorschlag mehr aufdraengen
        planer.projekt_speichern(AKTUELL)
        protokoll.eintragen(AKTUELL, "info", "Feste Gegenstände: " + (", ".join(g["name"] for g in neu) or "keine"))
        return h._json({"ok": True, "liste": gegenstaende_liste()})
    if url.path == "/api/bild_erzeugen":   # v1.29.0: Referenzbild bzw. Ortsbild mit Gegenstand ueber Maestro
        if body.get("bestaetigt") is not True:
            return h._json({"fehler": "Bitte erst bestätigen."}, 400)
        if _projekt_rendert():
            return h._json({"fehler": "Maestro rendert gerade – Bilder bitte erst danach erzeugen."}, 409)
        art = body.get("art")
        if art not in ("gegenstand", "ortsbild"):
            return h._json({"fehler": "Unbekannte Art."}, 400)
        g = next((x for x in steckbrief.gegenstaende(AKTUELL) if x["name"] == body.get("name")), None)
        if not g:
            return h._json({"fehler": "Gegenstand nicht gefunden – bitte erst speichern."}, 400)
        quelle = ""
        if art == "ortsbild":
            quelle = str(body.get("quelle") or "")
            if not any(str(b.get("pfad")) == quelle and b.get("rolle") == "scene" for b in AKTUELL.get("bilder") or []) \
                    or not Path(quelle).is_file():
                return h._json({"fehler": "Ortsbild nicht gefunden."}, 400)
        prompt = planer.eine_zeile(body.get("prompt")) or (bildgen.ortsbild_prompt(g, next((planer.eine_zeile(b.get("steckbrief")) for b in AKTUELL.get("bilder") or []
                                                if str(b.get("pfad")) == quelle), "")) if art == "ortsbild" else steckbrief.gegenstand_bild_prompt(g))
        ordner = bildgen.ziel_ordner(AKTUELL, CONFIG["medien_ordner"])
        kurz = g["name"].removeprefix("the ")   # v1.29.1: Zusatz vorn, sonst schneidet sicherer_name (60 Zeichen) ihn ab
        name = f"{kurz} - {Path(quelle).stem}" if art == "ortsbild" else kurz
        import prompt_sprache
        if prompt_sprache.deutsch(prompt, planer.namen(AKTUELL)):
            return h._json({"fehler": prompt_sprache.FEHLER}, 400)
        import werkstatt
        if not bildgen.starten(mcp(), art, prompt, quelle, ordner / f"{name}.png", galerie_ordner.ordner(CONFIG), name=g["name"],
                               modell=werkstatt.bildmodell(CONFIG, "image.edit" if quelle else "image.generate")):
            return h._json({"fehler": "Es wird schon ein Bild erzeugt."}, 409)
        protokoll.eintragen(AKTUELL, "info", f"Bild erzeugen ({art}) für {g['name']}: {prompt}")
        return h._json({"ok": True, "prompt": prompt})
    if url.path == "/api/bild_uebernehmen":   # v1.29.0: erzeugtes Bild als Gegenstand- bzw. Ortsbild eintragen
        z = bildgen.ZUSTAND
        if z.get("status") != "fertig" or not Path(z.get("datei") or "").is_file():
            return h._json({"fehler": "Kein fertiges Bild."}, 400)
        if z.get("art") == "gegenstand":
            for g in AKTUELL.get("gegenstaende") or []:
                if g.get("name") == z.get("name"):
                    g["bild"] = z["datei"]
        else:
            for b in AKTUELL.get("bilder") or []:
                if str(b.get("pfad")) == z.get("quelle") and b.get("rolle") == "scene":
                    b["pfad"] = z["datei"]
        AKTUELL.pop("_kontext", None)   # v1.29.1: neue Referenz -> Maestro-Kontext beim naechsten Pruefen neu holen
        planer.projekt_speichern(AKTUELL)
        protokoll.eintragen(AKTUELL, "info", f"Erzeugtes Bild übernommen: {z['datei']}")
        z["status"] = "uebernommen"
        return h._json({"ok": True, "liste": gegenstaende_liste(), "bilder": AKTUELL.get("bilder") or []})
    if url.path == "/api/nebenfiguren":
        # Aussehen einer Nebenfigur festlegen (leer = zurueck zum automatischen Vorschlag); gilt ab dem naechsten
        # "Aenderungen pruefen lassen" bzw. Nachdreh
        name = planer.eine_zeile(body.get("name"))
        if not name:
            return h._json({"fehler": "Name fehlt."}, 400)
        if name in planer.namen(AKTUELL):
            return h._json({"fehler": f"„{name}“ hat ein Referenzbild – das Aussehen steht im Figuren-Steckbrief."}, 400)
        eigen = AKTUELL.setdefault("nebenfiguren", {})
        text = planer.eine_zeile(body.get("aussehen"))
        konzept = dict(steckbrief.nebenfiguren_konzept(AKTUELL))
        if body.get("vorschlag") and body.get("ziel") in claude_bruecke.ZIELE:   # v1.27.3: Kopierbruecke

            besch = body.get("beschreibung") or konzept.get(name) or name
            art = steckbrief.projektart_en(AKTUELL.get("art"))
            system, nutzer = steckbrief.nebenfigur_anweisung(
                name, besch, list(steckbrief.steckbriefe(AKTUELL)),
                steckbrief.gruppen_anzahl(AKTUELL, name, besch) if steckbrief.ist_gruppe(name, besch) else 0, art=art)
            info = claude_bruecke.ZIELE[body["ziel"]]
            ort = "; ".join(f"{n}: {t}" for n, t in steckbrief.orte(AKTUELL).items())
            auftrag = (f"Hello {info['name']}! Please describe the look of a supporting character for a {art} "
                       "(video model MiniMax H3). Reply ONLY with the JSON block.\n\n=== TASK ===\n" + system
                       + ("\n\n=== LOCATION ===\n" + ort if ort else "")
                       + "\n\n=== CHARACTER ===\n" + nutzer
                       + '\n\n=== RESPONSE FORMAT (JSON only) ===\n```json\n{"aussehen": "one English line"}\n```')
            return h._json({"auftrag": auftrag, **info})
        if body.get("antwort"):   # v1.27.3: Antwort von Claude/Gemini einlesen

            try:
                text = planer.eine_zeile(claude_bruecke.json_lesen(body["antwort"]).get("aussehen"))
            except ValueError as e:
                if "{" in body["antwort"]:
                    return h._json({"fehler":str(e)},400)
                text = planer.eine_zeile(re.sub(r"```(?:json)?", "", str(body["antwort"])))
            if len(text) < 20:
                return h._json({"fehler": "Die Antwort enthält keine brauchbare Beschreibung – bitte den JSON-Block einfügen."}, 400)
            return h._json({"aussehen": steckbrief._einzeln_sichern(name, text)})
        if body.get("vorschlag"):   # neuen Vorschlag von Ollama holen
            try:
                besch = body.get("beschreibung") or konzept.get(name) or name
                text = steckbrief.nebenfigur_uebersetzen(ollama(), name, besch, list(steckbrief.steckbriefe(AKTUELL)),
                                                         steckbrief.gruppen_anzahl(AKTUELL, name, besch)
                                                         if steckbrief.ist_gruppe(name, besch) else 0)
            except (OllamaFehler, OSError) as e:
                return h._json({"fehler": f"Ollama: {e}"}, 500)
            return h._json({"aussehen": text})
        if len(text) > steckbrief.MAX_LAENGE:
            return h._json({"fehler": f"Bitte kürzer (höchstens {steckbrief.MAX_LAENGE} Zeichen)."}, 400)
        import eingaben_en
        if text and (eingaben_en.prompt_sprache.deutsch(text) or re.search("[äöüß]", text, re.I)):
            try:
                text = steckbrief._einzeln_sichern(name, eingaben_en.phrase(ollama(), "look", text))
            except (OllamaFehler, OSError, ValueError) as e:
                return h._json({"fehler": f"Ollama: {e}"}, 500)
        if text:
            eigen[name] = text
        else:
            eigen.pop(name, None)
        planer.projekt_speichern(AKTUELL)
        protokoll.eintragen(AKTUELL, "info", f"Nebenfigur {name}: " + (text or "zurück zum automatischen Vorschlag"))
        return h._json({"ok": True, "liste": nebenfiguren_liste()})
    if url.path == "/api/bild_hinzufuegen":
        # Ort- oder Figurenbild nachtraeglich in einen fertigen Plan aufnehmen (ohne die Prompts neu zu planen);
        # danach "Aenderungen pruefen lassen", damit Maestro das Bild als Referenz bekommt
        pfad = Path(str(body.get("pfad") or ""))
        rolle = body.get("rolle") or "scene"
        label = planer.eine_zeile(body.get("label") or pfad.stem)
        if not pfad.is_file():
            return h._json({"fehler": f"Bild nicht gefunden: {pfad}"}, 400)
        if rolle not in ("scene", "character", "object"):
            return h._json({"fehler": "Rolle muss scene, character oder object sein"}, 400)
        if not AKTUELL.get("prompts"):
            return h._json({"fehler": "Kein Projekt mit Plan geöffnet."}, 409)
        bilder = AKTUELL.setdefault("bilder", [])
        vorhanden = next((b for b in bilder if str(b.get("pfad")) == str(pfad)), None)
        eintrag = vorhanden or {"pfad": str(pfad)}
        eintrag.update(rolle=rolle, label=label, steckbrief=planer.eine_zeile(body.get("steckbrief") or eintrag.get("steckbrief") or ""))
        if not vorhanden:
            bilder.append(eintrag)
        planer.projekt_speichern(AKTUELL)
        # v1.19.0: auch in die gespeicherten Formulareingaben (Besetzung), sonst fehlt das Bild bei einem neuen Plan
        if AKTUELL.get("name"):
            ein = planer.eingaben_laden(AKTUELL["name"])
            if isinstance(ein, dict):
                bes = ein.setdefault("besetzung", {})
                alt = bes.get(str(pfad)) or {}
                bes[str(pfad)] = {**alt, "label": label, "rolle": rolle, "steckbrief": eintrag["steckbrief"],
                                  "beschreibung": alt.get("beschreibung", "")}
                planer.eingaben_speichern(AKTUELL["name"], ein)
        protokoll.eintragen(AKTUELL, "info", f"Bild nachträglich aufgenommen: {label} ({'Ort' if rolle == 'scene' else 'Figur'})",
                            steckbrief=eintrag["steckbrief"])
        return h._json({"ok": True, "bilder": [{k: b.get(k) for k in ("label", "rolle", "pfad")} for b in bilder]})
    if url.path == "/api/besetzung_aktualisieren":
        # Steckbrief/Mikro auch ins geoeffnete Projekt (wichtig fuer den Nachdreh ohne neuen Plan)
        neu = {str(b.get("pfad")): b for b in body.get("bilder") or [] if isinstance(b, dict)}
        geaendert = []
        for b in AKTUELL.get("bilder") or []:
            n = neu.get(str(b.get("pfad")))
            if not n:
                continue
            if "stimme" in n and str(n["stimme"] or "") != str(b.get("stimme") or ""):   # für „Stimmen angleichen“ am fertigen Film
                b["stimme"] = str(n["stimme"] or "")
                geaendert.append(f"{b.get('label')}: Stimmprobe")
            for feld in ("steckbrief", "singt", "mikro", "pronomen", "ausruestung", "dabei", "stimmtext"):
                if feld not in n:
                    continue
                wert_neu = planer.eine_zeile(n.get(feld))
                if feld in ("ausruestung", "stimmtext") and wert_neu:
                    import eingaben_en
                    try:
                        wert_neu = eingaben_en.phrase(ollama(), "voice" if feld == "stimmtext" else "equipment", wert_neu)
                    except (ValueError, OllamaFehler):
                        continue   # beim Tippen nicht stören, spätestens der neue Plan übersetzt
                if feld == "pronomen" and wert_neu not in ("","his","her","their"):
                    continue
                if feld == "singt" and wert_neu not in ("", "haupt", "refrain", "instrument", "nein"):
                    continue
                if feld == "mikro" and wert_neu not in ("", "kein", "hand", "staender"):
                    continue
                if wert_neu != planer.eine_zeile(b.get(feld)):
                    b[feld] = wert_neu
                    geaendert.append(f"{b.get('label')}: {feld}")
        if geaendert and AKTUELL.get("name"):
            planer.projekt_speichern(AKTUELL)
            protokoll.eintragen(AKTUELL, "info", "Besetzung aktualisiert: " + ", ".join(geaendert))
        return h._json({"ok": True, "geaendert": geaendert})
    if url.path == "/api/steckbrief_antwort":
        try:
            erg = steckbrief.antwort_lesen(body.get("text", ""))
        except ValueError as e:
            return h._json({"fehler": str(e)}, 400)
        return h._json({**erg, "hinweise": steckbrief.pruefen_text(erg["look"])})
    if url.path == "/api/bild_zeigen":
        import galerie
        p = Path(body.get("pfad", ""))
        if p.suffix.lower() not in steckbrief.BILD_ENDUNGEN or not p.is_file():
            return h._json({"fehler": "Bild nicht gefunden."}, 404)
        galerie.im_explorer_zeigen(p)
        return h._json({"ok": True})
    if url.path == "/api/briefing_vorschlag":
        ziel = body.get("ziel") or "ollama"
        try:
            if ziel == "ollama":
                erg = briefing.mit_ollama(ollama(), body)
                protokoll.eintragen({"name": body.get("name")}, "plan", "Briefing-Vorschlag von Ollama", briefing=erg["briefing"])
                return h._json(erg)
            return h._json(briefing.auftrag(body, ziel))
        except ValueError as e:
            return h._json({"fehler": str(e)}, 400)
    if url.path == "/api/briefing_antwort":
        try:
            return h._json(briefing.antwort_lesen(body.get("text", "")))
        except ValueError as e:
            return h._json({"fehler": str(e)}, 400)
    if url.path in ("/api/handlung_auftrag","/api/handlung_antwort"):
        import handlung_chat
        try:
            if url.path.endswith("_auftrag"):
                return h._json(dict(auftrag=handlung_chat.auftrag(body)))
            return h._json(dict(beats=handlung_chat.lesen(body)))
        except (ValueError,TypeError,KeyError,AttributeError) as e:
            return h._json({"fehler":str(e)},400)
    if url.path == "/api/handlung":
        import handlung
        try:
            handlung.pruefen(body,entwurf=True)
            rede=[d for s in handlung.struktur(body) for d in s["dialoge"]]
            info,rot=handlung.zeit(body["beats"],rede,float(body.get("dauer") or 10))
            return h._json(dict(info=info,rot=rot,dauer=handlung.schaetzung(body["beats"],rede)))
        except (ValueError,TypeError,KeyError,OllamaFehler) as e:
            return h._json({"fehler":str(e)},400)
    if url.path == "/api/drehbuch_umschreiben":
        text = (body.get("text") or "").strip()
        if len(text) < 10:
            return h._json({"fehler": "Bitte zuerst einen Text (Geschichte, Notizen oder Drehbuch) ins Feld schreiben."}, 400)
        if not ollama().erreichbar():
            return h._json({"fehler": "Ollama läuft nicht. Bitte Ollama starten."}, 400)
        try:
            return h._json(drehbuch.umschreiben(ollama(), text, body.get("namen") or [],
                                                   float(body.get("dauer") or 30), bool(body.get("erfinden"))))
        except (OllamaFehler, ValueError) as e:
            return h._json({"fehler": str(e)}, 500)
    if url.path == "/api/plan":
        try:
            import handlung, eingaben_en
            eingaben_en.besetzung(ollama(), body.get("bilder"))
            if any(body.get(k) for k in kulisse.FELDER):
                eingaben_en.ortsplan(ollama(), body)
            handlung.pruefen(body)
            kulisse.pruefen(body)
        except (ValueError, OllamaFehler) as exc:
            return h._json({"fehler": str(exc)}, 400)
        import baukasten
        if konflikt := baukasten.konflikt(body):
            return h._json({"fehler": konflikt}, 400)
        if body.get("art") == "kurzfilm":
            try:
                dauer = float(body.get("dauer") or 0)
            except ValueError:
                dauer = 0
            if not 5 <= dauer <= 300:
                return h._json({"fehler": "Laenge bitte zwischen 5 und 300 Sekunden angeben."}, 400)
            if not (body.get("briefing") or "").strip() and not (body.get("szenen") or "").strip():
                return h._json({"fehler": "Bitte Story oder Szenen beschreiben."}, 400)
            try:
                drehbuch.zerlegen(body.get("szenen",""))
            except ValueError as exc:
                return h._json({"fehler":str(exc)},400)
            body["dauer"] = dauer
            body.setdefault("name", "Kurzfilm")
        else:
            if not body.get("song"):
                return h._json({"fehler": "Bitte einen Song auswaehlen."}, 400)
            body["art"] = "musikvideo"
            body.setdefault("name", Path(body["song"]).stem)
        body.setdefault("bilder", [])
        ok = im_hintergrund("plan", plan_erstellen, body)
        return h._json({"ok": ok} if ok else {"fehler": "Es laeuft schon eine Aufgabe."}, 200 if ok else 409)
    if url.path == "/api/konzept_uebernehmen":
        if AKTUELL.get("status") != "konzept_wartet" and not AKTUELL.get("konzept"):
            return h._json({"fehler": "Kein Konzept vorhanden."}, 400)
        if AKTUELL.get("hybrid"):
            import dialogplan, eingaben_en
            try:
                eingaben_en.konzept(ollama(), body.get("konzept") or {}, planer.namen(AKTUELL))
                dialogplan.pruefen(AKTUELL,body.get("konzept") or {})
            except (ValueError, OllamaFehler) as e:
                return h._json({"fehler":str(e)},400)
        ok = im_hintergrund("prompts", prompts_schreiben, body.get("konzept"))
        return h._json({"ok": ok} if ok else {"fehler": "Es laeuft schon eine Aufgabe."}, 200 if ok else 409)
    if url.path == "/api/song_analyse":
        ok = im_hintergrund("analyse", song_analysieren, body.get("song", ""), body.get("liedtext", ""),
                            body.get("style", ""), body.get("gesang", ""))
        return h._json({"ok": ok} if ok else {"fehler": "Es laeuft schon eine Aufgabe."}, 200 if ok else 409)
    if url.path == "/api/song_abschnitte":
        return h._json(SONG_ANALYSE.get(body.get("song", "")) or {"abschnitte": []})
    if url.path == "/api/test_pruefen":
        ok = im_hintergrund("test", testlauf_vorbereiten, int(body.get("clip") or 1), bool(body.get("kurz")),
                            str(body.get("aufloesung") or ""), body.get("self_refiner"), body.get("seed"), body.get("zeit_ok",""))
        return h._json({"ok": ok} if ok else {"fehler": "Es laeuft schon eine Aufgabe."}, 200 if ok else 409)
    if url.path == "/api/test_starten":
        try:
            testlauf_starten(str(body.get("prepared_id") or ""))
        except MaestroFehler as e:
            return h._json({"fehler": str(e)}, 500)
        return h._json(testlauf_status())
    if url.path == "/api/test_status":
        try:
            return h._json(testlauf_status())
        except MaestroFehler as e:
            return h._json({"fehler": str(e)}, 500)
    if url.path == "/api/claude_antwort":
        if AKTUELL.get("status") != "claude_wartet" and not AKTUELL.get("claude_auftrag"):
            return h._json({"fehler": "Es gibt keinen offenen Claude-Auftrag. Bitte zuerst „Plan erstellen“ mit Claude."}, 400)
        try:
            if AKTUELL.get("hybrid"):
                import dialogplan
                dialogplan.entwurf(dict(AKTUELL),claude_bruecke.json_lesen(body.get("text","")))
            else:
                claude_bruecke.antwort_lesen(body.get("text", ""))
        except ValueError as e:
            return h._json({"fehler": str(e)}, 400)
        ok = im_hintergrund("prompts", claude_uebernehmen, body.get("text", ""), body.get("ziel"))
        return h._json({"ok": ok} if ok else {"fehler": "Es laeuft schon eine Aufgabe."}, 200 if ok else 409)
    if url.path == "/api/konzept_neu":
        ok = im_hintergrund("konzept", konzept_neu)
        return h._json({"ok": ok} if ok else {"fehler": "Es laeuft schon eine Aufgabe."}, 200 if ok else 409)
    if url.path in ("/api/duplizieren", "/api/look"):
        import planung
        if _projekt_rendert() or render.TEST.get("status") == "rendert" or not ARBEIT.acquire(blocking=False):
            return h._json({"fehler": "Bitte die laufende Aufgabe abwarten."}, 409)
        try:
            planung.variante(body, url.path == "/api/duplizieren")
            return h._json(oeffentliches_projekt())
        except (ValueError, KeyError, TypeError, IndexError, OSError) as e:
            return h._json({"fehler": str(e)}, 400)
        finally:
            ARBEIT.release()
    if url.path == "/api/pruefen":
        if _projekt_rendert() or render.TEST.get("status")=="rendert":
            return h._json({"fehler":"Es laeuft schon eine Aufgabe."},409)
        if isinstance(body.get("self_refiner"), bool):
            AKTUELL["self_refiner"] = body["self_refiner"]
        ok = im_hintergrund("pruefen", erneut_pruefen, body.get("clips", []), body.get("umbenennung"))
        return h._json({"ok": ok, "status":"started"} if ok else {"fehler": "Es laeuft schon eine Aufgabe."}, 200 if ok else 409)
    if url.path == "/api/abbrechen":   # v1.27.1
        if body.get("bestaetigt") is not True:
            return h._json({"fehler": "Abbrechen nur nach Bestätigung."}, 400)
        import render as _render
        try:
            return h._json({"ok": True, "maestro": _render.test_abbrechen() if body.get("test") else _render.abbrechen(AKTUELL)})
        except MaestroFehler as e:
            return h._json({"fehler": str(e)}, 400)
    if url.path == "/api/rendern":
        if body.get("bestaetigt") is not True:
            return h._json({"fehler": "Rendern nur nach ausdruecklicher Freigabe."}, 400)
        ok = im_hintergrund("rendern", rendern, str(body.get("prepared_id") or ""),body.get("zeit_ok",""))
        return h._json({"ok": ok} if ok else {"fehler": "Es laeuft schon eine Aufgabe."}, 200 if ok else 409)
    if url.path == "/api/darsteller_speichern":
        try:
            return h._json(planer.darsteller_speichern(body))
        except ValueError as e:
            return h._json({"fehler": str(e)}, 400)
    if url.path == "/api/darsteller_loeschen":
        return h._json(planer.darsteller_loeschen(body.get("name", "")))
    if url.path == "/api/prompt_fix":
        def uebersetzen(text: str) -> str:
            o = ollama()
            if not o.erreichbar():
                raise OllamaFehler("Ollama läuft nicht")
            d = o.json_chat("You are a precise German-to-English translator for video prompts.",
                            "Translate every German part into natural English. Keep everything else exactly: "
                            "English text, [Shot N] markers, times, names, and placeholders like \u27e6D0\u27e7 "
                            "unchanged and in place.\n\n" + text,
                            {"type": "object", "properties": {"text": {"type": "string"}}, "required": ["text"]},
                            temperatur=0.1, max_ausgabe=2000)
            return (d.get("text") or "").strip()
        def kuerzen(text: str, dauer: float) -> str:   # v1.35.0: zu volle Clips mit Ollama kuerzen
            o = ollama()
            if not o.erreichbar():
                raise OllamaFehler("Ollama läuft nicht")
            d = o.json_chat("You shorten video prompts for the MiniMax H3 video model. You keep facts and never invent new ones.",
                            f"This clip is {dauer:.0f} seconds long. Rewrite the text so it has at most two clear action moments: "
                            "drop repeated or decorative sentences and filler about atmosphere, keep concrete actions, positions, "
                            "camera and light. This is only one action fragment. Keep names and object transfers exactly. "
                            "No headings, dialogue or tags. English only, present tense.\n\n" + text,
                            {"type": "object", "properties": {"text": {"type": "string"}}, "required": ["text"]},
                            temperatur=0.2, max_ausgabe=2000)
            return (d.get("text") or "").strip()
        erg = promptcheck.korrigieren(body.get("prompt", ""), body.get("regeln") or None, uebersetzen,
                                      planer.namen(AKTUELL), look=stil.look(AKTUELL),
                                      nebenfiguren=steckbrief.nebenfiguren(AKTUELL), dauer=float(body.get("dauer") or 10),
                                      vorher=str(body.get("vorher") or ""), kuerzer=kuerzen)
        if not body.get("regeln") or "kontinuitaet" in body["regeln"]:
            ruhig = kontinuitaet.kamera_beruhigen(AKTUELL,erg["prompt"])
            if ruhig != erg["prompt"]:
                erg["aenderungen"].append(dict(regel="kontinuitaet",alt="Camera",neu="−"))
                erg["prompt"] = ruhig
        if "showlicht" in (body.get("regeln") or []):   # Test Z5: nur auf Klick, nie mit „alle“
            import licht
            erg["prompt"], raus = licht.streichen(erg["prompt"], planer.namen(AKTUELL), licht.verboten(AKTUELL),
                                                  AKTUELL.get("licht_behalten") or [], alles=True)
            erg["aenderungen"] += [{"regel": "showlicht", "alt": x, "neu": ""} for x in raus]
        if not body.get("regeln") or "haende_voll" in body["regeln"]:
            import haende
            erg["prompt"], aen = haende.reparieren(erg["prompt"], planer.namen(AKTUELL))
            erg["aenderungen"] += aen
        erg["warnungen"] = drehbuch.dialog_check(AKTUELL, body.get("nr"), erg["prompt"]) + promptcheck.pruefen(erg["prompt"], float(body.get("dauer") or 10),
                                               AKTUELL.get("format", ""), planer.namen(AKTUELL), steckbrief.steckbriefe(AKTUELL), **steckbrief.pruef_extras(AKTUELL))
        erg["warnungen"] += kontinuitaet.bericht(AKTUELL,body.get("nr"),erg["prompt"],body.get("vorher"))["hinweise"]
        return h._json(erg)
    if url.path == "/api/prompt_sprache":
        import prompt_sprache
        if _projekt_rendert() or render.TEST.get("status") == "rendert" or not ARBEIT.acquire(blocking=False):
            return h._json({"fehler": "Bitte die laufende Aufgabe abwarten."}, 409)
        try:
            p = {"video_prompt": planer.eine_zeile(body.get("prompt"))}
            if not p["video_prompt"] or prompt_sprache.pruefen(ollama(), p, planer.namen(AKTUELL) + list(steckbrief.nebenfiguren(AKTUELL))):
                return h._json({"fehler": prompt_sprache.FEHLER}, 400)
            if not p.get("prompt_de"):
                import lernzeit
                lernzeit.ende(False)
            return h._json({"prompt": p["video_prompt"], "de": p["prompt_de"] or prompt_sprache.KEIN_DE,
                            "warnungen": drehbuch.sprachwarnungen(AKTUELL, p["video_prompt"])})
        finally:
            ARBEIT.release()
    if url.path == "/api/licht_behalten":   # Test Z5: gestrichene Beleuchtung war doch gewollt
        satz, i = " ".join(str(body.get("satz") or "").split()), int(body.get("nr") or 0) - 1
        listen = [k[i] for k in (AKTUELL.get("prompts") or [], AKTUELL.get("clips_anzeige") or []) if 0 <= i < len(k)]
        if not satz or not any(x["satz"] == satz for k in listen for x in k.get("licht_weg") or []):
            return h._json({"fehler": "Diese Stelle gibt es nicht mehr."}, 400)
        AKTUELL["licht_behalten"] = list(dict.fromkeys((AKTUELL.get("licht_behalten") or []) + [satz]))
        for k in listen:
            k["licht_weg"] = [x for x in k.get("licht_weg") or [] if x["satz"] != satz]
        planer.projekt_speichern(AKTUELL)
        return h._json({"ok": True})
    if url.path == "/api/baustein":   # 2.4.1 Test M: Regie-Baustein wählen oder fertige Fassung holen
        import bausteine
        nr, b = int(body.get("nr") or 0), str(body.get("id") or "")
        if body.get("einsetzen"):
            try:
                return h._json({"prompt": bausteine.vorlage(AKTUELL, b, str(body.get("prompt") or ""))})
            except ValueError as e:
                return h._json({"fehler": str(e)}, 400)
        if _projekt_rendert():
            return h._json({"fehler": "Das geht erst, wenn der Render fertig ist."}, 409)
        if b and b not in bausteine.katalog(AKTUELL) or nr not in [f.get("index") for f in AKTUELL.get("fenster") or []]:
            return h._json({"fehler": "Diesen Baustein gibt es für den gewählten Stil nicht."}, 400)
        AKTUELL["bausteine"] = {**(AKTUELL.get("bausteine") or {}), str(nr): b}
        planer.projekt_speichern(AKTUELL)
        return h._json({"liste": bausteine.uebersicht(AKTUELL)})
    if url.path == "/api/prompt_check":
        import bausteine
        return h._json(bausteine.ohne_fehlalarm(kontinuitaet.bericht(AKTUELL,body.get("nr"),body.get("prompt",""),body.get("vorher"))["hinweise"] +
                       bausteine.hinweise(AKTUELL, int(body.get("nr") or 0), body.get("prompt", "")) +
                       drehbuch.dialog_check(AKTUELL, body.get("nr"), body.get("prompt", "")) + promptcheck.pruefen(body.get("prompt", ""), float(body.get("dauer") or 10),
                                           AKTUELL.get("format", ""), planer.namen(AKTUELL), steckbrief.steckbriefe(AKTUELL), **steckbrief.pruef_extras(AKTUELL)), body.get("prompt", "")))
    if url.path == "/api/eingaben_speichern":
        daten = body.get("daten") or {}
        return h._json({"ok": True, "name": planer.eingaben_speichern(body.get("name") or daten.get("name", ""), daten)})
    if url.path in ("/api/projekt_loeschen", "/api/papierkorb_leeren", "/api/projekt_zurueckholen"):
        import papierkorb, sprache
        if url.path != "/api/projekt_zurueckholen" and body.get("bestaetigt") is not True:
            return h._json({"fehler": "Löschen nur nach Bestätigung."}, 400)
        try:
            if url.path == "/api/papierkorb_leeren":
                return h._json({"ok": True, "anzahl": papierkorb.leeren()})
            if url.path == "/api/projekt_zurueckholen":
                return h._json({"ok": True, **papierkorb.zurueckholen(str(body.get("id") or ""))})
            offen = bool(AKTUELL.get("name")) and planer.sicherer_name(AKTUELL["name"]) == body.get("name")
            if offen and (ARBEIT.locked() or _projekt_rendert() or render.TEST.get("status") == "rendert"
                          or (AKTUELL.get("kette") or {}).get("status") == "laeuft"):
                return h._json({"fehler": "A task or render is still running for this project. Please wait or cancel it first." if sprache.englisch() else
                                "An diesem Projekt läuft noch eine Aufgabe oder ein Render. Bitte abwarten oder zuerst abbrechen."}, 409)
            erg = papierkorb.loeschen(str(body.get("name") or ""))
        except ValueError as e:
            return h._json({"fehler": str(e)}, 400)
        if offen:
            AKTUELL.clear()
            render.TEST.clear()
        return h._json({"ok": True, "offen": offen, **erg})
    if url.path == "/api/eingaben_laden":
        name = body.get("name", "")
        return h._json({"eingaben": planer.eingaben_laden(name), "projekt": planer.projekt_laden(name)})
    if url.path == "/api/projekt_laden":
        p = planer.projekt_laden(body.get("name", ""))
        if not p:
            return h._json({"fehler": "Projekt nicht gefunden."}, 404)
        if (p.get("status")=="claude_wartet"
                and p.get("_kontext") and p.get("fenster")):
            from planung import kopierauftraege
            kopierauftraege(p,p["ki_ziel"] if p.get("ki_ziel") in claude_bruecke.ZIELE else "claude")
        # Auch vor 1.40.1 gespeicherte, optionale Bildtexte aus der Prüfung entfernen.
        if p.get("_kontext") and not planer.bild_noetig(p["_kontext"]):
            for clip in (p.get("prompts") or []) + (p.get("clips_anzeige") or []):
                planer.bildfelder_anpassen(clip, p["_kontext"])
                clip["sprachfehler"] = [f for f in clip.get("sprachfehler", []) if f != "image_prompt"]
        AKTUELL.clear()
        AKTUELL.update(p)
        if AKTUELL.get("zeitprognose") is not None:
            import lernzeit
            AKTUELL["zeitprognose"]=lernzeit.prognose(lernzeit.projektzeit(AKTUELL))
            if not AKTUELL["zeitprognose"]["n"]:
                AKTUELL["renderzeit"]=planer.renderzeit_schaetzen(AKTUELL.get("fenster") or [], 1.0, (AKTUELL.get("einstellungen") or {}).get("resolution") or AKTUELL.get("aufloesung") or "",
                                                                    AKTUELL.get("modell") or "")
        from planung import aktualisiere_zustaende, clip_details
        clips = AKTUELL.get("clips_anzeige") or []
        for i,c in enumerate(clips):
            if c.get("video_prompt"):
                c.update(clip_details(AKTUELL,c["video_prompt"],clips[i-1].get("video_prompt","") if i else ""))
        aktualisiere_zustaende(AKTUELL,clips)
        if any(w["regel"]=="kontinuitaet" and w["stufe"]=="rot" for c in clips for w in c["warnungen"]) and AKTUELL.get("status")=="wartet_auf_ok":
            AKTUELL.update(status="abgelehnt",prepared_id=None,vorbereitet=None)
        return h._json(oeffentliches_projekt())
    return NICHT
