"""Galerie: listet Maestros fertige Videos/Bilder direkt aus dem Ausgabeordner."""
from __future__ import annotations

import json
import os
import subprocess
from datetime import datetime
from pathlib import Path

VIDEO = {".mp4", ".webm", ".mkv", ".mov"}
BILD = {".png", ".jpg", ".jpeg", ".webp"}
MIME = {".mp4": "video/mp4", ".webm": "video/webm", ".mkv": "video/x-matroska", ".mov": "video/quicktime",
        ".mp3": "audio/mpeg", ".wav": "audio/wav", ".flac": "audio/flac", ".m4a": "audio/mp4", ".ogg": "audio/ogg",
        ".png": "image/png", ".jpg": "image/jpeg", ".jpeg": "image/jpeg", ".webp": "image/webp"}


def ordner(cfg: dict) -> Path:
    eigen = (cfg.get("ausgabe_ordner") or "").strip()
    return Path(eigen) if eigen else Path(cfg["maestro_app_ordner"]) / "outputs"


def _meta(datei: Path) -> dict:
    for kandidat in (datei.with_suffix(".meta.json"), datei.with_suffix(datei.suffix + ".json"),
                     datei.with_suffix(".json")):
        if kandidat.is_file():
            try:
                return json.loads(kandidat.read_text(encoding="utf-8"))
            except (OSError, json.JSONDecodeError):
                return {}
    return {}


def _clip_nr(meta: dict, params: dict) -> int | None:
    """Clip-Nummer (ab 1) aus Maestros Infodatei; None, wenn Maestro keine notiert hat."""
    for wert in (meta.get("director_clip_index"), params.get("_director_clip_index")):
        if isinstance(wert, int) and not isinstance(wert, bool) and wert >= 0:
            return wert + 1
        if isinstance(wert, str) and wert.isdigit():
            return int(wert) + 1
    return None


def liste(cfg: dict, meine_pipelines: dict[str, str], max_anzahl: int = 300,
          clip_titel: dict[str, dict[int, str]] | None = None) -> dict:
    """meine_pipelines: Pipeline-ID -> Projektname; clip_titel: Pipeline-ID -> {Clip-Nr: Titel}"""
    clip_titel = clip_titel or {}
    wurzel = ordner(cfg)
    if not wurzel.is_dir():
        return {"ordner": str(wurzel), "vorhanden": False, "dateien": []}
    eintraege = []
    with os.scandir(wurzel) as it:
        for e in it:
            if not e.is_file():
                continue
            endung = Path(e.name).suffix.lower()
            if endung not in VIDEO and endung not in BILD:
                continue
            st = e.stat()
            eintraege.append((st.st_mtime, e.name, st.st_size, endung))
    eintraege.sort(reverse=True)
    dateien = []
    for mtime, name, groesse, endung in eintraege[:max_anzahl]:
        meta = _meta(wurzel / name)
        params = meta.get("params") if isinstance(meta.get("params"), dict) else {}
        pid = str(meta.get("director_pipeline_id") or params.get("_director_pipeline_id") or "")
        art = meta.get("director_artifact_kind") or ""
        nr = None if art == "joined" or endung not in VIDEO else _clip_nr(meta, params)
        dateien.append({
            "clip_nr": nr,
            "clip_titel": (clip_titel.get(pid) or {}).get(nr, "") if nr else "",
            "name": name,
            "typ": "video" if endung in VIDEO else "bild",
            "groesse_mb": round(groesse / 1024 / 1024, 1),
            "datum": datetime.fromtimestamp(mtime).strftime("%d.%m.%Y %H:%M"),
            "pipeline": pid,
            "projekt": meine_pipelines.get(pid, ""),
            "komplett": art == "joined",
            "art": ("Export · " + ("Shorts" if (meta.get("export") or {}).get("format") == "shorts" else "YouTube")
                    + " " + str((meta.get("export") or {}).get("groesse") or "")) if isinstance(meta.get("export"), dict)
                   else {"joined": "Komplettes Video", "clip": "Clip"}.get(art, "Clip" if pid else ""),
        })
    # Mehrere Fassungen desselben Clips (Neu drehen): die neueste ist die aktuelle
    gesehen = set()
    for d in dateien:  # neueste zuerst
        if d["clip_nr"] and d["pipeline"]:
            schluessel = (d["pipeline"], d["clip_nr"])
            d["aeltere_fassung"] = schluessel in gesehen
            gesehen.add(schluessel)
    # v1.24.1: neueste Fassung eines mehrfach gedrehten Clips = nachgedreht
    anzahl = {}
    for d in dateien:
        if d.get("clip_nr") and d.get("pipeline"):
            anzahl[(d["pipeline"], d["clip_nr"])] = anzahl.get((d["pipeline"], d["clip_nr"]), 0) + 1
    for d in dateien:
        d["nachgedreht"] = bool(d.get("clip_nr") and d.get("pipeline") and not d.get("aeltere_fassung")
                                and anzahl.get((d["pipeline"], d["clip_nr"]), 0) > 1)
    return {"ordner": str(wurzel), "vorhanden": True, "dateien": dateien}


def neue_videos(cfg: dict, seit: float) -> list[str]:
    """Videos, die seit dem Render-Start im Ausgabeordner entstanden sind (aelteste zuerst).
    Maestro schreibt jeden fertigen Clip sofort dorthin, die Infodateien erst ganz am Ende."""
    wurzel = ordner(cfg)
    if not wurzel.is_dir() or not seit:
        return []
    treffer = []
    with os.scandir(wurzel) as it:
        for e in it:
            if e.is_file() and Path(e.name).suffix.lower() in VIDEO:
                mtime = e.stat().st_mtime
                if mtime >= seit - 5:
                    treffer.append((mtime, e.name))
    return [n for _, n in sorted(treffer)]


def pfad(cfg: dict, name: str) -> Path | None:
    """Nur Dateinamen direkt im Ausgabeordner sind erlaubt."""
    if not name or "/" in name or "\\" in name or name in (".", ".."):
        return None
    p = ordner(cfg) / name
    if p.suffix.lower() not in VIDEO | BILD or not p.is_file():
        return None
    return p


def im_explorer_zeigen(p: Path) -> None:
    if os.name == "nt":
        subprocess.Popen(["explorer", "/select,", str(p)])
    else:
        subprocess.Popen(["xdg-open", str(p.parent)])


def _papierkorb_windows(pfade: list[Path]) -> bool:
    """Dateien in den Windows-Papierkorb verschieben (wiederherstellbar)."""
    import ctypes
    from ctypes import wintypes

    class SHFILEOPSTRUCTW(ctypes.Structure):
        _fields_ = [("hwnd", wintypes.HWND), ("wFunc", wintypes.UINT), ("pFrom", wintypes.LPCWSTR),
                    ("pTo", wintypes.LPCWSTR), ("fFlags", ctypes.c_uint16), ("fAnyOperationsAborted", wintypes.BOOL),
                    ("hNameMappings", ctypes.c_void_p), ("lpszProgressTitle", wintypes.LPCWSTR)]
    FO_DELETE, FOF_ALLOWUNDO, FOF_NOCONFIRMATION, FOF_SILENT, FOF_NOERRORUI = 3, 0x40, 0x10, 0x4, 0x400
    quelle = "\0".join(str(p) for p in pfade) + "\0\0"
    op = SHFILEOPSTRUCTW(None, FO_DELETE, quelle, None,
                         FOF_ALLOWUNDO | FOF_NOCONFIRMATION | FOF_SILENT | FOF_NOERRORUI, False, None, None)
    return ctypes.windll.shell32.SHFileOperationW(ctypes.byref(op)) == 0 and not op.fAnyOperationsAborted


def loeschen(cfg: dict, name: str) -> dict:
    """Video/Bild samt Infodatei loeschen: unter Windows in den Papierkorb, sonst in den Ordner _papierkorb."""
    p = pfad(cfg, name)
    if not p:
        raise FileNotFoundError("Datei nicht gefunden.")
    dateien = [p] + [k for k in (p.with_suffix(".meta.json"), p.with_suffix(p.suffix + ".json"), p.with_suffix(".json"))
                     if k.is_file()]
    try:
        im_korb = os.name == "nt" and _papierkorb_windows(dateien)
    except Exception:
        im_korb = False
    if im_korb and not p.exists():
        return {"ok": True, "wohin": "Papierkorb", "dateien": [d.name for d in dateien]}
    korb = ordner(cfg) / "_papierkorb"
    korb.mkdir(exist_ok=True)
    for d in dateien:
        ziel = korb / d.name
        n = 2
        while ziel.exists():
            ziel = korb / f"{d.stem}_{n}{d.suffix}"
            n += 1
        d.replace(ziel)
    return {"ok": True, "wohin": str(korb), "dateien": [d.name for d in dateien]}


def bild_loeschen(cfg: dict, pfad_text: str) -> dict:
    """Referenzbild aus dem Medienordner loeschen (Papierkorb bzw. Ordner _papierkorb)."""
    wurzel = Path(cfg["medien_ordner"]).resolve()
    p = Path(pfad_text or "")
    if not p.is_file():
        raise FileNotFoundError("Bild nicht gefunden.")
    p = p.resolve()
    if wurzel not in p.parents or p.suffix.lower() not in {".png", ".jpg", ".jpeg", ".webp"}:
        raise PermissionError("Nur Bilder im Medienordner können gelöscht werden.")
    try:
        im_korb = os.name == "nt" and _papierkorb_windows([p])
    except Exception:
        im_korb = False
    if im_korb and not p.exists():
        return {"ok": True, "wohin": "Papierkorb", "name": p.name}
    korb = wurzel / "_papierkorb"
    korb.mkdir(exist_ok=True)
    ziel, n = korb / p.name, 2
    while ziel.exists():
        ziel = korb / f"{p.stem}_{n}{p.suffix}"
        n += 1
    p.replace(ziel)
    return {"ok": True, "wohin": str(korb), "name": p.name}


def _mp4_kommentar(datei: Path) -> dict:
    """Videodaten überspringen, nur den begrenzten JSON-Kommentar lesen."""
    try:
        with datei.open("rb") as f:
            ende = os.fstat(f.fileno()).st_size
            budget = 8192
            # ISO BMFF: iTunes-Kommentar, meta und data haben eigene Header.
            for ziel in (b"moov", b"udta", b"meta", b"ilst", b"\xa9cmt", b"data"):
                while f.tell() + 8 <= ende and budget:
                    budget -= 1
                    start = f.tell()
                    kopf = f.read(8)
                    laenge = int.from_bytes(kopf[:4], "big")
                    if laenge == 1:
                        laenge = int.from_bytes(f.read(8), "big")
                    elif laenge == 0:
                        laenge = ende - start
                    if not f.tell() <= start + laenge <= ende:
                        return {}
                    if kopf[4:] == ziel:
                        ende = start + laenge
                        if ziel == b"meta":
                            f.seek(4, 1)
                        break
                    f.seek(start + laenge)
                else:
                    return {}
            f.seek(8, 1)
            rest = ende - f.tell()
            if 0 < rest <= 2_000_000:
                daten = json.loads(f.read(rest))
                return daten if isinstance(daten, dict) else {}
    except (OSError, ValueError, RecursionError):
        pass
    return {}


def _fenster(daten: dict) -> list:
    details = daten.get("model_details")
    traces = daten.get("h3_reference_handoffs") or (
        details.get("h3_reference_handoffs") if isinstance(details, dict) else None)
    if not isinstance(traces, list):
        return []

    def text(row, key):
        value = row.get(key)
        return value if isinstance(value, str) else ""

    result = []
    for i, trace in enumerate(traces, 1):
        if not isinstance(trace, dict) or trace.get("stage") != "runtime":
            continue
        scope = trace.get("voice_scope")
        scope = scope if isinstance(scope, dict) else {}
        rows = trace.get("dialogue_bindings")
        dialog = []
        for row in rows if isinstance(rows, list) else []:
            if isinstance(row, dict):
                dialog.append({key: text(row, key) for key in
                               ("name", "local_speaker", "compiled_subject", "audio_label",
                                "binding_status", "text")})
        index = trace.get("window_index")
        result.append({"nr": index if type(index) is int and index > 0 else i,
                       "prompt": text(trace, "compiled_prompt"), "dialog": dialog,
                       **{k: scope[k] for k in ("voice_kept", "voice_total", "voice_omitted")
                          if type(scope.get(k)) is int}})
    return result


def promptbericht(cfg: dict, name: str) -> dict:
    """Nur Anzeigedaten weitergeben, keine Dateipfade oder Stimmprüfsummen."""
    leer = {"prompt": ""}
    datei = pfad(cfg, name)
    if not datei or datei.suffix.lower() != ".mp4" or datei.is_symlink() or ":" in name:
        return leer
    daten = _mp4_kommentar(datei)
    prompt = daten.get("prompt")
    result = {"prompt": prompt if isinstance(prompt, str) else ""}
    fenster = _fenster(daten)
    quelle = "MP4"
    if not fenster:
        for meta in (datei.with_suffix(".meta.json"), datei.with_suffix(".mp4.json"),
                     datei.with_suffix(".json")):
            try:
                if meta.is_symlink() or not meta.is_file() or meta.stat().st_size > 2_000_000:
                    continue
                side = json.loads(meta.read_bytes())
                if not isinstance(side, dict):
                    continue
                if side.get("seed") is not None and daten.get("seed") is not None and side["seed"] != daten["seed"]:
                    continue
                fenster = _fenster(side)
                if fenster:
                    quelle = "JSON"
                    break
            except (OSError, ValueError, RecursionError):
                continue
    if fenster:
        result.update(fenster=fenster, quelle=quelle)
    return result


def renderprompt(cfg: dict, name: str) -> str:
    return promptbericht(cfg, name)["prompt"]
