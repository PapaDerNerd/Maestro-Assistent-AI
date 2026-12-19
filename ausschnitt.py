"""Song-Abschnitte auswaehlen (seit 1.7.0).

Maestro plant immer den ganzen Song. Damit nur bestimmte Abschnitte gerendert werden, schneidet der
Assistent die gewaehlten Abschnitte mit ffmpeg aus dem Song (kurze Blende an den Nahtstellen) und gibt
Maestro diesen Zusammenschnitt. Bild und Ton passen dadurch automatisch zusammen.
Liedtext-Zeiten werden aus der Whisper-Analyse des ganzen Songs auf den Zusammenschnitt umgerechnet.
"""
from __future__ import annotations

import hashlib
import subprocess
from pathlib import Path

import einblendung

BLENDE = 0.04  # Sekunden Ein-/Ausblendung an jeder Naht (verhindert Knackser)


def abschnitte_aus_fenster(fenster: list[dict]) -> list[dict]:
    """Aufeinanderfolgende Maestro-Clips mit gleichem Abschnitt zusammenfassen."""
    aus: list[dict] = []
    for f in fenster:
        label = str(f.get("section_label") or "").strip() or "Teil"
        a, e = float(f.get("start_seconds") or 0), float(f.get("end_seconds") or 0)
        if aus and aus[-1]["label"] == label and abs(aus[-1]["ende"] - a) < 0.3:
            aus[-1]["ende"] = e
            aus[-1]["clips"] += 1
            aus[-1]["energie"] = aus[-1]["energie"] or str(f.get("energy") or "")
        else:
            aus.append({"label": label, "start": a, "ende": e, "clips": 1, "energie": str(f.get("energy") or "")})
    zaehler: dict[str, int] = {}
    for i, x in enumerate(aus, start=1):
        x["nr"] = i
        zaehler[x["label"]] = zaehler.get(x["label"], 0) + 1
        x["name"] = f"{x['label'].capitalize()} {zaehler[x['label']]}" if sum(1 for y in aus if y["label"] == x["label"]) > 1 \
            else x["label"].capitalize()
        x["start"], x["ende"] = round(x["start"], 2), round(x["ende"], 2)
    return aus


def zusammenfassen(bereiche: list) -> list[tuple[float, float]]:
    """Bereiche sortieren und direkt aneinanderliegende verbinden."""
    liste = sorted((float(a), float(e)) for a, e in bereiche if float(e) - float(a) > 0.2)
    aus: list[list[float]] = []
    for a, e in liste:
        if aus and a <= aus[-1][1] + 0.05:
            aus[-1][1] = max(aus[-1][1], e)
        else:
            aus.append([a, e])
    return [(round(a, 3), round(e, 3)) for a, e in aus]


def schneiden(cfg: dict, quelle: Path, bereiche: list[tuple[float, float]], ordner: Path) -> Path:
    ffmpeg = einblendung.ffmpeg_finden(cfg)
    if not ffmpeg:
        raise RuntimeError("ffmpeg wurde nicht gefunden – nötig zum Ausschneiden der Abschnitte. "
                           "Pfad in den Einstellungen eintragen.")
    kennung = hashlib.sha256(quelle.read_bytes()[:2_000_000] + repr((quelle.stat().st_size, bereiche)).encode()).hexdigest()[:12]
    ordner.mkdir(parents=True, exist_ok=True)
    ziel = ordner / f"{quelle.stem}_auswahl_{kennung}.wav"
    if ziel.is_file() and ziel.stat().st_size > 1000:
        return ziel
    teile, namen = [], []
    for i, (a, e) in enumerate(bereiche):
        d = e - a
        teile.append(f"[0:a]atrim=start={a:.3f}:end={e:.3f},asetpts=PTS-STARTPTS,"
                     f"afade=t=in:st=0:d={BLENDE},afade=t=out:st={max(0.0, d - BLENDE):.3f}:d={BLENDE}[a{i}]")
        namen.append(f"[a{i}]")
    graph = ";".join(teile) + ";" + "".join(namen) + f"concat=n={len(bereiche)}:v=0:a=1[aus]"
    r = subprocess.run([ffmpeg, "-hide_banner", "-y", "-i", str(quelle), "-filter_complex", graph, "-map", "[aus]",
                        "-c:a", "pcm_s16le", str(ziel)], capture_output=True, text=True, encoding="utf-8",
                       errors="replace", timeout=600)
    if r.returncode != 0 or not ziel.is_file():
        raise RuntimeError("ffmpeg konnte die Abschnitte nicht ausschneiden: " + (r.stderr or "")[-500:])
    return ziel


def zeiten_umrechnen(zeilen: list[dict], bereiche: list[tuple[float, float]]) -> list[dict]:
    """Liedzeilen mit Zeiten im ganzen Song -> Zeiten im Zusammenschnitt. Zeilen ausserhalb fallen weg."""
    aus, versatz = [], 0.0
    for a, e in bereiche:
        for z in zeilen:
            s = z.get("start")
            if s is None or not (a <= s < e):
                continue
            neu = dict(z)
            neu["start"] = round(s - a + versatz, 2)
            if z.get("ende") is not None:
                neu["ende"] = round(min(z["ende"], e) - a + versatz, 2)
            aus.append(neu)
        versatz += e - a
    return aus


def abschnitte_aus_text(suno_abschnitte: list[dict], zeilen: list[dict], dauer: float) -> list[dict]:
    """Abschnitte aus dem Suno-Text + Whisper-Zeiten (viel genauer als Maestros Beat-Analyse).

    suno_abschnitte: aus suno.zerlegen (mit 'name', 'typ', 'tag', 'zeilen')
    zeilen: Ausrichtung des ganzen Songs (mit 'abschnitt', 'start', 'ende', 'sicher', 'geschaetzt')
    """
    if not suno_abschnitte or not dauer:
        return []
    zeiten = {}
    for z in zeilen:
        if z.get("start") is None:
            continue
        t = zeiten.setdefault(z["abschnitt"], {"a": z["start"], "e": z.get("ende") or z["start"], "sicher": 0, "n": 0})
        t["a"], t["e"] = min(t["a"], z["start"]), max(t["e"], z.get("ende") or z["start"])
        t["n"] += 1
        t["sicher"] += 1 if z.get("sicher") else 0
    roh = []
    for s in suno_abschnitte:
        t = zeiten.get(s["name"])
        roh.append({"label": s.get("tag") or s["name"], "name": s.get("tag") or s["name"], "typ": s.get("typ") or "",
                    "a": t["a"] if t else None, "e": t["e"] if t else None,
                    "zeilen": len(s.get("zeilen") or []), "sicher": (t or {}).get("sicher", 0)})
    # Startzeiten: kurz vor der ersten gesungenen Zeile; Abschnitte ohne Zeiten (instrumental) in die Luecke legen
    starts: list[float | None] = []
    for i, r in enumerate(roh):
        if r["a"] is not None:
            vorher_ende = next((x["e"] for x in reversed(roh[:i]) if x["e"] is not None), 0.0)
            starts.append(max(vorher_ende, r["a"] - 0.4))
        else:
            starts.append(None)
    for i, r in enumerate(roh):
        if starts[i] is None:
            vor = next((x["e"] for x in reversed(roh[:i]) if x["e"] is not None), 0.0)
            nach = next((starts[j] for j in range(i + 1, len(roh)) if starts[j] is not None), dauer)
            starts[i] = vor + 0.3 if nach - vor > 2.0 else None
    starts[0] = 0.0
    aus = []
    for i, r in enumerate(roh):
        if starts[i] is None:
            continue
        aus.append({**r, "start": round(starts[i], 2)})
    for i, x in enumerate(aus):
        x["ende"] = round(aus[i + 1]["start"] if i + 1 < len(aus) else dauer, 2)
    aus = [x for x in aus if x["ende"] - x["start"] >= 0.8]
    for i, x in enumerate(aus, start=1):
        x["nr"] = i
        x["clips"] = max(1, round((x["ende"] - x["start"]) / 10))
        x["energie"] = ""
        x["quelle"] = "text"
        x["genau"] = "≈" if x["a"] is None or x["sicher"] < max(1, x["zeilen"] // 2) else ""
        for k in ("a", "e"):
            x.pop(k, None)
    return aus


def einzelclips(fenster: list[dict]) -> list[dict]:
    """Rueckfall ohne Liedtext: jeden Maestro-Clip einzeln waehlbar machen."""
    aus = []
    for i, f in enumerate(fenster, start=1):
        label = str(f.get("section_label") or "").strip()
        aus.append({"nr": i, "name": f"Clip {i}" + (f" ({label})" if label else ""), "label": label or "Clip",
                    "start": round(float(f.get("start_seconds") or 0), 2), "ende": round(float(f.get("end_seconds") or 0), 2),
                    "clips": 1, "energie": str(f.get("energy") or ""), "quelle": "maestro", "genau": ""})
    return aus
