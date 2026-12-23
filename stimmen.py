"""Stimmen im fertigen Film angleichen: Jede Figur bekommt in allen Clips die Stimme aus ihrer Stimmprobe.

Nahtlose Clips beginnen mit einem Bild, dort nimmt H3 keine Stimmproben an und erfindet je Clip eine neue Stimme.
Maestros Werkzeug „Revoice“ (SeedVC) tauscht die Stimme im fertigen Ton und lässt Text, Betonung und Geräusche stehen.
Der ganze Film läuft einmal je Figur durch. Danach nimmt der Assistent für jede Dialogzeile die passende Fassung.
Wer wann spricht, steht im Prompt. Nur die Wechsel zwischen zwei Figuren werden im Ton gesucht, der Nutzer kann sie ändern."""
from __future__ import annotations

import array
import itertools
import json
import re
import subprocess
import tempfile
import time
from pathlib import Path

import einblendung
import export
import galerie
import handlung
import nachbearbeitung
import planer
import protokoll
import schutz
import steckbrief
from mcp_client import MaestroFehler
from zustand import AKTUELL, CONFIG, mcp, melden, ollama

OP = "api.post_tools_revoice"
RATE, RASTER = 16000, .02   # Abtastrate und Länge eines Messpunkts in Sekunden
MAX_SEKUNDEN = 1800


def _msg(de: str, en: str) -> str:
    return handlung.msg(de, en)


def proben(projekt: dict) -> dict[str, Path]:
    return {b["label"]: Path(b["stimme"]) for b in projekt.get("bilder") or []
            if b.get("label") and b.get("stimme") and Path(b["stimme"]).is_file()}


def dialog(prompt: str, namen: list[str]) -> list[dict]:
    """[{name, text}] in Sprechreihenfolge."""
    aus, pos = [], 0
    for m in re.finditer(r"<d>\s*(?:\[[^\]]*\])?\s*(.*?)</d>", prompt, re.S):
        davor = prompt[pos:m.start()]
        treffer = [(t.start(), n) for n in namen for t in re.finditer(rf"(?<![\w-]){re.escape(n)}\s*\(S\d+\)", davor, re.I)]
        aus.append({"name": max(treffer)[1] if treffer else "", "text": " ".join(m[1].split())})
        pos = m.end()
    return aus


def _zeilen(projekt: dict) -> list[list[dict]]:
    namen = [n for n in [*planer.namen(projekt), *steckbrief.nebenfiguren(projekt)] if n]
    return [dialog(p["video_prompt"], namen) for p in projekt.get("prompts") or []]


def quelle(projekt: dict) -> str:
    """Neuester Schnitt mit den ursprünglichen Stimmen."""
    ordner = galerie.ordner(CONFIG)
    for s in reversed(projekt.get("schnitte") or []):
        name = s.get("stimmen_aus") or s.get("datei")
        if name and (ordner / name).is_file():
            return name
    return next(iter(export.quellen(projekt, ordner)), "")


def pegel(ffmpeg: str, datei: Path) -> list[float]:
    """Lautstärke je 20 ms, 0 bis 1."""
    r = subprocess.run([ffmpeg, "-hide_banner", "-v", "error", "-i", str(datei), "-vn", "-ac", "1", "-ar", str(RATE), "-f", "s16le", "-"],
                       capture_output=True, timeout=300)
    if r.returncode or not r.stdout:
        raise MaestroFehler(_msg("Der Film hat keinen lesbaren Ton.", "The film has no readable audio."))
    a = array.array("h")
    a.frombytes(r.stdout[:len(r.stdout) // 2 * 2])
    n = int(RATE * RASTER)
    return [(sum(x * x for x in a[i:i + n:2]) / (n / 2)) ** .5 / 32768 for i in range(0, len(a) - n + 1, n)]


def wechsel(werte: list[float], laengen: list[int]) -> list[float]:
    """Grenzen (Sekunden) zwischen aufeinanderfolgenden Zeilen eines Clips. laengen = Zeichen je Zeile.
    Gesucht sind lange Pausen, die zugleich ungefähr zur Länge der Texte passen."""
    if len(laengen) < 2 or not werte:
        return []
    schwelle = max(.012, sorted(werte)[int(len(werte) * .9)] * .12)
    laut = [w > schwelle for w in werte]
    pausen, i = [], 0
    while i < len(laut):
        j = i
        while j < len(laut) and laut[j] == laut[i]:
            j += 1
        if not laut[i] and i and j < len(laut) and (j - i) * RASTER >= .12:
            pausen.append((i, j))
        i = j
    gesamt, noetig = max(1, sum(laut)), len(laengen) - 1
    pausen = sorted(sorted(pausen, key=lambda p: p[0] - p[1])[:14])
    if len(pausen) < noetig:   # durchgesprochen: nach Textlänge teilen
        return [round(sum(laengen[:k + 1]) / sum(laengen) * len(werte) * RASTER, 2) for k in range(noetig)]
    summe = list(itertools.accumulate(laut, initial=0))

    def kosten(wahl):
        grenzen = [0, *[(a + b) // 2 for a, b in wahl], len(laut)]
        soll = [gesamt * n / sum(laengen) for n in laengen]
        ist = [summe[b] - summe[a] for a, b in zip(grenzen, grenzen[1:])]
        return sum((x - s) ** 2 / s for x, s in zip(ist, soll)) / gesamt - 3 * sum(b - a for a, b in wahl) / len(laut)
    beste = min(itertools.combinations(pausen, noetig), key=kosten)
    return [round((a + b) / 2 * RASTER, 2) for a, b in beste]


def vorschlag(projekt: dict) -> dict:
    """{moeglich, grund, quelle, zeilen: [{clip, name, text, von, probe}]}"""
    namen = proben(projekt)
    alle = _zeilen(projekt)
    datei = quelle(projekt) if projekt.get("art") == "kurzfilm" else ""
    ffmpeg = einblendung.ffmpeg_finden(CONFIG)
    grund = ""
    if projekt.get("art") != "kurzfilm" or not any(alle):
        grund = _msg("In diesem Film spricht niemand.", "Nobody speaks in this film.")
    elif not datei:
        grund = _msg("Es gibt noch keinen fertigen Film.", "There is no finished film yet.")
    elif not ffmpeg:
        grund = "ffmpeg nicht gefunden (Einstellungen → ffmpeg-Pfad)."
    elif not any(z["name"] in namen for c in alle for z in c):
        grund = _msg("Keine sprechende Figur hat eine Stimmprobe. Ordne sie bei der Besetzung zu.",
                     "No speaking character has a voice sample. Assign one in the cast.")
    if grund:
        return {"moeglich": False, "grund": grund, "zeilen": [], "hinweis": bool(datei and any(alle))}
    pfad = galerie.ordner(CONFIG) / datei
    werte = pegel(ffmpeg, pfad)
    dauern = [nachbearbeitung.clip_dauer(projekt, i) for i in range(len(alle))]
    # Weiche Übergänge verkürzen den Film an jeder Naht gleich
    ueberlappt = max(0.0, sum(dauern) - len(werte) * RASTER) / max(1, len(dauern) - 1)
    aus, start = [], 0.0
    for ci, zeilen in enumerate(alle):
        teil = werte[int(start / RASTER):int((start + dauern[ci]) / RASTER)]
        grenzen = [0.0, *wechsel(teil, [max(1, len(z["text"])) for z in zeilen])]
        aus += [{"clip": ci + 1, "name": z["name"], "text": z["text"], "von": round(start + g, 2), "probe": z["name"] in namen}
                for z, g in zip(zeilen, grenzen)]
        start += dauern[ci] - ueberlappt
    alt = projekt.get("stimmen_schnitt") or {}
    if alt.get("quelle") == datei and len(alt.get("von") or []) == len(aus):   # eigene Korrekturen behalten
        for z, v in zip(aus, alt["von"]):
            z["von"] = v
    return {"moeglich": True, "grund": "", "quelle": datei, "dauer": round(len(werte) * RASTER, 2), "zeilen": aus,
            "fertig": next((s["datei"] for s in reversed(projekt.get("schnitte") or []) if s.get("stimmen_aus") == datei), "")}


def pruefen(projekt: dict, von: list) -> dict:
    v = vorschlag(projekt)
    if not v["moeglich"]:
        raise MaestroFehler(v["grund"])
    try:
        zeiten = [round(float(x), 2) for x in von]
    except (TypeError, ValueError):
        zeiten = []
    if len(zeiten) != len(v["zeilen"]) or any(b <= a for a, b in zip(zeiten, zeiten[1:])) or not all(0 <= x < v["dauer"] for x in zeiten):
        raise MaestroFehler(_msg("Die Zeiten müssen aufsteigen und im Film liegen.", "Times must ascend and lie within the film."))
    for z, x in zip(v["zeilen"], zeiten):
        z["von"] = x
    return v


def _revoice(datei: str, name: str, probe: Path) -> str:
    """Ganzen Film mit einer Stimme. Rückgabe: Dateiname im Ausgabeordner."""
    asset = planer.hochladen(mcp(), probe, melden)
    antwort = mcp().aufruf("execute_operation", {
        "operation_id": schutz._op_id(mcp(), OP), "request_id": planer.neue_request_id("revoice"),
        "body": {"video_path": datei, "voice_ref_paths": [asset], "mode": "single", "workspace": "default"}}, timeout=120)
    erg = antwort.get("result", antwort) if isinstance(antwort, dict) else {}
    job = (erg or {}).get("job_id")
    if not job:
        raise MaestroFehler(_msg("Maestro hat den Stimmentausch nicht angenommen: ", "Maestro did not accept the voice change: ") + json.dumps(antwort)[:300])
    start, zuletzt, ausfall = time.time(), "", 0
    while time.time() - start < MAX_SEKUNDEN:
        try:
            d = export._job_status(mcp(), job)
            ausfall = 0
        except MaestroFehler:
            ausfall += 1
            if ausfall > 10:
                raise
            time.sleep(3)
            continue
        status = str(d.get("status") or "").lower()
        if status in export.FERTIG:
            namen = [re.split(r"[\\/]", str(f))[-1] for f in d.get("output_files") or []]
            if not namen or not (galerie.ordner(CONFIG) / namen[-1]).is_file():
                raise MaestroFehler(_msg("Der Stimmentausch ist fertig, aber die Datei fehlt.", "The voice change finished but its file is missing."))
            return namen[-1]
        if status in export.FEHLER:
            raise MaestroFehler(_msg("Stimmentausch fehlgeschlagen: ", "Voice change failed: ") + str(d.get("error") or d.get("message") or status))
        text = _msg(f"Stimme von {name} wird angeglichen …", f"Matching the voice of {name} …")
        if text != zuletzt:
            melden(text)
            zuletzt = text
        time.sleep(3)
    raise MaestroFehler(_msg("Der Stimmentausch dauert zu lange. Bitte in Maestro nachsehen.", "The voice change takes too long. Please check Maestro."))


def abschnitte(zeilen: list[dict], dauer: float) -> list[tuple[float, float, str]]:
    """[(von, bis, Figur oder "")] lückenlos. Leer heißt: Original behalten."""
    aus = []
    for i, z in enumerate(zeilen):
        a = 0.0 if not i else z["von"]
        b = zeilen[i + 1]["von"] if i + 1 < len(zeilen) else dauer
        name = z["name"] if z["probe"] else ""
        if aus and aus[-1][2] == name:
            aus[-1] = (aus[-1][0], b, name)
        else:
            aus.append((a, b, name))
    return aus


def inseln(werte: list[float], luecke: float = .24) -> list[tuple[int, int]]:
    """Zusammenhängende laute Stellen [(von, bis)] in Messpunkten."""
    if not werte:
        return []
    schwelle, aus = max(.012, sorted(werte)[int(len(werte) * .9)] * .12), []
    for i, w in enumerate(werte):
        if w <= schwelle:
            continue
        if aus and (i - aus[-1][1]) * RASTER < luecke:
            aus[-1] = (aus[-1][0], i + 1)
        else:
            aus.append((i, i + 1))
    return aus


def lautstaerke(vorher: list[float], nachher: list[float]) -> str:
    """Ausdruck für den Filter „volume“: Jede laute Stelle wird wieder so laut wie im Original.
    Revoice liefert die Stimmen leiser, im Batman-Film 12 bis 19 dB, je Zeile verschieden (23.12.2026)."""
    n = min(len(vorher), len(nachher))

    def kraft(w, a, b):
        return (sum(x * x for x in w[a:b]) / max(1, b - a)) ** .5

    def faktor(a, b):
        return min(12.0, max(.5, kraft(vorher, a, b) / max(1e-5, kraft(nachher, a, b))))
    stellen = inseln(vorher[:n])
    if not stellen:
        return "1"
    # Dazwischen nur leicht anheben, sonst rauscht es
    grund = min(2.0, min(faktor(a, b) for a, b in stellen))
    teile, davor = [f"{grund:.3f}"], 0
    for i, (a, b) in enumerate(stellen):
        # Die Grenzen liegen in der Pause, höchstens 0,12 s neben der Stelle
        danach = stellen[i + 1][0] if i + 1 < len(stellen) else n
        von, bis = max((davor + a) / 2, a - 6), min((b + danach) / 2, b + 6)
        teile.append(f"between(t,{von * RASTER:.3f},{bis * RASTER - .001:.3f})*{faktor(a, b) - grund:.3f}")
        davor = b
    return "+".join(teile)


def mischen(ffmpeg: str, film: Path, stimmen: dict[str, Path], teile: list[tuple[float, float, str]], ziel: Path) -> None:
    eingang = [film, *stimmen.values()]
    nr = {"": 0, **{n: i + 1 for i, n in enumerate(stimmen)}}
    f = []
    for i, (a, b, name) in enumerate(teile):
        blenden = ("" if not i else ",afade=t=in:d=0.015") + ("" if i == len(teile) - 1 else f",afade=t=out:st={max(0, b - a - .015):.3f}:d=0.015")
        # Das letzte Stück läuft bis zum Filmende, apad gleicht Rundungen aus
        f.append(f"[{nr[name]}:a:0]aresample=48000,aformat=sample_fmts=fltp:channel_layouts=stereo,apad,"
                 f"atrim={a:.3f}:{b:.3f},asetpts=PTS-STARTPTS{blenden}[s{i}]")
    f.append("".join(f"[s{i}]" for i in range(len(teile))) + f"concat=n={len(teile)}:v=0:a=1[a]")
    befehl = []
    for e in eingang:
        befehl += ["-i", str(e)]
    with tempfile.TemporaryDirectory() as t:
        roh = Path(t) / "roh.wav"
        _ffmpeg(ffmpeg, [*befehl, "-filter_complex", ";".join(f), "-map", "[a]", "-c:a", "pcm_f32le", str(roh)], roh)
        gleich_laut(ffmpeg, film, roh, ziel)


def gleich_laut(ffmpeg: str, film: Path, ton: Path, ziel: Path) -> None:
    """Bild aus „film“, Ton aus „ton“, so laut wie der Ton von „film“."""
    v = lautstaerke(pegel(ffmpeg, film), pegel(ffmpeg, ton))
    _ffmpeg(ffmpeg, ["-i", str(film), "-i", str(ton), "-filter_complex",
                     f"[1:a:0]asetnsamples=n=240,volume='{v}':eval=frame,alimiter=limit=0.95:level=0[a]", "-map", "0:v:0", "-map", "[a]",
                     "-c:v", "copy", "-c:a", "aac", "-b:a", "256k", "-ar", "48000", "-movflags", "+faststart", str(ziel)], ziel)


def _ffmpeg(ffmpeg: str, befehl: list[str], ziel: Path) -> None:
    r = subprocess.run([ffmpeg, "-hide_banner", "-v", "error", "-y", *befehl], capture_output=True, text=True,
                       encoding="utf-8", errors="replace", timeout=900)
    if r.returncode or not ziel.is_file():
        raise MaestroFehler(_msg("Der Ton ließ sich nicht zusammensetzen: ", "Could not assemble the audio: ") + (r.stderr or "")[-300:])


def angleichen(v: dict) -> None:
    """Hintergrundaufgabe. v kommt aus pruefen()."""
    p, ordner, ffmpeg = AKTUELL, galerie.ordner(CONFIG), einblendung.ffmpeg_finden(CONFIG)
    probe = proben(p)
    # Fertige Fassungen behalten: Nach einer geänderten Grenze wird nur neu gemischt
    stand = p.get("stimmen_schnitt") or {}
    teile = stand.get("teile") if stand.get("quelle") == v["quelle"] else {}
    p["stimmen_schnitt"] = stand = {"quelle": v["quelle"], "von": [z["von"] for z in v["zeilen"]], "teile": dict(teile or {})}
    fassungen = {}
    for name in dict.fromkeys(z["name"] for z in v["zeilen"] if z["probe"]):
        s = probe[name].stat()
        merk = f"{probe[name]}|{s.st_size}|{int(s.st_mtime)}"
        da = stand["teile"].get(name) or {}
        if da.get("probe") != merk or not (ordner / str(da.get("datei"))).is_file():
            lage = schutz.maestro_lage(mcp())
            if lage["auftraege"] or lage["belegt"]:
                raise MaestroFehler("Maestro arbeitet gerade. Bitte warten, bis der laufende Auftrag fertig ist.")
            try:
                ollama().entladen()
            except Exception:
                pass
            melden(_msg(f"Stimme von {name} wird angeglichen. Beim ersten Mal lädt Maestro dafür Modelle herunter …",
                        f"Matching the voice of {name}. Maestro downloads models for this the first time …"))
            da = stand["teile"][name] = {"probe": merk, "datei": _revoice(v["quelle"], name, probe[name])}
            planer.projekt_speichern(p)
        fassungen[name] = ordner / da["datei"]
    melden(_msg("Ton wird zusammengesetzt …", "Assembling the audio …"))
    name = re.sub(r"[^\w-]+", "_", p.get("name") or "film").strip("_")
    ziel = ordner / f"{time.strftime('%Y-%m-%d-%Hh%Mm%Ss')}_{name}_stimmen.mp4"
    mischen(ffmpeg, ordner / v["quelle"], fassungen, abschnitte(v["zeilen"], v["dauer"]), ziel)
    p.setdefault("schnitte", []).append({"datei": ziel.name, "zeit": time.time(), "nachdrehs": [], "stimmen_aus": v["quelle"]})
    protokoll.eintragen(p, "schnitt", f"Stimmen angeglichen: {ziel.name}", figuren=list(fassungen))
    planer.projekt_speichern(p)
    melden(_msg("Fertig: ", "Done: ") + ziel.name)
