"""HTTP-Routen: Einstellungen, Verbindung, Status, Auslastung.

Teil des Maestro Assistenten (aus app.py ausgelagert in v1.9.0)."""
from __future__ import annotations

import aktualisieren
import datenordner
import protokoll

import aufloesung
import einblendung
import json
import os
import re
import planer
import sprache
import subprocess
from pathlib import Path
from render import dateien_auflisten, job_status, verbinden
from umgebung import gpu_dateien_vorhanden, whisper_python, whisper_quelle, whisper_vorhanden
from urllib.parse import parse_qs
from zustand import AKTUELL, ARBEIT, AUFGABE, BASIS, CONFIG, CONFIG_DATEI, STANDARD_CONFIG, VERSION, mcp, oeffentliches_projekt


NICHT = object()   # "Route gehoert nicht zu diesem Modul"

STATUS_DE = {"neu": "Plan wird erstellt", "claude_wartet": "wartet auf KI-Antwort", "konzept_wartet": "Konzept prüfen",
             "abgelehnt": "Plan abgelehnt", "wartet_auf_ok": "wartet auf Freigabe", "rendert": "rendert",
             "fertig": "fertig gerendert", "fehler": "Fehler beim Rendern"}


def _ollama_da() -> bool:
    from zustand import ollama
    try:
        return ollama().erreichbar()
    except Exception:
        return False


def projekt_stand() -> dict:
    """Kurzer Stand fuer Kopfzeile und Schrittanzeige (fragt Maestro nicht)."""
    p = AKTUELL
    status = str(p.get("status") or "")
    return {"name": p.get("name") or "", "status": status, "status_de": STATUS_DE.get(status, ""),
            "arbeit": AUFGABE.get("art") if AUFGABE.get("laeuft") else "",
            "clips": len(p.get("prompts") or p.get("fenster") or []), "verwaist": bool(p.get("verwaist")),
            "schnitte": len(p.get("schnitte") or []), "exporte": len(p.get("exporte") or []),
            "rejoins": len(p.get("maestro_rejoins") or [])}


def get(h, url):
    if url.path == "/api/lernzeit":
        import lernzeit
        return h._json(lernzeit.stand(parse_qs(url.query).get("id",[""])[0]))
    if url.path == "/api/zeitstatistik":
        import lernzeit
        return h._json(lernzeit.statistik())
    if url.path == "/api/sicherungen":
        return h._json({"version": VERSION, "sicherungen": aktualisieren.sicherungen(),
                        "ordner": str(aktualisieren.SICHERUNGEN)})
    if url.path == "/api/vorschau":
        pfad = Path(parse_qs(url.query).get("pfad", [""])[0])
        wurzel = Path(CONFIG["medien_ordner"]).resolve()
        if wurzel in pfad.resolve().parents and pfad.suffix.lower() in planer.BILD_ENDUNGEN:
            return h._datei(pfad)
        if wurzel in pfad.resolve().parents and pfad.suffix.lower() in planer.AUDIO_ENDUNGEN:
            return h._medien(pfad, False)
        return h.send_error(403)
    if url.path == "/api/config":
        return h._json({**CONFIG, "version": VERSION, "whisper_installiert": whisper_vorhanden(),
                           "whisper_quelle": whisper_quelle(), "gpu_dateien": gpu_dateien_vorhanden(),
                           "ffmpeg": einblendung.ffmpeg_finden(CONFIG) or "",
                           "sprache_aktiv": sprache.aktiv(), "sprache_system": sprache._system_sprache()})
    if url.path == "/api/datenordner":
        return h._json(datenordner.stand())
    if url.path == "/api/dateien":
        return h._json(dateien_auflisten())
    if url.path == "/api/aufgabe":
        return h._json({**AUFGABE, "projekt": oeffentliches_projekt()})
    if url.path == "/api/job":
        return h._json(job_status())
    if url.path == "/api/stand":
        return h._json(projekt_stand())
    if url.path == "/api/benchmark":
        import benchmark
        return h._json(benchmark.stand())
    if url.path == "/api/ollama_status":
        return h._json({"erreichbar": _ollama_da()})
    if url.path == "/api/hardware_empfehlung":   # v1.25.0
        import benchmark
        import hardware
        hw = benchmark.hardware()
        emp = hardware.empfehlung(hw)
        namen = hardware.installierte_modelle(CONFIG["ollama_url"])
        return h._json({"hardware": hw, "empfehlung": emp, "vergleich": hardware.vergleich(CONFIG, emp),
                        "ollama_installiert": hardware.ist_installiert(emp["werte"]["ollama_modell"], namen),
                        "ollama_erreichbar": bool(namen) or _ollama_da()})
    if url.path == "/api/update_pruefen":   # v1.34.0: neuestes Release auf GitHub
        import github_update
        still = "still=1" in (url.query or "")
        if still and not CONFIG.get("update_pruefen_start", True):
            return h._json({"neu": False, "aus": True})
        try:
            erg = github_update.still_pruefen(VERSION) if still else github_update.pruefen(VERSION)
        except github_update.GithubFehler as e:
            return h._json({"neu": False, "fehler": str(e)}, 200 if still else 502)
        return h._json(erg)
    if url.path == "/api/einrichtung":   # v1.32.0: Einrichtungs-Check
        import einrichtung
        return h._json({"punkte": einrichtung.pruefen()})
    if url.path == "/api/diagnose":   # v1.32.0: Bericht zum Kopieren (ohne Client-ID und private Pfade)
        import einrichtung
        return h._json({"text": einrichtung.bericht()})
    if url.path == "/api/aufloesungen":
        q = parse_qs(url.query)
        return h._json(aufloesung.liste(q.get("format", [""])[0], q.get("modell", [""])[0],
                                           float(CONFIG["vram_gb"]), float(CONFIG["ram_gb"])))
    if url.path == "/api/modelle":   # Test Z6: Modellliste beim Start, ohne die Maestro-Sitzung neu zu starten
        return h._json({"defaults": mcp().aufruf("get_creation_defaults", timeout=60)})
    if url.path == "/api/auslastung":
        st = mcp().aufruf("get_status", timeout=15)
        st = st if isinstance(st, dict) else {}
        return h._json({"cpu": st.get("cpu") or {}, "ram": st.get("ram") or {},
                           "gpu": st.get("gpu") or {}, "modell": st.get("model") or {}})
    return NICHT


def _update_gesperrt(url) -> str:
    """Grund, warum jetzt kein Update eingespielt werden darf, oder ''."""
    import werkstatt, bildgen
    if bildgen.ZUSTAND.get("laeuft") or AUFGABE.get("laeuft") or ARBEIT.locked() or werkstatt.ZUSTAND.get("status") == "laeuft" or werkstatt.SPERRE.locked():
        return "Gerade läuft eine Aufgabe – Update bitte danach einspielen."
    import zustand as _z   # v1.27.2: Neustart waehrend des Renderns kostet die Maestro-Sitzung (Auftrag verwaist)
    import render
    if (render.TEST.get("status") == "rendert" or _z.AKTUELL.get("status") == "rendert"
            or (_z.AKTUELL.get("nachdreh") or {}).get("status") == "rendert"):
        return ("Maestro rendert gerade für dieses Projekt. Ein Update startet den Assistenten neu – "
                "danach darf er den laufenden Auftrag nicht mehr verfolgen oder abbrechen. Bitte nach dem Rendern einspielen.")
    return ""


def post(h, url, body):
    if url.path == "/api/zeitstatistik/reset":
        import lernzeit
        if body.get("bestaetigt") is not True:
            return h._json({"fehler":"OK?"},400)
        lernzeit.reset()
        return h._json({"ok":True})
    if url.path in ("/api/benchmark/pruefen", "/api/benchmark/starten"):
        import benchmark
        from zustand import im_hintergrund
        if url.path.endswith("pruefen"):
            ok = im_hintergrund("benchmark_pruefen", benchmark.pruefen, str(body.get("bild") or ""))
        else:
            if body.get("bestaetigt") is not True:
                return h._json({"fehler": "Benchmark nur nach ausdrücklicher Freigabe."}, 400)
            if list(body.get("prepared_ids") or []) != benchmark.BENCH.get("prepared_ids"):
                return h._json({"fehler": "Der Benchmark wurde inzwischen neu vorbereitet. Bitte die Tabelle ansehen und erneut bestätigen."}, 409)
            ok = im_hintergrund("benchmark", benchmark.starten, list(body.get("prepared_ids")))
        return h._json({"ok": ok} if ok else {"fehler": "Es läuft schon eine Aufgabe."}, 200 if ok else 409)
    if url.path == "/api/bild_loeschen":
        import galerie
        try:
            erg = galerie.bild_loeschen(CONFIG, body.get("pfad", ""))
        except FileNotFoundError as e:
            return h._json({"fehler": str(e)}, 404)
        except PermissionError as e:
            return h._json({"fehler": str(e)}, 403)
        except OSError as e:
            return h._json({"fehler": f"Löschen nicht möglich (Datei evtl. geöffnet): {e}"}, 500)
        protokoll.eintragen(AKTUELL, "info",
                            f"Referenzbild gelöscht: {erg['name']} → {erg['wohin']}")
        return h._json(erg)
    if url.path == "/api/update":
        laenge = int(h.headers.get("Content-Length") or 0)
        if not laenge:
            return h._json({"fehler": "Keine Datei empfangen."}, 400)
        if laenge > aktualisieren.MAX_GROESSE:
            return h._json({"fehler": "Die Datei ist zu groß für ein Update."}, 400)
        roh = h.rfile.read(laenge)
        if "bestaetigt=1" not in (url.query or ""):   # v1.31.0: nur nach der Rueckfrage in der Oberflaeche
            return h._json({"fehler": "Update bitte über Einstellungen → Update einspielen bestätigen."}, 400)
        sperre = _update_gesperrt(url)
        if sperre:
            return h._json({"fehler": sperre}, 409)
        try:
            erg = aktualisieren.einspielen(roh, VERSION)
        except aktualisieren.UpdateFehler as e:
            return h._json({"fehler": str(e)}, 400)
        protokoll.eintragen(AKTUELL, "info", f"Update eingespielt: {erg['alt']} → {erg['neu']} (Sicherung {erg['sicherung']})")
        h._json(erg)
        aktualisieren.neu_starten()
        return True
    if url.path == "/api/datenordner":
        if body.get("bestaetigt") is not True:
            return h._json({"fehler": "Bitte in den Einstellungen bestätigen."}, 400)
        if sperre := _update_gesperrt(url):
            return h._json({"fehler": sperre}, 409)
        try:
            if body.get("nachholen") is True:
                return h._json({"ok": True, "projekte": datenordner.nachholen()})
            erg = datenordner.einrichten(body.get("ordner"))
        except datenordner.DatenFehler as e:
            return h._json({"fehler": str(e)}, 400)
        h._json({"ok": True, **erg})
        aktualisieren.neu_starten()
        return True
    if url.path == "/api/update_github":   # v1.34.0: Update von GitHub laden, Pruefsumme pruefen, einspielen
        import github_update
        if body.get("bestaetigt") is not True:
            return h._json({"fehler": "Update bitte in den Einstellungen bestätigen."}, 400)
        sperre = _update_gesperrt(url)
        if sperre:
            return h._json({"fehler": sperre}, 409)
        try:
            roh = github_update.herunterladen(VERSION, str(body.get("version") or ""))
            sperre = _update_gesperrt(url)
            if sperre:
                return h._json({"fehler": sperre}, 409)
            erg = aktualisieren.einspielen(roh, VERSION)
        except (github_update.GithubFehler, aktualisieren.UpdateFehler) as e:
            return h._json({"fehler": str(e)}, 400)
        protokoll.eintragen(AKTUELL, "info", f"Update von GitHub eingespielt: {erg['alt']} → {erg['neu']} (Sicherung {erg['sicherung']})")
        h._json({**erg, "quelle": "github"})
        aktualisieren.neu_starten()
        return True
    if url.path == "/api/import":   # v1.34.0: Bilder und Songs nach <Medienordner>/Import kopieren
        import github_update
        laenge = int(h.headers.get("Content-Length") or 0)
        name = (parse_qs(url.query or "").get("name") or [""])[0]
        medien = Path(CONFIG["medien_ordner"])
        try:
            ziel, grenze = github_update.import_ziel(medien, name, planer.BILD_ENDUNGEN, planer.AUDIO_ENDUNGEN)
        except ValueError as e:
            if 0 < laenge <= 300 * 1024 * 1024:
                h.rfile.read(laenge)
            return h._json({"fehler": str(e)}, 400)
        if not laenge:
            return h._json({"fehler": "Keine Datei empfangen."}, 400)
        if laenge > grenze:
            if laenge <= 300 * 1024 * 1024:
                h.rfile.read(laenge)
            return h._json({"fehler": f"Die Datei ist zu groß (höchstens {grenze // (1024 * 1024)} MB)."}, 400)
        if not medien.is_dir():
            h.rfile.read(laenge)
            return h._json({"fehler": "Medienordner nicht gefunden – bitte in den Einstellungen eintragen."}, 400)
        ziel.parent.mkdir(parents=True, exist_ok=True)
        tmp = ziel.with_name(ziel.name + ".tmp")
        rest = laenge
        with open(tmp, "wb") as f:
            while rest > 0:
                stueck = h.rfile.read(min(rest, 1024 * 1024))
                if not stueck:
                    break
                f.write(stueck)
                rest -= len(stueck)
        if rest:
            tmp.unlink(missing_ok=True)
            return h._json({"fehler": "Übertragung abgebrochen."}, 400)
        os.replace(tmp, ziel)
        return h._json({"ok": True, "pfad": str(ziel), "name": ziel.name})
    if url.path == "/api/selbsttest":
        return h._json(aktualisieren.selbsttest())
    if url.path == "/api/ollama_laden":   # v1.25.0: Modell ueber Ollama herunterladen
        import hardware
        modell = str(body.get("modell") or "").strip()
        if not modell or any(z in modell for z in " /\\\"'"):
            return h._json({"fehler": "Ungültiger Modellname."}, 400)
        import zustand as _z   # Modul-Zugriff: in dieser Funktion werden Namen teils lokal importiert
        if not _z.im_hintergrund("ollama_laden", hardware.modell_laden, CONFIG["ollama_url"], modell, _z.melden):
            return h._json({"fehler": "Gerade läuft eine andere Aufgabe."}, 409)
        return h._json({"ok": True})
    if url.path == "/api/config":
        if "client_id" in body:
            cid = str(body["client_id"]).strip()
            if cid and not re.fullmatch(r"[a-zA-Z0-9][a-zA-Z0-9_-]{0,127}", cid):
                return h._json({"fehler": "Bitte nur die ID hinter --client einfügen."}, 400)
        for k in STANDARD_CONFIG:
            if k in body:
                if k in ("port", "vram_gb", "ram_gb"):
                    CONFIG[k] = int(float(body[k]))
                elif k in ("externe_chats", "whisper_aktiv", "konzept_pruefen", "self_refiner_standard", "update_pruefen_start"):
                    CONFIG[k] = bool(body[k])
                elif k == "sprache":
                    CONFIG[k] = body[k] if body[k] in ("auto", "de", "en") else "auto"
                elif k == "farbschema":
                    CONFIG[k] = body[k] if body[k] in ("standard", "schwarz", "hell") else "standard"
                else:
                    CONFIG[k] = str(body[k]).strip()
        planer._json_speichern(CONFIG_DATEI, CONFIG)   # v1.31.0: sicher speichern
        return h._json({"ok": True})
    if url.path == "/api/verbinden":
        return h._json(verbinden())
    if url.path == "/api/vram_uebernehmen":   # v1.32.0: erkannten Grafikspeicher als Einstellung uebernehmen
        try:
            wert = float(body.get("wert"))
        except (TypeError, ValueError):
            return h._json({"fehler": "Ungültiger Wert."}, 400)
        if not 2 <= wert <= 192:
            return h._json({"fehler": "Ungültiger Wert."}, 400)
        CONFIG["vram_gb"] = round(wert, 1)
        planer._json_speichern(CONFIG_DATEI, CONFIG)
        return h._json({"ok": True})
    if url.path == "/api/whisper_test":
        if not whisper_vorhanden():
            return h._json({"ok": False, "fehler": "faster-whisper ist nicht installiert."})
        flags = 0x08000000 if os.name == "nt" else 0
        try:
            lauf = subprocess.run([whisper_python(), str(BASIS / "whisper_ausrichten.py"), "--test",
                                   CONFIG["maestro_app_ordner"]], capture_output=True, timeout=600,
                                  creationflags=flags, cwd=str(BASIS))
        except subprocess.TimeoutExpired:
            return h._json({"ok": False, "fehler": "Zeitueberschreitung beim Test."})
        for zeile in reversed(lauf.stdout.decode("utf-8", "replace").splitlines()):
            try:
                return h._json(json.loads(zeile))
            except json.JSONDecodeError:
                continue
        return h._json({"ok": False, "fehler": lauf.stderr.decode("utf-8", "replace")[-300:]})
    return NICHT
