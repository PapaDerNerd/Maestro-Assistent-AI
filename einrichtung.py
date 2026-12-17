"""Einrichtungs-Check und Diagnosebericht (v1.32.0).

Ein Blick auf alles, was der Assistent braucht – je Punkt grün/gelb/rot mit einem Lösungsweg – und ein Bericht zum
Kopieren für Fehlermeldungen, ohne Client-ID und ohne private Pfade.

Teil des Maestro Assistenten."""
from __future__ import annotations

import os
import platform
import re
import shutil
from pathlib import Path

from zustand import AKTUELL, BASIS, CONFIG, LOGS, VERSION


def _punkt(nr: str, titel: str, stufe: str, text: str, aktion: dict | None = None) -> dict:
    return {"id": nr, "titel": titel, "stufe": stufe, "text": text, "aktion": aktion or {}}


def _rendert() -> bool:
    return AKTUELL.get("status") == "rendert" or (AKTUELL.get("nachdreh") or {}).get("status") == "rendert"


def pruefen() -> list[dict]:
    """Alle Punkte. Startet Maestro-MCP nie neu (laufende Auftraege bleiben verfolgbar)."""
    import benchmark
    import einblendung
    import hardware
    from umgebung import gpu_dateien_vorhanden, whisper_vorhanden
    from zustand import mcp, ollama, ollama_bild

    aus: list[dict] = []
    # 1 Maestro-Ordner
    app = Path(CONFIG.get("maestro_app_ordner") or "")
    version = benchmark.maestro_version()
    if app.is_dir() and ((app / "launch.py").is_file() or version != "unbekannt"):
        aus.append(_punkt("maestro_ordner", "Maestro-Ordner", "gruen", f"Maestro {version} gefunden."))
    else:
        aus.append(_punkt("maestro_ordner", "Maestro-Ordner", "rot",
                          "Der Maestro-App-Ordner ist nicht eingestellt oder existiert nicht (z. B. …\\Maestro.git\\app).",
                          {"art": "einstellung", "feld": "maestro_app_ordner", "label": "Ordner eintragen"}))
    # 2 Client-ID und Verbindung (ohne Neustart der Sitzung)
    if not (CONFIG.get("client_id") or "").strip():
        aus.append(_punkt("maestro_verbindung", "Maestro-Verbindung (Agent Access)", "rot",
                          "Keine Client-ID eingetragen. In Maestro unter Agent Access einen Client mit den Rechten observe, "
                          "generate, manage anlegen und die ID hier eintragen.",
                          {"art": "einstellung", "feld": "client_id", "label": "Client-ID eintragen"}))
    elif _rendert():
        aus.append(_punkt("maestro_verbindung", "Maestro-Verbindung (Agent Access)", "gruen",
                          "Maestro rendert gerade – Verbindung steht (nicht neu geprüft, um den Auftrag nicht zu stören)."))
    else:
        try:
            st = mcp().aufruf("get_status", timeout=20) or {}
            gpu = (st.get("gpu") or {}) if isinstance(st, dict) else {}
            aus.append(_punkt("maestro_verbindung", "Maestro-Verbindung (Agent Access)", "gruen",
                              "Maestro antwortet." + (f" Grafikspeicher belegt: {gpu.get('vram_used_gb')} von "
                                                      f"{gpu.get('vram_total_gb')} GB." if gpu.get("vram_total_gb") else "")))
        except Exception as e:
            text = str(e)
            ursache = ("Client-ID ungültig oder ohne Rechte – in Maestro unter Agent Access prüfen (observe, generate, manage)."
                       if re.search(r"client|unauthori|forbidden|scope|pair", text, re.I) else
                       "Läuft Maestro in Pinokio? Ist Agent Access (Local MCP) eingeschaltet?")
            aus.append(_punkt("maestro_verbindung", "Maestro-Verbindung (Agent Access)", "rot",
                              f"{ursache} Meldung: {_sauber(text)[:200]}", {"art": "verbinden", "label": "Verbindung testen"}))
    # 3 GPU / VRAM
    hw = benchmark.hardware()
    if hw.get("gpu") in ("", "unbekannt"):
        aus.append(_punkt("gpu", "Grafikkarte", "gelb", "Keine NVIDIA-Grafikkarte erkannt (nvidia-smi fehlt oder antwortet nicht)."))
    else:
        soll = float(CONFIG.get("vram_gb") or 0)
        ist = float(hw.get("vram_gb") or 0)
        if ist and abs(ist - soll) >= 1:
            aus.append(_punkt("gpu", "Grafikkarte", "gelb",
                              f"{hw['gpu']} mit {ist:g} GB, eingestellt sind {soll:g} GB – die VRAM-Ampel rechnet dann falsch.",
                              {"art": "vram", "wert": ist, "label": f"{ist:g} GB übernehmen"}))
        else:
            aus.append(_punkt("gpu", "Grafikkarte", "gruen", f"{hw['gpu']} mit {ist:g} GB, Treiber {hw.get('treiber') or '?'}."))
    # 4 Ollama + Modelle
    namen = hardware.installierte_modelle(CONFIG["ollama_url"])
    if not namen:
        try:
            erreichbar = ollama().erreichbar()
        except Exception:
            erreichbar = False
        aus.append(_punkt("ollama", "Ollama", "gelb" if not erreichbar else "gruen",
                          "Ollama ist nicht erreichbar – Planen geht dann nur mit Claude oder Gemini zum Kopieren."
                          if not erreichbar else "Ollama läuft, aber es ist noch kein Modell installiert.",
                          {"art": "link", "url": "https://ollama.com/download", "label": "Ollama herunterladen"} if not erreichbar else None))
    else:
        aus.append(_punkt("ollama", "Ollama", "gruen", f"Ollama läuft, {len(namen)} Modelle installiert."))
    for feld, titel, wozu in (("ollama_modell", "Sprachmodell", "für Planung und Prompts"),
                              ("ollama_bildmodell", "Bildmodell", "für Steckbriefe und den Ortsplan aus Bildern")):
        modell = (CONFIG.get(feld) or "").strip()
        if not namen:
            continue
        if modell and hardware.ist_installiert(modell, namen):
            aus.append(_punkt(feld, titel, "gruen", f"{modell} ist installiert ({wozu})."))
        else:
            aus.append(_punkt(feld, titel, "gelb", f"{modell or 'kein Modell'} ist nicht installiert ({wozu}).",
                              {"art": "ollama_laden", "modell": modell, "label": f"{modell} laden"} if modell else
                              {"art": "einstellung", "feld": feld, "label": "Modell eintragen"}))
    # 5 ffmpeg
    ff = einblendung.ffmpeg_finden(CONFIG)
    aus.append(_punkt("ffmpeg", "ffmpeg", "gruen" if ff else "rot",
                      "ffmpeg gefunden." if ff else "ffmpeg fehlt – Zusammenschneiden, Export und die Prüfung leerer Anfänge gehen nicht.",
                      None if ff else {"art": "einstellung", "feld": "ffmpeg_pfad", "label": "Pfad zu ffmpeg.exe eintragen"}))
    # 6 Whisper
    if whisper_vorhanden():
        aus.append(_punkt("whisper", "Whisper (Liedtext-Zeiten)", "gruen" if gpu_dateien_vorhanden() or CONFIG.get("whisper_geraet") == "cpu"
                          else "gelb", "faster-whisper ist da." + ("" if gpu_dateien_vorhanden() or CONFIG.get("whisper_geraet") == "cpu"
                                                                     else " Für die Grafikkarte fehlen die CUDA-Dateien – "
                                                                          "Whisper-GPU-einrichten.bat ausführen (sonst langsamer auf der CPU).")))
    else:
        aus.append(_punkt("whisper", "Whisper (Liedtext-Zeiten)", "gelb",
                          "faster-whisper fehlt – Liedzeilen werden dann geschätzt statt gehört."))
    # 7 Ordner und Speicherplatz
    for feld, titel in (("medien_ordner", "Medienordner"), ("ausgabe_ordner", "Maestro-Ausgabeordner")):
        wert = (CONFIG.get(feld) or "").strip()
        if not wert and feld == "ausgabe_ordner":
            continue   # leer = automatisch (Maestro-Standard)
        ok = bool(wert) and Path(wert).is_dir()
        aus.append(_punkt(feld, titel, "gruen" if ok else "rot", "Ordner vorhanden." if ok else "Ordner fehlt oder ist nicht eingestellt.",
                          None if ok else {"art": "einstellung", "feld": feld, "label": "Ordner eintragen"}))
    try:
        import galerie
        ziel = galerie.ordner(CONFIG)
        frei = shutil.disk_usage(ziel if Path(ziel).exists() else BASIS).free / 1024 ** 3
        aus.append(_punkt("speicher", "Freier Speicher (Ausgabe)", "gruen" if frei >= 30 else "gelb" if frei >= 10 else "rot",
                          f"{frei:.0f} GB frei." + ("" if frei >= 30 else " Ein Musikvideo mit Zwischenständen braucht leicht 5–15 GB.")))
    except Exception:
        pass
    return aus


# --------------------------------------------------------------------------- Diagnosebericht
_PFAD = re.compile(r"(?:[A-Za-z]:\\|\\\\|/(?:home|Users|mnt|media)/)[^\s\"'<>|,;]*")


def _sauber(text: str) -> str:
    """Client-ID und private Pfade entfernen: Pfade -> <Pfad>\\letzter Teil."""
    t = str(text or "")
    cid = (CONFIG.get("client_id") or "").strip()
    if cid:
        t = t.replace(cid, "<client-id>")
    t = re.sub(r"\b[0-9a-f]{8}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{12}\b", "<id>", t, flags=re.I)
    t = re.sub(r"(?i)(token|api[_-]?key|secret|password)([\"'\s:=]+)[^\s\"',;]+", r"\1\2<entfernt>", t)
    return _PFAD.sub(lambda m: "<Pfad>\\" + re.split(r"[\\/]", m.group(0).rstrip("\\/"))[-1], t)


def bericht(punkte: list[dict] | None = None) -> str:
    import benchmark
    punkte = punkte if punkte is not None else pruefen()
    hw = benchmark.hardware()
    zeichen = {"gruen": "OK  ", "gelb": "WARN", "rot": "FEHL"}
    zeilen = [f"Maestro Assistent AI {VERSION} – Diagnosebericht",
              f"System: {hw.get('system')} · Python {platform.python_version()}",
              f"Maestro: {hw.get('maestro')} · GPU: {hw.get('gpu')} ({hw.get('vram_gb')} GB, Treiber {hw.get('treiber') or '?'})"
              f" · RAM: {hw.get('ram_gb')} GB · CPU: {hw.get('cpu')}",
              "", "Einrichtung:"]
    zeilen += [f"  [{zeichen.get(p['stufe'], '?')}] {p['titel']}: {p['text']}" for p in punkte]
    einst = {k: v for k, v in CONFIG.items() if k not in ("client_id",)}
    zeilen += ["", "Einstellungen (ohne Client-ID):"] + [f"  {k}: {v}" for k, v in sorted(einst.items())]
    if AKTUELL.get("name"):
        zeilen += ["", f"Aktuelles Projekt: Status {AKTUELL.get('status') or '–'}, {len(AKTUELL.get('prompts') or [])} Clips"]
    log = LOGS / "fehler.log"
    if log.is_file():
        rest = log.read_text(encoding="utf-8", errors="replace").splitlines()[-25:]
        zeilen += ["", "Letzte Einträge in logs/fehler.log:"] + ["  " + z for z in rest]
    return _sauber("\n".join(zeilen))
