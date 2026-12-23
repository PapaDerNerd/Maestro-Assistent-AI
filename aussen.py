"""Ortswechsel nach draußen ohne eigenes Bild: „gehen aus dem Café raus“ und danach eine Szene „draußen …“.

Der äußere Teil beginnt immer mit einem eigenen Clip. Dort gelten Ortsbild, Ortsplan, feste Gegenstände und die Plätze
aus Schritt 6 nicht mehr, sonst zeigt H3 wieder den Innenraum."""
from __future__ import annotations

import re

MARKE = "The scene is now outside on the street"
BILD = r"(?:dem |the )?(?:bild|frame|picture|image|shot|view|scene)\b"
# "verlässt den Tisch" ist kein Ortswechsel
MOEBEL = r"(?:den |die |das |the )?(?:tisch|table|stuhl|chair|sofa|couch|bühne|stage|theke|counter|bett|bed|bank|bench|bild|frame|picture)\b"
RAUS = re.compile(r"\b(?:geh\w*|lauf\w*|läuf\w*|komm\w*|renn\w*|tret\w*|tritt|schlender\w*|eil\w*|spazier\w*)\b(?!.*\b(?:aus|out of) " + BILD + r")"
                  r".*\b(?:raus|hinaus|heraus|nach (?:draußen|draussen)|ins freie|vor die tür|auf die straße)\b"
                  r"|\b(?:verlassen|verlässt)\b(?! (?:sich\b|" + MOEBEL + "))"
                  r"|\b(?:walks?|goes|go|runs?|steps?|comes?|strolls?|hurry|hurries)\b.*\bout of (?!" + BILD + r")"
                  r"|\b(?:walks?|goes|go|runs?|steps?|comes?|strolls?|head|heads) outside\b"
                  r"|\b(?:leaves?|exits?) (?!" + MOEBEL + r")the\b", re.I)
AUSSEN = re.compile(r"\b(?:draußen|draussen|outside|outdoors|im freien|vor der tür|auf (?:der straße|dem gehweg|dem bürgersteig)|on the (?:street|sidewalk|pavement))\b", re.I)
DRINNEN = re.compile(r"\b(?:drinnen|drin|wieder (?:rein|hinein|herein)|zurück (?:im|ins|in der|in die)|back in(?:side|to)?|indoors)\b", re.I)
GEBAEUDE = re.compile(r"\b(?:out of|leaves?|exits?) (?:the |a |an )([a-z][\w-]*(?: [a-z][\w-]*)?)", re.I)
NACHT = re.compile(r"\b(?:nachts?|mitternacht|night|midnight|abends?|evening)\b", re.I)


def _wer(text: str, namen: list[str]) -> list[str]:
    da = [n for n in namen if re.search(r"(?<!\w)" + re.escape(n) + r"(?!\w)", text)]
    return namen if not da and re.search(r"\b(?:beide|alle|both|everyone|all of them)\b", text, re.I) else da


def geht_raus(a: dict, namen: list[str]) -> list[str]:
    """Figuren, die in dieser Handlung das Gebäude verlassen."""
    if not (RAUS.search(a.get("en") or "") or RAUS.search(a.get("text") or "")):
        return []
    return _wer(a.get("en") or "", namen)


def verschwindet(a: dict, namen: list[str]) -> list[str]:
    """Figuren, die danach nicht mehr zu sehen sind: aus dem Gebäude oder gemeinsam aus dem Bild."""
    en = a.get("en") or ""
    paar = _wer(en, namen) if re.search(r"\b(?:walk|run|step|go|move|leave|climb)(?:s|es)?\b[^.]*\bout of " + BILD, en, re.I) else []
    return geht_raus(a, namen) or (paar if len(paar) > 1 else [])


def szenen(p: dict) -> set[int]:
    """Nummern der Szenen draußen. Nur, wenn vorher alle Figuren hinausgegangen sind."""
    import planer
    if not p.get("beats"):
        return set()
    import drehbuch
    namen = [n for n in planer.namen(p) if n]
    aus, weg, draussen = set(), set(), False
    for nr, s in enumerate(drehbuch.zerlegen(p.get("szenen") or "", namen), 1):
        if draussen and DRINNEN.search(s["text"]):
            draussen, weg = False, set()
        elif not draussen and namen and weg >= set(namen) and AUSSEN.search(s["text"]):
            draussen = True
        if draussen:
            aus.add(nr)
        for a in p["beats"]:
            if a.get("szene") == nr:
                weg |= set(geht_raus(a, namen))
    return aus


def ende(p: dict, nr: int, zustaende: dict) -> list[str]:
    """Endzustand, wenn gerade alle hinausgegangen sind."""
    import planer
    namen = [n for n in planer.namen(p) if n]
    raus = {n for a in p.get("beats") or [] if a.get("szene") == nr for n in geht_raus(a, namen)}
    if nr in szenen(p) or not namen or raus != set(namen) or any(zustaende.get((n.casefold(), "")) != "" for n in namen):
        return []
    return [" and ".join(namen) + (" has" if len(namen) == 1 else " have") + f" left the {gebaeude(p)}"]


def start(p: dict) -> int:
    return min(szenen(p), default=0)


def gebaeude(p: dict) -> str:
    treffer = next((m for a in p.get("beats") or [] if (m := GEBAEUDE.search(a.get("en") or ""))), None)
    wort = treffer[1].split(" ")[0].lower() if treffer else ""
    return wort if wort and wort not in ("front", "main", "door") else "building"


def satz(p: dict) -> str:
    """Erster Satz des äußeren Clips. Er ersetzt die Beschreibung des Innenraums."""
    text = " ".join([p.get("szenen") or "", p.get("briefing") or "", *(b.get("steckbrief") or "" for b in p.get("bilder") or [] if b.get("rolle") == "scene")])
    return (f"{MARKE} in front of the {gebaeude(p)}, " + ("at night under street lamps" if NACHT.search(text) else "in natural daylight")
            + ", with its facade, shop window and entrance door behind the characters and no part of the interior around them")


def im_prompt(text: str) -> bool:
    return MARKE in (text or "")


def fenster_noetig() -> str:
    import handlung
    return handlung.msg("Der Ort wechselt nach draußen. Dafür braucht der Film mindestens zwei Clips. Bitte den Film länger machen, zum Beispiel 24 Sekunden.",
                        "The location changes to the outside. The film needs at least two clips for that. Please make it longer, for example 24 seconds.")
