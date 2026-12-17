"""Aufloesungen fuer MiniMax H3 und VRAM-Ampel.

Werte stammen aus Maestro 4.1 (models/minimax_h3/minimax_h3_handler.py) und der
Maestro-Doku docs/Duration-recommendations.md (Empfehlungen pro GPU/RAM).
"""
from __future__ import annotations

import re

# (Aufloesung, Format, Stufe)
AUFLOESUNGEN = [
    ("608x352", "16:9", "min"), ("352x608", "9:16", "min"),
    ("864x480", "16:9", "480p"), ("480x864", "9:16", "480p"), ("640x640", "1:1", "480p"),
    ("640x480", "4:3", "480p"), ("480x640", "3:4", "480p"), ("1120x480", "21:9", "480p"),
    ("960x544", "16:9", "540p"), ("544x960", "9:16", "540p"), ("736x736", "1:1", "540p"),
    ("736x544", "4:3", "540p"), ("544x736", "3:4", "540p"), ("1280x544", "21:9", "540p"),
    ("1152x640", "16:9", "640p"), ("640x1152", "9:16", "640p"),
    ("1280x704", "16:9", "720p"), ("704x1280", "9:16", "720p"), ("704x704", "1:1", "720p"),
    ("928x704", "4:3", "720p"), ("704x928", "3:4", "720p"), ("1632x704", "21:9", "720p"),
    ("1344x768", "16:9", "768p"), ("768x1344", "9:16", "768p"), ("768x768", "1:1", "768p"),
    ("1024x768", "4:3", "768p"), ("768x1024", "3:4", "768p"), ("1792x768", "21:9", "768p"),
    ("1920x1088", "16:9", "1080p"), ("1088x1920", "9:16", "1080p"), ("1088x1088", "1:1", "1080p"),
    ("1440x1088", "4:3", "1080p"), ("1088x1440", "3:4", "1080p"), ("2528x1088", "21:9", "1080p"),
]

# Maestro-Tabelle: maximale Clip-Laenge (Sekunden) pro Durchgang, None = kleinere Aufloesung waehlen.
# Spalten: 480p, 540p, 720p, 1080p. Bei 8/32 gilt 720p: Fused 10.1 s, Pruned 5.2 s.
EMPFEHLUNG = [
    ((6, 32), (5.2, 5.2, None, None)),
    ((8, 16), (5.2, None, None, None)),
    ((8, 32), (10.1, 10.1, "fused10/pruned5", None)),
    ((10, 32), (14.4, 14.4, 10.1, None)),
    ((12, 32), (14.4, 14.4, 14.4, 5.2)),
    ((16, 32), (14.4, 14.4, 14.4, 6.6)),
    ((20, 32), (14.4, 14.4, 14.4, 8.0)),
    ((20, 64), (14.4, 14.4, 14.4, 10.1)),
    ((24, 32), (14.4, 14.4, 14.4, 6.6)),
    ((24, 64), (14.4, 14.4, 14.4, 10.1)),
    ((24, 128), (14.4, 14.4, 14.4, 10.1)),
]
FLAECHE = {"480p": 864 * 480, "540p": 960 * 544, "720p": 1280 * 704, "1080p": 1920 * 1088}


def _zeile(vram: float, ram: float):
    passend = [z for (v, r), z in EMPFEHLUNG if v <= vram and r <= ram]
    if passend:
        return passend[-1]
    return EMPFEHLUNG[0][1]


def _sekunden(aufl: str, modell: str, vram: float, ram: float):
    m = re.fullmatch(r"(\d+)x(\d+)", aufl or "")
    if not m:
        return None, None
    flaeche = int(m.group(1)) * int(m.group(2))
    zeile = _zeile(vram, ram)
    if flaeche <= FLAECHE["480p"]:
        wert, spalte = zeile[0], "480p"
    elif flaeche <= FLAECHE["540p"]:
        wert, spalte = zeile[1], "540p"
    elif flaeche <= FLAECHE["720p"]:
        wert, spalte = zeile[2], "720p"
    elif flaeche <= 1344 * 768:
        # 768p: eine Stufe vorsichtiger als 720p
        w = zeile[2]
        w = 10.1 if w == "fused10/pruned5" else w
        wert = None if w is None or w < 10 else (5.2 if w < 14 else 10.1)
        spalte = "768p"
    else:
        wert, spalte = zeile[3], "1080p"
    if wert == "fused10/pruned5":
        m = (modell or "").lower()
        wert = 10.1 if ("fused" in m or "turbo" in m or "fast" in m) else 5.2
    return wert, spalte


def ampel(aufl: str, modell: str, vram: float, ram: float) -> tuple[str, str]:
    """Ampel fuer Grafikspeicher bei gewaehlter Aufloesung."""
    if not aufl:
        return "gelb", "Maestro waehlt automatisch (meist 1280x704); fuer 8 GB eher 960x544 waehlen"
    sek, spalte = _sekunden(aufl, modell, vram, ram)
    if spalte is None:
        return "gelb", "Aufloesung unbekannt"
    if sek is None:
        return "rot", f"{spalte}: fuer {vram:g} GB VRAM / {ram:g} GB RAM nicht empfohlen, kleinere Aufloesung waehlen"
    knapp = vram <= 8 and spalte in ("720p", "768p", "1080p")
    zwischen = spalte == "720p" and int(aufl.split("x")[0]) * int(aufl.split("x")[1]) < FLAECHE["720p"]
    if sek < 10 or knapp:
        text = f"knapp: Clips bis ca. {sek:g} s, Maestro lagert in den RAM aus (langsamer)"
        if zwischen or knapp:
            text += "; Speicher-Warnung moeglich"
        return "gelb", text
    return "gruen", f"passt: Clips bis ca. {sek:g} s pro Durchgang"


def liste(format_: str, modell: str, vram: float, ram: float) -> list[dict]:
    aus = []
    for aufl, fmt, stufe in AUFLOESUNGEN:
        if format_ and fmt != format_:
            continue
        farbe, text = ampel(aufl, modell, vram, ram)
        aus.append({"wert": aufl, "stufe": stufe, "ampel": farbe, "text": text})
    return aus


def test_aufloesung(format_: str) -> str:
    """Kleinste H3-Aufloesung im gleichen Seitenverhaeltnis (fuer Probeclips)."""
    passend = [a for a, f, _ in AUFLOESUNGEN if f == (format_ or "16:9")]
    if not passend:
        return "608x352"
    return min(passend, key=lambda a: int(a.split("x")[0]) * int(a.split("x")[1]))
