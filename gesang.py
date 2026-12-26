"""Hört, wann im Song wirklich gesungen wird (Trennung von Gesang und Begleitung mit Maestros Werkzeug).

Der Liedtext kennt weder Einwürfe im Intro noch Wiederholungen des Chors. Bei „Dam Dam Dudi“ geigte die Figur deshalb
während des Gesangs (25.12.2026). Ohne Maestros Werkzeug bleibt es bei den Zeiten aus Liedtext und Whisper."""
from __future__ import annotations

import hashlib
import json
import os
import subprocess
from pathlib import Path

LUECKE, STOSS, REST = 2.0, 3.0, 16.0   # kürzere Pausen gehören zum Gesang, kürzere Rufe nicht; so viel leiser als die Musik ist es nur ein Rest der Trennung


def python_finden() -> tuple[str, str] | None:
    """(Python, Maestro-App-Ordner), wenn audio-separator dort installiert ist."""
    import umgebung
    for py in umgebung._maestro_pythons():
        env = Path(py).parent.parent
        if any((o / "audio_separator").is_dir() for o in [env / "Lib" / "site-packages", *env.glob("lib/python3*/site-packages")]):
            return str(py), str(umgebung.CONFIG.get("maestro_app_ordner") or "")
    return None


def zeiten(daten: dict) -> list[list[float]]:
    """Abschnitte mit Gesang [[von, bis], ...] in Sekunden."""
    werte, schritt = daten.get("stimme") or [], float(daten.get("schritt") or .25)
    if not werte:
        return []
    laut = sorted(werte)[int(len(werte) * .95)]
    if laut < -45:   # reines Instrumentalstück
        return []
    grenze = max(-45.0, laut - 20)
    musik = daten.get("begleitung") or []
    roh = []
    for i, w in enumerate(werte):
        if w < grenze or (i < len(musik) and w < musik[i] - REST):
            continue
        a, e = i * schritt, (i + 1) * schritt
        if roh and a - roh[-1][1] < LUECKE:
            roh[-1][1] = e
        else:
            roh.append([a, e])
    return [[round(a, 2), round(e, 2)] for a, e in roh if e - a >= STOSS]


def messen(projekt: dict, melden) -> None:
    """projekt["stimme_zeiten"] füllen. Fehler sind kein Abbruch, dann zählt der Liedtext."""
    import ausschnitt
    from zustand import BASIS, CONFIG, DATEN, ollama
    projekt.pop("stimme_zeiten", None)
    bereiche = projekt.get("bereiche")
    audio = Path(projekt.get("song_original") if bereiche and projekt.get("song_original") else projekt.get("song") or "")
    if not audio.is_file():
        return
    cache = DATEN / "daten" / "gesang" / (hashlib.sha256(audio.read_bytes()).hexdigest()[:32] + ".json")
    if not cache.exists():
        fund = python_finden()
        if not fund:
            melden("Gesang ließ sich nicht heraushören (Maestros audio-separator fehlt). Es gelten die Zeiten aus dem Liedtext.")
            return
        cache.parent.mkdir(parents=True, exist_ok=True)
        melden("Höre heraus, wann gesungen wird. Das dauert beim ersten Mal ein paar Minuten ...")
        ollama().entladen()
        for geraet in ("auto", "cpu"):
            fehler = _lauf(fund, audio, cache, geraet, BASIS)
            if cache.exists():
                break
            if geraet == "auto":
                melden("Auf der Grafikkarte hat es nicht geklappt, ich versuche es auf dem Prozessor. Das kann 10 bis 20 Minuten dauern ...")
        if not cache.exists():
            melden(f"Gesang ließ sich nicht heraushören ({fehler[:160]}). Es gelten die Zeiten aus dem Liedtext.")
            return
    try:
        daten = json.loads(cache.read_text(encoding="utf-8"))
    except (OSError, ValueError):
        cache.unlink(missing_ok=True)
        return
    funde = zeiten(daten)
    if bereiche:
        neu, versatz = [], 0.0
        for a, e in bereiche:   # auch angeschnittene Stellen zählen
            neu += [[round(max(a, x) - a + versatz, 2), round(min(e, y) - a + versatz, 2)] for x, y in funde if y > a and x < e]
            versatz += e - a
        funde = neu
    projekt["stimme_zeiten"] = funde
    melden(f"Gesang herausgehört: {len(funde)} Stellen, zusammen {round(sum(e - a for a, e in funde))} Sekunden.")


def _lauf(fund, audio: Path, cache: Path, geraet: str, basis: Path) -> str:
    import einblendung
    from zustand import CONFIG, LOGS
    fehler, umwelt = "keine Antwort", dict(os.environ)
    ffmpeg = einblendung.ffmpeg_finden(CONFIG)
    if ffmpeg:   # liegt meist nur im Pinokio-Ordner; hinten anhängen, damit keine fremden DLLs vorgehen (Test P, 25.12.2026)
        umwelt["PATH"] = umwelt.get("PATH", "") + os.pathsep + str(Path(ffmpeg).parent)
    try:
        r = subprocess.run([fund[0], str(basis / "gesang_trennen.py"), str(audio), str(cache), fund[1], geraet], cwd=str(basis), env=umwelt,
                           stdout=subprocess.PIPE, stderr=subprocess.DEVNULL, timeout=600 if geraet == "auto" else 2400,
                           creationflags=0x08000000 if os.name == "nt" else 0)
        for zeile in r.stdout.decode("utf-8", "replace").splitlines():
            try:
                d = json.loads(zeile)
                fehler = d.get("fehler") or fehler
                if d.get("spur"):
                    with open(LOGS / "fehler.log", "a", encoding="utf-8") as f:
                        f.write(f"Gesangstrennung ({geraet}): {d['spur']}\n")
            except ValueError:
                continue
    except subprocess.TimeoutExpired:
        fehler = "Zeit überschritten"
    except OSError as e:
        fehler = str(e)
    return fehler


# ------------------------------------------------------------ fertiges Bühnenvideo mit dem Song abgleichen
def _singt_alt(prompt: str, dauer: float) -> list[tuple[float, float]]:
    """Wann die Figur laut gerendertem Prompt singt: [(von, bis)] ab Clipbeginn."""
    import re
    teile = re.split(r"\[Shot \d+\](?: At (\d+):(\d+(?:\.\d+)?),)?", prompt or "")
    shots = [(int(teile[i] or 0) * 60 + float(teile[i + 1] or 0), teile[i + 2]) for i in range(1, len(teile) - 2, 3)]
    aus = []
    for k, (start, text) in enumerate(shots):
        if re.search(r"\bsings?\b", text.split("Opening state")[-1].split("Final state:")[0]):
            aus.append((start, shots[k + 1][0] if k + 1 < len(shots) else dauer))
    return aus


def abgleich(projekt: dict, melden) -> dict:
    """Findet Clips, in denen Singen und Spielen nicht zum Song passen, und legt dafür Nachdreh-Prompts bereit. Rendert nichts."""
    import buehne
    import haende
    import nachdreh
    import planer
    import steckbrief
    if not buehne.aktiv(projekt) or not projekt.get("prompts") or not projekt.get("fenster"):
        raise ValueError("Der Abgleich geht nur bei einem geplanten Bühnenauftritt.")
    messen(projekt, melden)
    if projekt.get("stimme_zeiten") is None:
        raise ValueError("Der Gesang ließ sich nicht heraushören, deshalb ist kein Abgleich möglich. Details stehen im Fortschritt.")
    fenster, inst = projekt["fenster"], buehne.instrument(projekt)
    kopie = dict(projekt)
    kopie["konzept"] = buehne.konzept(kopie, fenster)
    neu = buehne.clip_prompts(kopie, fenster, None)
    for p in neu:
        p["video_prompt"] = haende.reparieren(steckbrief.alles_einfuegen(p["video_prompt"], kopie), planer.namen(projekt))[0]
    steckbrief.uebergaben_alle(neu, kopie)
    falsch, auch, frisch, vorlagen = [], [], {}, {k: v for k, v in (projekt.get("nachdreh_vorlagen") or {}).items() if not v.get("fertig")}
    for i, (f, p, c) in enumerate(zip(fenster, neu, buehne.plan(kopie, fenster))):
        fassung = nachdreh.letzte_fassung(projekt, i) or {}
        alt = fassung.get("prompt") or (projekt["prompts"][i] or {}).get("video_prompt", "")
        singt_alt = _singt_alt(alt, c["dauer"])
        drin = lambda t, liste: any(a <= t < e for a, e in liste)
        frisch[str(i)] = {"prompt": p["video_prompt"], "fertig": True, "problem": ""}
        singt_neu = [(a, e) for art, a, e in c["stuecke"] if art == "singt"]
        takte = [k * .25 for k in range(int(c["dauer"] * 4))]
        daneben = sum(.25 for t in takte if drin(t, singt_alt) != drin(t, singt_neu))
        # Vor Test P fehlte der Satz zum leeren Ständer, dabei entstand manchmal eine zweite Geige.
        doppelt = bool(inst) and not inst[2] and any(w in alt for w in ("lifts the single", "lowers the")) and "small stand beside" not in alt.replace("rests on its own small stand beside", "")
        # Bis Test S nahm die Figur das Instrument erst vom Ständer, wenn es schon zu hören war.
        spaet = bool(inst) and not inst[2] and "lifts the single" in alt and any(a == "spielt" for a, _ in c["folge"])
        if daneben < 3 and not doppelt and not spaet:
            continue
        nr = i + 1
        (falsch if daneben >= 3 or spaet else auch).append((daneben, nr))
        vorlagen[str(i)] = {"prompt": p["video_prompt"], "fertig": True,
                            "problem": (f"Singing and playing do not match the song for about {round(daneben)} seconds of this clip."
                                        if daneben >= 3 else f"The {inst[1]} is already heard, but playing starts seconds too late." if spaet else f"There must be only one {inst[1]} in the picture.")}
    frei = nachdreh.budget_stand(projekt, 0)["frei"]
    wahl = [nr for _, nr in sorted(falsch, key=lambda x: (-x[0], x[1])) if nachdreh.budget_stand(projekt, nr - 1)["clip_benutzt"] < nachdreh.MAX_PRO_CLIP]
    ergebnis = {"clips": sorted(wahl[:frei]), "rest": sorted(wahl[frei:]), "auch": sorted(nr for _, nr in auch), "frei": frei}
    projekt["nachdreh_vorlagen"], projekt["buehne_abgleich"] = vorlagen, ergebnis
    projekt["buehne_neu"] = frisch   # aktueller Bühnenprompt für jeden Clip, falls der Nutzer noch andere anhakt
    planer.projekt_speichern(projekt)
    liste = lambda x: ", ".join(map(str, x)) or "keine"
    melden(f"Abgleich fertig. Singen und Spielen passen nicht zum Song in Clip: {liste(sorted(wahl))}. Neue Prompts liegen bereit, gerendert wurde nichts.")
    return ergebnis
