"""Pruefung "leerer Anfang" nach dem Rendern (seit v1.24.0).

Problem (My Wife, My Life, My Destiny, 09./10.12.2026): H3 beginnt manche Clips mit dem Ortsfoto ohne Figuren
(Clip 4: 0,9 s, Clip 9: 1,9 s) oder mit dem grauen Hintergrund des Referenzbildes, der erst nach ~1 s in den Ort
ueberblendet (Testclip 21). Erkannt wird das an den ersten 3,5 s des Clips (10 Bilder/s, 48x27 Graustufen):
- harter Schnitt: ein Bildsprung >= 25 und >= 5x so gross wie die uebliche Bewegung im Clip
- Ueberblendung: Bild 0 -> 1,5 s veraendert sich >= 1,6x so stark wie 1,5 s -> 3,0 s (und mindestens 30)
Eingestellt an den 26 Clips des Projekts und zwei Testclips: trifft Clip 4, 9 und den grauen Testclip,
keinen der uebrigen (Blitze in Clip 20 bleiben mit 22,9 unter der Schwelle).
Test Z7 (27.12.2026): Ist der Prompt bekannt, zählt der Vergleich mit den geplanten Schnitten. H3 schneidet eher zu spät als zu früh:
Hat ein Clip mehr Schnitte als geplant und liegt der erste deutlich vor dem geplanten, war die Einstellung davor nicht bestellt.
Geeicht an 27 Clips von „Skal to the Gods Nordlicht“: findet 1, 5, 9 (2 Bilder), 14, 16 und 21, keinen der übrigen.
Ohne numpy, damit es mit jeder Python-Installation des Assistenten laeuft.
"""
from __future__ import annotations

import statistics
import subprocess
from pathlib import Path

B, H, FPS, DAUER = 48, 27, 10, 5.0   # v1.26.0: 5 s (weisser Studio-Anfang dauerte bis 3,6 s)
HELL, HELL_ANTEIL = 200, 0.35
RUECKWAERTS_MAX = 0.75   # bis hierhin fällt rückwärts laufende Bewegung nicht auf; schon 14 stehende Bilder wirkten wie ein Ruckler
BILDER = 24              # Bilder pro Sekunde im Schnitt
ZEITLUPE_MAX = 2.0   # hoechstens halbe Geschwindigkeit, sonst Standbild   # Studio-Hintergrund der Figuren-Referenz: viele fast weisse Pixel
SCHNITT_MIN, SCHNITT_FAKTOR = 25.0, 5.0
BLENDE_MIN, BLENDE_FAKTOR = 30.0, 1.6


def _bilder(ffmpeg: str, datei: Path) -> list[bytes]:
    r = subprocess.run([ffmpeg, "-nostdin", "-loglevel", "error", "-t", str(DAUER), "-i", str(datei),
                        "-vf", f"fps={FPS},scale={B}:{H},format=gray", "-f", "rawvideo", "-"],
                       capture_output=True, timeout=120)
    roh, n = r.stdout, B * H
    return [roh[i:i + n] for i in range(0, len(roh) - n + 1, n)]


def _diff(a: bytes, b: bytes) -> float:
    return sum(abs(x - y) for x, y in zip(a, b)) / len(a)


def bewerten(bilder: list[bytes]) -> dict | None:
    """{'art': 'schnitt'|'blende', 'bis': Sekunden, 'wert': …} oder None (Anfang in Ordnung)."""
    if len(bilder) < 31:
        return None
    studio = _studio_anfang(bilder)
    if studio:
        return studio
    sprung = [_diff(bilder[i], bilder[i + 1]) for i in range(len(bilder) - 1)]
    ruhe = statistics.median(sprung) or 0.1
    j = max(range(len(sprung)), key=lambda i: sprung[i])
    if sprung[j] >= SCHNITT_MIN and sprung[j] >= SCHNITT_FAKTOR * ruhe and (j + 1) / FPS <= 3.0:
        return {"art": "schnitt", "bis": round((j + 1) / FPS, 1), "wert": round(sprung[j], 1)}
    frueh, spaet = _diff(bilder[0], bilder[15]), _diff(bilder[15], bilder[30])
    if frueh >= BLENDE_MIN and frueh >= BLENDE_FAKTOR * max(spaet, 1.0):
        # Ende der Blende: letzter grosser Sprung in den ersten 2 s
        grenze = 2 * ruhe
        bis = max((i + 1 for i in range(min(20, len(sprung))) if sprung[i] > grenze), default=15)
        return {"art": "blende", "bis": round(bis / FPS, 1), "wert": round(frueh, 1)}
    return None


def _hell(bild: bytes) -> float:
    return sum(1 for x in bild if x >= HELL) / len(bild)


def _studio_anfang(bilder: list[bytes]) -> dict | None:
    """v1.26.0: Clip beginnt mit dem weissen Hintergrund des Figuren-Referenzbildes (Raven doppelt, Charakterblatt)
    und schneidet oder blendet erst nach Sekunden in den Ort. Ende = erstes Bild, das dem Ort gleicht."""
    if _hell(bilder[0]) < HELL_ANTEIL:
        return None
    hell = [_hell(b) for b in bilder]
    ziel = bilder[-5:]
    for i in range(1, len(bilder) - 5):
        if hell[i] < 0.12 and min(_diff(bilder[i], z) for z in ziel) < 35:
            return {"art": "studio", "bis": round(i / FPS, 1), "wert": round(hell[0] * 100, 1)}
    return None


def schnitte(ffmpeg: str, datei: Path) -> tuple[list[float], float]:
    """(Zeiten aller Bildschnitte im Clip, Länge des Clips) mit der Szenenerkennung von ffmpeg, bildgenau."""
    import re
    r = subprocess.run([ffmpeg, "-nostdin", "-hide_banner", "-i", str(datei), "-vf", "select='gt(scene,0.2)',showinfo",
                        "-an", "-f", "null", "-"], capture_output=True, text=True, encoding="utf-8", errors="replace", timeout=180)
    aus: list[float] = []
    for z in sorted(float(z) for z in re.findall(r"pts_time:([\d.]+)", r.stderr or "")):
        if not aus or z - aus[-1] > 0.15:   # ein Schnitt kann über zwei Bilder gehen
            aus.append(round(z, 3))
    m = re.search(r"Duration: (\d+):(\d+):([\d.]+)", r.stderr or "")
    return aus, (int(m[1]) * 3600 + int(m[2]) * 60 + float(m[3])) if m else 0.0


def geplant(prompt: str) -> list[float]:
    import re
    return [int(a) * 60 + float(b) for a, b in re.findall(r"\[Shot \d+\] At (\d\d):(\d\d(?:\.\d+)?)", prompt or "")]


def ungeplant(zeiten: list[float], prompt: str) -> float | None:
    """Zeitpunkt, an dem die erste bestellte Einstellung wirklich beginnt, oder None."""
    plan = geplant(prompt)
    if not zeiten or zeiten[0] > 3.0 or len(zeiten) <= len(plan) or (plan and zeiten[0] > plan[0] - 0.5):
        return None
    return zeiten[0]


def messen(ffmpeg: str, datei: Path) -> dict:
    zeiten, laenge = schnitte(ffmpeg, datei)
    return {"v": 3, "roh": bewerten(_bilder(ffmpeg, datei)), "schnitte": zeiten, "laenge": round(laenge, 3)}


def befund(messung: dict, prompt: str = "") -> dict | None:
    """Messung und Prompt zusammen beurteilen."""
    roh, zeiten = messung.get("roh"), messung.get("schnitte") or []
    if roh and roh["art"] == "studio":
        b = dict(roh)
    elif prompt:
        t = ungeplant(zeiten, prompt)
        b = {"art": "schnitt", "bis": round(t, 2), "genau": t} if t is not None else \
            dict(roh) if roh and roh["art"] == "blende" and not any(z <= 3.0 for z in zeiten) else None
    else:
        b = dict(roh) if roh else None
    if b:
        b["schnitt_danach"] = next((z for z in zeiten if z > float(b["bis"]) + 0.5), None)
        b["laenge"] = messung.get("laenge") or 0
    return b


def text(befund: dict | None) -> str:
    if not befund:
        return ""
    if befund["art"] == "studio":
        return f"beginnt mit weißem Studio-Hintergrund (Referenzbild) bis {befund['bis']:.1f} s".replace(".", ",")
    if befund["art"] == "schnitt":
        return f"leerer Anfang: ungeplanter Schnitt bei {befund['bis']:.1f} s".replace(".", ",")
    return f"Anfang blendet erst bis ca. {befund['bis']:.1f} s in die Szene über".replace(".", ",")


def fuer_clips(ffmpeg: str, projekt: dict, clips: list[dict]) -> dict[int, dict]:
    """{Clip-Nr: Befund} fuer die Clips mit auffaelligem Anfang. Messungen je Datei im Projekt zwischengespeichert.
    Clips dürfen "prompt" mitbringen, dann zählen die geplanten Schnitte."""
    speicher = projekt.setdefault("anfang_pruefung", {})
    aus = {}
    for c in clips:
        name = Path(c["datei"]).name
        if (speicher.get(name) or {}).get("v") != 3:
            try:
                speicher[name] = messen(ffmpeg, Path(c["datei"]))
            except (OSError, subprocess.SubprocessError):
                continue
        if b := befund(speicher[name], c.get("prompt") or ""):
            aus[int(c["nr"])] = {**b, "rede": mit_rede(c.get("prompt") or "")}
    return aus


def mit_rede(prompt: str) -> bool:
    """Singt oder spricht jemand in der ersten Einstellung? Dann darf sie nicht langsamer laufen (Lippensync)."""
    import re
    import pruefung
    erste = re.split(r"\[Shot 2\]", prompt or "", maxsplit=1)[0]
    return "<d>" in erste or any(len(m.group(0).split()) > 2 for m in pruefung.GESUNGEN.finditer(erste))


def _ab(b: dict) -> float:
    """Erstes gutes Bild. Bildgenau gemessen: ein Bild nach dem Schnitt, sonst 0,1 s Reserve."""
    return min(4.5, float(b["genau"]) + 1.02 / BILDER if b.get("genau") is not None else float(b["bis"]) + 0.1)


def weg(b: dict) -> str:
    """Womit die Lücke am Anfang gefüllt wird: 'rueckwaerts', 'strecken' oder 'standbild'."""
    ab, ende = _ab(b), float(b.get("schnitt_danach") or b.get("laenge") or 0)
    platz = ende - ab
    if platz <= 0:
        return "standbild"
    if ab <= RUECKWAERTS_MAX or b.get("rede") and ab <= 1.1 and b["art"] != "studio":
        return "rueckwaerts" if platz > ab + 0.2 else "standbild"
    if b.get("rede"):
        return "standbild"
    return "strecken" if ende / platz <= ZEITLUPE_MAX else "standbild"


def filter_text(b: dict | None, marke: str = "0", einfach: bool = False) -> str:
    """ffmpeg-Filter: den kaputten Anfang mit Bewegung aus der ersten guten Einstellung füllen. Länge und Lippensync bleiben gleich.
    Kurze Lücken laufen rückwärts in die Einstellung hinein, längere strecken sie mit Zwischenbildern bis zum nächsten Schnitt.
    marke: eindeutiger Name je Clip, einfach=True: nur Standbild (falls ffmpeg die Filter nicht kennt)."""
    if not b or bleibt(b):
        return ""
    ab, art = _ab(b), "standbild" if einfach else weg(b)
    if art == "standbild":
        return f"trim=start={ab:.3f},setpts=PTS-STARTPTS,tpad=start_mode=clone:start_duration={ab:.3f},"
    k, ein = f"anf{marke}", 1 / BILDER
    if art == "rueckwaerts":
        return (f"split=2[{k}a][{k}b];[{k}a]trim=start={ab + ein:.3f}:end={2 * ab + ein:.3f},reverse,setpts=PTS-STARTPTS,fps={BILDER},"
                f"tpad=stop_mode=clone:stop=2,trim=duration={ab:.3f},setpts=PTS-STARTPTS[{k}c];"
                f"[{k}b]trim=start={ab:.3f},setpts=PTS-STARTPTS[{k}d];[{k}c][{k}d]concat=n=2:v=1:a=0,")
    ende = b.get("schnitt_danach")
    bis = float(ende or b["laenge"])
    # minterpolate liefert die letzten Bilder nicht mehr, deshalb zwei Bilder Reserve statt stehender Bilder am Ende
    strecken = (f"setpts=(PTS-STARTPTS)*{bis / (bis - ab - 2 * ein):.5f},minterpolate=fps={BILDER}:mi_mode=mci:mc_mode=aobmc:vsbmc=1:scd=none,"
                f"tpad=stop_mode=clone:stop=8,trim=duration={bis:.3f},setpts=PTS-STARTPTS")
    if not ende:
        return f"trim=start={ab:.3f},{strecken},"
    return (f"split=2[{k}a][{k}b];[{k}a]trim=start={ab:.3f}:end={bis - ein / 2:.3f},{strecken}[{k}c];"
            f"[{k}b]trim=start={bis - ein / 2:.3f},setpts=PTS-STARTPTS[{k}d];[{k}c][{k}d]concat=n=2:v=1:a=0,")


def bleibt(befund: dict) -> bool:
    """2.4.0 Test Z4: Nach einem ungeplanten Schnitt wird sofort gesungen. Ein langes Standbild mit stummem Mund waere
    schlimmer als die zusaetzliche Einstellung davor (Clip 5 in „Skal to the Gods Nordlicht“)."""
    return bool(befund.get("rede")) and befund.get("art") == "schnitt" and float(befund.get("bis") or 0) > 1.0


def art_text(befund: dict | None) -> str:
    """Wie der Anfang repariert wird (fuer die Meldung beim Schnitt)."""
    if befund and bleibt(befund):
        return "bleibt so, weil danach gesungen oder gesprochen wird und die Lippen sonst nicht mehr passen"
    return {"rueckwaerts": "die Lücke wird mit Bewegung aus derselben Einstellung gefüllt",
            "strecken": "die erste gute Einstellung läuft bis zum nächsten Schnitt etwas langsamer",
            "standbild": "das erste gute Bild wird so lange gehalten"}[weg(befund)] if befund else ""
