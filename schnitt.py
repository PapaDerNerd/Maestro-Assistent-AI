"""Eigenes Zusammenschneiden der Clips mit ffmpeg (Ersatz fuer Maestros "Rejoin", der fuer Agenten gesperrt ist).

- Reihenfolge und Laenge kommen aus den Zeitfenstern des Plans (start/end je Clip).
- Alle Clips werden auf gleiche Groesse, Bildrate und Pixelformat gebracht (Maestro-Issue #221).
- Musikvideo: Ton = der Song, den Maestro bekommen hat. Kurzfilm: Ton aus den Clips.
- Qualitaet: libx264 CRF 16 (Maestro nimmt CRF 18 "fast" und komprimiert doppelt, Issue #166).
- Neben das Video kommt eine Infodatei, damit die Galerie es als "Komplettes Video" des Projekts erkennt.
"""
from __future__ import annotations

import json
import re
import subprocess
import time
from pathlib import Path

import einblendung
from mcp_client import MaestroFehler

FPS = 24
UEBERGAENGE = {"hart": "Harter Schnitt", "blende": "Überblendung", "schwarz": "Kurz über Schwarz"}
XFADE = {"blende": "fade", "schwarz": "fadeblack"}


def _groesse(projekt: dict) -> tuple[int, int] | None:
    text = str((projekt.get("einstellungen") or {}).get("resolution") or projekt.get("aufloesung") or "")
    m = re.match(r"\s*(\d{3,4})\s*[x×]\s*(\d{3,4})", text)
    return (int(m.group(1)), int(m.group(2))) if m else None


def _hat_ton(ffmpeg: str, datei: Path) -> bool:
    r = subprocess.run([ffmpeg, "-hide_banner", "-i", str(datei)], capture_output=True, text=True,
                       encoding="utf-8", errors="replace", timeout=60)
    return "Audio:" in (r.stderr or "")


def clip_liste(projekt: dict, pipeline_clips: list[dict], ordner: Path) -> list[dict]:
    """Je Clip die Datei, die ins Video soll: uebernommener Nachdreh > Maestros Clip."""
    nachdrehs = {}
    for v in projekt.get("nachdreh_verlauf") or []:
        if v.get("status") == "uebernommen" and v.get("dateien"):
            nachdrehs[int(v.get("clip_index", 0))] = v["dateien"][-1]
    fenster = projekt.get("fenster") or []
    liste = []
    for i, clip in enumerate(pipeline_clips):
        name = nachdrehs.get(i) or re.split(r"[\\/]", str(clip.get("video_filename") or clip.get("video_file") or ""))[-1]
        if not name:
            raise MaestroFehler(f"Für Clip {i + 1} gibt es noch kein fertiges Video.")
        datei = ordner / name
        if not datei.is_file():
            raise MaestroFehler(f"Clip {i + 1}: Datei nicht gefunden ({name}).")
        f = fenster[i] if i < len(fenster) else {}
        try:
            dauer = float(f.get("end_seconds")) - float(f.get("start_seconds"))
        except (TypeError, ValueError):
            dauer = 0.0
        liste.append({"nr": i + 1, "datei": datei, "dauer": dauer if dauer > 0.2 else None, "nachdreh": i in nachdrehs})
    if not liste:
        raise MaestroFehler("Das Projekt hat keine Clips.")
    return liste


def originale(projekt: dict, ordner: Path) -> dict[int, str]:
    """Clip-Index (0-basiert) -> erstes (Original-)Render laut Infodateien; fehlende Clips fehlen einfach."""
    return {i: d for i, (_, d) in _originale(projekt, ordner).items()}


def lokale_clips(projekt: dict, ordner: Path) -> list[dict]:
    """Clip-Liste ohne Maestro: aus den Infodateien (.meta.json) im Ausgabeordner.
    Fuer Projekte, die die aktuelle Maestro-Verbindung nicht mehr abfragen darf (z. B. nach Neuinstallation).
    Nachdreh-Fassungen zaehlen hier nicht als Original – sie kommen ueber den Nachdreh-Verlauf dazu."""
    gefunden = _originale(projekt, ordner)
    anzahl = max(len(projekt.get("fenster") or []), (max(gefunden) + 1) if gefunden else 0)
    if not gefunden:
        raise MaestroFehler("Keine Clips dieses Projekts im Ausgabeordner gefunden (Infodateien fehlen).")
    return _mit_ersatz(projekt, ordner, gefunden, anzahl)


def _originale(projekt: dict, ordner: Path) -> dict[int, tuple[float, str]]:
    pid = str(projekt.get("job_id") or "")
    nachdreh_dateien = {d for v in projekt.get("nachdreh_verlauf") or [] for d in (v.get("dateien") or [])}
    gefunden: dict[int, tuple[float, str]] = {}
    for meta in ordner.glob("*.meta.json") if ordner.is_dir() else []:
        try:
            d = json.loads(meta.read_text(encoding="utf-8"))
        except (OSError, ValueError):
            continue
        params = d.get("params") if isinstance(d.get("params"), dict) else {}
        if str(d.get("director_pipeline_id") or params.get("_director_pipeline_id") or "") != pid:
            continue
        if d.get("director_artifact_kind") not in (None, "", "clip"):
            continue
        idx = d.get("director_clip_index", params.get("_director_clip_index"))
        if not isinstance(idx, int):
            continue
        for endung in (".mp4", ".mov", ".mkv", ".webm"):
            v = meta.with_name(meta.name[:-len(".meta.json")] + endung)
            if v.is_file() and v.name not in nachdreh_dateien:
                alt = gefunden.get(idx)
                if alt is None or v.stat().st_mtime < alt[0]:   # das erste (Original-)Render
                    gefunden[idx] = (v.stat().st_mtime, v.name)
    return gefunden


def _mit_ersatz(projekt: dict, ordner: Path, gefunden: dict, anzahl: int) -> list[dict]:
    # Fehlt ein Original (Maestro ersetzt es beim Nachdreh teils), nimmt die neueste fertige Nachdreh-Fassung seinen Platz
    ersatz: dict[int, str] = {}
    for v in projekt.get("nachdreh_verlauf") or []:
        i = int(v.get("clip_index", -1))
        if i not in gefunden and v.get("status") in ("fertig", "uebernommen") and v.get("dateien") \
                and (ordner / v["dateien"][-1]).is_file():
            ersatz[i] = v["dateien"][-1]
    fehlen = [str(i + 1) for i in range(anzahl) if i not in gefunden and i not in ersatz]
    if fehlen:
        raise MaestroFehler("Im Ausgabeordner fehlen Clips: " + ", ".join(fehlen))
    return [{"video_filename": gefunden[i][1]} if i in gefunden else {"video_filename": ersatz[i], "ersatz": True}
            for i in range(anzahl)]


def zusammenschneiden(cfg: dict, projekt: dict, clips: list[dict], ordner: Path, melden=print,
                      uebergang: str = "hart", blende: float = 0.3) -> Path:
    ffmpeg = einblendung.ffmpeg_finden(cfg)
    if not ffmpeg:
        raise MaestroFehler("ffmpeg nicht gefunden (Einstellungen → ffmpeg-Pfad).")
    w, h = _groesse(projekt) or (960, 544)
    musikvideo = projekt.get("art") != "kurzfilm"
    song = Path(projekt.get("song") or "") if musikvideo else None
    if musikvideo and not (song and song.is_file()):
        raise MaestroFehler("Song-Datei nicht gefunden: " + str(song))
    mit_clipton = not musikvideo and all(_hat_ton(ffmpeg, c["datei"]) for c in clips)

    befehl = [ffmpeg, "-hide_banner", "-y"]
    for c in clips:
        befehl += ["-i", str(c["datei"])]
    # v1.26.0: Einschub – ab Sekunde 'ab' laeuft ein Ausschnitt aus einem anderen Clip (z. B. statt einer Wiederholung)
    extra = len(clips) + (1 if musikvideo else 0)
    einschub_eingang = {}
    for i, c in enumerate(clips):
        e = c.get("einschub")
        if e and c.get("dauer") and 0 < e["ab"] < c["dauer"]:
            einschub_eingang[i] = extra + len(einschub_eingang)
    # Uebergaenge brauchen die Fensterlaengen; ohne sie (oder bei 1 Clip) harter Schnitt
    blende = max(0.1, min(1.0, float(blende or 0.3)))
    xfade = XFADE.get(uebergang) if len(clips) > 1 and all(c["dauer"] and c["dauer"] > blende * 2 for c in clips) else None
    teile, eingaenge, aeingaenge = [], "", ""
    for i, c in enumerate(clips):
        letzter = i == len(clips) - 1
        # Mit Uebergang: jeder Clip (ausser dem letzten) laeuft 'blende' Sekunden laenger, damit die Gesamtlaenge
        # und damit die Synchronitaet zum Song gleich bleibt. Fehlt Material, wird das letzte Bild gehalten.
        laenge = (c["dauer"] + (0 if letzter else blende)) if (xfade and c["dauer"]) else c["dauer"]
        verlaengern = f"tpad=stop_mode=clone:stop_duration={blende:.3f}," if xfade and not letzter \
            else "tpad=stop_mode=clone:stop=3," if c["dauer"] else ""   # Test Z7: fehlende Einzelbilder ausgleichen, sonst wandert der Ton
        kuerzen = f"trim=duration={laenge:.3f}," if laenge else ""
        norm = (f"scale={w}:{h}:force_original_aspect_ratio=decrease,"
                f"pad={w}:{h}:(ow-iw)/2:(oh-ih)/2,setsar=1,fps={FPS},format=yuv420p")
        if i in einschub_eingang:
            e = c["einschub"]
            rest = c["dauer"] - e["ab"]
            teile.append(f"[{i}:v]setpts=PTS-STARTPTS,{c.get('anfang') or ''}trim=end={e['ab']:.3f},setpts=PTS-STARTPTS,{norm}[ea{i}]")
            teile.append(f"[{einschub_eingang[i]}:v]trim=start={e['quelle_ab']:.3f}:duration={rest:.3f},setpts=PTS-STARTPTS,"
                         f"{norm},tpad=stop_mode=clone:stop_duration=1[eb{i}]")
            teile.append(f"[ea{i}][eb{i}]concat=n=2:v=1:a=0,{verlaengern}{kuerzen}setpts=PTS-STARTPTS,fps={FPS}[v{i}]")
        else:
            teile.append(f"[{i}:v]setpts=PTS-STARTPTS,{c.get('anfang') or ''}{norm},{verlaengern}{kuerzen}"
                         f"setpts=PTS-STARTPTS,fps={FPS}[v{i}]")
        eingaenge += f"[v{i}]"
        if mit_clipton:
            akuerzen = f"atrim=duration={c['dauer']:.3f}," if c["dauer"] else ""
            teile.append(f"[{i}:a]{akuerzen}asetpts=PTS-STARTPTS,aresample=48000[a{i}]")
            aeingaenge += f"[a{i}]"
    if xfade:
        vorher, versatz = "v0", 0.0
        for i in range(1, len(clips)):
            versatz += clips[i - 1]["dauer"]
            aus = "v" if i == len(clips) - 1 else f"x{i}"
            teile.append(f"[{vorher}][v{i}]xfade=transition={xfade}:duration={blende:.3f}:offset={versatz:.3f},fps={FPS}[{aus}]")
            vorher = aus
        if mit_clipton:
            teile.append(f"{aeingaenge}concat=n={len(clips)}:v=0:a=1[a]")
    elif mit_clipton:
        teile.append("".join(f"[v{i}][a{i}]" for i in range(len(clips))) + f"concat=n={len(clips)}:v=1:a=1[v][a]")
    else:
        teile.append(f"{eingaenge}concat=n={len(clips)}:v=1:a=0[v]")
    befehl += (["-i", str(song)] if musikvideo else [])
    for i in sorted(einschub_eingang, key=einschub_eingang.get):
        befehl += ["-i", str(clips[i]["einschub"]["datei"])]
    befehl += ["-filter_complex", ";".join(teile), "-map", "[v]"]
    if musikvideo:
        befehl += ["-map", f"{len(clips)}:a", "-shortest"]
    elif mit_clipton:
        befehl += ["-map", "[a]"]
    name = re.sub(r"[^\w-]+", "_", projekt.get("name") or "projekt").strip("_")
    ziel = ordner / f"{time.strftime('%Y-%m-%d-%Hh%Mm%Ss')}_{name}_neu_geschnitten.mp4"
    befehl += ["-c:v", "libx264", "-crf", "16", "-preset", "medium", "-pix_fmt", "yuv420p",
               "-c:a", "aac", "-b:a", "320k", "-movflags", "+faststart", str(ziel)]
    art = f"{UEBERGAENGE.get(uebergang, uebergang)} {blende:.1f} s" if xfade else "harte Schnitte"
    if uebergang in XFADE and not xfade:
        melden("Hinweis: Übergänge brauchen die Zeitfenster aller Clips – es wird hart geschnitten.")
    melden(f"Schneide {len(clips)} Clips zusammen ({w}x{h}, {FPS} fps, {art}) – das dauert ein paar Minuten …")
    r = subprocess.run(befehl, capture_output=True, text=True, encoding="utf-8", errors="replace", timeout=3600)
    if r.returncode != 0 or not ziel.is_file():
        letzte = "\n".join((r.stderr or "").strip().splitlines()[-10:])
        raise MaestroFehler("ffmpeg konnte das Video nicht zusammenschneiden:\n" + letzte)
    ziel.with_suffix(".meta.json").write_text(json.dumps({
        "director_pipeline_id": projekt.get("job_id"), "director_artifact_kind": "joined",
        "erstellt_von": "Maestro Assistent AI", "uebergang": uebergang if xfade else "hart",
        "blende": blende if xfade else 0, "clips": [{"nr": c["nr"], "datei": c["datei"].name, "nachdreh": c["nachdreh"]}
                                                       for c in clips],
    }, ensure_ascii=False, indent=1), encoding="utf-8")
    melden(f"Fertig: {ziel.name}")
    return ziel
