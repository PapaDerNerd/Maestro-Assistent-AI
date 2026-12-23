"""Gelernte Zeiten fuer Nachdreh und Hochskalieren (seit v1.17.0).

Bisher schaetzte der Assistent nur die Renderzeit der Clips. Hochskalieren und Nachdreh waren grobe Zahlen
im Text ("ca. 30 Minuten", "1–1,5 Stunden") – am 05.12.2026 dauerte FlashVSR fuer 4:11 Min Video aber 312 Minuten.
Jetzt wird jede echte Dauer pro Sekunde Video gemerkt; die Schaetzung zeigt eine Spanne aus den letzten Laeufen.
Solange noch nichts gemessen ist, gilt ein Erfahrungswert (RTX 4060 8 GB, gemessen am 05.12.2026).
"""
from __future__ import annotations

import datenordner
import json
import math
from datetime import datetime
from pathlib import Path

DATEI = datenordner.ORDNER / "daten" / "zeiten.json"

# Sekunden Rechenzeit pro Sekunde Video (Erfahrungswerte RTX 4060 8 GB, H3 Fused 4-Step 960x544)
STANDARD = {
    "flashvsr2": 74.6,      # 251 s Video -> 312 Min (19 Abschnitte a ~16,4 Min)
    "relayvsr2": 74.6,      # nicht gemessen, wie FlashVSR angenommen
    "kandinsky_video_2x": 74.6,
    "nachdreh": 43.3,       # polish_take, 10-s-Clip -> 7 Min 13 s (ohne Self Refiner)
}
GEMESSEN = {"flashvsr2", "nachdreh"}   # Erfahrungswerte, die wirklich gemessen sind
FRAMES_PRO_ABSCHNITT = 319              # FlashVSR rechnet in Abschnitten zu 319 Bildern (+11 Ueberlappung)
FPS = 24
ART_DE = {"flashvsr2": "FlashVSR 2×", "relayvsr2": "RelayVSR 2×", "kandinsky_video_2x": "Kandinsky 2×",
          "nachdreh": "Nachdreh"}


def _laden() -> dict:
    try:
        d = json.loads(DATEI.read_text(encoding="utf-8"))
        return d if isinstance(d, dict) else {}
    except (OSError, ValueError):
        return {}


def merken(art: str, video_sek: float, sek: float, **extra) -> None:
    """Eine echte Dauer merken (die letzten 20 je Art)."""
    if video_sek <= 0 or sek <= 0:
        return
    d = _laden()
    liste = d.setdefault(art, [])
    liste.append({"datum": datetime.now().isoformat(timespec="seconds"), "video_sek": round(video_sek, 2),
                  "sek": round(sek, 1), "faktor": round(sek / video_sek, 2), **extra})
    d[art] = liste[-20:]
    import planer
    planer._json_speichern(DATEI, d, indent=1)   # v1.31.0: sicher speichern


def faktoren(art: str) -> list[float]:
    return [float(x["faktor"]) for x in (_laden().get(art) or [])[-10:] if x.get("faktor")]


def schaetzen(art: str, video_sek: float) -> dict:
    """{'sek', 'von', 'bis', 'basis', 'quelle'} – Spanne aus den letzten Messungen, sonst Erfahrungswert +-25 %."""
    werte = sorted(faktoren(art))
    if werte:
        mitte = werte[len(werte) // 2]
        von, bis = werte[0], werte[-1]
        if bis - von < mitte * 0.2:        # zu wenig Streuung -> mindestens +-10 % zeigen
            von, bis = mitte * 0.9, mitte * 1.1
        return {"sek": mitte * video_sek, "von": von * video_sek, "bis": bis * video_sek,
                "basis": len(werte), "quelle": "gelernt"}
    f = STANDARD.get(art)
    if not f:
        return {"sek": 0, "von": 0, "bis": 0, "basis": 0, "quelle": "unbekannt"}
    return {"sek": f * video_sek, "von": f * 0.75 * video_sek, "bis": f * 1.25 * video_sek, "basis": 0,
            "quelle": "erfahrung" if art in GEMESSEN else "annahme"}


def dauer_text(sek: float) -> str:
    m = int(round(sek / 60))
    if m < 60:
        return f"{max(m, 1)} Min"
    return f"{m // 60} Std {m % 60:02d} Min"


def text(art: str, video_sek: float) -> str:
    """'ca. 4 Std 50 Min – 5 Std 30 Min (aus 3 eigenen Läufen)'."""
    s = schaetzen(art, video_sek)
    if not s["sek"]:
        return "unbekannt"
    spanne = dauer_text(s["von"]) + " – " + dauer_text(s["bis"])
    herkunft = {"gelernt": f"aus {s['basis']} eigenen Läufen",
                "erfahrung": "Erfahrungswert RTX 4060, wird bei dir dazugelernt",
                "annahme": "grobe Annahme, noch nie gemessen"}[s["quelle"]]
    return f"ca. {spanne} ({herkunft})"


def abschnitte(video_sek: float, fps: float = FPS) -> int:
    """Anzahl der FlashVSR-Abschnitte (Maestro zeigt sie nur in seiner Konsole: 'Chunk x/N')."""
    return max(1, math.ceil(video_sek * fps / FRAMES_PRO_ABSCHNITT))


def zeitlimit(art: str, video_sek: float, minimum: float = 6 * 3600) -> float:
    """Abbruchgrenze: doppelte obere Schaetzung, mindestens 6 Std (bis v1.16 fest 6 Std – zu knapp ab ~4:45 Min Video)."""
    return max(minimum, 2 * schaetzen(art, video_sek)["bis"])


# ---------------------------------------------------------------- Self-Refiner-Aufschlag (seit v1.19.3)
REFINER_STANDARD = 1.55     # Erfahrungswert, solange kein Benchmark gelaufen ist


def refiner_faktor() -> tuple[float, bool]:
    """Faktor fuer 'mit Self Refiner' aus den eigenen Benchmarks (Median B/A der letzten 5), sonst 1,55.
    Liefert (faktor, gemessen)."""
    try:
        alle = json.loads((DATEI.parent / "benchmark.json").read_text(encoding="utf-8"))
    except (OSError, ValueError):
        alle = []
    werte = []
    for e in (alle if isinstance(alle, list) else [])[-5:]:
        s = (e or {}).get("sek") or {}
        if s.get("a") and s.get("b") and s["a"] > 0:
            werte.append(s["b"] / s["a"])
    if not werte:
        return REFINER_STANDARD, False
    werte.sort()
    return round(min(2.5, max(1.1, werte[len(werte) // 2])), 2), True


def refiner_text() -> str:
    f, gemessen = refiner_faktor()
    return f"ca. {round((f - 1) * 100)} % mehr Renderzeit" + (" (gemessen im Benchmark)" if gemessen else "")
