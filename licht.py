"""Show-Lichter vermeiden (2.4.0 Test V).

Anlass: „Skal to the Gods“ (26.12.2026). Zweimal standen Neonröhren und farbige Lichtstrahlen in einer Wikingerszene. H3 hat
sie nicht erfunden, die planende KI hat sie aus „electronic dance“ und „Rave“ abgeleitet und in Look, Ort und Prompts geschrieben.
Ein Negativ-Prompt hilft nicht: H3 Fused rechnet mit guidance_scale 1.0, und verneinte Dinge im Prompt („the neon tubes are unlit“)
setzt H3 erst recht ins Bild. Deshalb: der planenden KI nur Lichtquellen des Orts erlauben und Funde vor dem Render streichen.

projekt['licht']: 'auto' (Standard: nur was Ort oder Briefing nennen; Bühnenauftritt bleibt frei), 'aus' (nie), 'an' (frei).
"""
from __future__ import annotations

import re

_FARBE = r"(?:cyan|magenta|turquoise|teal|purple|violet|colou?red|colou?rful|multi-?colou?red)"
WORT = re.compile(
    r"\bneon\b(?:[- ](?:tubes?|lights?|signs?|accents?|glow|beams?|strips?))?"
    r"|\blasers?\b(?: (?:beams?|lights?|show))?"
    r"|\bLED\b(?:[- ](?:tubes?|lights?|strips?|walls?|panels?|bars?))?"
    r"|\bdisco (?:balls?|lights?)\b|\bstrobes?\b(?: lights?)?|\bstroboscop\w*|\bmoving heads?\b"
    r"|\b(?:stage|club|party|rave|show) ?(?:lights?|lighting)\b|\bspotlights?\b|\blight tubes?\b"
    rf"|\b{_FARBE}(?:(?:,| and|/) ?{_FARBE})* (?:light |stage )?(?:beams?|lights?|lighting|spotlights?|glow)\b", re.I)
WUNSCH = re.compile(r"\bneon\w*|\blaser\w*|\bLEDs?\b|\bLED-\w+|\bdisco\w*|\bstrobo\w*|\bstrobe\w*|\bscheinwerfer\w*|\bspotlights?\b"
                    r"|\blichtshow\w*|\blight ?show\b|\bb(?:ü|ue)hnenlicht\w*|\bstage lights?\b|\bnachtclub\w*|\bnight ?club\w*"
                    r"|\blight beams\b|\blichtstrahlen\b", re.I)
NEIN = re.compile(r"\b(?:kein\w*|ohne|nie|niemals|nicht|no|without|never|avoid)\b[^.;\n]{0,60}$", re.I)
REGEL = ("LIGHT: every light comes from a visible source that belongs to this place and era (sun, moon, sky, fire, torches, candles, "
         "lanterns, room lamps, street lamps). The music genre never adds light sources: electronic, dance or rave music does NOT mean neon, "
         "lasers, LED tubes, colored beams, strobes, disco or stage lights. Show the energy with movement, cuts, sparks, flames, water and "
         "smoke instead. Never mention absent or switched-off lights, simply describe the light that is there")


def gewuenscht(projekt: dict) -> bool:
    """Nennt der Nutzer selbst solche Lichter (Briefing, Drehbuch, Bühnenwünsche, Ort)? Verneinungen zählen nicht."""
    texte = [projekt.get(k) for k in ("briefing", "szenen", "buehne_details")]
    for b in projekt.get("bilder") or []:
        if isinstance(b, dict) and b.get("rolle") != "character":
            texte += [b.get("beschreibung"), b.get("steckbrief")]
    for text in texte:
        text = str(text or "")
        if any(not NEIN.search(text[:m.start()]) for m in WUNSCH.finditer(text)):
            return True
    return False


def meiden(projekt: dict) -> bool:
    wahl = str((projekt or {}).get("licht") or "auto")
    if wahl in ("aus", "an"):
        return wahl == "aus"
    if projekt.get("art") != "kurzfilm" and projekt.get("videoart") == "buehne":
        return False
    return not gewuenscht(projekt)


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


def funde(prompt: str) -> list[str]:
    return list(dict.fromkeys(m.group(0).lower() for m in WORT.finditer(_frei(prompt)[0])))


def streichen(prompt: str, namen=()) -> tuple[str, list[str]]:
    """Sätze und Nebensätze, die nur von Show-Lichtern handeln, entfernen. Sätze mit einer Figur bleiben (Warnung in der Prüfung)."""
    text, stuecke = _frei(prompt)
    weg: list[str] = []

    def nur_licht(teil: str) -> bool:
        m = WORT.search(teil)
        if not m or "\u27e6" in teil or any(n and re.search(rf"(?<!\w){re.escape(n)}(?!\w)", teil, re.I) for n in namen):
            return False
        vorn = teil[:m.start()].strip().lower()   # das Licht ist selbst das Subjekt
        return bool(re.fullmatch(r"(?:(?:the|a|an|two|several|many|bright|soft|warm|cold|cool|thin|wide|moving|and|cyan|magenta)[\s,]*)*", vorn))
    neu = []
    for satz in re.findall(r"[^.!?]*[.!?]+\s*|[^.!?]+$", text):
        marke = re.match(r"\s*(?:\[Shot \d+\]\s*)?(?:At \d\d:\d\d\.?$)?", satz).group(0)
        kern = satz[len(marke):]
        ende = re.search(r"[.!?]*\s*$", kern).group(0)
        teile = re.split(r";\s*", kern[:len(kern) - len(ende)] if ende else kern)
        bleibt = [t for t in teile if not nur_licht(t)]
        if len(bleibt) == len(teile):
            neu.append(satz)
            continue
        weg += [t.strip() for t in teile if t not in bleibt]
        rest = "; ".join(bleibt).strip()
        neu.append(marke + (rest + ende if rest and not re.fullmatch(r"Final state:?", rest) else ""))
    return (_zurueck("".join(neu), stuecke), weg) if weg else (prompt, [])
