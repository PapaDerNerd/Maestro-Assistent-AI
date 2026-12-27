"""Suno-Text zerlegen und Liedzeilen zeitlich zuordnen.

zerlegen():   Style-Prompt, Abschnitte ([Verse], [Chorus] ...) und Zeilen aus dem eingefuegten Suno-Text
zuordnen():   gleicht die bekannten Zeilen mit Whisper-Woertern (mit Zeitmarken) ab
fuer_fenster(): welche Zeilen/Abschnitte in einem Shot (Zeitfenster) laufen
"""
from __future__ import annotations

import difflib
import re
import unicodedata

STYLE_PRAEFIXE = re.compile(r"^\s*(style of music|styles?|stil|genre|tags|musikstil)\s*[:=]\s*(.+)$", re.I)
IGNORIEREN = re.compile(r"^\s*(exclude(d)? styles?|negative|title|titel|lyrics|songtext|liedtext)\s*[:=]", re.I)
TAG = re.compile(r"^\s*\[([^\]]+)\]\s*$")
UNSICHTBAR = re.compile("[\u00ad\u200b-\u200f\u202a-\u202e\u2060\ufeff]")   # Suno setzt sie beim Kopieren vor „[Verse 1]“
MUSIK_ENDE = re.compile(r"\b(?:drop|hits?|solo|riff|kicks?|rolls?|fills?|breakdown|build-?up|fade(?:s|\s+out)?|instrumental|outro|intro)\s*$", re.I)
TAG_IN_ZEILE = re.compile(r"\[[^\]]*\]")

# Abschnittsnamen vereinheitlichen
ABSCHNITTE = [
    (r"pre[- ]?chorus|pre[- ]?refrain", "Pre-Chorus"),
    (r"chorus|refrain|hook", "Chorus"),
    (r"verse|strophe", "Verse"),
    (r"bridge", "Bridge"),
    (r"intro", "Intro"),
    (r"outro|end", "Outro"),
    (r"break|drop|instrumental|solo|interlude", "Instrumental"),
]


def abschnitt_typ(tag: str) -> str:
    t = tag.lower()
    for muster, name in ABSCHNITTE:
        if re.search(muster, t):
            return name
    return tag.strip().title()


def ist_abschnitt(tag: str) -> bool:
    t = tag.lower()
    return any(re.search(muster, t) for muster, _ in ABSCHNITTE)


def beschreibt_nur(tag: str, davor: dict) -> bool:
    """„[Chorus]“ und direkt darunter „[Explosive 138 BPM festival drop with ...]“: Das zweite beschreibt nur die Musik.
    Bis 24.12.2026 wurde daraus ein eigenes „Instrumental“, obwohl dort der Refrain gesungen wird (Dam Dam Dudi)."""
    if not davor["tag"] or davor["zeilen"] or len(tag.split()) < 5:
        return False
    # „[Final Chorus with ...]“ bleibt ein Abschnitt, „[Beat drops out, ...]“ nicht
    return not re.search(r"\b(?:chorus|refrain|hook|verse|strophe|bridge|intro|outro)\b", " ".join(tag.split()[:3]), re.I)


def ist_anweisung(zeile: str) -> bool:
    """Ganze Zeile in Klammern mit Beschreibung (Instrumente, BPM ...) statt kurzer Backing-Vocals wie (oh oh)."""
    z = zeile.strip()
    if not (z.startswith("(") and z.endswith(")")):
        return False
    inhalt = z[1:-1]
    if len(inhalt.split()) >= 3 and MUSIK_ENDE.search(inhalt) and not re.search(r"\b(?:the|a|my|your|you|we|i|me|to|it)\b", inhalt, re.I):
        return True   # „(Full power party drop)“, aber nicht „(feel the drop)“
    return (len(inhalt.split()) > 4 or "," in inhalt or re.search(r"\d", inhalt) is not None
            or re.match(r"\s*(?:fast |loud |soft |final |electronic )?(?:drums?|snare|synth|guitars?|fiddle|violin|piano|instrumental|bass|beat) \w+", inhalt, re.I) is not None)


def zerlegen(text: str, style_feld: str = "") -> dict:
    style = [style_feld.strip()] if style_feld and style_feld.strip() else []
    abschnitte: list[dict] = []
    aktuell = {"tag": "", "typ": "", "zeilen": []}
    for roh in UNSICHTBAR.sub("", text or "").splitlines():
        zeile = roh.strip()
        if not zeile:
            continue
        m = STYLE_PRAEFIXE.match(zeile)
        if m:
            if not style_feld:
                style.append(m.group(2).strip())
            continue
        if IGNORIEREN.match(zeile):
            continue
        m = TAG.match(zeile)
        if m:
            tag = m.group(1).strip()
            if not ist_abschnitt(tag) or beschreibt_nur(tag, aktuell):
                # Gesangs-/Stil-Hinweis wie [Deep Roaring Vocals]: kein neuer Abschnitt
                aktuell.setdefault("hinweise", []).append(tag)
                continue
            if aktuell["zeilen"] or aktuell["tag"]:
                abschnitte.append(aktuell)
            aktuell = {"tag": tag, "typ": abschnitt_typ(tag), "zeilen": []}
            continue
        sauber = TAG_IN_ZEILE.sub("", zeile).strip()
        if ist_anweisung(sauber):
            # z. B. "(140 BPM heavy sidechain trance kick, roaring guitar ...)": Musik-Anweisung, nicht gesungen
            aktuell.setdefault("hinweise", []).append(sauber.strip("() "))
            continue
        if sauber:
            aktuell["zeilen"].append(sauber)
    if aktuell["zeilen"] or aktuell["tag"]:
        abschnitte.append(aktuell)
    # gleiche Abschnittstypen durchnummerieren (Chorus 1, Chorus 2 ...)
    zaehler: dict[str, int] = {}
    for a in abschnitte:
        if a["typ"]:
            zaehler[a["typ"]] = zaehler.get(a["typ"], 0) + 1
            a["name"] = f"{a['typ']} {zaehler[a['typ']]}"
        else:
            a["name"] = "Text"
    zeilen = [{"text": z, "abschnitt": a["name"], "typ": a["typ"] or "Text"}
              for a in abschnitte for z in a["zeilen"]]
    return {"style": "; ".join(style), "abschnitte": abschnitte, "zeilen": zeilen}


def _norm(wort: str) -> str:
    w = unicodedata.normalize("NFKD", wort.lower())
    w = "".join(c for c in w if not unicodedata.combining(c))
    return re.sub(r"[^a-z0-9]", "", w)


def _aehnlich(a: str, b: str) -> float:
    if a == b:
        return 1.0
    if not a or not b or a[0] != b[0] or abs(len(a) - len(b)) > 3:
        return 0.0
    return difflib.SequenceMatcher(None, a, b).ratio()


def _abgleich(lied: list[str], erkannt: list[str]) -> list[tuple[int, int]]:
    """Unscharfer Wortabgleich in richtiger Reihenfolge (verzeiht Hoerfehler wie 'unstopable')."""
    n, m = len(lied), len(erkannt)
    if not n or not m or n * m > 2_000_000:
        sm = difflib.SequenceMatcher(None, lied, erkannt, autojunk=False)
        return [(b.a + k, b.b + k) for b in sm.get_matching_blocks() for k in range(b.size)]
    cache: dict = {}
    punkte = [[0.0] * (m + 1) for _ in range(n + 1)]
    for i in range(1, n + 1):
        zeile, oben = punkte[i], punkte[i - 1]
        a = lied[i - 1]
        for j in range(1, m + 1):
            schluessel = (a, erkannt[j - 1])
            sim = cache.get(schluessel)
            if sim is None:
                sim = cache[schluessel] = _aehnlich(*schluessel)
            beste = oben[j] if oben[j] > zeile[j - 1] else zeile[j - 1]
            if sim >= 0.75 and oben[j - 1] + sim > beste:
                beste = oben[j - 1] + sim
            zeile[j] = beste
    paare, i, j = [], n, m
    while i > 0 and j > 0:
        if punkte[i][j] == punkte[i - 1][j]:
            i -= 1
        elif punkte[i][j] == punkte[i][j - 1]:
            j -= 1
        else:
            paare.append((i - 1, j - 1))
            i -= 1
            j -= 1
    return paare[::-1]


ZEILE_PAUSE = 6.0   # s; so lange kann eine Pause innerhalb einer gesungenen Zeile höchstens dauern


def _zusammenhang(t: list[float] | None) -> list[float] | None:
    """Test Z: ein falsch gehörtes „the“ im Intro (1,3 s) zog die erste Zeile auf 44 s Länge, und vier stumme Clips bekamen Lippensync
    (Skal, 27.12.2026). Nur die größte Wortgruppe ohne lange Pause zählt, bei Gleichstand die spätere."""
    if not t:
        return t
    paare = sorted(zip(t[::2], t[1::2]))
    gruppen = [[paare[0]]]
    for p in paare[1:]:
        if p[0] - gruppen[-1][-1][1] > ZEILE_PAUSE:
            gruppen.append([])
        gruppen[-1].append(p)
    return [x for p in max(reversed(gruppen), key=len) for x in p]


def zuordnen(zeilen: list[dict], woerter: list[dict], dauer: float | None = None) -> dict:
    """zeilen: [{text,...}], woerter: [{wort,start,ende}] von Whisper.
    Gibt Zeilen mit start/ende (Sekunden) zurueck. sicher = von Whisper gehoert,
    geschaetzt = aus Nachbarzeilen errechnet."""
    lied = []  # (zeilen_index, normwort)
    for i, z in enumerate(zeilen):
        for w in z["text"].split():
            n = _norm(w)
            if n:
                lied.append((i, n))
    erkannt = [(_norm(w["wort"]), w["start"], w["ende"]) for w in woerter]
    erkannt = [e for e in erkannt if e[0]]
    zeiten: dict[int, list[float]] = {}
    for a, b in _abgleich([n for _, n in lied], [n for n, _, _ in erkannt]):
        zi = lied[a][0]
        _, s, e = erkannt[b]
        zeiten.setdefault(zi, []).extend([s, e])
    ergebnis = []
    for i, z in enumerate(zeilen):
        anzahl = len([w for w in z["text"].split() if _norm(w)])
        t = _zusammenhang(zeiten.get(i))
        # einzelne Zufallstreffer (z. B. "the") nicht als Zeile werten: mind. 2 Woerter oder ganze Zeile
        sicher = bool(t) and (len(t) // 2 >= min(2, anzahl))
        ergebnis.append({**z, "start": min(t) if sicher else None, "ende": max(t) if sicher else None,
                         "sicher": sicher, "geschaetzt": False})
    # Reihenfolge erzwingen: Ausreisser (Zeit kleiner als Vorgaenger) verwerfen
    letzte = -1.0
    for z in ergebnis:
        if z["start"] is not None:
            if z["start"] < letzte - 0.5:
                z.update(start=None, ende=None, sicher=False)
            else:
                letzte = z["ende"]
    _luecken_fuellen(ergebnis)
    _raender_schaetzen(ergebnis, dauer)
    gefunden = sum(1 for z in ergebnis if z["sicher"])
    geschaetzt = sum(1 for z in ergebnis if z["geschaetzt"])
    return {"zeilen": ergebnis, "gefunden": gefunden, "geschaetzt": geschaetzt, "gesamt": len(ergebnis)}


def _raender_schaetzen(zeilen: list[dict], dauer: float | None) -> None:
    """Zeilen vor der ersten bzw. nach der letzten erkannten Zeile im gleichen Tempo davor/dahinter legen."""
    sicher = [z for z in zeilen if z["sicher"]]
    if not sicher:
        return
    laengen = sorted(max(0.8, z["ende"] - z["start"]) for z in sicher)
    tempo = min(8.0, max(1.5, laengen[len(laengen) // 2] * 1.25))  # inkl. kurzer Pause
    erste = next(i for i, z in enumerate(zeilen) if z["start"] is not None)
    if erste > 0:
        anfang = zeilen[erste]["start"]
        schritt = min(tempo, anfang / erste) if anfang > 0 else 0
        if schritt >= 0.8:
            for k in range(erste):
                s = anfang - (erste - k) * schritt
                zeilen[k].update(start=round(s, 2), ende=round(s + schritt, 2), geschaetzt=True)
    letzte = max(i for i, z in enumerate(zeilen) if z["start"] is not None)
    rest = len(zeilen) - 1 - letzte
    if rest > 0:
        ende = zeilen[letzte]["ende"]
        platz = (dauer - ende) if dauer else rest * tempo
        schritt = min(tempo, platz / rest) if platz > 0 else 0
        if schritt >= 0.8:
            for k in range(1, rest + 1):
                s = ende + (k - 1) * schritt
                zeilen[letzte + k].update(start=round(s, 2), ende=round(s + schritt, 2), geschaetzt=True)


def _luecken_fuellen(zeilen: list[dict]) -> None:
    """Nicht erkannte Zeilen zwischen erkannten gleichmaessig verteilen."""
    n = len(zeilen)
    i = 0
    while i < n:
        if zeilen[i]["start"] is not None:
            i += 1
            continue
        j = i
        while j < n and zeilen[j]["start"] is None:
            j += 1
        vorher = zeilen[i - 1]["ende"] if i > 0 else None
        nachher = zeilen[j]["start"] if j < n else None
        # nur plausible Luecken fuellen: ca. 1 bis 10 s pro Zeile, sonst lieber "unbekannt"
        if vorher is not None and nachher is not None and 1.0 <= (nachher - vorher) / (j - i) <= 10.0:
            schritt = (nachher - vorher) / (j - i)
            for k in range(i, j):
                zeilen[k]["start"] = round(vorher + (k - i) * schritt, 2)
                zeilen[k]["ende"] = round(vorher + (k - i + 1) * schritt, 2)
                zeilen[k]["geschaetzt"] = True
        elif vorher is not None and nachher is not None:
            # Lange Lücke: Das Solo liegt meist zwischen Bridge und letztem Refrain. Ganze Abschnitte daher ans Ende der Lücke legen.
            a = j - 1
            while a > i and zeilen[a - 1].get("abschnitt") == zeilen[j - 1].get("abschnitt"):
                a -= 1
            sicher = sorted(max(0.8, z["ende"] - z["start"]) for z in zeilen if z["sicher"])
            tempo = min(6.0, max(1.5, sicher[len(sicher) // 2] * 1.25)) if sicher else 4.0
            if (zeilen[j - 1].get("abschnitt") not in (None, zeilen[i - 1].get("abschnitt"), zeilen[j].get("abschnitt"))
                    and (j - a) * tempo <= nachher - vorher):
                for k in range(a, j):
                    s = nachher - (j - k) * tempo
                    zeilen[k].update(start=round(s, 2), ende=round(s + tempo, 2), geschaetzt=True)
        i = j


def fuer_fenster(ausrichtung: list[dict] | None, start: float, ende: float) -> dict:
    """Zeilen und Abschnitte, die zwischen start und ende (Sekunden) laufen."""
    if not ausrichtung:
        return {"zeilen": [], "abschnitte": [], "geschaetzt": False}
    treffer = [z for z in ausrichtung
               if z.get("start") is not None and z["start"] < ende and (z.get("ende") or z["start"]) > start]
    abschnitte = []
    for z in treffer:
        if z["abschnitt"] not in abschnitte:
            abschnitte.append(z["abschnitt"])
    if not abschnitte:
        # instrumentale Stelle: letzten Abschnitt davor nehmen
        davor = [z for z in ausrichtung if z.get("start") is not None and z["start"] < start]
        if davor:
            abschnitte = [davor[-1]["abschnitt"] + " (instrumental)"]
    return {"zeilen": [z["text"] for z in treffer], "abschnitte": abschnitte,
            "geschaetzt": any(z.get("geschaetzt") for z in treffer)}
