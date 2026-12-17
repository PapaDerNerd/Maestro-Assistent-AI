"""Hardware-Empfehlung (seit v1.25.0): passende Modelle und Einstellungen je Grafikkarte und Arbeitsspeicher.

Ollama und Maestro laufen nie gleichzeitig (der Assistent entlaedt Ollama vor dem Rendern) – das Planungsmodell
darf den Grafikspeicher also allein nutzen.
Quellen: Ollama-Bibliothek (qwen3:8b 5,2 GB, 14b 9,3 GB, 30b 19 GB, 32b 20 GB; Stand Dezember 2026) und Maestros
docs/Duration-recommendations.md (Clip-Laengen je VRAM/RAM, dort meist „Estimated“). Getestet ist nur die Stufe
„Einstieg“ (RTX 4060 8 GB, 32 GB RAM); alle anderen Werte sind Startwerte.
"""
from __future__ import annotations

STUFEN = [
    # (Name, min VRAM, Empfehlung)
    ("Sehr stark", 22, {"ollama_modell": "qwen3:30b", "whisper_modell": "large-v3", "aufloesung": "1280x704 (720p)",
                        "clip": "14,4 s (1080p bis 10,1 s bei 64 GB RAM)", "self_refiner_standard": True,
                        "groesse": "19 GB", "getestet": False}),
    ("Stark", 14, {"ollama_modell": "qwen3:14b", "whisper_modell": "large-v3", "aufloesung": "1280x704 (720p)",
                   "clip": "14,4 s", "self_refiner_standard": True, "groesse": "9,3 GB", "getestet": False}),
    ("Mittel", 10, {"ollama_modell": "qwen3:14b", "whisper_modell": "large-v3", "aufloesung": "1280x704 (720p)",
                    "clip": "10,1–14,4 s", "self_refiner_standard": False, "groesse": "9,3 GB", "getestet": False}),
    ("Einstieg", 6, {"ollama_modell": "qwen3:8b", "whisper_modell": "medium", "aufloesung": "960x544 (540p)",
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
