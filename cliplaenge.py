"""Clip-Länge passend zum Dialog (2.4.0 Test W).

Anlass: Testbericht vom 25.12.2026 (Pika Flex, Hochformat). Maestro begrenzt die Clip-Länge nach Modell, Bildgröße und Grafikspeicher,
im schlechtesten Fall auf 124 Bilder = 5,2 s. Der Film zerfällt dann in Filmlänge / 5,2 s Clips: mehr Clips als Dialogtakte. Ein kürzerer
Film macht die Clips zu kurz für den Text. Ausweg: Clip-Länge und Filmlänge gemeinsam aus dem Dialog berechnen und Maestro die Clip-Länge
über den Director-Parameter director_max_shot_frames mitgeben (in Maestro: Director, „GPU clip limit“).
"""
from __future__ import annotations

import math

MIN, SCHRITT, MAX, FPS = 124, 17, 345, 24.0   # H3: 124 + 17 * k Bilder
FILM_MAX = 300.0                              # wie die Eingabe „Länge“
LUFT = 0.85                                   # so viel eines Clips darf Sprache sein (wie drehbuch.verteilen)


def _msg(de: str, en: str) -> str:
    import sprache
    return en if sprache.englisch() else de


def raster(bilder: float) -> int:
    return MIN + max(0, int((bilder - MIN) // SCHRITT)) * SCHRITT


def fenster(anzahl: int, bilder: int) -> list[dict]:
    return [{"index": i + 1, "start_seconds": i * bilder / FPS, "end_seconds": (i + 1) * bilder / FPS} for i in range(anzahl)]


def bloecke(projekt: dict, struktur: list[dict]) -> list[dict]:
    """Unteilbare Blöcke: eine Dialogzeile mit ihren Handlungen oder eine stumme Handlung."""
    import drehbuch
    import handlung
    aus = []
    for nr, s in enumerate(struktur, 1):
        if projekt.get("beats") and not s["dialoge"]:
            for a in handlung.am_takt(projekt, dict(nr=nr)) or [None]:
                aus.append({"szene": nr, "name": "", "rede": 0.0, "zeit": max(.5, handlung.reserve(a)) if a else .5})
            continue
        for j, d in enumerate(s["dialoge"] or [None], 1):
            rede = drehbuch.sprechdauer([d]) if d else 0.0
            kosten = 0.0
            if projekt.get("beats"):
                t = dict(nr=nr, zeile=j)
                kosten = sum(handlung.reserve(a) for a in handlung.am_takt(projekt, t) + handlung.am_takt(projekt, t, True))
            aus.append({"szene": nr, "name": d["name"] if d else "", "rede": rede, "zeit": max(.5, rede + kosten)})
    return aus


def _bedarf(block: dict) -> float:
    """Mindestlänge eines Clips, der nur diesen Block enthält."""
    return max(block["zeit"], block["rede"] / LUFT)


def passt(projekt: dict, struktur: list[dict], liste: list[dict]) -> bool:
    """Verteilt der Assistent den Dialog auf diese Clips ohne Sperre und ohne überfüllten Clip?"""
    import copy
    import drehbuch
    import handlung
    import planer
    if not projekt.get("beats"):
        return not drehbuch.verteilen(struktur, liste)[1]
    probe = copy.copy(projekt)
    try:
        plan = handlung.verteilen(probe, struktur, liste)
    except ValueError:
        return False
    je_clip = {f["index"]: 0.0 for f in liste}
    for schluessel, clip in probe["beat_slots"].items():
        nr, j = (int(x) for x in schluessel.split("."))
        szene = struktur[nr - 1]
        if szene["dialoge"]:
            t = dict(nr=nr, zeile=j)
            zeit = drehbuch.sprechdauer([szene["dialoge"][j - 1]]) + sum(
                handlung.reserve(a) for a in handlung.am_takt(projekt, t) + handlung.am_takt(projekt, t, True))
        else:
            rows = handlung.am_takt(projekt, dict(nr=nr))
            zeit = (handlung.reserve(rows[j - 1]) if str(nr) in probe["beat_stumm"] and j <= len(rows)
                    else sum(handlung.reserve(a) for a in rows))
        je_clip[clip] += zeit
    for nr, reden in plan.items():   # Sprecherwechsel wie in handlung.schaetzung
        je_clip[nr] += handlung.wechselzeit(reden)
    return all(je_clip[f["index"]] <= planer._clip_dauer(f)
               and drehbuch.sprechdauer(plan[f["index"]]) <= planer._clip_dauer(f) * LUFT for f in liste)


def obergrenze(projekt: dict, maestro: int, vram: float, ram: float) -> int:
    """Längster vertretbarer Clip: Maestros Grenze oder, falls höher, die Empfehlung für diese Karte und Bildgröße."""
    import aufloesung
    sek, _ = aufloesung._sekunden(projekt.get("aufloesung") or "", projekt.get("modell") or "", vram, ram)
    if not isinstance(sek, (int, float)):
        return maestro
    return min(MAX, max(maestro, raster(sek * FPS + 1)))


def berechnen(projekt: dict, struktur: list[dict], hoechstens: int, wunsch: float) -> tuple[int, int] | None:
    """(Anzahl Clips, Bilder je Clip), so nah wie möglich an der gewünschten Filmlänge. None: eine Zeile passt in keinen Clip."""
    teile = bloecke(projekt, struktur)
    if not teile:
        return None
    beste = None
    for bilder in range(MIN, raster(hoechstens) + 1, SCHRITT):
        if max(_bedarf(b) for b in teile) > bilder / FPS * 1.001:
            continue
        for n in range(max(1, math.ceil(sum(b["zeit"] for b in teile) / (bilder / FPS))), len(teile) + 1):
            if n * bilder / FPS > FILM_MAX:
                break
            if not passt(projekt, struktur, fenster(n, bilder)):
                continue
            wert = (abs(n * bilder / FPS - wunsch), bilder)
            if beste is None or wert < beste[0]:
                beste = (wert, n, bilder)
    return beste and (beste[1], beste[2])


def lange(projekt: dict, struktur: list[dict], hoechstens: int, wunsch: float) -> tuple[int, int] | None:
    """Möglichst wenige, möglichst lange Clips (Wunsch eines Testers: längere Einstellungen wirken ruhiger)."""
    teile = bloecke(projekt, struktur)
    summe = max(wunsch, sum(b["zeit"] for b in teile))
    for n in range(max(1, math.ceil(summe * FPS / raster(hoechstens))), max(1, len(teile)) + 1):
        for bilder in range(max(MIN, raster(summe * FPS / n + SCHRITT - 1)), raster(hoechstens) + 1, SCHRITT):
            if n * bilder / FPS > FILM_MAX:
                break
            if max((_bedarf(b) for b in teile), default=0) <= bilder / FPS * 1.001 and passt(projekt, struktur, fenster(n, bilder)):
                return n, bilder
    return None


def maestro_grenze(kontext: dict, liste: list[dict]) -> int:
    for ort in (kontext.get("execution_profile"), (kontext.get("timeline") or {}).get("director_timeline")):
        for k in ("effective_max_frames", "native_maximum_frames"):
            if isinstance(ort, dict) and isinstance(ort.get(k), int) and ort[k] >= MIN:
                return min(MAX, ort[k])
    return max([MIN] + [int(f.get("duration_frames") or 0) for f in liste])


def anpassen(projekt: dict, kontext: dict, liste: list[dict], struktur: list[dict], vram: float, ram: float, melden) -> bool:
    """True: Clip- und Filmlänge wurden im Projekt neu gesetzt, der Kontext muss neu geholt werden."""
    lang = projekt.get("cliplaenge") == "lang"
    if (projekt.get("art") != "kurzfilm" or projekt.get("cliplaenge") == "maestro" or not (lang and struktur or any(s["dialoge"] for s in struktur))
            or "h3" not in str(kontext.get("model_type") or projekt.get("modell") or "").lower() or (not lang and passt(projekt, struktur, liste))):
        return False
    import aussen
    if aussen.start(projekt):   # Wechsel nach draußen erzwingt eigene Clips: Zuordnung bleibt bei Maestros Raster
        return False
    grenze = maestro_grenze(kontext, liste)
    oben = obergrenze({**projekt, "modell": kontext.get("model_type") or projekt.get("modell")}, grenze, vram, ram)
    wunsch = float(projekt.get("dauer") or 30)
    wahl = (lange(projekt, struktur, oben, wunsch) if lang else None) or berechnen(projekt, struktur, grenze, wunsch) or (
        berechnen(projekt, struktur, oben, wunsch) if oben > grenze else None)
    if not wahl:
        zeile = max(bloecke(projekt, struktur), key=_bedarf)
        if _bedarf(zeile) > oben / FPS:
            wer = f" ({zeile['name']})" if zeile["name"] else ""
            melden(_msg(f"Szene {zeile['szene']}{wer} braucht etwa {_bedarf(zeile):.0f} s, ein Clip darf hier höchstens {oben / FPS:.1f} s lang "
                        "sein. Bitte die Zeile auf zwei Zeilen aufteilen, kürzen oder eine kleinere Auflösung wählen.",
                        f"Scene {zeile['szene']}{wer} needs about {_bedarf(zeile):.0f} s, but a clip can be at most {oben / FPS:.1f} s here. "
                        "Please split or shorten the line or choose a smaller resolution."))
        elif sum(b["zeit"] for b in bloecke(projekt, struktur)) > FILM_MAX * LUFT:
            melden(_msg("Das Drehbuch passt nicht in 300 Sekunden, das ist die längste erlaubte Filmlänge. Bitte kürzen oder auf zwei Filme aufteilen.",
                        "The script does not fit into 300 seconds, the longest allowed film. Please shorten it or split it into two films."))
        return False
    n, bilder = wahl
    neu = round(n * bilder / FPS, 2)
    projekt.update(max_shot_frames=bilder, dauer_wunsch=projekt.get("dauer_wunsch") or projekt.get("dauer"), dauer=neu)
    melden(_msg(f"Clip-Länge an den Dialog angepasst: {n} Clips zu je {bilder / FPS:.1f} s, Film {neu:.0f} s (gewünscht waren {wunsch:.0f} s).",
                f"Clip length adapted to the dialogue: {n} clips of {bilder / FPS:.1f} s each, film {neu:.0f} s (requested: {wunsch:.0f} s)."))
    if bilder > grenze:   # Test Z4: braucht in der Freigabe einen eigenen Haken
        projekt["clip_ueber_grenze"] = {"grenze": round(grenze / FPS, 1), "clip": round(bilder / FPS, 1)}
        melden(_msg(f"Achtung: Maestro empfiehlt für dieses Modell und diese Bildgröße höchstens {grenze / FPS:.1f} s je Clip. Längere Clips "
                    "brauchen mehr Grafikspeicher. Bricht der Render ab, bitte eine kleinere Auflösung wählen.",
                    f"Note: for this model and image size Maestro recommends at most {grenze / FPS:.1f} s per clip. Longer clips need more "
                    "graphics memory. If the render fails, please choose a smaller resolution."))
    return True


def nachpruefen(projekt: dict, struktur: list[dict], liste: list[dict], melden) -> None:
    """Hat Maestro die Clip-Länge wirklich übernommen? Entscheidend sind die gelieferten Clips, nicht unsere Rechnung."""
    import planer
    laengster = max((planer._clip_dauer(f) for f in liste), default=0)
    ueber = projekt.get("clip_ueber_grenze")
    if ueber and laengster <= ueber["grenze"] + .05:
        projekt.pop("clip_ueber_grenze")
    elif ueber:
        ueber["clip"] = round(laengster, 1)
    if not passt(projekt, struktur, liste):
        melden(_msg(f"Achtung: Maestro hat die Clips anders eingeteilt als gewünscht ({len(liste)} Clips, höchstens {laengster:.1f} s). "
                    "Der Dialog passt nicht überall. Bitte Text kürzen oder eine kleinere Auflösung wählen.",
                    f"Note: Maestro split the clips differently than requested ({len(liste)} clips, at most {laengster:.1f} s). "
                    "The dialogue does not fit everywhere. Please shorten the text or choose a smaller resolution."))
