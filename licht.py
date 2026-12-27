"""Show-Lichter vermeiden (2.4.0 Test V).

Anlass: „Skal to the Gods“ (26.12.2026). Zweimal standen Neonröhren und farbige Lichtstrahlen in einer Wikingerszene. H3 hat
sie nicht erfunden, die planende KI hat sie aus „electronic dance“ und „Rave“ abgeleitet und in Look, Ort und Prompts geschrieben.
Ein Negativ-Prompt hilft nicht: H3 Fused rechnet mit guidance_scale 1.0, und verneinte Dinge im Prompt („the neon tubes are unlit“)
setzt H3 erst recht ins Bild. Deshalb: der planenden KI nur Lichtquellen des Orts erlauben und Funde vor dem Render streichen.

projekt['licht']: 'auto' (Standard: nur was Ort oder Briefing nennen; Bühnenauftritt bleibt frei), 'aus' (nie), 'an' (frei).

Test Z5 (27.12.2026, Hinweis von Codex): Gestrichen wird nur noch reine Beleuchtung („Neon tubes glow behind him“). Gegenstände und
Handlungen („A laser cuts the door open“, „A neon sign points to the exit“) bleiben stehen, dazu gibt es einen gelben Hinweis.
Einzeln ausgeschlossene Lichter („Nachtclub ohne Laser“) gelten auch dort, wo Show-Licht sonst erlaubt ist.
"""
from __future__ import annotations

import re

_FARBE = r"(?:cyan|magenta|turquoise|teal|purple|violet|colou?red|colou?rful|multi-?colou?red)"
ARTEN = {   # Art: (Muster im englischen Prompt, Wort im Briefing, Name für die KI)
    "neon": (r"\bneon\b(?:[- ](?:tubes?|lights?|signs?|accents?|glow|beams?|strips?))?|\blight tubes?\b",
             r"\bneon\w*|\bleuchtreklame\w*|\blichtreklame\w*|\bleuchtschrift\w*", "neon"),
    "laser": (r"\blasers?\b(?: (?:beams?|lights?|show))?", r"\blaser\w*", "lasers"),
    "led": (r"\bLED\b(?:[- ](?:tubes?|lights?|strips?|walls?|panels?|bars?))?", r"\bLEDs?\b|\bLED-\w+", "LED lights"),
    "disco": (r"\bdisco (?:balls?|lights?)\b", r"\bdisk?co\w*|\bdisko\w*", "disco lights"),
    "strobo": (r"\bstrobes?\b(?: lights?)?|\bstroboscop\w*", r"\bstrobo\w*|\bstrobe\w*", "strobes"),
    "show": (r"\bmoving heads?\b|\b(?:stage|club|party|rave|show) ?(?:lights?|lighting)\b|\bspotlights?\b",
             r"\bscheinwerfer\w*|\bspotlights?\b|\blichtshow\w*|\blight ?show\b|\bb(?:ü|ue)hnenlicht\w*|\bstage lights?\b"
             r"|\bpartylicht\w*|\bclublicht\w*", "stage or club lights"),
    "farbe": (rf"\b{_FARBE}(?:(?:,| and|/) ?{_FARBE})* (?:light |stage )?(?:beams?|lights?|lighting|spotlights?|glow)\b",
              r"\blight beams\b|\blichtstrahlen\b", "colored light beams"),
}
ALLE = frozenset(ARTEN)
WORT = re.compile("|".join(m for m, _, _ in ARTEN.values()), re.I)
# Orte und Welten, zu denen solche Lichter gehören
WELT = re.compile(r"\bnachtclub\w*|\bnight ?club\w*|(?<!golf )(?<!yacht )(?<!book )(?<!tennis )\bclub\b|\btechnoclub\w*|\bclubszene\w*"
                  r"|\bdiscothe\w*|\bdiskothe\w*|\bsci-?fi\b|\bscience[- ]?fiction\b|\bcyberpunk\w*|\bfuturis\w*|\braumschiff\w*|\braumstation\w*"
                  r"|\bweltraum\w*|\bweltall\b|\bspace ?ship\w*|\bspace station\w*|\bstarship\w*|\bkonzertb(?:ü|ue)hne\w*", re.I)
NEIN = re.compile(r"\b(?:kein\w*|ohne|nie|niemals|nicht|no|without|never|avoid)\b(?:(?!\b(?:mit|aber|sondern|dafür|nur|with|but|only)\b)[^.;\n]){0,60}$", re.I)
REGEL = ("LIGHT: every light comes from a visible source that belongs to this place and era (sun, moon, sky, fire, torches, candles, "
         "lanterns, room lamps, street lamps). The music genre never adds light sources: electronic, dance or rave music does NOT mean neon, "
         "lasers, LED tubes, colored beams, strobes, disco or stage lights. Show the energy with movement, cuts, sparks, flames, water and "
         "smoke instead. Never mention absent or switched-off lights, simply describe the light that is there")


def _wuensche(projekt: dict) -> tuple[bool, set[str]]:
    """(Passt Show-Licht zu Briefing, Drehbuch, Bühnenwünschen oder Ort?, ausdrücklich ausgeschlossene Arten)"""
    texte = [projekt.get(k) for k in ("briefing", "szenen", "buehne_details")]
    for b in projekt.get("bilder") or []:
        if isinstance(b, dict) and b.get("rolle") != "character":
            texte += [b.get("beschreibung"), b.get("steckbrief")]
    ja, nein, welt = set(), set(), False
    for text in texte:
        text = str(text or "")
        for art, (_, wort, _) in ARTEN.items():
            for m in re.finditer(wort, text, re.I):
                (nein if NEIN.search(text[:m.start()]) else ja).add(art)
        welt = welt or any(not NEIN.search(text[:m.start()]) for m in WELT.finditer(text))
    return bool(ja) or welt, nein - ja


def verboten(projekt: dict) -> frozenset[str]:
    """Lichtarten, die nicht ins Bild sollen."""
    projekt = projekt or {}
    wahl = str(projekt.get("licht") or "auto")
    if wahl in ("aus", "an"):
        return ALLE if wahl == "aus" else frozenset()
    passt, nein = _wuensche(projekt)
    if passt or projekt.get("art") != "kurzfilm" and projekt.get("videoart") == "buehne":
        return frozenset(nein)
    return ALLE


def meiden(projekt: dict) -> bool:
    return verboten(projekt) == ALLE


def ausgeschlossen(projekt: dict) -> str:
    """Einzeln ausgeschlossene Lichter als englische Aufzählung, leer wenn alles oder nichts verboten ist."""
    weg = verboten(projekt)
    return "" if weg == ALLE else ", ".join(name for art, (_, _, name) in ARTEN.items() if art in weg)


def regel(projekt: dict) -> str:
    """Vorgabe für die planende KI, leer wenn alles erlaubt ist."""
    if meiden(projekt):
        return REGEL
    namen = ausgeschlossen(projekt)
    return f"LIGHT: the user excluded {namen}. Never mention them, not even as absent" if namen else ""


def merken(prompt: str, weg: list[str], bisher: list[dict]) -> list[dict]:
    """Gestrichene Sätze mit ihrem Shot, damit sie sich an der richtigen Stelle zurückholen lassen."""
    aus = list(bisher or [])
    for teil in weg:
        i = prompt.find(teil)
        shots = re.findall(r"\[Shot (\d+)\]", prompt[:i]) if i >= 0 else []
        satz = " ".join(teil.split())
        if satz not in [x["satz"] for x in aus]:
            aus.append({"satz": satz, "shot": int(shots[-1]) if shots else 1})
    return aus


def _frei(prompt: str) -> tuple[str, list[str]]:
    """Gesungenes, Dialog und der feste Ort-Satz bleiben außen vor."""
    import pruefung
    import steckbrief
    stuecke: list[str] = []

    def merken(m):
        stuecke.append(m.group(0))
        return f"\u27e6L{len(stuecke) - 1}\u27e7"
    text = re.sub(r"<d>.*?</d>", merken, prompt or "", flags=re.S)
    text = pruefung.GESUNGEN.sub(merken, text)
    marken = "|".join(re.escape(m) for m in (steckbrief.MARKE, steckbrief.MARKE_ORT, steckbrief.MARKE_NEBEN))
    return re.sub(rf"(?:{marken})[^.]*\.", merken, text), stuecke


def _zurueck(text: str, stuecke: list[str]) -> str:
    while "\u27e6L" in text:
        text = re.sub("\u27e6L(\\d+)\u27e7", lambda m: stuecke[int(m.group(1))], text)
    return text


def _satz(text: str) -> str:
    text = re.sub(r"^\s*(?:\[Shot \d+\]\s*)?(?:At \d\d:\d\d(?:\.\d+)?,?\s*)?", "", text or "")
    return re.sub(r"\W+", " ", text).strip().lower()


def _art(m: re.Match) -> str:
    return next(a for a, (muster, _, _) in ARTEN.items() if re.fullmatch(muster, m.group(0), re.I))


def _treffer(text: str, weg=ALLE) -> list[re.Match]:
    return [m for m in WORT.finditer(text) if _art(m) in weg]


def funde(prompt: str, weg=ALLE, behalten=()) -> list[str]:
    fest = {_satz(b) for b in behalten}
    return list(dict.fromkeys(m.group(0).lower() for teil in re.split(r"(?:[!?;]|\.(?!\d))\s*", _frei(prompt)[0]) if _satz(teil) not in fest
                              for m in _treffer(teil, weg)))


LEUCHTET = re.compile(r"\b(?:flar|flash|flicker|glow|shin|puls|blink|sweep|illuminat|light|fill|bath|wash|hang|lin|cast|danc|mov|spin|rotat|glitter"
                      r"|sparkl|paint|reflect|streak|stream|criss-?cross|cross|surround|tint)(?:e?s|ed|ing|e)?\b|\b(?:is|are|lit|unlit|swept|hung)\b"
                      r"|\bcut(?:s|ting)? through the (?:air|smoke|fog|haze|mist|dark\w*|night)\b", re.I)
HANDELT = re.compile(r"\bcut(?:s|ting)?\b(?! through the (?:air|smoke|fog|haze|mist|dark|night))|\b(?:hit|strik|struck|open|clos|destroy|burn|melt|point|show"
                     r"|read|spell|say|writ|display|shoot|shot|explod|scan|reveal|guid|lead|warn|signal|break|crash|collaps|targets?|block|trigger"
                     r"|carv|weld|slic|pierc|activat)(?:e?s|ed|ing|e)?\b|\bfir(?:es at|ed|ing)\b", re.I)
WO = re.compile(r"\s*(?:(?:in|on|along|behind|above|over|through|across|at|under|around|from|between)\b.*)?", re.I | re.S)
VORN = re.compile(r"(?:(?:the|a|an|two|several|many|bright|soft|warm|cold|cool|thin|wide|moving|and|with|cyan|magenta)[\s,]*)*", re.I)


def _nennt(teil: str, namen) -> bool:
    return "\u27e6" in teil or any(n and re.search(rf"(?<!\w){re.escape(n)}(?!\w)", teil, re.I) for n in namen)


def _nur_beleuchtung(teil: str, namen, weg) -> bool:
    """Handelt der Satzteil nur von Beleuchtung? Schilder, Werkzeuge, Waffen und alles, was etwas bewirkt, zählt nicht dazu."""
    m = next(iter(_treffer(teil, weg)), None)
    if not m or _nennt(teil, namen) or HANDELT.search(teil[m.end():]) or re.search(r"\bsigns?\b", teil, re.I):
        return False
    if not VORN.fullmatch(teil[:m.start()].strip()):   # das Licht ist selbst das Subjekt
        return False
    rest = teil[m.end():]
    return bool(LEUCHTET.search(rest) or WO.fullmatch(rest))


def streichen(prompt: str, namen=(), weg=ALLE, behalten=(), alles: bool = False) -> tuple[str, list[str]]:
    """Sätze und Nebensätze, die nur von unerwünschter Beleuchtung handeln, entfernen. Sätze mit einer Figur, einem Gegenstand oder
    einer Handlung bleiben (gelber Hinweis in der Prüfung). alles=True: auf Klick auch die unklaren Stellen ohne Figur."""
    text, stuecke = _frei(prompt)
    fest = {_satz(b) for b in behalten}
    raus: list[str] = []

    def fort(teil: str) -> bool:
        if _satz(_zurueck(teil, stuecke)) in fest:
            return False
        return bool(_treffer(teil, weg)) and not _nennt(teil, namen) if alles else _nur_beleuchtung(teil, namen, weg)
    neu = []
    for satz in re.findall(r"(?:[^.!?]|\.(?=\d))*[.!?]+\s*|(?:[^.!?]|\.(?=\d))+$", text):   # „00:05.900“ ist kein Satzende
        marke = re.match(r"\s*(?:\[Shot \d+\]\s*)?(?:At \d\d:\d\d(?:\.\d+)?,?\s*)?", satz).group(0)
        kern = satz[len(marke):]
        ende = re.search(r"[.!?]*\s*$", kern).group(0)
        teile = re.split(r";\s*", kern[:len(kern) - len(ende)] if ende else kern)
        bleibt = [t for t in teile if not fort(t)]
        if len(bleibt) == len(teile):
            neu.append(satz)
            continue
        raus += [t.strip() for t in teile if t not in bleibt]
        rest = "; ".join(bleibt).strip()
        neu.append(marke + (rest + ende if rest and not re.fullmatch(r"Final state:?", rest) else ""))
    return (_zurueck("".join(neu), stuecke), raus) if raus else (prompt, [])
