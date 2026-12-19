"""Texteinblendung ins fertige Video (seit 0.9.9).

H3 kann keine saubere Schrift erzeugen. Deshalb schreibt der Assistent Texte wie
"schöne Tage euch allen" nach dem Render mit ffmpeg (drawtext) ins Video.
Das Original bleibt unverändert; es entsteht eine neue Datei <name>_text.mp4.
"""
from __future__ import annotations

import os
import re
import shutil
import subprocess
from pathlib import Path

FARBEN = {"weiss": "white", "gold": "#FFD24A", "rot": "#E8333A", "gruen": "#3FD27A", "schwarz": "black"}
GROESSEN = {"klein": 0.042, "mittel": 0.058, "gross": 0.078}
SCHRIFTEN = [
    "C:/Windows/Fonts/arialbd.ttf", "C:/Windows/Fonts/segoeuib.ttf", "C:/Windows/Fonts/arial.ttf",
    "/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf", "/System/Library/Fonts/Supplemental/Arial Bold.ttf",
]


class EinblendFehler(Exception):
    pass


def _exe(name: str) -> str:
    return name + (".exe" if os.name == "nt" else "")


def ffmpeg_finden(cfg: dict) -> str | None:
    """Sucht ffmpeg: Einstellung -> PATH -> Pinokio (bin/ffmpeg-env, miniforge, miniconda) -> Maestro-Umgebung."""
    eigen = (cfg.get("ffmpeg_pfad") or "").strip()
    if eigen and Path(eigen).is_file():
        return eigen
    gefunden = shutil.which("ffmpeg")
    if gefunden:
        return gefunden
    app = Path(cfg.get("maestro_app_ordner") or ".")
    kandidaten = [app / "ffmpeg_bins" / _exe("ffmpeg"), app.parent / _exe("ffmpeg"),
                  app / "env-sol" / "Library" / "bin" / _exe("ffmpeg"), app / "env-sol" / "Scripts" / _exe("ffmpeg")]
    for k in kandidaten:
        if k.is_file():
            return str(k)
    # Pinokio-Ordner: F:\Programme\api\Maestro.git -> F:\Programme\bin\...
    for eltern in list(app.parents)[:5]:
        bin_ordner = eltern / "bin"
        if not bin_ordner.is_dir():
            continue
        for unter in ("ffmpeg-env", "miniforge", "miniconda"):
            basis = bin_ordner / unter
            for k in (basis / "Library" / "bin" / _exe("ffmpeg"), basis / "bin" / _exe("ffmpeg"), basis / _exe("ffmpeg")):
                if k.is_file():
                    return str(k)
        ffenv = bin_ordner / "ffmpeg-env"
        if ffenv.is_dir():
            for k in ffenv.rglob(_exe("ffmpeg")):
                return str(k)
    # imageio-ffmpeg in Maestros Python
    for site in (app / "env-sol" / "Lib" / "site-packages", app / "env" / "Lib" / "site-packages"):
        b = site / "imageio_ffmpeg" / "binaries"
        if b.is_dir():
            for k in b.glob("ffmpeg*"):
                if k.suffix.lower() in (".exe", ""):
                    return str(k)
    return None


def schrift_finden() -> str | None:
    for s in SCHRIFTEN:
        if Path(s).is_file():
            return s
    return None


def _esc_pfad(p: str) -> str:
    """Pfad fuer ffmpeg-Filter: Schraegstriche vorwaerts, Doppelpunkt maskiert, in einfachen Anfuehrungszeichen."""
    return "'" + p.replace("\\", "/").replace(":", "\\:").replace("'", "") + "'"


def video_info(ffmpeg: str, datei: Path) -> dict:
    r = subprocess.run([ffmpeg, "-hide_banner", "-i", str(datei)], capture_output=True, text=True,
                       encoding="utf-8", errors="replace", timeout=60)
    text = r.stderr
    m = re.search(r"Duration:\s*(\d+):(\d+):([\d.]+)", text)
    dauer = int(m.group(1)) * 3600 + int(m.group(2)) * 60 + float(m.group(3)) if m else 0.0
    g = re.search(r"Video:.*?(\d{2,5})x(\d{2,5})", text)
    breite, hoehe = (int(g.group(1)), int(g.group(2))) if g else (1280, 720)
    return {"dauer": dauer, "breite": breite, "hoehe": hoehe, "ton": "Audio:" in text}


def drawtext_vorhanden(ffmpeg: str) -> bool:
    try:
        r = subprocess.run([ffmpeg, "-hide_banner", "-filters"], capture_output=True, text=True,
                           encoding="utf-8", errors="replace", timeout=30)
        return " drawtext " in r.stdout
    except Exception:
        return False


def einblenden(cfg: dict, quelle: Path, text: str, position: str = "unten", start: float | None = None,
               dauer: float = 3.0, farbe: str = "weiss", groesse: str = "mittel", arbeitsordner: Path | None = None) -> Path:
    zeilen = [z.strip() for z in (text or "").splitlines() if z.strip()][:4]
    if not zeilen:
        raise EinblendFehler("Bitte einen Text eingeben.")
    ffmpeg = ffmpeg_finden(cfg)
    if not ffmpeg:
        raise EinblendFehler("ffmpeg wurde nicht gefunden. Bitte in den Einstellungen den Pfad zu ffmpeg.exe eintragen "
                             "(bei Pinokio meist unter ...\\bin\\ffmpeg-env\\Library\\bin\\ffmpeg.exe).")
    if not drawtext_vorhanden(ffmpeg):
        raise EinblendFehler(f"Dieses ffmpeg ({ffmpeg}) kann keinen Text zeichnen (drawtext fehlt). "
                             "Bitte ein anderes ffmpeg in den Einstellungen eintragen.")
    schrift = schrift_finden()
    if not schrift:
        raise EinblendFehler("Keine Schriftart gefunden (z. B. C:\\Windows\\Fonts\\arialbd.ttf).")
    info = video_info(ffmpeg, quelle)
    gesamt = info["dauer"] or 10.0
    dauer = max(0.5, float(dauer or 3))
    if start is None or start == "":
        start = max(0.0, gesamt - dauer)
    s = max(0.0, min(float(start), gesamt - 0.5))
    e = min(gesamt, s + dauer)
    fs = max(14, int(info["hoehe"] * GROESSEN.get(groesse, 0.058)))
    # breite Zeilen verkleinern, damit sie ins Bild passen (grob: Zeichen * 0.55 * fs)
    laengste = max(len(z) for z in zeilen)
    if laengste * fs * 0.55 > info["breite"] * 0.9:
        fs = max(14, int(info["breite"] * 0.9 / (laengste * 0.55)))
    abstand = int(fs * 1.25)
    block = abstand * len(zeilen)
    y0 = {"oben": int(info["hoehe"] * 0.10), "mitte": int((info["hoehe"] - block) / 2)}.get(
        position, int(info["hoehe"] * 0.86 - block))
    farbwert = FARBEN.get(farbe, "white")
    ein = min(0.5, (e - s) / 3)
    alpha = (f"if(lt(t,{s:.3f}),0,if(lt(t,{s + ein:.3f}),(t-{s:.3f})/{ein:.3f},"
             f"if(lt(t,{e - ein:.3f}),1,if(lt(t,{e:.3f}),({e:.3f}-t)/{ein:.3f},0))))")
    arbeit = arbeitsordner or quelle.parent
    arbeit.mkdir(parents=True, exist_ok=True)
    filter_teile, textdateien = [], []
    for i, z in enumerate(zeilen):
        td = arbeit / f"_einblendung_{os.getpid()}_{i}.txt"
        td.write_text(z, encoding="utf-8")
        textdateien.append(td)
        filter_teile.append(
            f"drawtext=fontfile={_esc_pfad(schrift)}:textfile={_esc_pfad(str(td))}:fontsize={fs}:"
            f"fontcolor={farbwert}:borderw={max(2, fs // 14)}:bordercolor=black@0.75:"
            f"shadowcolor=black@0.5:shadowx=2:shadowy=2:x=(w-text_w)/2:y={y0 + i * abstand}:"
            f"alpha='{alpha}'")
    ziel = quelle.with_name(quelle.stem + "_text" + quelle.suffix)
    n = 2
    while ziel.exists():
        ziel = quelle.with_name(f"{quelle.stem}_text{n}{quelle.suffix}")
        n += 1
    befehl = [ffmpeg, "-hide_banner", "-y", "-i", str(quelle), "-vf", ",".join(filter_teile),
              "-c:v", "libx264", "-preset", "veryfast", "-crf", "16", "-pix_fmt", "yuv420p"]
    befehl += ["-c:a", "copy"] if info["ton"] else []
    befehl.append(str(ziel))
    try:
        r = subprocess.run(befehl, capture_output=True, text=True, encoding="utf-8", errors="replace", timeout=900)
    finally:
        for td in textdateien:
            try:
                td.unlink()
            except OSError:
                pass
    if r.returncode != 0 or not ziel.is_file():
        raise EinblendFehler("ffmpeg-Fehler: " + (r.stderr or "")[-800:])
    return ziel
