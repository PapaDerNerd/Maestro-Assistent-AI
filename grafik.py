"""Grafik-Daten fuer die Oberflaeche (v1.16.0): Song-Wellenform und Clip-Vorschaubilder.

Beides rechnet ffmpeg aus; die Ergebnisse liegen im Zwischenspeicher daten/grafik und werden
nur neu berechnet, wenn sich die Quelldatei aendert. Maestro wird dafuer nicht gefragt."""
from __future__ import annotations

import array
import hashlib
import json
import subprocess
import sys
from pathlib import Path

import einblendung
import galerie
import schnitt
from zustand import BASIS

PUNKTE = 720           # Balken der Wellenform (reicht fuer volle Breite)
ABTAST = 4000          # Hz fuer die Analyse (Lautstaerke-Huelle, nicht fuer den Klang)
BILD_BREITE = 240      # Pixel der Clip-Vorschaubilder
_OHNE_FENSTER = 0x08000000 if sys.platform == "win32" else 0   # kein schwarzes Konsolenfenster unter Windows


def _cache_ordner() -> Path:
    o = BASIS / "daten" / "grafik"
    o.mkdir(parents=True, exist_ok=True)
    return o


def _schluessel(pfad: Path, extra: str = "") -> str:
    st = pfad.stat()
    roh = f"{pfad.resolve()}|{st.st_size}|{int(st.st_mtime)}|{extra}"
    return hashlib.sha1(roh.encode("utf-8")).hexdigest()[:20]


def wellenform(cfg: dict, song: Path, punkte: int = PUNKTE) -> dict:
    """{'dauer': Sekunden, 'spitzen': [0..1, ...]} – Lautstaerke-Spitzen gleich breiter Abschnitte."""
    if not song.is_file():
        raise FileNotFoundError(f"Song nicht gefunden: {song}")
    ziel = _cache_ordner() / f"welle_{_schluessel(song, str(punkte))}.json"
    if ziel.is_file():
        try:
            return json.loads(ziel.read_text(encoding="utf-8"))
        except ValueError:
            pass
    ffmpeg = einblendung.ffmpeg_finden(cfg)
    if not ffmpeg:
        raise RuntimeError("ffmpeg nicht gefunden (Einstellungen → ffmpeg-Pfad).")
    roh = subprocess.run([ffmpeg, "-v", "error", "-i", str(song), "-ac", "1", "-ar", str(ABTAST), "-f", "s16le", "-"],
                         capture_output=True, timeout=180, creationflags=_OHNE_FENSTER).stdout
    werte = array.array("h")
    werte.frombytes(roh[: len(roh) // 2 * 2])
    if sys.byteorder == "big":
        werte.byteswap()
    n = len(werte)
    if not n:
        raise RuntimeError("ffmpeg konnte den Song nicht lesen.")
    schritt = max(1, n // punkte)
    spitzen = []
    for i in range(0, n, schritt):
        teil = werte[i:i + schritt]
        spitzen.append(max(max(teil), -min(teil)))
    hoechst = max(spitzen) or 1
    daten = {"dauer": round(n / ABTAST, 2), "spitzen": [round(s / hoechst, 3) for s in spitzen[:punkte]]}
    ziel.write_text(json.dumps(daten), encoding="utf-8")
    return daten


def clipbild(cfg: dict, video: Path) -> Path:
    """Standbild aus der Mitte eines Clips (JPG, 240 px breit), zwischengespeichert."""
    ziel = _cache_ordner() / f"bild_{_schluessel(video)}.jpg"
    if ziel.is_file() and ziel.stat().st_size:
        return ziel
    ffmpeg = einblendung.ffmpeg_finden(cfg)
    if not ffmpeg:
        raise RuntimeError("ffmpeg nicht gefunden.")
    dauer = 0.0
    try:
        import export
        dauer = float(export.video_info(ffmpeg, video).get("dauer") or 0)
    except Exception:
        pass
    zeit = f"{max(0.0, dauer * 0.5):.2f}" if dauer else "1"
    for ss in (zeit, "0"):
        subprocess.run([ffmpeg, "-v", "error", "-y", "-ss", ss, "-i", str(video), "-frames:v", "1",
                        "-vf", f"scale={BILD_BREITE}:-2", "-q:v", "5", str(ziel)],
                       capture_output=True, timeout=60, creationflags=_OHNE_FENSTER)
        if ziel.is_file() and ziel.stat().st_size:
            return ziel
    raise RuntimeError(f"Kein Standbild aus {video.name}")


def _clip_dateien(cfg: dict, projekt: dict) -> dict[int, str]:
    """Clip-Nummer (1-basiert) -> Datei, die gerade im Video steckt (Original oder uebernommener Nachdreh).
    Toleriert fehlende Clips (z. B. waehrend des Renderns)."""
    if not projekt.get("job_id"):
        return {}
    ordner = galerie.ordner(cfg)
    aus = {i + 1: d for i, d in schnitt.originale(projekt, ordner).items()}
    for v in projekt.get("nachdreh_verlauf") or []:
        if not (v.get("dateien") and (ordner / v["dateien"][-1]).is_file()):
            continue
        nr = int(v.get("clip_index", -1)) + 1
        if v.get("status") == "uebernommen" or (v.get("status") == "fertig" and nr not in aus):
            aus[nr] = v["dateien"][-1]      # gewaehlte Fassung bzw. Ersatz fuer ein fehlendes Original
    return aus


def song_abschnitte(projekt: dict, dauer: float) -> list[dict]:
    """v1.26.0: Abschnitte mit eigenen Zeiten aus Liedtext-Tags + Whisper-Zeilen (statt Maestros grober Beat-Analyse).
    Intro, laengere Instrumental-Luecken und Outro werden ergaenzt. [] wenn zu wenig sicher erkannt."""
    if projekt.get("ausschnitt"):   # Zeiten gelten fuer den ganzen Song, nicht fuer den Zusammenschnitt
        return []
    zeilen = [z for z in (projekt.get("ausrichtung") or {}).get("zeilen") or [] if z.get("start") is not None]
    if not zeilen or sum(1 for z in zeilen if z.get("sicher")) < max(2, len(zeilen) // 2):
        return []
    tags = {s.get("name"): s for s in ((projekt.get("suno") or {}).get("abschnitte") or [])}
    gruppen: list[dict] = []
    for z in sorted(zeilen, key=lambda z: z["start"]):
        name = z.get("abschnitt") or ""
        ende = float(z.get("ende") or z["start"])
        if gruppen and gruppen[-1]["schluessel"] == name:
            gruppen[-1]["e"] = max(gruppen[-1]["e"], ende)
        else:
            s = tags.get(name) or {}
            typ = s.get("typ") or z.get("typ") or ""
            tag = (s.get("tag") or "").strip()
            anzeige = tag if tag and tag.lower() != typ.lower() and tag.lower() != name.lower() and not tag.lower().startswith(typ.lower() + " ") else name
            gruppen.append({"schluessel": name, "name": anzeige or typ or "?", "typ": typ, "a": float(z["start"]), "e": ende})
    dauer = max(dauer, gruppen[-1]["e"])
    aus: list[dict] = []
    def dazu(name, typ, a, e):
        if e - a >= 0.8:
            aus.append({"name": name, "typ": typ, "start": round(a, 2), "ende": round(e, 2)})
    if gruppen[0]["a"] > 3.0:
        dazu("Intro", "Intro", 0.0, gruppen[0]["a"] - 0.3)
    for i, g in enumerate(gruppen):
        start = aus[-1]["ende"] if aus else 0.0
        naechster = gruppen[i + 1]["a"] - 0.3 if i + 1 < len(gruppen) else dauer
        if i + 1 < len(gruppen) and naechster - g["e"] > 6.0:   # laengere Pause: Instrumental-Teil
            dazu(g["name"], g["typ"], start, g["e"] + 1.0)
            dazu("Instrumental", "Instrumental", g["e"] + 1.0, naechster)
        elif i + 1 == len(gruppen) and dauer - g["e"] > 4.0:
            dazu(g["name"], g["typ"], start, g["e"] + 1.0)
            dazu("Outro", "Outro", g["e"] + 1.0, dauer)
        else:
            dazu(g["name"], g["typ"], start, naechster)
    return aus


def zeitleiste(cfg: dict, projekt: dict) -> dict:
    """Alles fuer die grafische Zeitleiste: Clip-Zeiten, Abschnitte, Dateien, Wellenform (falls Song da)."""
    anzeige = {int(c["nr"]): c for c in projekt.get("clips_anzeige") or [] if str(c.get("nr", "")).isdigit()}
    clips = []
    for i, f in enumerate(projekt.get("fenster") or []):
        nr = int(f.get("index") or i + 1)
        a = anzeige.get(nr, {})
        clips.append({"nr": nr, "start": float(f.get("start_seconds") or 0), "ende": float(f.get("end_seconds") or 0),
                      "label": a.get("label") or "", "abschnitt": a.get("abschnitt") or ""})
    erg = {"clips": clips, "dateien": {}, "welle": None, "hinweis": "",
           "abschnitte": song_abschnitte(projekt, max((c["ende"] for c in clips), default=0.0))}
    try:
        erg["dateien"] = {str(k): v for k, v in _clip_dateien(cfg, projekt).items()}
    except Exception as e:      # Ausgabeordner fehlt o. Ae. – Zeitleiste geht trotzdem
        erg["hinweis"] = f"Vorschaubilder nicht verfuegbar: {e}"
    song = Path(projekt.get("song") or "") if projekt.get("art") != "kurzfilm" and projekt.get("song") else None
    if song:
        try:
            erg["welle"] = wellenform(cfg, song)
        except Exception as e:
            erg["hinweis"] = (erg["hinweis"] + " · " if erg["hinweis"] else "") + f"Wellenform nicht verfuegbar: {e}"
    return erg
