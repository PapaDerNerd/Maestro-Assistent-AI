"""Export (seit v1.13.0): fertiges Video fuer YouTube / Shorts aufbereiten.

Ablauf (alles optional, Reihenfolge fest):
1. Hochskalieren mit Maestros FlashVSR/RelayVSR ueber Agent Access (`/api/v1/tools/upscale`, Recht "generate").
   Das Original bleibt; Maestro legt "<name>_upscaled.mp4" daneben. Der Ton bleibt erhalten.
2. Format: Original 16:9 oder YouTube Shorts 9:16 (Mittenausschnitt oder unscharfer Hintergrund).
3. Lautheit: ffmpeg loudnorm auf -14 LUFS (YouTube-Standard), True Peak -1 dB.
4. Vorschaubild als JPG aus dem fertigen Export.
"""
from __future__ import annotations

import json
import re
import subprocess
import time
from pathlib import Path

import einblendung
import planer
from mcp_client import MaestroFehler

FORMATE = {"original": "Original 16:9", "shorts": "YouTube Shorts 9:16"}
SHORTS_MODI = {"ausschnitt": "Mittenausschnitt", "unschaerfe": "Ganzes Bild, unscharfer Hintergrund"}
HOCHSKALIEREN = {"aus": "Nicht hochskalieren", "flashvsr2": "FlashVSR 2× (empfohlen)",
                 "relayvsr2": "RelayVSR 2× (Alternative)",
                 "kandinsky_video_2x": "Kandinsky Video SR 2× (experimentell, Maestro 4.3)"}
LAUTHEIT_LUFS = -14
UPSCALE_OP = "api.post_tools_upscale"
FERTIG = {"completed", "complete", "done", "finished", "success"}
FEHLER = {"failed", "error", "cancelled", "canceled", "crashed", "interrupted"}


def optionen_pruefen(o: dict) -> dict:
    """Unbekannte Werte auf sichere Standards setzen."""
    o = dict(o or {})
    return {
        "quelle": Path(str(o.get("quelle") or "")).name,
        "format": o.get("format") if o.get("format") in FORMATE else "original",
        "shorts_modus": o.get("shorts_modus") if o.get("shorts_modus") in SHORTS_MODI else "unschaerfe",
        "hochskalieren": o.get("hochskalieren") if o.get("hochskalieren") in HOCHSKALIEREN else "aus",
        "lautheit": bool(o.get("lautheit", True)),
        "vorschaubild": bool(o.get("vorschaubild", True)),
        "vorschau_sekunde": _zahl(o.get("vorschau_sekunde")),
    }


def _zahl(wert) -> float | None:
    try:
        w = float(wert)
        return w if w >= 0 else None
    except (TypeError, ValueError):
        return None


def video_info(ffmpeg: str, datei: Path) -> dict:
    """{'breite','hoehe','dauer','ton'} aus der ffmpeg-Ausgabe (ohne ffprobe)."""
    r = subprocess.run([ffmpeg, "-hide_banner", "-i", str(datei)], capture_output=True, text=True,
                       encoding="utf-8", errors="replace", timeout=60)
    t = r.stderr or ""
    m = re.search(r"Duration:\s*(\d+):(\d+):([\d.]+)", t)
    dauer = int(m.group(1)) * 3600 + int(m.group(2)) * 60 + float(m.group(3)) if m else 0.0
    g = re.search(r"Video:.*?(\d{2,5})x(\d{2,5})", t)
    return {"breite": int(g.group(1)) if g else 0, "hoehe": int(g.group(2)) if g else 0,
            "dauer": dauer, "ton": "Audio:" in t}


def quellen(projekt: dict, ordner: Path) -> list[str]:
    """Moegliche Ausgangsvideos, neueste zuerst: eigene Schnitte, danach Maestros Gesamtvideo des Projekts.
    Exporte und hochskalierte Zwischenstufen zaehlen nicht."""
    namen = [s.get("datei") for s in reversed(projekt.get("schnitte") or []) if s.get("datei")]
    pid = str(projekt.get("job_id") or "")
    if pid and ordner.is_dir():
        maestro = []
        for meta in ordner.glob("*.meta.json"):
            try:
                d = json.loads(meta.read_text(encoding="utf-8"))
            except (OSError, ValueError):
                continue
            if str(d.get("director_pipeline_id") or "") != pid or d.get("director_artifact_kind") != "joined" \
                    or d.get("export") or d.get("erstellt_von"):
                continue
            for endung in (".mp4", ".mov", ".mkv"):
                v = meta.with_name(meta.name[:-len(".meta.json")] + endung)
                if v.is_file():
                    maestro.append((v.stat().st_mtime, v.name))
        namen += [n for _, n in sorted(maestro, reverse=True)]
    return [n for n in dict.fromkeys(namen) if n and (ordner / n).is_file() and "_upscaled" not in n]


def auswahl(cfg: dict, projekt: dict) -> list[dict]:
    """Test Z13: Alle fertigen Videos zum Auswählen: zuerst dieses Projekt (neueste zuerst), dann die übrigen.
    Einzelne Clips, Exporte und hochskalierte Fassungen fehlen. gruppe: projekt | andere."""
    import galerie
    ordner = galerie.ordner(cfg)
    if not ordner.is_dir():
        return []
    schnitte = {s.get("datei") for s in projekt.get("schnitte") or []}
    eigene = set(quellen(projekt, ordner))
    kern = re.sub(r"[^a-z0-9]+", "", planer.sicherer_name(projekt.get("name") or "").lower()) if projekt.get("name") else ""
    aus = []
    for p in ordner.iterdir():
        if p.suffix.lower() not in (".mp4", ".mov", ".mkv", ".webm") or "_upscaled" in p.name or not p.is_file():
            continue
        meta = galerie._meta(p)
        if meta.get("export"):
            continue
        if p.name not in eigene:
            # Maestro schreibt zu jedem Clip eine Infodatei. Ohne sie und ohne Maestros Namen ist es ein selbst gemachter Film.
            maestro = bool(meta) or re.match(r"\d{4}-\d\d-\d\d-\d\dh\d\dm\d\ds_seed", p.name)
            if maestro and meta.get("director_artifact_kind") != "joined" and not p.stem.endswith("_multiclip"):
                continue
        glatt = re.sub(r"[^a-z0-9]+", "", p.stem.lower())
        st = p.stat()
        aus.append({"name": p.name, "zeit": st.st_mtime, "mb": round(st.st_size / 1024 / 1024),
                    "gruppe": "projekt" if p.name in eigene or (len(kern) > 3 and kern in glatt) else "andere",
                    "art": "schnitt" if p.name in schnitte or "neu_geschnitten" in p.name else
                           "maestro" if p.stem.endswith("_multiclip") or meta.get("director_artifact_kind") == "joined" else "eigen"})
    aus.sort(key=lambda x: (x["gruppe"] != "projekt", -x["zeit"]))
    return [x for x in aus if x["gruppe"] == "projekt"] + [x for x in aus if x["gruppe"] == "andere"][:60]


def filter_bauen(fmt: str, modus: str, breite: int, hoehe: int, hochskaliert: bool) -> tuple[str, int, int]:
    """Videofilter und Zielgroesse. Hochskaliert -> 1080p bzw. 1080x1920."""
    if fmt == "shorts":
        zb, zh = 1080, 1920
        if modus == "ausschnitt":
            return (f"scale={zb}:{zh}:force_original_aspect_ratio=increase:flags=lanczos,crop={zb}:{zh},"
                    "setsar=1,format=yuv420p"), zb, zh
        return (f"split=2[hg][vg];[hg]scale={zb}:{zh}:force_original_aspect_ratio=increase,crop={zb}:{zh},"
                f"boxblur=luma_radius=40:luma_power=2,eq=brightness=-0.08[hg2];"
                f"[vg]scale={zb}:-2:flags=lanczos[vg2];[hg2][vg2]overlay=(W-w)/2:(H-h)/2,setsar=1,format=yuv420p"), zb, zh
    if hochskaliert:
        zb, zh = 1920, 1080
        return (f"scale={zb}:{zh}:force_original_aspect_ratio=increase:flags=lanczos,crop={zb}:{zh},"
                "setsar=1,format=yuv420p"), zb, zh
    zb, zh = breite - breite % 2, hoehe - hoehe % 2
    return f"crop={zb}:{zh},setsar=1,format=yuv420p", zb, zh


def hochskalieren(mcp, dateiname: str, methode: str, melden, warten: float = 5.0,
                  max_sekunden: float | None = None, video_sek: float = 0.0) -> str:
    """Maestro skaliert hoch; liefert den Dateinamen des Ergebnisses im Ausgabeordner.
    Seit v1.17.0: Abschnittszaehler ('Abschnitt 3 von ~19'), Restzeit aus gelernten Zeiten, Dauer wird gemerkt,
    Abbruchgrenze waechst mit der Videolaenge."""
    import schutz
    import zeiten
    if max_sekunden is None:
        max_sekunden = zeiten.zeitlimit(methode, video_sek)
    gesamt = zeiten.abschnitte(video_sek) if video_sek and methode == "flashvsr2" else 0
    try:
        antwort = mcp.aufruf("execute_operation", {
            "operation_id": schutz._op_id(mcp, UPSCALE_OP),
            "body": {"media_path": dateiname, "media_type": "video", "method": methode, "workspace": "default"},
            "request_id": planer.neue_request_id("upscale")}, timeout=120)
    except MaestroFehler as e:
        raise MaestroFehler(f"Maestro hat das Hochskalieren abgelehnt: {e}") from e
    ergebnis = antwort.get("result", antwort) if isinstance(antwort, dict) else {}
    job_id = (ergebnis or {}).get("job_id")
    if not job_id:
        raise MaestroFehler("Maestro hat keinen Auftrag für das Hochskalieren angelegt: " + json.dumps(antwort)[:300])
    melden(f"Maestro skaliert hoch ({HOCHSKALIEREN.get(methode, methode)}), Auftrag {job_id} – beim ersten Mal lädt "
           "Maestro die FlashVSR-Gewichte herunter …")
    if video_sek:
        melden(f"Voraussichtliche Dauer: {zeiten.text(methode, video_sek)}"
               + (f" – Maestro rechnet in etwa {gesamt} Abschnitten, die Prozentanzeige beginnt bei jedem neu" if gesamt else ""))
    start, zuletzt, abschnitt, phase_alt = time.time(), "", 0, ""
    while time.time() - start < max_sekunden:
        d = _job_status(mcp, job_id)
        status = str(d.get("status") or "").lower()
        if status in FERTIG:
            dateien = [re.split(r"[\\/]", str(f))[-1] for f in (d.get("output_files") or [])]
            videos = [f for f in dateien if f.lower().endswith((".mp4", ".mov", ".mkv", ".webm"))]
            if not videos:
                raise MaestroFehler("Hochskalieren fertig, aber Maestro nennt keine Ausgabedatei.")
            dauer = time.time() - start
            melden(f"Hochskaliert in {int(dauer // 60)} min: {videos[-1]}")
            if video_sek and dauer > 60:
                zeiten.merken(methode, video_sek, dauer, abschnitte=abschnitt)
            return videos[-1]
        if status in FEHLER:
            raise MaestroFehler(f"Hochskalieren fehlgeschlagen: {d.get('error') or d.get('message') or status}")
        text = str(d.get("message") or d.get("phase") or status)
        jetzt, vorher = text.lower(), phase_alt.lower()
        # jeder Abschnitt beginnt mit "Caching" (ca. 10 s, kann zwischen zwei Abfragen liegen), dann "Denoising"
        if ("caching" in jetzt and "caching" not in vorher) or \
                ("denoising" in jetzt and "denoising" not in vorher and "caching" not in vorher):
            abschnitt += 1
        phase_alt = text
        if d.get("progress") is not None:
            text += f" – {d.get('progress')} %"
        if abschnitt and gesamt:
            text = f"Abschnitt {min(abschnitt, gesamt)} von ~{gesamt} · " + text
            if abschnitt > 1:
                rest = (time.time() - start) / (abschnitt - 1) * (gesamt - abschnitt + 1)
                text += f" · noch ca. {zeiten.dauer_text(rest)}"
        if text != zuletzt:
            melden("Hochskalieren: " + text)
            zuletzt = text
        time.sleep(warten)
    raise MaestroFehler(f"Hochskalieren dauert länger als {zeiten.dauer_text(max_sekunden)} – der Assistent wartet "
                        "nicht mehr. Maestro rechnet evtl. weiter: bitte in Maestro nachsehen.")


def _job_status(mcp, job_id: str) -> dict:
    """get_job; falls Maestro den Werkzeug-Auftrag dort nicht fuehrt: /api/v1/status/{job_id} (observe)."""
    import schutz
    try:
        d = mcp.aufruf("get_job", {"job_id": job_id}, timeout=60)
        if isinstance(d, dict) and d.get("status"):
            return d
    except MaestroFehler:
        pass
    antwort = mcp.aufruf("execute_operation", {"operation_id": schutz._op_id(mcp, "api.get_status_by_job_id"),
                                               "path_params": {"job_id": job_id}}, timeout=60)
    d = antwort.get("result", antwort) if isinstance(antwort, dict) else {}
    return d if isinstance(d, dict) else {}


def exportieren(cfg: dict, projekt: dict, ordner: Path, optionen: dict, mcp=None, melden=print) -> dict:
    """Fuehrt den Export aus. Rueckgabe {'video': Name, 'vorschaubild': Name|None, 'hochskaliert': Name|None}."""
    o = optionen_pruefen(optionen)
    quelle = o["quelle"] or next(iter(quellen(projekt, ordner)), "")
    if not quelle or not (ordner / quelle).is_file():
        raise MaestroFehler("Kein fertiges Video gefunden. Bitte zuerst „✂ Video … neu zusammenschneiden“.")
    ffmpeg = einblendung.ffmpeg_finden(cfg)
    if not ffmpeg:
        raise MaestroFehler("ffmpeg nicht gefunden (Einstellungen → ffmpeg-Pfad).")
    basis, hochskaliert = quelle, None
    if o["hochskalieren"] != "aus":
        if mcp is None:
            raise MaestroFehler("Für das Hochskalieren muss Maestro verbunden sein.")
        vorab = video_info(ffmpeg, ordner / quelle)
        hochskaliert = hochskalieren(mcp, quelle, o["hochskalieren"], melden, video_sek=float(vorab.get("dauer") or 0))
        basis = hochskaliert
    eingang = ordner / basis
    info = video_info(ffmpeg, eingang)
    if not info["breite"]:
        raise MaestroFehler(f"Video nicht lesbar: {basis}")
    vf, zb, zh = filter_bauen(o["format"], o["shorts_modus"], info["breite"], info["hoehe"], bool(hochskaliert))
    name = re.sub(r"[^\w-]+", "_", projekt.get("name") or "projekt").strip("_")
    profil = "shorts" if o["format"] == "shorts" else "youtube"
    ziel = ordner / f"{time.strftime('%Y-%m-%d-%Hh%Mm%Ss')}_{name}_export_{profil}_{zh if profil == 'youtube' else zb}p.mp4"
    befehl = [ffmpeg, "-hide_banner", "-y", "-i", str(eingang), "-filter_complex", f"[0:v]{vf}[v]", "-map", "[v]"]
    if info["ton"]:
        befehl += ["-map", "0:a:0"]
        if o["lautheit"]:
            befehl += ["-af", f"loudnorm=I={LAUTHEIT_LUFS}:TP=-1:LRA=11,aresample=48000"]
        befehl += ["-c:a", "aac", "-b:a", "320k", "-ar", "48000"]
    befehl += ["-c:v", "libx264", "-crf", "17", "-preset", "medium", "-pix_fmt", "yuv420p", "-r", "24",
               "-movflags", "+faststart", str(ziel)]
    schritte = [FORMATE[o["format"]] + (f" ({SHORTS_MODI[o['shorts_modus']]})" if o["format"] == "shorts" else ""),
                f"{zb}x{zh}"] + ([f"Lautheit {LAUTHEIT_LUFS} LUFS"] if o["lautheit"] and info["ton"] else [])
    melden("Exportiere: " + ", ".join(schritte) + " …")
    r = subprocess.run(befehl, capture_output=True, text=True, encoding="utf-8", errors="replace", timeout=3 * 3600)
    if r.returncode != 0 or not ziel.is_file():
        raise MaestroFehler("ffmpeg-Export fehlgeschlagen:\n" + "\n".join((r.stderr or "").strip().splitlines()[-6:]))
    bild = None
    if o["vorschaubild"]:
        sek = o["vorschau_sekunde"] if o["vorschau_sekunde"] is not None else max(0.0, info["dauer"] / 3)
        sek = min(sek, max(0.0, info["dauer"] - 0.1))
        bild = ziel.with_suffix(".jpg")
        b = subprocess.run([ffmpeg, "-hide_banner", "-y", "-ss", f"{sek:.2f}", "-i", str(ziel), "-frames:v", "1",
                            "-q:v", "2", str(bild)], capture_output=True, text=True, encoding="utf-8",
                           errors="replace", timeout=120)
        if b.returncode != 0 or not bild.is_file():
            melden("Hinweis: Vorschaubild konnte nicht erstellt werden.")
            bild = None
    ziel.with_suffix(".meta.json").write_text(json.dumps({
        "director_pipeline_id": projekt.get("job_id"), "director_artifact_kind": "joined",
        "erstellt_von": "Maestro Assistent AI", "export": {**o, "quelle": quelle, "hochskaliert": hochskaliert,
                                                         "groesse": f"{zb}x{zh}"},
    }, ensure_ascii=False, indent=1), encoding="utf-8")
    melden(f"Fertig: {ziel.name}" + (f" + Vorschaubild {bild.name}" if bild else ""))
    return {"video": ziel.name, "vorschaubild": bild.name if bild else None, "hochskaliert": hochskaliert,
            "groesse": f"{zb}x{zh}", "quelle": quelle}
