"""Gemeinsamer Zustand: Version, Pfade, Einstellungen, Verbindungen zu Maestro/Ollama, Hintergrund-Aufgabe, aktuelles Projekt.

Teil des Maestro Assistenten (aus app.py ausgelagert in v1.9.0)."""
from __future__ import annotations

import datenordner
import lernzeit

import protokoll

import json
import threading
import time
import traceback
from mcp_client import MCPClient, MaestroFehler
from ollama_client import Ollama, OllamaFehler
from pathlib import Path

# Gemeinsame Versionsangabe für Oberfläche, Updater und MCP-Client.
VERSION = "2.4.1"

# v1.31.0: zufaelliges Token pro Start – nur Seiten, die der Assistent selbst ausliefert, kennen es (Schutz vor
# Anfragen fremder Webseiten an 127.0.0.1)
import secrets as _secrets
TOKEN = _secrets.token_urlsafe(24)
BASIS = Path(__file__).resolve().parent
STATIC = BASIS / "static"
DATEN = datenordner.ORDNER   # Einstellungen und Projekte, sonst der Programmordner
CONFIG_DATEI = DATEN / "config.json"
LOGS = BASIS / "logs"
LOGS.mkdir(exist_ok=True)

def _maestro_suchen() -> str:
    """Maestro-App-Ordner einer Pinokio-Installation suchen (Standard: <Laufwerk>:\\pinokio\\api\\Maestro.git\\app).
    Wird nur gebraucht, solange in config.json noch nichts steht; aenderbar unter Einstellungen."""
    kandidaten = [Path.home() / "pinokio" / "api" / "Maestro.git" / "app"]
    for lw in "CDEFGH":
        for wurzel in ("pinokio", "Pinokio", "Programme", "Programs"):
            kandidaten.append(Path(f"{lw}:\\") / wurzel / "api" / "Maestro.git" / "app")
    for k in kandidaten:
        try:
            if (k / "maestro_mcp.py").is_file():
                return str(k)
        except OSError:
            pass
    return r"C:\pinokio\api\Maestro.git\app"


STANDARD_CONFIG = {
    "maestro_app_ordner": _maestro_suchen(),
    "client_id": "",
    "ollama_url": "http://127.0.0.1:11434",
    "ollama_modell": "qwen3:8b",
    "ollama_bildmodell": "qwen3-vl:8b-instruct",
    "maestro_bild_erzeugen": "",    # 2.4.1 Test L: Bildmodell in Maestro, leer = Maestro-Standard
    "maestro_bild_bearbeiten": "",
    "medien_ordner": str(Path.home() / "Music"),
    "port": 8766,
    "ausgabe_ordner": "",
    "whisper_aktiv": True,
    "whisper_modell": "large-v3-turbo",
    "whisper_geraet": "auto",
    "whisper_sprache": "auto",
    "externe_chats": False,
    "konzept_pruefen": True,
    "update_pruefen_start": False,   # v1.34.0: beim Start hoechstens einmal am Tag still bei GitHub nachsehen
    "vram_gb": 8,
    "ram_gb": 32,
    "ffmpeg_pfad": "",
    "sprache": "auto",      # v1.20: "auto" (Windows-Sprache), "de" oder "en"
    "farbschema": "standard",
    "self_refiner_standard": False,   # v1.25: Vorgabe fuer neue Projekte (Hardware-Empfehlung)   # v1.22: "standard", "schwarz" (Schwarz & Orange) oder "hell" (Hell & Schwarz)
}


def config_laden() -> dict:
    cfg = dict(STANDARD_CONFIG)
    for datei in (CONFIG_DATEI, CONFIG_DATEI.with_name(CONFIG_DATEI.name + ".bak")):   # v1.31.0: Sicherung als Rueckfall
        try:
            cfg.update(json.loads(datei.read_text(encoding="utf-8")))
            break
        except (OSError, json.JSONDecodeError, UnicodeDecodeError):
            continue
    return cfg


CONFIG = config_laden()
_mcp: MCPClient | None = None
_mcp_lock = threading.Lock()


def mcp() -> MCPClient:
    global _mcp
    with _mcp_lock:
        if _mcp is None or _mcp.client_id != CONFIG["client_id"] or str(_mcp.app_ordner) != CONFIG["maestro_app_ordner"]:
            if _mcp:
                _mcp.stoppen()
            _mcp = MCPClient(CONFIG["maestro_app_ordner"], CONFIG["client_id"], LOGS / "mcp.log")
        return _mcp


def mcp_stoppen() -> None:
    if _mcp:
        _mcp.stoppen()


def ollama() -> Ollama:
    return Ollama(CONFIG["ollama_url"], CONFIG["ollama_modell"])


def ollama_bild() -> Ollama:
    """Ollama mit dem Bildmodell (kann Bilder sehen, z. B. qwen3-vl:8b-instruct)."""
    return Ollama(CONFIG["ollama_url"], CONFIG.get("ollama_bildmodell") or "qwen3-vl:8b-instruct")


# ------------------------------------------------------------ Hintergrund-Aufgabe
ARBEIT = threading.Lock()
AUFGABE = {"laeuft": False, "art": "", "log": [], "fehler": "", "fertig": False}
AKTUELL: dict = {}  # aktuelles Projekt


def melden(text: str) -> None:
    AUFGABE["log"].append(time.strftime("%H:%M:%S ") + text)
    protokoll.eintragen(AKTUELL, "info", text)


def im_hintergrund(art: str, funktion, *args) -> bool:
    if AUFGABE["laeuft"] or not ARBEIT.acquire(blocking=False):
        return False
    AUFGABE.update(laeuft=True, art=art, log=[], fehler="", fertig=False)

    messung = lernzeit.uebergeben(art)
    def lauf():
        lernzeit.fortsetzen(messung)
        try:
            funktion(*args)
            AUFGABE["fertig"] = True
        except (MaestroFehler, OllamaFehler, ValueError) as e:
            AUFGABE["fehler"] = str(e)
            protokoll.eintragen(AKTUELL, "fehler", f"{art}: {e}")
        except Exception as e:  # unerwartet -> ins Log
            AUFGABE["fehler"] = f"Unerwarteter Fehler: {e}"
            protokoll.eintragen(AKTUELL, "fehler", f"{art}: unerwarteter Fehler {e}", details=traceback.format_exc()[-3000:])
            with open(LOGS / "fehler.log", "a", encoding="utf-8") as f:
                f.write(traceback.format_exc() + "\n")
        finally:
            lernzeit.ende(AUFGABE["fertig"] and not (art in ("plan","prompts","pruefen","konzept")
                          and AKTUELL.get("status") in ("fehler","abgelehnt")))
            AUFGABE["laeuft"] = False
            ARBEIT.release()

    threading.Thread(target=lauf, daemon=True).start()
    return True




def oeffentliches_projekt() -> dict:
    import requisiten, drehbuch
    namen = requisiten.promptnamen(AKTUELL) if AKTUELL.get("prompts") else {}
    kompakt = (AKTUELL.get("status") == "claude_wartet" and requisiten.kompakt(AKTUELL)
               and any(requisiten.ablauf(AKTUELL,f["index"]) for f in AKTUELL.get("fenster") or []))
    import bausteine, handlung
    return {"bausteine_liste": bausteine.uebersicht(AKTUELL), "bausteine_auswahl": bausteine.auswahl_liste(AKTUELL), "zeitstand":handlung.stand(AKTUELL) if AKTUELL.get("beats") or AKTUELL.get("clip_ueber_grenze") else "", "stimmstatus":drehbuch.stimmstatus(AKTUELL), "kompakt_hinweis":kompakt, "objektnamen":namen, **{k: v for k, v in AKTUELL.items() if not k.startswith("_") and k not in ("vorbereitet", "fenster", "plan")}}
