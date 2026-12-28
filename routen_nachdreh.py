"""HTTP-Routen: Clips nachdrehen und Video neu schneiden.

Teil des Maestro Assistenten (aus app.py ausgelagert in v1.9.0)."""
from __future__ import annotations

import steckbrief

import protokoll

import claude_bruecke
import deutsch
import handlung
import nachdreh
import planer
import time
from pathlib import Path
from mcp_client import MaestroFehler
import nachbearbeitung
import zeiten
from nachbearbeitung import _verlauf_setzen, maestro_rejoin, video_exportieren, video_neu_schneiden
from zustand import AKTUELL, im_hintergrund, mcp, ollama


NICHT = object()   # "Route gehoert nicht zu diesem Modul"


def get(h, url):
    if url.path == "/api/export/info":
        import export
        import galerie
        from zustand import CONFIG
        ordner = galerie.ordner(CONFIG)
        exporte = [e for e in (AKTUELL.get("exporte") or []) if (ordner / str(e.get("video"))).is_file()]
        return h._json({"quellen": export.quellen(AKTUELL, ordner), "videos": export.auswahl(CONFIG, AKTUELL), "wahl": AKTUELL.get("export_wahl") or {},
                        "exporte": exporte[-5:][::-1], "formate": export.FORMATE, "shorts_modi": export.SHORTS_MODI,
                        "hochskalieren": export.HOCHSKALIEREN})
    if url.path == "/api/gegenstand/namen":
        import gegenstand_look
        return h._json({"namen": gegenstand_look.namen(AKTUELL)})
    if url.path == "/api/nachdreh/status":
        import kette
        if kette.laeuft(AKTUELL):   # Den Fortschritt zeigt die Filmansicht
            return h._json({"status": "keiner", "neu_gedreht": {}})
        return h._json(nachbearbeitung.nachdreh_stand())
    return NICHT


def kette_post(h, aktion, body):
    """Film von Anfang an nahtlos rendern. Gerendert wird nur mit „bestaetigt“."""
    import kette
    try:
        if aktion == "vorschlag":
            return h._json(kette.vorschlag(AKTUELL))
        if aktion == "prompt":
            return h._json({"prompt": kette.prompt_fuer(int(body.get("clip") or 0) - 1, body.get("nur") is True)})
        if aktion not in ("starten", "weiter"):
            return h._json({"fehler": "Unbekannte Aktion."}, 404)
        if body.get("bestaetigt") is not True:
            return h._json({"fehler": "Rendern nur nach ausdruecklicher Freigabe."}, 400)
        if aktion == "starten":
            vorher, ci = kette.anlegen(str(body.get("prepared_id") or ""), str(body.get("modus") or "pause"),
                                       body.get("neu") or [], body.get("zeit_ok", "")), 0
            planer.preset_speichern(AKTUELL)
        else:
            vorher = {"kette": dict(AKTUELL.get("kette") or {}), "status": AKTUELL.get("status")}
            ci = kette.weiter(body.get("ab"), str(body.get("prompt") or ""), str(body.get("modus") or ""),
                              body.get("nur") is True)
        if not im_hintergrund("kette", kette.laufen, ci):
            AKTUELL.update(vorher)
            return h._json({"fehler": "Es laeuft schon eine Aufgabe."}, 409)
        return h._json({"ok": True})
    except (ValueError, MaestroFehler) as e:
        return h._json({"fehler": str(e)}, 400)


def post(h, url, body):
    if url.path in ("/api/stimmen/vorschlag", "/api/stimmen/angleichen"):
        import stimmen
        try:
            if url.path.endswith("vorschlag"):
                return h._json(stimmen.vorschlag(AKTUELL))
            if body.get("bestaetigt") is not True:
                return h._json({"fehler": "Rendern nur nach ausdruecklicher Freigabe."}, 400)
            v = stimmen.pruefen(AKTUELL, body.get("von") or [])
            if v["quelle"] != body.get("quelle"):
                return h._json({"fehler": handlung.msg("Der Film hat sich geändert. Bitte die Seite neu laden.",
                                                       "The film has changed. Please reload the page.")}, 409)
        except MaestroFehler as e:
            return h._json({"fehler": str(e)}, 400)
        ok = im_hintergrund("stimmen", stimmen.angleichen, v)
        return h._json({"ok": ok} if ok else {"fehler": "Es laeuft schon eine Aufgabe."}, 200 if ok else 409)
    if url.path.startswith("/api/kette/"):
        return kette_post(h, url.path[len("/api/kette/"):], body)
    if AKTUELL.get("kette") and url.path in ("/api/nachdreh/pruefen", "/api/nachdreh/reihe", "/api/nachdreh/starten"):
        return h._json({"fehler": handlung.msg("Dieser Film ist nahtlos gerendert. Nutze „Ab hier neu“ beim Clip.",
                                               "This film was rendered seamlessly. Use “Redo from here” on the clip.")}, 409)
    if url.path == "/api/nachdreh/pruefen":
        if not AKTUELL.get("job_id"):
            return h._json({"fehler": "Dieses Projekt wurde noch nicht gerendert."}, 400)
        if (AKTUELL.get("nachdreh") or {}).get("status") == "rendert" or AKTUELL.get("_reihe"):
            return h._json({"fehler": "Es laeuft schon ein Nachdreh."}, 409)
        if AKTUELL.get("verwaist"):
            return h._json({"fehler": "Dieses Projekt stammt aus einer früheren Maestro-Verbindung. Maestro erlaubt der "
                                      "neuen Verbindung keinen Nachdreh im alten Auftrag. Fertige Fassungen kannst du in "
                                      "der Zeitleiste übernehmen; neue Fassungen gehen nur mit einem neuen Render."}, 409)
        ci = int(body.get("clip_index", 0))
        eigene = AKTUELL.get("prompts") or []
        eigener = (eigene[ci] or {}).get("video_prompt", "") if 0 <= ci < len(eigene) and isinstance(eigene[ci], dict) else ""
        budget = nachdreh.budget_stand(AKTUELL, ci)
        if budget["clip_benutzt"] >= budget["clip_max"]:
            return h._json({"fehler": f"Clip {ci + 1} wurde schon {budget['clip_benutzt']}× nachgedreht – mehr erlaubt "
                                         "Maestros Nachdreh-Budget pro Clip nicht. Alternative: Clip im Projekt ändern und "
                                         "neu rendern lassen."}, 409)
        if budget["gesamt_benutzt"] >= budget["gesamt_max"]:
            return h._json({"fehler": f"Das Nachdreh-Budget dieses Projekts ist aufgebraucht ({budget['gesamt_max']} Nachdrehs)."}, 409)
        vorher = nachdreh.letzte_fassung(AKTUELL, ci)
        if vorher and vorher.get("prompt"):
            eigener = vorher["prompt"]     # beim erneuten Nachdreh mit dem zuletzt benutzten Prompt weiterarbeiten
        vl = nachdreh.vorlage(AKTUELL, ci)   # v1.23.1: vorbereiteter Nachdreh-Prompt hat Vorrang
        if vl:
            eigener = vl["prompt"]
        pruefung = nachdreh.pruefen(mcp(), AKTUELL["job_id"], ci, eigener,
                                    vorher["dateien"][-1] if vorher else "", vorrang=bool(vl), figuren=planer.namen(AKTUELL))
        AKTUELL["_nachdreh_pruefung"] = pruefung
        return h._json({**pruefung, "kategorien": nachdreh.KATEGORIEN, "budget": budget,
                           "vorher_problem": (vorher or {}).get("problem", ""),
                           "vorlage_problem": vl.get("problem", "") if vl else "",
                           "neueste_fassung": bool(vorher),
                           "dauer": zeiten.text("nachdreh", nachbearbeitung.clip_dauer(AKTUELL, ci)),
                           "ohne_refiner": bool(AKTUELL.get("self_refiner")),
                           "gruppe": steckbrief.gruppe_im_prompt(pruefung.get("prompt", ""), steckbrief.nebenfiguren(AKTUELL))})
    if url.path in ("/api/nahtlos/vorschlag", "/api/nahtlos/pruefen", "/api/nahtlos/starten"):
        import nahtlos
        if AKTUELL.get("kette"):
            return h._json({"fehler": handlung.msg("Dieser Film ist nahtlos gerendert. Nutze „Ab hier neu“ beim Clip.",
                                                   "This film was rendered seamlessly. Use “Redo from here” on the clip.")}, 409)
        try:
            if url.path.endswith("vorschlag"):
                import einblendung
                from zustand import CONFIG
                ci = int(body.get("clip_index", 0))
                nahtlos.moeglich(AKTUELL, ci)
                ffmpeg = einblendung.ffmpeg_finden(CONFIG)
                if not ffmpeg:
                    return h._json({"fehler": "ffmpeg nicht gefunden (Einstellungen → ffmpeg-Pfad)."}, 400)
                return h._json(nahtlos.vorschlag(AKTUELL, ci, nachbearbeitung.aktuelle_clips(AKTUELL), ffmpeg,
                                                 nachbearbeitung.clip_dauer(AKTUELL, ci)))
            if url.path.endswith("pruefen"):
                return h._json(nahtlos.vorbereiten(mcp(), AKTUELL, body.get("prompt", "")))
            nd = nahtlos.starten(mcp(), AKTUELL, str(body.get("bestaetigt") or ""), ollama().entladen)
            planer.projekt_speichern(AKTUELL)
            protokoll.eintragen(AKTUELL, "nachdreh", f"Clip {nd['clip_index'] + 1} wird nahtlos angeschlossen",
                                prompt=nd["prompt"], job_id=nd["job_id"])
            return h._json({"ok": True})
        except (ValueError, MaestroFehler) as e:
            return h._json({"fehler": str(e)}, 400)
    if url.path == "/api/anfang_pruefen":   # v1.24.0: leere/graue Clip-Anfaenge
        import anfang
        if "reparieren" in body:
            AKTUELL["anfang_reparieren"] = bool(body["reparieren"])
        try:
            befunde = nachbearbeitung.anfaenge_pruefen(AKTUELL)
            # fertige, noch nicht uebernommene Nachdrehs mitpruefen
            import galerie as _galerie
            from zustand import CONFIG as _cfg
            ordner = _galerie.ordner(_cfg)
            extra = [{"nr": int(v.get("clip_index", 0)) + 1, "datei": ordner / v["dateien"][-1], "prompt": v.get("prompt") or ""}
                     for v in AKTUELL.get("nachdreh_verlauf") or []
                     if v.get("status") == "fertig" and v.get("dateien") and (ordner / v["dateien"][-1]).is_file()]
            import einblendung
            nd = anfang.fuer_clips(einblendung.ffmpeg_finden(_cfg), AKTUELL, extra) if extra else {}
        except MaestroFehler as e:
            return h._json({"fehler": str(e)}, 400)
        planer.projekt_speichern(AKTUELL)
        return h._json({"reparieren": AKTUELL.get("anfang_reparieren", True),
                        "befunde": [{"nr": n, "text": anfang.text(b), **b} for n, b in sorted(befunde.items())],
                        "nachdrehs": [{"nr": n, "text": anfang.text(b), **b} for n, b in sorted(nd.items())]})
    if url.path == "/api/nachdreh/vorlagen":   # v1.23.1: Nachdreh-Prompts vorbereiten und im Projekt speichern
        neu = body.get("vorlagen") or {}
        alle = dict(AKTUELL.get("nachdreh_vorlagen") or {})
        for k, v in neu.items():
            if isinstance(v, dict) and (v.get("prompt") or "").strip():
                alle[str(int(k))] = {"prompt": v["prompt"].strip(), "problem": (v.get("problem") or "").strip()}
            else:
                alle.pop(str(int(k)), None)
        AKTUELL["nachdreh_vorlagen"] = alle
        planer.projekt_speichern(AKTUELL)
        return h._json({"ok": True, "clips": sorted(int(k) + 1 for k in alle)})
    if url.path == "/api/einschub":   # v1.26.0: Teil eines Clips durch Ausschnitt aus einem anderen ersetzen
        alle = dict(AKTUELL.get("einschuebe") or {})
        try:
            k = str(int(body["clip"]) - 1)
            if body.get("loeschen"):
                alle.pop(k, None)
            else:
                alle[k] = {"ab": float(body["ab"]), "quelle": int(body["quelle_clip"]) - 1,
                           "quelle_ab": float(body.get("quelle_ab") or 0), "fuer_datei": str(body.get("fuer_datei") or "")}
        except (KeyError, TypeError, ValueError):
            return h._json({"fehler": "Clip, Zeitpunkt (ab) und Quell-Clip angeben."}, 400)
        AKTUELL["einschuebe"] = alle
        planer.projekt_speichern(AKTUELL)
        return h._json({"ok": True, "einschuebe": alle})
    if url.path == "/api/gegenstand/aussehen":   # v2.4.0: neue Prompts fuer alle Clips mit diesem Gegenstand, rendert nichts
        import eingaben_en
        import gegenstand_look
        if AKTUELL.get("_reihe") or (AKTUELL.get("nachdreh") or {}).get("status") == "rendert":
            return h._json({"fehler": "Es laeuft schon ein Nachdreh."}, 409)
        text = " ".join(str(body.get("aussehen") or "").split())
        try:
            if eingaben_en.deutsch(text):
                text = eingaben_en.phrase(ollama(), "equipment", text)
            clips = gegenstand_look.anwenden(AKTUELL, body.get("name"), text)
        except ValueError as e:
            return h._json({"fehler": str(e)}, 400)
        planer.projekt_speichern(AKTUELL)
        return h._json({"ok": True, "clips": clips, "aussehen": text})
    if url.path == "/api/buehne/abgleich":   # v2.4.0: Singen und Spielen mit dem Song vergleichen, rendert nichts
        import gesang
        from zustand import melden
        if AKTUELL.get("_reihe") or (AKTUELL.get("nachdreh") or {}).get("status") == "rendert":
            return h._json({"fehler": "Es laeuft schon ein Nachdreh."}, 409)
        ok = im_hintergrund("buehne_abgleich", gesang.abgleich, AKTUELL, melden)
        return h._json({"ok": ok} if ok else {"fehler": "Es laeuft schon eine Aufgabe."}, 200 if ok else 409)
    if url.path == "/api/nachdreh/reihe_pruefen":
        try:
            return h._json(nachbearbeitung.reihe_pruefen(body.get("clips") or []))
        except ValueError as e:
            return h._json({"fehler": str(e)}, 400)
    if url.path == "/api/nachdreh/freigeben":
        if body.get("bestaetigt") is not True:
            return h._json({"fehler": "Weitere Nachdrehs nur nach ausdruecklicher Freigabe."}, 400)
        if AKTUELL.get("_reihe") or (AKTUELL.get("nachdreh") or {}).get("status") == "rendert":
            return h._json({"fehler": "Es laeuft schon ein Nachdreh."}, 409)
        nachdreh.budget_freigeben(AKTUELL)
        protokoll.eintragen(AKTUELL, "nachdreh", f"{nachdreh.MAX_GESAMT} weitere Nachdrehs freigegeben")
        planer.projekt_speichern(AKTUELL)
        return h._json({"ok": True})
    if url.path == "/api/nachdreh/reihe":
        if body.get("bestaetigt") is not True:
            return h._json({"fehler": "Nachdreh nur nach ausdruecklicher Freigabe."}, 400)
        if not AKTUELL.get("job_id") or AKTUELL.get("verwaist"):
            return h._json({"fehler": "Nachdrehen geht nur bei einem Projekt dieser Maestro-Verbindung."}, 409)
        if (AKTUELL.get("nachdreh") or {}).get("status") == "rendert":
            return h._json({"fehler": "Es laeuft schon ein Nachdreh."}, 409)
        problem = " ".join(str(body.get("problem") or "").split())
        if len(problem) < 12:
            return h._json({"fehler": "Bitte kurz beschreiben, was an den Clips nicht stimmt (mindestens 12 Zeichen)."}, 400)
        ok = im_hintergrund("nachdreh_reihe", nachbearbeitung.nachdreh_reihe, list(body.get("clips") or []),
                            body.get("kategorie") or "other", problem, bool(body.get("uebernehmen", True)),
                            str(body.get("uebergang") or ""), float(body.get("blende") or 0.3))
        return h._json({"ok": ok} if ok else {"fehler": "Es laeuft schon eine Aufgabe."}, 200 if ok else 409)
    if url.path == "/api/nachdreh/verwerfen":
        nd = AKTUELL.get("nachdreh") or {}
        if nd.get("status") not in ("fertig", "fehler"):
            return h._json({"fehler": "Es gibt keinen fertigen Nachdreh zum Verwerfen."}, 400)
        nd["status"] = "verworfen"
        protokoll.eintragen(AKTUELL, "nachdreh", f"Nachdreh Clip {nd.get('clip_index', 0) + 1} verworfen")
        _verlauf_setzen(nd, "verworfen")
        planer.projekt_speichern(AKTUELL)
        return h._json({"ok": True})
    if url.path == "/api/nachdreh/prompt":
        pr = AKTUELL.get("_nachdreh_pruefung")
        if not pr:
            return h._json({"fehler": "Bitte zuerst den Clip pruefen lassen."}, 400)
        if not ollama().erreichbar():
            return h._json({"fehler": "Ollama laeuft nicht."}, 500)
        try:
            return h._json(nachdreh.prompt_ueberarbeiten(ollama(), body.get("prompt") or pr["prompt"],
                                body.get("problem", ""), AKTUELL.get("format", ""),
                                nachdreh.figuren_info(AKTUELL,pr.get("clip_index")), planer.namen(AKTUELL)))
        except ValueError as e:
            return h._json({"fehler":str(e)},400)
    if url.path == "/api/nachdreh/starten":
        pr = AKTUELL.get("_nachdreh_pruefung")
        if body.get("bestaetigt") is not True:
            return h._json({"fehler": "Nachdreh nur nach ausdruecklicher Freigabe."}, 400)
        if not pr:
            return h._json({"fehler": "Bitte zuerst den Clip pruefen lassen."}, 400)
        if AKTUELL.get("_reihe"):
            return h._json({"fehler": "Es laeuft gerade eine Nachdreh-Reihe."}, 409)
        erg = nachbearbeitung.nachdreh_beginnen(pr, body.get("kategorie", "other"), body.get("problem", ""),
                                                body.get("prompt", ""))
        return h._json({"ok": True, **erg})
    if url.path == "/api/nachdreh/uebernehmen":
        nd = AKTUELL.get("nachdreh") or {}
        if nd.get("status") not in ("fertig", "uebernommen"):
            return h._json({"fehler": "Kein fertiger Nachdreh vorhanden."}, 400)
        nd["status"] = "uebernommen"
        protokoll.eintragen(AKTUELL, "nachdreh", f"Nachdreh Clip {nd.get('clip_index', 0) + 1} übernommen")
        _verlauf_setzen(nd, "uebernommen")
        planer.projekt_speichern(AKTUELL)
        ok = im_hintergrund("schnitt", video_neu_schneiden, str(body.get("uebergang") or ""),
                            float(body.get("blende") or 0.3))
        return h._json({"ok": ok} if ok else {"fehler": "Es laeuft schon eine Aufgabe."}, 200 if ok else 409)
    if url.path == "/api/nachdreh/ki_auftrag":
        pr = AKTUELL.get("_nachdreh_pruefung")
        if not pr:
            return h._json({"fehler": "Bitte zuerst den Clip prüfen lassen."}, 400)
        ziel = body.get("ziel") if body.get("ziel") in claude_bruecke.ZIELE else "claude"
        auftrag = nachdreh.ki_auftrag(body.get("prompt") or pr["prompt"], body.get("problem", ""),
                                      AKTUELL.get("format", ""), nachdreh.figuren_info(AKTUELL,pr.get("clip_index")), ziel)
        return h._json({"auftrag": auftrag, **claude_bruecke.ZIELE[ziel]})
    if url.path == "/api/nachdreh/ki_antwort":
        try:
            return h._json(nachdreh.ki_antwort_lesen(body.get("text", ""), body.get("prompt", ""),
                                                        AKTUELL.get("format", ""), planer.namen(AKTUELL)))
        except ValueError as e:
            return h._json({"fehler": str(e)}, 400)
    if url.path == "/api/neu_schneiden":
        ok = im_hintergrund("schnitt", video_neu_schneiden, str(body.get("uebergang") or ""),
                            float(body.get("blende") or 0.3))
        return h._json({"ok": ok} if ok else {"fehler": "Es laeuft schon eine Aufgabe."}, 200 if ok else 409)
    if url.path == "/api/nachdreh/fassung":
        # Fertige Nachdreh-Fassung fuers Video waehlen (oder zurueck zum Original) – ohne Maestro
        verlauf = AKTUELL.get("nachdreh_verlauf") or []
        aktion = body.get("aktion")
        if (AKTUELL.get("kette") or {}).get("status") == "laeuft" or aktion == "original" and AKTUELL.get("kette"):
            return h._json({"fehler": handlung.msg("Das geht hier nicht, solange der Film nahtlos gerendert wird.",
                                                   "This is not available while the film is rendered seamlessly.")}, 409)
        if aktion == "uebernehmen":
            try:
                ci = nachbearbeitung.fassung_waehlen(str(body.get("job_id") or ""))
            except MaestroFehler as e:
                return h._json({"fehler": str(e)}, 404)
            text = ""
        elif aktion == "original":
            ci = int(body.get("clip_index", -1))
            for v in verlauf:
                if int(v.get("clip_index", -1)) == ci and v.get("status") == "uebernommen":
                    v["status"] = "fertig"
            text = f"Clip {ci + 1}: wieder die Original-Fassung im Video"
        else:
            return h._json({"fehler": "Unbekannte Aktion."}, 400)
        if text:
            protokoll.eintragen(AKTUELL, "nachdreh", text)
        if AKTUELL.get("kette"):
            import kette
            kette.anschluss(AKTUELL)
        planer.projekt_speichern(AKTUELL)
        import render
        return h._json({"ok": True, "fassungen": render.fassungen(AKTUELL)})
    if url.path == "/api/maestro_rejoin" and AKTUELL.get("kette"):
        return h._json({"fehler": handlung.msg("Maestro kennt hier nur einzelne Clips. Bitte „Video neu zusammenschneiden“ benutzen.",
                                               "Maestro only knows single clips here. Please use “Re-cut video”.")}, 409)
    if url.path == "/api/maestro_rejoin":
        ok = im_hintergrund("schnitt", maestro_rejoin)
        return h._json({"ok": ok} if ok else {"fehler": "Es laeuft schon eine Aufgabe."}, 200 if ok else 409)
    if url.path == "/api/export/schaetzung":
        # Dauer des Hochskalierens fuer das gewaehlte Video (gelernt bzw. Erfahrungswert)
        import einblendung
        import export
        import galerie
        from zustand import CONFIG
        methode = body.get("hochskalieren") or "aus"
        if methode == "aus":
            return h._json({"text": "", "abschnitte": 0})
        ffmpeg = einblendung.ffmpeg_finden(CONFIG)
        datei = galerie.ordner(CONFIG) / Path(str(body.get("quelle") or "")).name
        if not ffmpeg or not datei.is_file():
            return h._json({"text": "", "abschnitte": 0})
        sek = float(export.video_info(ffmpeg, datei).get("dauer") or 0)
        return h._json({"text": zeiten.text(methode, sek) if sek else "", "video_sek": sek,
                        "abschnitte": zeiten.abschnitte(sek) if sek and methode == "flashvsr2" else 0})
    if url.path == "/api/export":
        if not AKTUELL.get("name"):
            return h._json({"fehler": "Bitte zuerst ein Projekt öffnen."}, 400)
        ok = im_hintergrund("export", video_exportieren, dict(body or {}))
        return h._json({"ok": ok} if ok else {"fehler": "Es laeuft schon eine Aufgabe."}, 200 if ok else 409)
    return NICHT
