"""Schutzfunktionen vor dem Planen (seit 0.9.4).

1. Maestro-Check: Laeuft in Maestro noch ein Auftrag? Haelt Maestro sein Videomodell
   im Grafikspeicher? (Maestro laesst H3 nach einem Render absichtlich geladen.)
2. Ollama-Check: Laeuft das Sprachmodell wirklich auf der Grafikkarte oder nur auf
   dem Prozessor? (GET /api/ps: size_vram im Verhaeltnis zu size)
"""
from __future__ import annotations

import json
import re
import threading
import time
import urllib.request

from mcp_client import MaestroFehler


class SchutzFehler(MaestroFehler):
    pass


class SpeicherFehler(SchutzFehler):
    pass


AKTIV = {"queued", "running", "held", "rendering", "preparing", "planning"}
_OPS: dict[str, str] = {}


def _op_id(mcp, basis: str) -> str:
    """Operation-ID suchen (Maestro haengt bei Namensgleichheit einen Hash an)."""
    if basis in _OPS:
        return _OPS[basis]
    try:
        liste = json.dumps(mcp.aufruf("list_operations", {}, timeout=30), ensure_ascii=False)
        treffer = re.findall(re.escape(basis) + r"(?:\.[0-9a-f]+)?(?=\")", liste)
        _OPS[basis] = treffer[0] if treffer else basis
    except Exception:
        _OPS[basis] = basis
    return _OPS[basis]


def _operation(mcp, basis: str):
    antwort = mcp.aufruf("execute_operation", {"operation_id": _op_id(mcp, basis)}, timeout=30)
    return antwort.get("result", antwort) if isinstance(antwort, dict) else antwort


def maestro_lage(mcp) -> dict:
    """{'auftraege': [Text...], 'belegt': bool, 'modell': Name|None, 'vram_gb', 'vram_gesamt_gb'}"""
    lage = {"auftraege": [], "belegt": False, "modell": None, "vram_gb": 0.0, "vram_gesamt_gb": 0.0}
    try:
        st = mcp.aufruf("get_status", timeout=15) or {}
        gpu = st.get("gpu") or {}
        lage["vram_gb"] = float(gpu.get("vram_used_gb") or 0)
        lage["vram_gesamt_gb"] = float(gpu.get("vram_total_gb") or 0)
        m = st.get("model") or {}
        if m.get("loaded"):
            lage["modell"] = m.get("name") or m.get("model_type") or "Videomodell"
    except Exception:
        pass
    # Director-Laeufe (der Assistent sieht nur seine eigenen; in Maestro selbst gestartete evtl. nicht)
    try:
        daten = _operation(mcp, "api.get_director_pipelines")
        for p in (daten or {}).get("pipelines") or []:
            if str(p.get("status", "")).lower() in AKTIV:
                text = (p.get("scene_description") or "").strip()[:60]
                lage["auftraege"].append(f"Director-Lauf {str(p.get('id', ''))[:8]}" + (f" ({text})" if text else ""))
    except Exception:
        pass
    try:
        daten = _operation(mcp, "api.get_jobs")
        if isinstance(daten, dict) and daten.get("busy"):
            lage["belegt"] = True  # gilt fuer ALLE Auftraege, auch in Maestro selbst gestartete
        jobs = daten.get("jobs") if isinstance(daten, dict) else daten
        for j in jobs or []:
            if isinstance(j, dict) and str(j.get("status", "")).lower() in {"queued", "running"}:
                lage["auftraege"].append(f"Auftrag {str(j.get('job_id', ''))[:8]} ({j.get('kind', 'generation')})")
    except Exception:
        pass
    return lage


def ollama_lage(url: str, modell: str) -> dict | None:
    """{'gpu_anteil': 0..1, 'groesse_gb': float} fuer das geladene Modell, sonst None."""
    try:
        with urllib.request.urlopen(url.rstrip("/") + "/api/ps", timeout=5) as r:
            daten = json.loads(r.read().decode("utf-8"))
    except Exception:
        return None
    for m in daten.get("models") or []:
        name = m.get("name") or m.get("model") or ""
        if name == modell or name.split(":")[0] == modell.split(":")[0]:
            groesse = float(m.get("size") or 0)
            vram = float(m.get("size_vram") or 0)
            if groesse <= 0:
                return None
            return {"gpu_anteil": min(1.0, vram / groesse), "groesse_gb": groesse / 1024 ** 3}
    return None


class Lebenszeichen:
    """Meldet waehrend langer Ollama-Antworten jede Minute, dass noch gearbeitet wird."""

    def __init__(self, melden, text: str, alle_sek: int = 60):
        self.melden, self.text, self.alle = melden, text, alle_sek
        self._stop = threading.Event()
        self._t = threading.Thread(target=self._lauf, daemon=True)

    def _lauf(self):
        minuten = 0
        while not self._stop.wait(self.alle):
            minuten += self.alle // 60
            self.melden(f"… {self.text} läuft seit {minuten} Min. (Ollama antwortet noch)")

    def __enter__(self):
        self._t.start()
        return self

    def __exit__(self, *a):
        self._stop.set()


def maestro_pruefen(mcp, melden, modell_warnen: bool = True) -> None:
    """Vor dem Planen: bricht ab, wenn Maestro rendert; warnt, wenn das Videomodell den VRAM belegt."""
    lage = maestro_lage(mcp)
    if lage["auftraege"] or lage["belegt"]:
        liste = ", ".join(lage["auftraege"]) or "ein Auftrag, der in Maestro selbst gestartet wurde"
        raise SchutzFehler(
            f"Maestro arbeitet gerade ({liste}). Solange Maestro rendert, ist die Grafikkarte belegt und "
            "Ollama müsste auf dem Prozessor rechnen (sehr langsam). Bitte warten, bis Maestro fertig ist, "
            "oder den Auftrag in Maestro abbrechen. Danach erneut „Plan erstellen lassen“.")
    if modell_warnen and lage["modell"] and lage["vram_gb"] >= 3:
        melden(f"Achtung: Maestro hält noch „{lage['modell']}“ im Grafikspeicher "
               f"({lage['vram_gb']:.1f} von {lage['vram_gesamt_gb']:.0f} GB belegt). Ollama hat dann "
               "zu wenig Platz. Tipp: in Maestro links unten im Bereich „System“ auf „Unload“ klicken, dann geht das Planen viel schneller.")


def speicher_frei(mcp, versuche: int = 3, pause: float = 2.0) -> None:
    """Vor einem Nachdreh: Belegt ein fremdes Programm (Spiel) den Grafikspeicher? Dann gar nicht erst starten,
    denn Maestro zaehlt auch gescheiterte Nachdrehs zum Budget. Nur aussagekraeftig, wenn Maestros Modell nicht geladen ist."""
    for i in range(versuche):
        try:
            st = mcp.aufruf("get_status", timeout=15) or {}
            gpu, modell = st.get("gpu") or {}, st.get("model") or {}
            belegt, gesamt = float(gpu.get("vram_used_gb") or 0), float(gpu.get("vram_total_gb") or 0)
        except Exception:
            return
        if modell.get("loaded") or gesamt <= 0 or gesamt - belegt >= min(5.0, 0.6 * gesamt):
            return
        if i < versuche - 1:
            time.sleep(pause)   # Ollama gibt den Speicher erst nach einem Moment frei
    raise SpeicherFehler(
        f"Ein anderes Programm belegt den Grafikspeicher ({belegt:.1f} von {gesamt:.0f} GB). "
        "Bitte Spiele und andere große Programme schließen und dann noch einmal starten. "
        "Es wurde nichts gerendert und kein Nachdreh verbraucht.")


def ollama_pruefen(ollama, melden) -> None:
    """Laedt das Sprachmodell vor und prueft, wie viel davon auf der Grafikkarte liegt."""
    try:
        ollama.vorladen()
    except Exception:
        return
    lage = ollama_lage(ollama.url, ollama.modell)
    if not lage:
        return
    gpu = round(lage["gpu_anteil"] * 100)
    if gpu >= 95:
        melden(f"Ollama läuft auf der Grafikkarte ({gpu} % im VRAM). 👍")
    elif gpu == 0:
        melden("⚠️ Ollama läuft zu 100 % auf dem Prozessor! Jeder Schritt kann mehrere Minuten dauern. "
               "Ursache ist meist ein Programm, das den Grafikspeicher belegt (Maestro-Modell, Spiel, Browser mit Video). "
               "In Maestro das Modell entladen und Ollama neu starten hilft.")
    else:
        melden(f"⚠️ Ollama läuft nur zu {gpu} % auf der Grafikkarte, der Rest auf dem Prozessor – "
               "das Planen wird deutlich langsamer. Grafikspeicher freimachen (z. B. Maestro-Modell entladen) hilft.")
