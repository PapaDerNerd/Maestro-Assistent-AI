"""Regie-Bausteine je Musikstil (2.4.1 Test M und O). Bisher gibt es sie für Musical und Pop-Rock.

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
ZAEHLT = re.compile(r"\bExactly (?:two|three|four) people: (?:one|two|three|four)\b")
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
# Test O: im Stiltest „Keep On Walking“ (31.12.2026) mit Song gerendert. {band} = wer welches Instrument spielt.
POPROCK = {
    "strophe": ("🎸", "Lässige Strophe", "Easygoing verse", "Strophe",
                "the lead singer is alone in the picture and strolls towards the camera, playing the own instrument; three phases: first looks down the street or into the distance and sings, then sways the shoulders with the rhythm, only in the last part looks straight into the lens. {band}",
                r"\bstrums?\b|\bstrumming\b|\bstrolls?\b"),
    "groove": ("🎵", "Nah am Instrument", "Close on the player", "ohne Gesang",
               "one musician of the band alone in the picture, not the singer; the camera moves slowly from the hands on the instrument up to the face; first hands and hips, then head and shoulders nod to the groove, only in the last part this musician looks into the lens and grins. {band}",
               r"\bgroove\b|\bplucks?\b"),
    "explosion": ("💥", "Refrain-Explosion", "Chorus explosion", "Refrain",
                  "the whole band in one wide low-angle shot, everyone at a fixed place and fully visible, the drummer seated on the right next to the others and never hidden behind them; three phases: first all play almost motionless, then the drummer raises both sticks and the others bend their knees, only in the last part the others jump up together and all play with full energy. {band}",
                  r"\bjumps?\b[^.]{0,40}\b(?:up|together|high)\b"),
}
STILE = {"musical": MUSICAL, "poprock": POPROCK}

# Kennung: (Suchmuster in der Beschreibung der Figur, Aussehen, Gurt)
INSTRUMENTE = {
    "bass": (r"bass", "a single sunburst electric bass guitar", "a black strap"),
    "drums": (r"schlagzeug|drum", "a single dark red drum kit", ""),
    "akustik": (r"akustik|acoustic|western-?gitarre", "a single light natural-wood acoustic guitar with a fully rounded body", "a brown leather strap"),
    "egitarre": (r"gitar|guitar", "a single cherry red electric guitar", "a black strap"),
}
VERTEILT = ("akustik", "bass", "drums", "egitarre")   # ohne Angabe: Hauptstimme, dann die übrigen Figuren der Reihe nach


def band(projekt: dict) -> dict[str, str]:
    """{Figur: Instrument}. Zuerst zählt die Beschreibung („spielt E-Bass“), jedes Instrument gibt es einmal, höchstens vier Musiker."""
    haupt, rest = besetzung(projekt)
    text = {b.get("label"): f"{b.get('beschreibung') or ''} {b.get('ausruestung') or ''}" for b in steckbrief.figuren(projekt)}
    alle, aus = [n for n in [haupt, *rest] if n], {}
    for n in alle:
        for k, (muster, _, _) in INSTRUMENTE.items():
            if k not in aus.values() and re.search(muster, text.get(n, ""), re.I):
                aus[n] = k
                break
    for n in alle:
        frei = [k for k in VERTEILT if k not in aus.values()]
        if n not in aus and frei:
            aus[n] = frei[0]
    return {n: aus[n] for n in alle if n in aus}


def _instrument(k: str) -> str:
    _, was, gurt = INSTRUMENTE[k]
    return was + (f" on {gurt}" if gurt else "")


def _regel(projekt: dict, b: str) -> str:
    text = katalog(projekt)[b][4]
    if "{band}" not in text:
        return text
    return text.replace("{band}", "The band, always with the same words: " + ", ".join(
        f"{n} {'sits at' if k == 'drums' else 'plays'} {_instrument(k)}" for n, k in band(projekt).items()))


def eigene_aufstellung(projekt: dict, nr: int, prompt: str) -> bool:
    """Test O: Eine eingesetzte Fassung nennt Platz und Haltung selbst. „Opening state“ mit dem Endbild des vorigen Clips widerspricht ihr."""
    b = verteilung(projekt).get(nr) if nr and TAKE in (prompt or "") else ""
    return bool(b) and enthalten(b, prompt, projekt)


def katalog(projekt: dict) -> dict:
    """Bausteine des gewählten Musikstils, leer ohne passenden Stil."""
    import buehne
    import stil
    if projekt.get("art") == "kurzfilm" or buehne.aktiv(projekt):
        return {}
    solo = stil.solo(projekt)   # 2.5.0: Die Pop-Rock-Bausteine brauchen eine Band
    return next((STILE[g] for g in stil.auswahl(projekt)[0] if g in STILE and not (solo and g == "poprock")), {})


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


def _refrains(fenster: list[dict], nrn: list[int], lage: dict) -> list[int]:
    """Erster Clip jedes Refrains."""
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
    return bloecke


def _band_vorschlag(projekt: dict, fenster: list[dict], nrn: list[int], lage: dict) -> dict[int, str]:
    """Pop-Rock: Refrainbeginn = Explosion, ohne Gesang = nah am Instrument, Strophen und Ausklang lässig."""
    aus = {n: "explosion" for n in _refrains(fenster, nrn, lage)}
    leise = lambda n, b, weit: n not in aus and all(aus.get(n - i) != b and aus.get(n + i) != b for i in range(1, weit + 1))
    spieler = any(k != "drums" for n, k in band(projekt).items() if n != besetzung(projekt)[0])
    if lage[nrn[-1]] in ("gesang", "unbekannt") and nrn[-1] not in aus:
        aus[nrn[-1]] = "strophe"
    if spieler:
        for n in nrn:
            if lage[n] == "instrumental" and leise(n, "groove", 1):
                aus[n] = "groove"
    for n in nrn:
        if lage[n] == "gesang" and leise(n, "strophe", 2):
            aus[n] = "strophe"
    return aus


def vorschlag(projekt: dict, fenster: list[dict]) -> dict[int, str]:
    """{Clip-Nr.: Baustein}: höchstens einer je Clip, nicht jeder Clip bekommt einen."""
    if not katalog(projekt) or len(fenster) < 3 or not besetzung(projekt)[0]:
        return {}
    import singen
    nrn = [f["index"] for f in fenster]
    lage = {f["index"]: singen.lage(projekt, f)[0] for f in fenster}
    if "explosion" in katalog(projekt):
        return _band_vorschlag(projekt, fenster, nrn, lage)
    aus = {nrn[-1]: "pose"}
    bloecke = _refrains(fenster, nrn, lage)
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
    return (f"STAGING OF THIS CLIP (mandatory, {e[2]}): {_regel(projekt, b)}. Begin Shot 1 with one sentence that only describes the location. "
            "Prefer one continuous take.")


def plan_text(projekt: dict) -> str:
    """Überblick für das Konzept."""
    v = verteilung(projekt)
    if not v:
        return ""
    kat = katalog(projekt)
    return "STAGING PLAN (fixed, the idea of these clips must fit it): " + "; ".join(f"clip {n} = {kat[b][2]}: {_regel(projekt, b)}" for n, b in sorted(v.items()))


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
    """Die feste Tänzergruppe hat Kleidung und Unschärfe schon im Text. „Exactly three people“ zählt die Band, das sind keine Nebenfiguren."""
    prompt = prompt or ""
    if ZAEHLT.search(prompt):
        warnungen = [w for w in warnungen if not (w.get("regel") == "nebenfigur" and w.get("fund") == "people" or w.get("regel") == "gruppe_scharf"
                                                  or w.get("regel") == "person" and str(w.get("fund")).endswith(" people"))]
    if "sits at a single dark red drum kit" in prompt:   # der Platz am Schlagzeug ist eindeutig
        warnungen = [w for w in warnungen if w.get("regel") != "sitzen"]
    if TAENZER not in prompt:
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


ZAHL = ("no", "one", "two", "three", "four")


def _band_fassung(projekt: dict, baustein: str, haupt: str) -> tuple[str, str, list[str]]:
    """(Handlung, Endzustand, Figuren im Bild) der Pop-Rock-Bausteine."""
    import requisiten
    leute = band(projekt)
    if baustein == "explosion":
        stehend, sitzt = [n for n, k in leute.items() if k != "drums"], next((n for n, k in leute.items() if k == "drums"), "")
        plaetze = ["in front in the center", "on the left", "on the far left" if sitzt else "on the right", "on the far left"]
        wo = dict(zip(stehend, plaetze))
        zahl = len(leute)
        teile = [f"Wide low-angle shot{f' with the feet of {_und(stehend)} in view' if stehend else ''}."]
        if zahl > 1:
            # 31.12.2026: Lena saß halb verdeckt hinter Tom und stand noch einmal rechts daneben. Anzahl und freier Platz halfen.
            teile.append(f"Exactly {ZAHL[zahl]} people: " + (f"{ZAHL[len(stehend)]} standing with {'guitars' if len(stehend) > 1 else 'a guitar'}" if stehend else "")
                         + (" and one sitting at the drums" if sitzt else "") + ".")
        teile += [f"{n} stands {wo[n]} with {_instrument(leute[n])}." for n in stehend]
        platz = "On the right side of the frame" if stehend else "In the center of the frame"
        if sitzt:
            teile.append(f"{platz} {sitzt} sits at {_instrument('drums')}, fully visible, {f'next to {stehend[0]}, ' if stehend else ''}facing the camera, "
                         "with one drumstick in each hand, and the front of the bass drum points towards the camera.")
        teile.append(f"In the first part {f'all {ZAHL[zahl]} play' if zahl > 2 else 'both play' if zahl == 2 else f'{haupt} plays'} almost motionless, with small nods"
                     + (" and expectant glances at each other." if zahl > 1 else "."))
        beugen = f"{_und(stehend)} {'bend their knees' if len(stehend) > 1 else 'bends the knees'}"
        teile.append("In the middle part " + " and ".join(x for x in (f"{sitzt} stays seated and raises both drumsticks high" if sitzt else "", beugen if stehend else "") if x) + ".")
        sprung = (f"{_und(stehend)} {'jump up together, land with their feet wide apart and keep' if len(stehend) > 1 else 'jumps up high, lands with the feet wide apart and keeps'} "
                  "playing with big energetic movements and a beaming face")
        teile.append("Only in the last part " + " while ".join(x for x in (f"{sitzt} strikes the drums with full force" if sitzt else "", sprung if stehend else "") if x) + ".")
        teile.append("The camera pushes forward at the moment of the jump." if stehend else "The camera pushes forward.")
        ende = ", ".join([f"{n} stands {wo[n]} with the {'bass' if leute[n] == 'bass' else 'guitar'}" for n in stehend]
                         + ([f"{sitzt} sits at the drum kit" + (" on the right" if stehend else "")] if sitzt else []))
        return " ".join(teile), ende, list(leute)
    if baustein == "strophe":
        wer = haupt
    else:
        wer = next((n for k in ("bass", "egitarre", "akustik") for n, x in leute.items() if x == k and n != haupt), "" if leute.get(haupt) == "drums" else haupt)
        if not wer:
            raise ValueError("Für „Nah am Instrument“ braucht es eine Figur mit Gitarre oder Bass.")
    k, sein = leute[wer], requisiten.pronomen(projekt, wer)
    ding = "bass" if k == "bass" else "guitar"
    spielt = "" if k == "drums" else (INSTRUMENTE[k][1][0].upper() + INSTRUMENTE[k][1][1:] + f" hangs from {INSTRUMENTE[k][2]} in front of {sein} body, ")
    if baustein == "strophe":
        if spielt:
            spielt += f"{sein} left hand holds the neck and {sein} right hand {'plucks' if k == 'bass' else 'strums'} it in a relaxed rhythm. "
        return (f"Wide shot at eye level with {wer} visible from head to feet, the camera glides backwards in front of {wer} at walking pace. "
                f"{wer} strolls towards the camera with loose, easy steps. {spielt}"
                f"In the first part {wer} looks into the distance and sings with an easy smile. In the middle part {wer} sways the shoulders with the rhythm. "
                f"Only in the last part {wer} looks straight into the lens and sings to the viewer with a wide smile.",
                f"{wer} walks towards the camera" + (f", the {ding} in front of {sein} body, both hands on it" if spielt else ""), [wer])
    return (f"Medium shot from a slightly low angle, the camera moves slowly from the hands of {wer} up to {sein} face. {wer} stands with the feet apart. {spielt}"
            f"{sein} left hand moves along the neck and the fingers of {sein} right hand {'pluck' if k == 'bass' else 'strum'} the strings. "
            f"In the first part the frame shows the hands on the {ding} and the slow sway of the hips. In the middle part {sein} shoulders and {sein} head nod to the groove. "
            f"Only in the last part {wer} looks into the lens and grins.",
            f"{wer} stands with the {ding} in front of {sein} body, both hands on it", [wer])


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
    if baustein in POPROCK:
        tat, ende, alle = _band_fassung(projekt, baustein, haupt)
        viele = len(alle) > 1
    elif baustein == "ansingen":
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
               f"{alle[0]} appears exactly once; no other person joins in the foreground.")
    teile = ["[Shot 1]", ort, TAKE, tat, f"Final state: {ende}.", schluss, planer.FORMAT_SATZ.get(projekt.get("format", "16:9"), "")]
    neu = [{"video_prompt": " ".join(t for t in teile if t)}]
    anwenden(neu, [], projekt)
    return neu[0]["video_prompt"]
