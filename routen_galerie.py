"""HTTP-Routen: Galerie, Medien, Text einblenden, Werkstatt.

Teil des Maestro Assistenten (aus app.py ausgelagert in v1.9.0)."""
from __future__ import annotations

import bildgruppen
import einblendung
import galerie
import grafik
import planer
import werkstatt
from mcp_client import MaestroFehler
from ollama_client import OllamaFehler
from urllib.parse import parse_qs
from zustand import AKTUELL, CONFIG, DATEN, mcp, melden, ollama


NICHT = object()   # "Route gehoert nicht zu diesem Modul"


def get(h, url):
    if url.path == "/api/renderprompt":
        name = parse_qs(url.query).get("name", [""])[0]
        return h._json(galerie.promptbericht(CONFIG, name))
    if url.path == "/api/galerie":
        meine, titel = {}, {}
        for name in planer.projekte_liste():
            p = planer.projekt_laden(name) or {}
            if p.get("job_id"):
                meine[str(p["job_id"])] = p.get("name", name)
                titel[str(p["job_id"])] = {int(c["nr"]): c.get("label") or c.get("abschnitt") or ""
                                           for c in (p.get("clips_anzeige") or []) if str(c.get("nr", "")).isdigit()}
            if p.get("kette"):
                meine.update({str(v["job_id"]): p.get("name", name) for v in p.get("nachdreh_verlauf") or [] if v.get("job_id")})
        daten = galerie.liste(CONFIG, meine, clip_titel=titel)
        bildgruppen.ausgabe(daten["dateien"])
        return h._json(daten)
    if url.path == "/api/zeitleiste":
        return h._json(grafik.zeitleiste(CONFIG, AKTUELL))
    if url.path == "/api/clipbild":
        pfad = galerie.pfad(CONFIG, parse_qs(url.query).get("name", [""])[0])
        if not pfad:
            return h.send_error(404)
        try:
            return h._medien(grafik.clipbild(CONFIG, pfad), False)
        except Exception:
            return h.send_error(404)
    if url.path == "/api/medien":
        q = parse_qs(url.query)
        pfad = galerie.pfad(CONFIG, q.get("name", [""])[0])
        if not pfad:
            return h.send_error(404)
        return h._medien(pfad, q.get("download", ["0"])[0] == "1")
    return NICHT


def post(h, url, body):
    if url.path == "/api/einblenden":
        quelle = galerie.pfad(CONFIG, body.get("name", ""))
        if not quelle:
            return h._json({"fehler": "Video nicht gefunden."}, 404)
        try:
            start = body.get("start")
            ziel = einblendung.einblenden(CONFIG, quelle, body.get("text", ""), body.get("position", "unten"),
                                          None if start in (None, "") else float(start),
                                          float(body.get("dauer") or 3), body.get("farbe", "weiss"),
                                          body.get("groesse", "mittel"), DATEN / "daten" / "tmp")
        except (einblendung.EinblendFehler, ValueError, OSError) as e:
            return h._json({"fehler": str(e)}, 500)
        return h._json({"ok": True, "name": ziel.name})
    if url.path.startswith("/api/werkstatt/"):
        aktion = url.path.rsplit("/", 1)[-1]
        with werkstatt.SPERRE:
            if aktion in ("stimme", "bild", "neues_bild", "startbild") and werkstatt.ZUSTAND.get("status") == "laeuft":
                return h._json({"fehler": "Bitte die laufende Aufgabe abwarten."}, 409)
            return werkstatt_aktion(h, aktion, body)
    if url.path == "/api/bildgruppe":
        namen = body.get("namen")
        try:
            if body.get("bereich") == "medien" and isinstance(namen, list):
                namen = [k for k in (bildgruppen.schluessel(CONFIG["medien_ordner"], str(n)) for n in namen) if k]
            return h._json({"ok": True, "anzahl": bildgruppen.setzen(body.get("bereich"), namen, body.get("gruppe"))})
        except (ValueError, OSError) as e:
            return h._json({"fehler": str(e)}, 400)
    if url.path == "/api/galerie_loeschen":
        try:
            return h._json(galerie.loeschen(CONFIG, body.get("name", "")))
        except FileNotFoundError as e:
            return h._json({"fehler": str(e)}, 404)
        except OSError as e:
            return h._json({"fehler": f"Löschen nicht möglich (Datei evtl. noch in Benutzung): {e}"}, 500)
    if url.path == "/api/im_ordner":
        pfad = galerie.pfad(CONFIG, body.get("name", ""))
        if not pfad:
            return h._json({"fehler": "Datei nicht gefunden."}, 404)
        galerie.im_explorer_zeigen(pfad)
        return h._json({"ok": True})
    return NICHT


def werkstatt_aktion(h, aktion: str, body: dict):
    try:
        if aktion == "faehigkeiten":
            return h._json(werkstatt.faehigkeiten(mcp()))
        if aktion == "download":
            return h._json(werkstatt.herunterladen(mcp(), body.get("model_type", "")))
        if aktion == "downloads":
            return h._json(werkstatt.download_status(mcp()))
        if aktion == "stimme":
            return h._json(werkstatt.stimme_pruefen(mcp(), ollama(), CONFIG, body.get("name", ""),
                                                       body.get("beschreibung", ""), body.get("text", ""),
                                                       body.get("sprache", "german"), body.get("modell", "")))
        if aktion == "startbild":
            import startbild
            from zustand import AKTUELL
            return h._json(startbild.pruefen(mcp(), CONFIG, AKTUELL, melden, bool(body.get("gaeste"))))
        if aktion == "neues_bild":
            if not body.get("name", "").strip():
                raise ValueError("Bitte einen Bildnamen angeben.")
            return h._json(werkstatt.neues_bild(mcp(), ollama(), CONFIG, body["name"], body.get("beschreibung", "")))
        if aktion == "bild":
            return h._json(werkstatt.bild_pruefen(mcp(), ollama(), CONFIG, body.get("quelle", ""),
                                                     body.get("wunsch", ""), body.get("name", ""),
                                                     bool(body.get("referenz", True)), body.get("modell", ""), melden,
                                                     body.get("anweisung", ""), ort=bool(body.get("ort"))))
        if aktion == "starten":
            return h._json(werkstatt.starten(mcp(), ollama(), body.get("prepared_id")))
        if aktion == "status":
            return h._json(werkstatt.status(mcp(), CONFIG))
        return h._json({"fehler": "Unbekannte Werkstatt-Aktion."}, 404)
    except (MaestroFehler, OllamaFehler, OSError, ValueError) as e:
        return h._json({"fehler": str(e)}, 500)
