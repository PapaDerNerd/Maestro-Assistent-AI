"""Wer singt? Rolle je Figur und Lippen je Clip im Musikvideo (2.4.1 Test I).

Anlass: „Nothing Is Impossible“ (29.12.2026). In Clip 8 und 14 bewegten alle drei die Lippen, obwohl laut Prompt nur Tom sang.
Maestro vergibt solche Rollen, wenn es die Prompts selbst schreibt. Unsere Prompts übernimmt es fertig, also muss die Rolle im Prompt stehen.
H3 Fused beachtet keine Verneinung. Deshalb „relaxed closed lips“ statt „does not sing“.

bilder[].singt: '' (automatisch nach Musikstil), 'haupt', 'refrain', 'instrument', 'nein'.
"""
from __future__ import annotations

import re

import steckbrief

ROLLEN = {"haupt": "lead singer, sings all sung lines", "refrain": "backing singer, joins the singing only in the choruses and keeps relaxed closed lips elsewhere",
          "instrument": "plays an instrument with relaxed closed lips, does not sing", "nein": "does not sing, keeps relaxed closed lips and reacts with face and body"}
GRUPPE = {"musical", "schlager"}   # hier singt die Gruppe im Refrain mit
RUHIG = {"ballade"}
MARKE_BEWEGUNG = "Motion: the movement keeps"
STILL = re.compile(r"\b(?:asleep|sleep(?:s|ing)|motionless|frozen|freezes|stands? still|holds? the pose|statue)\b", re.I)
AB = 1.5   # Sekunden Gesang, ab denen ein Clip als gesungen zählt


def rollen(projekt: dict) -> dict[str, str]:
    """{Figur: Rolle}. Leer, wenn weder eine Rolle noch ein Musikstil gewählt ist, dann bleibt alles wie vor Test I."""
    import buehne
    import stil
    if projekt.get("art") == "kurzfilm" or buehne.aktiv(projekt):
        return {}
    figuren = [b for b in steckbrief.figuren(projekt) if b.get("label")]
    aus = {b["label"]: b["singt"] for b in figuren if b.get("singt") in ROLLEN}
    stile = {g for g in stil.auswahl(projekt)[0] if g in stil.MUSIK}
    if not aus and not stile:
        return {}
    offen = [b["label"] for b in figuren if b["label"] not in aus]
    if "haupt" not in aus.values():
        laut_text = [b["label"] for b in figuren if b["label"] in offen and steckbrief.SAENGER_WORT.search(str(b.get("beschreibung") or ""))]
        for n in laut_text or [n for n in steckbrief.saenger(projekt) if n in offen] or (offen if len(offen) == 1 else []):
            aus[n] = "haupt"
    if "haupt" in aus.values():   # ohne bekannte Hauptstimme keine Vermutung über die anderen
        for n in offen:
            aus.setdefault(n, "refrain" if stile & GRUPPE else "nein")
    return aus


def _ueberlappung(paare, a: float, e: float) -> float:
    return sum(max(0.0, min(e, y) - max(a, x)) for x, y in paare)


def _luecken(projekt: dict) -> list[tuple[float, float]]:
    """Zeiten der Abschnitte ohne Text (z. B. [Guitar Solo]) zwischen den gesungenen Zeilen davor und danach."""
    zeilen = (projekt.get("ausrichtung") or {}).get("zeilen") or []
    abschnitte = (projekt.get("suno") or {}).get("abschnitte") or []
    if sum(len(ab.get("zeilen") or []) for ab in abschnitte) != len(zeilen):   # Ausschnitt: Zuordnung nicht mehr sicher
        return []
    aus, k = [], 0
    for ab in abschnitte:
        n = len(ab.get("zeilen") or [])
        if not n and ab.get("typ") == "Instrumental" and 0 < k < len(zeilen):
            vor, nach = zeilen[k - 1], zeilen[k]
            if vor.get("ende") is not None and nach.get("start") is not None and vor.get("sicher") and nach.get("sicher"):
                aus.append((float(vor["ende"]), float(nach["start"])))
        k += n
    return aus


def lage(projekt: dict, fenster: dict) -> tuple[str, bool]:
    """('refrain'|'gesang'|'instrumental'|'unbekannt', hat Pausen ab 2 s)"""
    a, e = float(fenster.get("start_seconds") or 0), float(fenster.get("end_seconds") or 0)
    zeilen = [z for z in ((projekt.get("ausrichtung") or {}).get("zeilen") or []) if z.get("start") is not None and z.get("sicher", True)]
    je = lambda typ=None: _ueberlappung([(float(z["start"]), float(z.get("ende") or z["start"])) for z in zeilen if typ in (None, z.get("typ"))], a, e)
    text, stimme = je(), projekt.get("stimme_zeiten")
    gesungen = text if stimme is None else max(_ueberlappung(stimme, a, e), text)
    if gesungen < AB:
        if stimme is not None or _ueberlappung(_luecken(projekt), a, e) >= .8 * (e - a) > 0:
            return "instrumental", False
        return "unbekannt", False
    info = next((i for i in projekt.get("shot_infos") or [] if i.get("nr") == fenster.get("index")), {})
    refrain = je("Chorus") >= text / 2 if text >= AB else bool(re.match(r"(?:Final )?Chorus", str(info.get("suno_abschnitt") or "")))
    return ("refrain" if refrain else "gesang"), stimme is not None and e - a - gesungen >= 2


def _liste(namen: list[str]) -> str:
    return " and ".join([", ".join(namen[:-1]), namen[-1]] if len(namen) > 1 else namen)


def _im_clip(projekt: dict, text: str) -> list[str]:
    handlung = steckbrief._alten_satz_weg(text)
    return [n for n in rollen(projekt) if steckbrief._kommt_vor(n, handlung)]


def satz(projekt: dict, fenster: dict, namen: list[str]) -> str:
    """'Lip-sync: Tom sings …; Rick and Lena keep relaxed closed lips … .' für die Figuren dieses Clips."""
    r = rollen(projekt)
    namen = [n for n in namen if n in r]
    was, pausen = lage(projekt, fenster)
    if not namen:
        return ""
    if was == "instrumental":
        return (f"{steckbrief.MARKE_GESANG} this part is instrumental, {_liste(namen)} "
                f"{'keep' if len(namen) > 1 else 'keeps'} relaxed closed lips in every shot apart from natural smiles and laughter. ")
    singt = [n for n in namen if r[n] == "haupt" or r[n] == "refrain" and was == "refrain"]
    still = [n for n in namen if n not in singt and not (was == "unbekannt" and r[n] == "refrain")]
    teile = []
    if singt and was != "unbekannt":
        teile.append(f"{_liste(singt)} {'sing' if len(singt) > 1 else 'sings'} the words heard in this part with clear, accurate mouth movements"
                     + (", also while moving" if len(singt) == 1 else " together, also while moving")
                     + (", with lips at rest in the pauses" if pausen else ""))
    if still:
        teile.append(f"{_liste(still)} {'keep' if len(still) > 1 else 'keeps'} relaxed closed lips in every shot and "
                     f"{'answer' if len(still) > 1 else 'answers'} with looks, smiles and body movement")
    return f"{steckbrief.MARKE_GESANG} {'; '.join(teile)}. " if teile else ""


def _bewegung(projekt: dict, text: str) -> str:
    import stil
    if set(stil.auswahl(projekt)[0]) & RUHIG or STILL.search(steckbrief._alten_satz_weg(text)):
        return ""
    return f"{MARKE_BEWEGUNG} developing through the whole clip and reaches the final state only at the very end. "


def anwenden(prompts: list[dict], fenster: list[dict], projekt: dict) -> list[int]:
    """Lippen- und Bewegungssatz in jeden Clip setzen (wiederholbar). Rückgabe: Clips ohne Gesang."""
    ohne = []
    for p, f in zip(prompts, fenster):
        text = weg(p.get("video_prompt", ""))
        neu = satz(projekt, f, _im_clip(projekt, text)) + _bewegung(projekt, text)
        k = text.find("Final state:")
        ende = text.find("[Shot 2]")
        k = k if k >= 0 and (ende < 0 or k < ende) else ende if ende >= 0 else len(text)
        p["video_prompt"] = text[:k] + ("" if not k or text[k - 1].isspace() else " ") + neu + text[k:] if neu else text
        if lage(projekt, f)[0] == "instrumental":
            ohne.append(int(f.get("index") or len(ohne) + 1))
    return ohne


def weg(text: str) -> str:
    return re.sub(rf"(?:{re.escape(steckbrief.MARKE_GESANG)}|{re.escape(MARKE_BEWEGUNG)}) [^.]*\.\s*", "", text or "")


def anweisung(projekt: dict) -> str:
    """Regeln für die planende KI (planer.figuren_text)."""
    r = rollen(projekt)
    if not r:
        return ""
    return ("VOCAL ROLES (the lips of each clip are described automatically, let the action fit): " + "; ".join(f"{n} = {ROLLEN[v]}" for n, v in r.items())
            + ". In instrumental parts nobody sings, show playing, dancing or reactions instead. Let every action develop until the end of the clip "
              "instead of reaching its final pose early and holding it")


def clip_text(projekt: dict, fenster: dict) -> str:
    """Kurzer Hinweis im Auftrag für einen Clip."""
    if not rollen(projekt):
        return ""
    return satz(projekt, fenster, list(rollen(projekt))).replace(steckbrief.MARKE_GESANG, "Lips:").strip()


def hinweise(projekt: dict, fenster: dict, text: str) -> list[dict]:
    """Gelb, wenn die Handlung jemanden singen lässt, der hier nicht singt."""
    r = rollen(projekt)
    if not r:
        return []
    was, _ = lage(projekt, fenster)
    if was == "unbekannt":
        return []
    handlung, aus = steckbrief._alten_satz_weg(weg(text)), []
    for n, v in r.items():
        if was != "instrumental" and (v == "haupt" or v == "refrain" and was == "refrain"):
            continue
        m = re.search(rf"(?<![\w-]){re.escape(n)}(?:\s+(?!and\b|while\b)[\w'-]+){{0,2}}\s+(?:sings?|singing|raps?|belts?)\b", handlung)
        if m:
            grund = "hier wird im Song nicht gesungen" if was == "instrumental" else "die Figur singt laut „Wer singt?“ hier nicht"
            aus.append({"regel": "gesang", "stufe": "gelb", "fund": m.group(0), "stellen": [m.group(0)],
                        "text": f"„{m.group(0)}“: {grund}. Bitte den Satz im Prompt ändern, sonst widersprechen sich die Angaben."})
    return aus
