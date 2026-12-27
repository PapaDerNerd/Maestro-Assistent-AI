"""Pruefung "leerer Anfang" nach dem Rendern (seit v1.24.0).

Problem (My Wife, My Life, My Destiny, 09./10.12.2026): H3 beginnt manche Clips mit dem Ortsfoto ohne Figuren
(Clip 4: 0,9 s, Clip 9: 1,9 s) oder mit dem grauen Hintergrund des Referenzbildes, der erst nach ~1 s in den Ort
ueberblendet (Testclip 21). Erkannt wird das an den ersten 3,5 s des Clips (10 Bilder/s, 48x27 Graustufen):
- harter Schnitt: ein Bildsprung >= 25 und >= 5x so gross wie die uebliche Bewegung im Clip
- Ueberblendung: Bild 0 -> 1,5 s veraendert sich >= 1,6x so stark wie 1,5 s -> 3,0 s (und mindestens 30)
Eingestellt an den 26 Clips des Projekts und zwei Testclips: trifft Clip 4, 9 und den grauen Testclip,
keinen der uebrigen (Blitze in Clip 20 bleiben mit 22,9 unter der Schwelle).
Ohne numpy, damit es mit jeder Python-Installation des Assistenten laeuft.
"""
from __future__ import annotations

import statistics
import subprocess
from pathlib import Path

B, H, FPS, DAUER = 48, 27, 10, 5.0   # v1.26.0: 5 s (weisser Studio-Anfang dauerte bis 3,6 s)
HELL, HELL_ANTEIL = 200, 0.35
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


def naechster_schnitt(ffmpeg: str, datei: Path, ab: float) -> float | None:
    """Zeit des ersten Bildschnitts nach 'ab' (+0,5 s) im ganzen Clip (ffmpeg-Szenenerkennung)."""
    import re
    r = subprocess.run([ffmpeg, "-nostdin", "-hide_banner", "-i", str(datei), "-vf", "select='gt(scene,0.2)',showinfo",
                        "-f", "null", "-"], capture_output=True, text=True, encoding="utf-8", errors="replace", timeout=180)
    zeiten = [float(z) for z in re.findall(r"pts_time:([\d.]+)", r.stderr or "")]
    return next((round(z, 3) for z in sorted(zeiten) if z > ab + 0.5), None)


def pruefen(ffmpeg: str, datei: Path) -> dict | None:
    befund = bewerten(_bilder(ffmpeg, datei))
    if befund and befund["bis"] > 1.0:   # v1.26.1: fuer die Zeitlupe bis zum naechsten Schnitt
        try:
            befund["schnitt_danach"] = naechster_schnitt(ffmpeg, datei, float(befund["bis"]))
        except (OSError, subprocess.SubprocessError):
            pass
    return befund


def text(befund: dict | None) -> str:
    if not befund:
        return ""
    if befund["art"] == "studio":
        return f"beginnt mit weißem Studio-Hintergrund (Referenzbild) bis {befund['bis']:.1f} s".replace(".", ",")
    if befund["art"] == "schnitt":
        return f"leerer Anfang: ungeplanter Schnitt bei {befund['bis']:.1f} s".replace(".", ",")
    return f"Anfang blendet erst bis ca. {befund['bis']:.1f} s in die Szene über".replace(".", ",")


def fuer_clips(ffmpeg: str, projekt: dict, clips: list[dict]) -> dict[int, dict]:
    """{Clip-Nr: Befund} fuer die Clips mit auffaelligem Anfang. Ergebnisse je Datei im Projekt zwischengespeichert."""
    speicher = projekt.setdefault("anfang_pruefung", {})
    aus = {}
    for c in clips:
        name = Path(c["datei"]).name
        alt = speicher.get(name)
        if name not in speicher or alt is not None and "v" not in alt:   # v1.26.1: neue Pruefung (Studio, Zeitlupe)
            try:
                speicher[name] = {**(pruefen(ffmpeg, Path(c["datei"])) or {}), "v": 2}
            except (OSError, subprocess.SubprocessError):
                continue
        if speicher[name].get("art"):
            aus[int(c["nr"])] = speicher[name]
    return aus


def mit_rede(prompt: str) -> bool:
    """Singt oder spricht jemand in der ersten Einstellung? Dann darf sie nicht langsamer laufen (Lippensync)."""
    import re
    import pruefung
    erste = re.split(r"\[Shot 2\]", prompt or "", maxsplit=1)[0]
    return "<d>" in erste or any(len(m.group(0).split()) > 2 for m in pruefung.GESUNGEN.finditer(erste))


def filter_text(befund: dict | None) -> str:
    """ffmpeg-Filter: das erste gute Bild ueber den kaputten Anfang halten – Laenge und Lippensync bleiben gleich."""
    if not befund or bleibt(befund):
        return ""
    ab = min(4.5, float(befund["bis"]) + 0.1)
    schnitt = befund.get("schnitt_danach")
    if schnitt and ab > 1.0 and schnitt > ab and schnitt / (schnitt - ab) <= ZEITLUPE_MAX and not befund.get("rede"):
        # v1.26.1: die erste gute Einstellung in Zeitlupe ueber die Luecke ziehen; ab dem naechsten Schnitt
        # laeuft alles wieder in Originalzeit (Lippensync der Nahaufnahmen bleibt).
        f = schnitt / (schnitt - ab)
        return f"trim=start={ab:.3f},setpts='if(lt(T\\,{schnitt:.3f})\\,(T-{ab:.3f})*{f:.4f}\\,T)/TB',"
    return f"trim=start={ab:.2f},setpts=PTS-STARTPTS,tpad=start_mode=clone:start_duration={ab:.2f},"


def bleibt(befund: dict) -> bool:
    """2.4.0 Test Z4: Nach einem ungeplanten Schnitt wird sofort gesungen. Ein langes Standbild mit stummem Mund waere
    schlimmer als die zusaetzliche Einstellung davor (Clip 5 in „Skal to the Gods Nordlicht“)."""
    return bool(befund.get("rede")) and befund.get("art") == "schnitt" and float(befund.get("bis") or 0) > 1.0


def art_text(befund: dict | None) -> str:
    """Wie der Anfang repariert wird (fuer die Meldung beim Schnitt)."""
    if befund and bleibt(befund):
        return "bleibt so, weil danach gesungen oder gesprochen wird und die Lippen sonst nicht mehr passen"
    f = filter_text(befund)
    return "die erste gute Einstellung läuft bis zum nächsten Schnitt in Zeitlupe" if "if(lt(T" in f \
        else "das erste gute Bild wird so lange gehalten"
