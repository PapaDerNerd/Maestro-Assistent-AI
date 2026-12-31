"""Regie-Bausteine je Musikstil (2.4.1 Test M). Bisher gibt es sie für Musical.

Anlass: „Nothing Is Impossible Musical“ (30.12.2026). Der Stil-Satz brachte mehr Tanz, aber kein Musical-Gefühl, denn die
Regie-Vorgabe war nur ein Hinweis an die planende KI. Jetzt bekommt jeder passende Clip einen festen Baustein. Der Planer
schreibt ihn aus, die Prüfung meldet, wenn er fehlt, und „Einsetzen“ schreibt eine fertige Fassung in den Prompt.
Ansingen, Lichtwechsel, Ensemble und Schlusspose sind am 31.12.2026 in Testclips geprüft (docs/Test-2.4.1.md).

projekt["bausteine"] = {"13": "ensemble", "14": ""}: eigene Wahl je Clip. Fehlt ein Clip, gilt der automatische Vorschlag.
"""
from __future__ import annotations

import re

import steckbrief

TAKE = "One continuous take without any cut."
# Kleidung klar anders als bei den Hauptfiguren und leicht unscharf: so gab es im Test keine Doppelgänger
TAENZER = "a group of six dancers in plain pastel shirts, pastel trousers and white shoes"
SCHLUSS_ALLEIN = re.compile(r"(\beach )?\b(appears?) exactly once(?: in front)?; (?:no other person joins (?:them )?in the foreground|the dancers stay in the two rows behind (?:them|\w+))")

# id: (Emoji, Deutsch, Englisch, wo im Song, Regel für die planende KI, Suchmuster im Prompt)
MUSICAL = {
    "alltag": ("🚶", "Alltag wird zu Tanz", "Everyday life turns into dance", "vor dem ersten Refrain",
               "wide framing with the feet in view, three phases: in the first part one character only snaps their fingers while walking and the others behave normally; in the middle part this character starts to dance with wide side steps and swinging arms and the others watch; only in the last part the others join in and all dance the same steps",
               r"\b(?:turns?|flows?|grows?|becomes?|melts?)\b[^.]{0,60}\b(?:danc\w+|choreograph\w+|song)\b|\b(?:starts?|begins?) (?:to dance|dancing)\b"),
    "ansingen": ("🎶", "Ansingen", "Singing to each other", "Strophe",
                 "the singer sings directly to another character, not to the camera, with an open hand or a step towards them, and that character answers with a look and a movement",
                 r"\bsing(?:s|ing)?\b[^.]{0,50}\b(?:to|at) (?:each other|her|him|them|{namen})(?!\w)"),
    "licht": ("🔦", "Lichtwechsel", "Change of light", "Beginn einer großen Nummer",
              "in the second half the surrounding light dims softly and a warm pool of light stays on the characters, like on a theatre stage; no coloured show lights",
              r"\b(?:surrounding|ambient|other|daylight)?\s*\blight\w*\b[^.]{0,60}\b(?:dims?|fades?|softens?|darkens?)\b|\b(?:pool|circle) of (?:\w+ )?light\b"),
    "ensemble": ("👯", "Ensemble in V-Formation", "Ensemble in V formation", "Refrain",
                 f"the named characters dance in a V formation with the lead singer at the front point; behind them {TAENZER} dances the same steps in two rows, slightly soft in focus; describe the steps one after another and let the arms sweep up only at the end",
                 r"\bdancers\b|\bensemble\b"),
    "pose": ("🏁", "Schlusspose", "Final pose", "letzter Clip",
             "all characters end side by side in a proud final pose with raised arms, facing the camera, and hold the pose until the last frame; nobody walks away",
             r"\bholds? (?:the|a|an|their|this)\b[^.]{0,30}\bpose\b|\bfinal pose\b"),
}
STILE = {"musical": MUSICAL}


def katalog(projekt: dict) -> dict:
    """Bausteine des gewählten Musikstils, leer ohne passenden Stil."""
    import buehne
    import stil
    if projekt.get("art") == "kurzfilm" or buehne.aktiv(projekt):
        return {}
    return next((STILE[g] for g in stil.auswahl(projekt)[0] if g in STILE), {})


def besetzung(projekt: dict) -> tuple[str, list[str]]:
    """(Hauptstimme, übrige Figuren)"""
    import singen
    namen = [b["label"] for b in steckbrief.figuren(projekt) if b.get("label")]
    rollen = singen.rollen(projekt)
    haupt = next((n for n in namen if rollen.get(n) == "haupt"), namen[0] if namen else "")
    return haupt, [n for n in namen if n != haupt]


def _allein(projekt: dict, i: int) -> bool:
    """Steht im fertigen Prompt nur eine Figur? Dann gibt es niemanden zum Ansingen (Test N)."""
    prompts = projekt.get("prompts") or []
    if i >= len(prompts) or not (prompts[i] or {}).get("video_prompt"):
        return False
    text = steckbrief._alten_satz_weg(prompts[i]["video_prompt"])
    return sum(steckbrief._kommt_vor(b["label"], text) for b in steckbrief.figuren(projekt) if b.get("label")) < 2


def vorschlag(projekt: dict, fenster: list[dict]) -> dict[int, str]:
    """{Clip-Nr.: Baustein}: höchstens einer je Clip, nicht jeder Clip bekommt einen."""
    if not katalog(projekt) or len(fenster) < 3 or not besetzung(projekt)[0]:
        return {}
    import singen
    nrn = [f["index"] for f in fenster]
    lage = {f["index"]: singen.lage(projekt, f)[0] for f in fenster}
    aus = {nrn[-1]: "pose"}
    bloecke = [n for i, n in enumerate(nrn[:-1]) if lage[n] == "refrain" and (not i or lage[nrn[i - 1]] != "refrain")]
    if not bloecke:   # ohne erkannte Refrains: die lautesten Stellen, nicht direkt nebeneinander
        def kraft(f):
            try:
                return float(f.get("energy") or 0)
            except (TypeError, ValueError):
                return 0.0
        for f in sorted(fenster[1:-1], key=kraft, reverse=True):
            if kraft(f) > 0 and len(bloecke) < max(1, len(nrn) // 8) and all(abs(f["index"] - b) > 2 for b in bloecke):
                bloecke.append(f["index"])
        bloecke.sort()
    for n in bloecke:
        aus.setdefault(n, "ensemble")
    if bloecke and bloecke[0] - 1 in nrn:
        aus.setdefault(bloecke[0] - 1, "alltag")
    if len(bloecke) > 1 and bloecke[-1] - 1 in nrn:   # vor der letzten großen Nummer
        aus.setdefault(bloecke[-1] - 1, "licht")
    if besetzung(projekt)[1]:
        for n in nrn[1:]:
            if n not in aus and lage[n] == "gesang" and aus.get(n - 1) != "ansingen" and not _allein(projekt, nrn.index(n)):
                aus[n] = "ansingen"
    return aus


def verteilung(projekt: dict, fenster: list[dict] | None = None) -> dict[int, str]:
    """Vorschlag mit den eigenen Änderungen."""
    kat = katalog(projekt)
    if not kat:
        return {}
    fenster = fenster or projekt.get("fenster") or []
    aus = vorschlag(projekt, fenster)
    for f in fenster:
        wahl = (projekt.get("bausteine") or {}).get(str(f["index"]))
        if wahl is not None:
            aus.pop(f["index"], None)
            if wahl in kat:
                aus[f["index"]] = wahl
    return aus


def clip_text(projekt: dict, fenster: dict) -> str:
    """Auftrag für einen Clip an die planende KI."""
    b = verteilung(projekt).get(fenster["index"])
    if not b:
        return ""
    e = katalog(projekt)[b]
    return (f"STAGING OF THIS CLIP (mandatory, {e[2]}): {e[4]}. Begin Shot 1 with one sentence that only describes the location. "
            "Prefer one continuous take.")


def plan_text(projekt: dict) -> str:
    """Überblick für das Konzept."""
    v = verteilung(projekt)
    if not v:
        return ""
    kat = katalog(projekt)
    return "STAGING PLAN (fixed, the idea of these clips must fit it): " + "; ".join(f"clip {n} = {kat[b][2]}: {kat[b][4]}" for n, b in sorted(v.items()))


def enthalten(baustein: str, prompt: str, projekt: dict) -> bool:
    e = katalog(projekt).get(baustein)
    if not e:
        return True
    text = steckbrief._alten_satz_weg(prompt or "")
    text = SCHLUSS_ALLEIN.sub("", text)
    namen = "|".join(re.escape(b["label"]) for b in steckbrief.figuren(projekt) if b.get("label")) or "someone"
    return bool(re.search(e[5].replace("{namen}", namen), text, re.I))


def hinweise(projekt: dict, nr: int, prompt: str) -> list[dict]:
    b = verteilung(projekt).get(nr)
    if not b or enthalten(b, prompt, projekt):
        return []
    return [{"regel": "baustein", "stufe": "gelb", "fund": "", "stellen": [], "korrigierbar": False,
             "text": f"Der Regie-Baustein „{katalog(projekt)[b][1]}“ fehlt im Prompt. Unter „Regie-Bausteine“ kannst du ihn einsetzen oder abwählen."}]


def ohne_fehlalarm(warnungen: list[dict], prompt: str) -> list[dict]:
    """Die feste Tänzergruppe hat Kleidung und Unschärfe schon im Text."""
    if TAENZER not in (prompt or ""):
        return warnungen
    return [w for w in warnungen if not (w.get("regel") == "nebenfigur" and "dancers" in str(w.get("fund"))
                                         or w.get("regel") == "gruppe_scharf" and "soft in focus" in prompt)]


def anwenden(prompts: list[dict], fenster: list[dict], projekt: dict) -> None:
    """Schluss-Satz passend zum Ensemble: „no other person joins“ und sechs Tänzer widersprechen sich."""
    if not katalog(projekt):
        return
    for p in prompts:
        text = p.get("video_prompt", "")
        m = SCHLUSS_ALLEIN.search(text)
        if not m:
            continue
        gruppe = bool(re.search(r"\bdancers\b", SCHLUSS_ALLEIN.sub("", text)))
        viele = bool(m.group(1))
        neu = f"{m.group(1) or ''}{m.group(2)} exactly once" + (
            " in front; the dancers stay in the two rows behind them" if gruppe else
            "; no other person joins " + ("them " if viele else "") + "in the foreground")
        p["video_prompt"] = text[:m.start()] + neu + text[m.end():]


def uebersicht(projekt: dict) -> list[dict]:
    """Für die Oberfläche: je Clip Songteil, Baustein und ob er im Prompt steht."""
    kat, clips = katalog(projekt), projekt.get("clips_anzeige") or []
    if not kat or not clips:
        return []
    import singen
    v = verteilung(projekt)
    auto = vorschlag(projekt, projekt.get("fenster") or [])
    fenster = {f["index"]: f for f in projekt.get("fenster") or []}
    aus = []
    for c in clips:
        b = v.get(c.get("nr"), "")
        aus.append({"nr": c.get("nr"), "zeit": c.get("zeit", ""), "label": c.get("label", ""),
                    "teil": singen.lage(projekt, fenster[c["nr"]])[0] if c.get("nr") in fenster else "unbekannt",
                    "baustein": b, "auto": auto.get(c.get("nr"), ""), "da": bool(b) and enthalten(b, c.get("video_prompt", ""), projekt)})
    return aus


def auswahl_liste(projekt: dict) -> list[dict]:
    return [{"id": k, "emoji": e[0], "de": e[1], "en": e[2], "wo": e[3]} for k, e in katalog(projekt).items()]


# ---------------------------------------------------------------- fertige Fassung
def _und(namen: list[str]) -> str:
    return " and ".join([", ".join(namen[:-1]), namen[-1]] if len(namen) > 1 else namen)


def _reihe(haupt: str, rest: list[str]) -> str:
    if not rest:
        return f"{haupt} is in the middle"
    if len(rest) == 1:
        return f"{haupt} is on the left, {rest[0]} on the right"
    if len(rest) == 2:
        return f"{rest[0]} is on the left, {haupt} in the middle, {rest[1]} on the right"
    return f"{haupt} is in the middle, {_und(rest)} are beside {haupt} on both sides"


def _v_form(haupt: str, rest: list[str]) -> str:
    if not rest:
        return f"{haupt} at the front in the middle"
    if len(rest) == 1:
        return f"{haupt} at the front in the middle, {rest[0]} behind on the right"
    if len(rest) == 2:
        return f"{haupt} at the front point in the middle, {rest[0]} behind on the left, {rest[1]} behind on the right"
    return f"{haupt} at the front point in the middle, {_und(rest)} behind on both sides"


def vorlage(projekt: dict, baustein: str, prompt: str) -> str:
    """Handlung des Clips durch die Fassung des Bausteins ersetzen. Der Ort bleibt. Steckbriefe und Lippen-Satz setzt die Prüfung ein."""
    import planer
    import requisiten
    if baustein not in katalog(projekt):
        raise ValueError("Diesen Baustein gibt es für den gewählten Stil nicht.")
    haupt, rest = besetzung(projekt)
    if not haupt:
        raise ValueError("Für einen Regie-Baustein braucht das Projekt mindestens eine Figur.")
    ort = steckbrief.kulisse_satz(prompt)
    if any(steckbrief._kommt_vor(n, ort) for n in [haupt, *rest]):
        ort = ""
    if not ort and not steckbrief.orte(projekt):
        raise ValueError("Der Prompt beginnt nicht mit einem Satz zum Ort. Bitte schreib ihn an den Anfang, zum Beispiel „An open old-town square in warm sunlight.“, und versuche es noch einmal.")
    alle, viele = [haupt, *rest], bool(rest)
    ihn = {"his": "him", "her": "her"}.get(requisiten.pronomen(projekt, haupt), haupt)
    if baustein == "ansingen":
        if not rest:
            raise ValueError("Zum Ansingen braucht es mindestens zwei Figuren.")
        partner, zuschauer = rest[-1], rest[:-1]
        dabei = f" {_und(zuschauer)} {'stand' if len(zuschauer) > 1 else 'stands'} a few steps behind them and {'watch' if len(zuschauer) > 1 else 'watches'} with a smile." if zuschauer else ""
        zu = {"his": "him", "her": "her"}.get(requisiten.pronomen(projekt, partner), partner)
        tat = (f"{haupt} stands on the left and {partner} stands on the right, facing each other, two steps apart.{dabei} Medium wide shot. "
               f"{haupt} sings directly to {partner}, not to the camera, and reaches out one open hand towards {zu}. "
               f"{partner} answers with a look and takes one step towards {ihn}. The camera moves in slowly on them.")
        ende = f"{haupt} is on the left, {partner} is on the right one step in front of {ihn}" + (f", {_und(zuschauer)} {'are' if len(zuschauer) > 1 else 'is'} behind them" if zuschauer else "")
    elif baustein == "licht":
        tat = (f"{_reihe(haupt, rest)}. Medium wide shot. {haupt} takes one slow step forward and opens both arms"
               + (f", {_und(rest)} {'turn' if len(rest) > 1 else 'turns'} towards {ihn}" if rest else "") + ". "
               f"In the second half the surrounding light dims softly and a warm pool of light stays on {_und(alle)}, like on a theatre stage. The camera moves in slowly.")
        ende = f"{_reihe(haupt, rest)}, in the warm pool of light"
    elif baustein == "alltag":
        # 31.12.2026: „The walk turns into a dance step“ ergab nur beschwingtes Gehen. Drei Teile wie beim Ensemble wirken.
        gehen, schauen, steigen = ("walk", "watch", "join") if len(rest) > 1 else ("walks", "watches", "joins")
        tat = (f"{_reihe(haupt, rest)}. Wide shot, everyone visible from head to feet. In the first part "
               + (f"only {haupt} snaps the fingers of one hand while walking, {_und(rest)} {gehen} normally beside {ihn}. " if rest else
                  f"{haupt} walks casually and snaps the fingers of one hand. ")
               + f"In the middle part {haupt} starts to dance with wide side steps and swinging arms"
               + (f", {_und(rest)} {schauen} {ihn} and smile{'' if len(rest) > 1 else 's'}. " if rest else ". ")
               + (f"Only in the last part {_und(rest)} {steigen} in, and all dance the same wide steps to the left and to the right. " if rest else
                  f"Only in the last part {haupt} dances with big steps to the left and to the right and wide open arms. ")
               + "The camera glides backwards in front of " + ("them." if viele else f"{ihn}."))
        ende = f"{_reihe(haupt, rest)}, dancing towards the camera"
    elif baustein == "ensemble":
        tat = (f"Wide shot. {_und(alle)} {'dance' if viele else 'dances'}{' in a V formation' if viele else ''}, {_v_form(haupt, rest)}. "
               f"Behind them, {TAENZER} dances the same steps in two rows, slightly soft in focus. All dance the same choreography in unison towards the camera. "
               "In the first part they take two steps to the left and two steps to the right with low swinging arms. In the middle part they turn once around themselves and clap twice at chest height. "
               "Only in the last part both arms sweep up to the sky. The camera glides backwards and rises slightly.")
        ende = f"{_v_form(haupt, rest)}, the dancers in two rows behind them, all with raised arms"
    else:
        tat = (f"{_reihe(haupt, rest)}, {'standing side by side' if viele else 'standing'} and facing the camera. Medium wide shot. "
               + (f"{_und(rest)} {'smile' if len(rest) > 1 else 'smiles'} at {haupt}. Then all take one step forward together and raise their right arms to the sky at the same moment. "
                  "All strike a proud final pose, arms raised, and hold the pose until the last frame. " if viele else
                  f"Then {haupt} takes one step forward and raises the right arm to the sky. {haupt} strikes a proud final pose and holds the pose until the last frame. ")
               + "The camera pulls back slowly.")
        ende = f"{_reihe(haupt, rest)}, with raised right arm{'s' if viele else ''}, facing the camera"
    schluss = (f"{_und(alle)} each appear exactly once; no other person joins them in the foreground." if viele else
               f"{haupt} appears exactly once; no other person joins in the foreground.")
    teile = ["[Shot 1]", ort, TAKE, tat, f"Final state: {ende}.", schluss, planer.FORMAT_SATZ.get(projekt.get("format", "16:9"), "")]
    neu = [{"video_prompt": " ".join(t for t in teile if t)}]
    anwenden(neu, [], projekt)
    return neu[0]["video_prompt"]
