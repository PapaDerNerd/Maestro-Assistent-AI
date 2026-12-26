"""Hardware-Empfehlung (seit v1.25.0): passende Modelle und Einstellungen je Grafikkarte und Arbeitsspeicher.

Ollama und Maestro laufen nie gleichzeitig (der Assistent entlaedt Ollama vor dem Rendern) – das Planungsmodell
darf den Grafikspeicher also allein nutzen.
Quellen: Ollama-Bibliothek (qwen3:8b 5,2 GB, 14b 9,3 GB, 30b 19 GB, 32b 20 GB; Stand Dezember 2026) und Maestros
docs/Duration-recommendations.md (Clip-Laengen je VRAM/RAM, dort meist „Estimated“). Getestet ist nur die Stufe
„Einstieg“ (RTX 4060 8 GB, 32 GB RAM); alle anderen Werte sind Startwerte.
"""
from __future__ import annotations

import math
import re

# Prioritäten, kein Modellkatalog. Nur live angebotene IDs für den jeweiligen Workflow.
KLEIN = "flux2_klein_9b"
EDIT_INT4 = "qwen_image_edit_plus_20B_nunchaku_r128_int4"
EDIT_FP4 = "qwen_image_edit_plus_20B_nunchaku_r128_fp4"
EDIT_2511 = "qwen_image_edit_plus2_20B"
DEV = ("flux2_dev_nvfp4", "flux2_dev")
STUFEN = [
    # (Name, min VRAM, Empfehlung)
    ("Sehr stark", 22, {"bild_erzeugen": DEV,
                        "bild_bearbeiten": (EDIT_2511, *DEV),
                        "ollama_modell": "qwen3:30b", "whisper_modell": "large-v3", "aufloesung": "1280x704 (720p)",
                        "clip": "14,4 s (1080p bis 10,1 s bei 64 GB RAM)", "self_refiner_standard": True,
                        "groesse": "19 GB", "getestet": False}),
    ("Stark", 14, {"bild_erzeugen": ("qwen_image_2512_20B", "flux_krea"),
                   "bild_bearbeiten": (EDIT_2511, "flux_dev_kontext"),
                   "ollama_modell": "qwen3:14b", "whisper_modell": "large-v3", "aufloesung": "1280x704 (720p)",
                   "clip": "14,4 s", "self_refiner_standard": True, "groesse": "9,3 GB", "getestet": False}),
    ("Mittel", 10, {"bild_erzeugen": (KLEIN, "z_image"),
                   "bild_bearbeiten": (KLEIN, "qwen_image_edit_2511_20B_fp8_lightning_4step"),
                    "ollama_modell": "qwen3:14b", "whisper_modell": "large-v3", "aufloesung": "1280x704 (720p)",
                    "clip": "10,1–14,4 s", "self_refiner_standard": False, "groesse": "9,3 GB", "getestet": False}),
    ("Einstieg", 6, {"bild_erzeugen": (KLEIN, "flux2_klein_4b", "z_image"),
                     "bild_bearbeiten": (KLEIN, EDIT_FP4, EDIT_INT4),
                     "ollama_modell": "qwen3:8b", "whisper_modell": "large-v3-turbo", "aufloesung": "960x544 (540p)",
                     "clip": "10,1 s", "self_refiner_standard": False, "groesse": "5,2 GB", "getestet": True}),
]
FELDER = ["ollama_modell", "whisper_modell", "vram_gb", "ram_gb", "self_refiner_standard"]


def empfehlung(hw: dict) -> dict:
    """Stufe und empfohlene Einstellungen fuer die erkannte Hardware."""
    gpu = str(hw.get("gpu") or "")
    vram = float(hw.get("vram_gb") or 0)
    ram = float(hw.get("ram_gb") or 0)
    nvidia = bool(gpu) and gpu != "unbekannt"
    if not nvidia or vram < 6:
        return {"stufe": "Nicht geeignet", "nvidia": nvidia,
                "hinweis": "Maestros H3-Videomodelle brauchen eine NVIDIA-Grafikkarte mit mindestens 6 GB. "
                           "Planen (Ollama, Claude, Gemini) geht trotzdem; gerendert werden kann auf diesem PC nicht.",
                "werte": {"ollama_modell": "qwen3:8b", "whisper_modell": "small", "vram_gb": vram, "ram_gb": ram,
                          "self_refiner_standard": False},
                "anzeige": {"aufloesung": "–", "clip": "–", "groesse": "5,2 GB"}, "getestet": False}
    name, e = next((n, e) for n, v, e in STUFEN if vram >= v)
    werte = {"ollama_modell": e["ollama_modell"], "whisper_modell": e["whisper_modell"],
             "vram_gb": round(vram), "ram_gb": round(ram), "self_refiner_standard": e["self_refiner_standard"]}
    anzeige = {"aufloesung": e["aufloesung"], "clip": e["clip"], "groesse": e["groesse"]}
    hinweis = ""
    if name == "Einstieg" and ram < 30:
        anzeige.update(aufloesung="864x480 (480p)", clip="5,2 s")
        hinweis = "Mit weniger als 32 GB Arbeitsspeicher empfiehlt Maestro 480p und kurze Clips."
    if vram < 8:
        werte["whisper_modell"] = "small"
        hinweis = (hinweis + " " if hinweis else "") + "Unter 8 GB: Whisper small und 480p als sichere Wahl."
        anzeige.update(aufloesung="864x480 (480p)", clip="5,2 s")
    return {"stufe": name, "nvidia": True, "werte": werte, "anzeige": anzeige, "getestet": e["getestet"],
            "hinweis": hinweis}


WHISPER_RANG = ["tiny", "base", "small", "medium", "large-v3-turbo", "large-v3"]
OLLAMA_RANG = ["qwen3:4b", "qwen3:8b", "qwen3:14b", "qwen3:30b", "qwen3:32b"]


def _rang(liste: list[str], wert) -> int:
    return liste.index(str(wert)) if str(wert) in liste else -1


def vergleich(cfg: dict, emp: dict) -> list[dict]:
    """Zeilen 'eingestellt ↔ empfohlen'. Eine bewusst staerkere Wahl (z. B. Whisper large-v3-turbo statt medium)
    gilt als passend und wird nicht zurueckgestuft (v1.25.0)."""
    aus = []
    for f in FELDER:
        neu = emp["werte"].get(f)
        alt = cfg.get(f)
        anders = str(alt) != str(neu)
        if anders and f in ("whisper_modell", "ollama_modell"):
            rang = WHISPER_RANG if f == "whisper_modell" else OLLAMA_RANG
            if _rang(rang, alt) > _rang(rang, neu) >= 0:
                anders = False   # schon staerker als empfohlen
        if anders and f == "self_refiner_standard" and alt is True:
            anders = False       # Self Refiner bewusst an
        aus.append({"feld": f, "aktuell": alt, "empfohlen": neu, "anders": anders})
    return aus


def installierte_modelle(ollama_url: str) -> list[str]:
    import json
    import urllib.request
    try:
        with urllib.request.urlopen(ollama_url.rstrip("/") + "/api/tags", timeout=8) as r:
            return [m.get("name", "") for m in json.loads(r.read().decode("utf-8")).get("models", [])]
    except Exception:
        return []


def ist_installiert(modell: str, namen: list[str]) -> bool:
    gesucht = modell if ":" in modell else modell + ":latest"
    return gesucht in namen


def modell_laden(ollama_url: str, modell: str, melden) -> None:
    """Ollama-Modell herunterladen (POST /api/pull, Fortschritt alle ~5 %)."""
    import json
    import urllib.request
    from mcp_client import MaestroFehler
    req = urllib.request.Request(ollama_url.rstrip("/") + "/api/pull", data=json.dumps({"model": modell, "stream": True}).encode(),
                                 headers={"Content-Type": "application/json"})
    melden(f"Lade {modell} über Ollama herunter …")
    zuletzt = -5
    try:
        with urllib.request.urlopen(req, timeout=3600) as r:
            for zeile in r:
                try:
                    d = json.loads(zeile.decode("utf-8"))
                except ValueError:
                    continue
                if d.get("error"):
                    raise MaestroFehler(f"Ollama: {d['error']}")
                ges, fertig = d.get("total") or 0, d.get("completed") or 0
                if ges:
                    pz = int(fertig * 100 / ges)
                    if pz >= zuletzt + 5:
                        zuletzt = pz
                        melden(f"{modell}: {pz} % ({fertig / 1024 ** 3:.1f} von {ges / 1024 ** 3:.1f} GB)")
                if d.get("status") == "success":
                    melden(f"{modell} ist installiert.")
                    return
    except OSError as e:
        raise MaestroFehler(f"Ollama nicht erreichbar oder Download abgebrochen: {e}") from e
    melden(f"{modell}: Download beendet.")


def bildempfehlung(hw, workflow, modelle):
    """Prüft pro Aufgabe die von Maestro gemeldeten Modelle. Keine Modellumschaltung."""
    gpu = str(hw.get("gpu") or "").strip()
    try:
        vram = float(hw.get("vram_gb") or 0)
        ram = float(hw.get("ram_gb") or 0)
    except (ValueError, TypeError):
        return {}
    if not math.isfinite(vram) or not re.search(r"\b(?:NVIDIA|GeForce|RTX|GTX|Quadro)\b", gpu, re.I):
        return {}
    stufe = next(((n, e) for n, grenze, e in STUFEN if vram >= grenze), None)
    if not stufe or workflow not in ("image.generate", "image.edit"):
        return {}
    name, profil = stufe
    rtx50 = bool(re.search(r"\bRTX\s*50[5-9]0(?:\b|ti\b|super\b)", gpu, re.I))
    feld = "bild_erzeugen" if workflow == "image.generate" else "bild_bearbeiten"
    prioritaet = list(profil[feld])
    # Kleine Alternativen für knappen Arbeitsspeicher, auch bei viel VRAM.
    wenig_ram = not math.isfinite(ram) or ram < 32
    if wenig_ram:
        prioritaet.extend([KLEIN, "flux2_klein_4b", "z_image"] if feld == "bild_erzeugen"
                          else [KLEIN, EDIT_INT4, "qwen_image_edit_20B_gguf_q4_k_m"])
    erlaubt = {}
    for m in modelle:
        mid = m.get("model_type")
        if not mid or workflow not in (m.get("workflows") or []):
            continue
        key = mid.lower()
        info = (key + " " + str(m.get("name") or "")).lower()
        if ("experimental" in info or "gated" in info or
                any(m.get(k) for k in ("experimental", "gated", "is_experimental", "is_gated"))):
            continue
        if "fp4" in info and not rtx50:
            continue
        gross = key.startswith("flux2_dev") or re.search(r"(?:20|32)\s*b", info)
        if gross and wenig_ram and not re.search(r"int4|gguf[ _-]q4",info):
            continue
        erlaubt[key] = m
    # Rückfall nur bei vorhandener, erlaubter Live-ID. Installiert vor Download.
    kandidaten = [erlaubt[k.lower()] for k in dict.fromkeys(prioritaet) if k.lower() in erlaubt]
    kandidaten.sort(key=lambda m: not m.get("is_downloaded"))
    fallback = erlaubt.get(KLEIN)
    if fallback and fallback not in kandidaten:
        kandidaten.append(fallback)
    result = dict(stufe=name, gpu=gpu, vram_gb=vram, ram_gb=ram if math.isfinite(ram) and ram > 0 else 0)
    if not kandidaten:
        return result
    erste = kandidaten[0]["model_type"]
    test_pc = (vram == 8 and ram == 32
                and bool(re.search(r"\bRTX\s*4060\s*$",gpu,re.I)))
    result.update(empfohlen=erste, getestet=test_pc and erste.lower() == KLEIN,
                  auslagerung=erste.lower() == KLEIN and vram <= 8,
                  installiert=bool(kandidaten[0].get("is_downloaded")))
    if len(kandidaten) > 1:
        result["alternative"] = kandidaten[1]["model_type"]
        result["alternative_getestet"] = test_pc and result["alternative"].lower() == KLEIN
    return result
