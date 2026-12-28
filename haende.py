"""Handbelegung im Prompt: Wer ein Instrument mit beiden Händen spielt, kann nichts anderes halten.

Anlass: Im Musikvideo „Dam Dam Dudi“ (24.12.2026) verlangten neun Clips Geigenspiel und zugleich ein Glas in der rechten Hand.
H3 malte dafür eine dritte Hand. In 15 Clips lag die Geige „in his left hand“ und zugleich auf der Theke.
Geprüft wird je Shot und je Figur, repariert wird nur der Prompt-Text. Dialoge und feste Sätze bleiben unverändert."""
from __future__ import annotations

import re

INSTRUMENT = (r"(?:violin|fiddle|viola|cello|double bass|guitar|bass guitar|banjo|mandolin|ukulele|lute|harp|accordion|piano|keyboard|"
              r"organ|synthesizer|drums?|drum kit|saxophone|flute|clarinet|bagpipes?|trombone)")
GLEICH = {"fiddle": "violin", "drum": "drums", "drum kit": "drums", "bagpipe": "bagpipes", "bass guitar": "guitar", "keyboard": "piano"}
MIT_BOGEN = {"violin", "viola", "cello", "double bass"}
ZUBEHOER = re.compile(r"\b(?:bow|pick|plectrum|drum ?sticks?|sticks?|mallets?|neck|strings?|capo|hand|hands|arm|" + INSTRUMENT + r")$", re.I)
SPIELT = re.compile(
    r"\b(?:plays?|playing|strums?|strumming|bows|bowing|plucks?|plucking)\b(?!\s+with\b)(?:(?!\b(?:while|as|to|for|on stage)\b)[^.;,]){0,40}?"
    r"\b(?P<i1>" + INSTRUMENT + r")\b"
    r"|\b(?P<i2>" + INSTRUMENT + r")\b[^.;]{0,80}?\b(?:bowing|strumming) it\b"
    r"|\b(?P<i3>" + INSTRUMENT + r")\b[^.;]{0,60}?\bthe strings (?:hum|sing|vibrat|ring)\w*"
    r"|\b(?P<b>(?:his|her|their|the) bow (?:mov|glid|danc|saw|slid|fly)\w*|(?:raises?|draws?|drawing) (?:the|his|her) bow)", re.I)
KLAMMER = r"(?:\s*\((?:outer|inner|left|right|free)[^)]*\))?"
HAND = r"in (?:his|her|their) (?:(?:left|right|other|free|outer) )?hands?" + KLAMMER
# „the silver microphone in his right hand“, „the drink spins slightly in his right hand“
HAELT = re.compile(r"(?P<art>\b(?:the|a|an|his|her|one)\s+)(?P<ding>(?:single\s+)?[a-z][\w'-]*(?:\s+[a-z][\w'-]*){0,4}?)"
                   r"(?P<verb>\s+(?:is\s+)?(?:still\s+|now\s+)?(?:held|raised|spins?|spinning|sways?|swaying|swings?|swinging|glows?|glowing|vibrates?|"
                   r"vibrating|sloshes|sloshing|clutched|tilted)(?:\s+\w+ly)?|\s+still|\s+now)?\s+(?P<hand>" + HAND + r")(?P<still>\s+still\b)?", re.I)
RUHT = re.compile(HAELT.pattern + r",?\s+(?P<liegt>(?:rests?|lies|lying|sits|stands|leans|is (?:lying|resting|placed))\s+(?:on|against|in|at)\s+"
                  r"(?!(?:his|her|their)\b)(?:the|a)\b)", re.I)
# „the violin rests on the bar, untouched“
LIEGT = re.compile(r"(?P<vor>\b(?:the|a|an|his|her)\s+(?:[a-z][\w'-]*\s+){0,3}?)(?P<ding>" + INSTRUMENT + r")(?P<hand>\s+" + HAND + r")?,?\s+"
                   r"(?:still\s+)?(?:rests?|remains?|stays|lies|lying|sits|leans|is (?:lying|resting|placed))\s+(?:on|against|in|at)\s+"
                   r"(?!(?:his|her|their)\b)(?:the|a)\s+[^,.;]+(?:,\s*untouched)?", re.I)
ABGELEGT = r"\b(?:puts?|sets?|places?|lays?|laying|placing|putting|setting|(?<!both )(?<!left )(?<!right )hands|gives?|drops?|tosses|finishes)\b"
NIMMT = r"\b(?:takes?|picks? up|grabs?|lifts?|reaches for|taking|picking up|grabbing)\b"
FLAECHE = re.compile(r"\bon the (?P<f>bar counter|bar|counter|coffee table|table|piano|sideboard|shelf|window ?sill|workbench|desk)\b(?!\s+stool)", re.I)
ORTSWORT = re.compile(r"\b(?:bar counter|counter|coffee table|table|sideboard|desk)\b|\bbar\b(?=[^.]{0,40}\b(?:center|left|right|polished|wood))", re.I)
SHOT = re.compile(r"(\[Shot \d+\](?:\s*At \d+:\d+\.\d+,)?)")
REDE = re.compile(r"(<d\b.*?</d>)", re.S | re.I)


def _nomen(ding: str) -> str:
    return ding.split()[-1].lower()


def _instrument(m) -> str:
    if m.group("b"):
        return "violin"
    name = next(m.group(g) for g in ("i1", "i2", "i3") if m.group(g)).lower()
    return GLEICH.get(name, name)


def _figur(text: str, bis: int, figuren) -> str:
    """Zuletzt genannte Figur vor der Stelle."""
    funde = [(m.end(), n) for n in figuren or () if n for m in re.finditer(rf"(?<!\w){re.escape(n)}(?!\w)", text[:bis])]
    return max(funde)[1] if funde else ""


def _selbe(a: str, b: str) -> bool:
    return not a or not b or a == b   # ohne Namen davor zählt die einzige genannte Figur


def _stuecke(prompt: str) -> list[tuple[str, bool]]:
    """(Text, prüfbar): feste Sätze des Assistenten und Dialoge sind nicht prüfbar."""
    import steckbrief
    grenzen = sorted([m.span() for m in steckbrief.EIGENE_SAETZE.finditer(prompt) if m.end() > m.start()]
                     + [m.span() for m in REDE.finditer(prompt)])
    aus, pos = [], 0
    for a, b in grenzen:
        if a < pos:
            pos = max(pos, b)
            continue
        aus += [(prompt[pos:a], True), (prompt[a:b], False)]
        pos = b
    return aus + [(prompt[pos:], True)]


def _shots(prompt: str) -> list[str]:
    text = "".join(t if frei else " " for t, frei in _stuecke(prompt or ""))
    return SHOT.split(text.split("Soundscape:")[0])[::2]


def _gespielt_und_abgelegt(text: str, figuren) -> list[dict]:
    """Das Instrument wird gespielt und liegt im selben Shot, ohne dass es jemand nimmt oder weglegt."""
    funde = []
    for m in LIEGT.finditer(text):
        name = GLEICH.get(m.group("ding").lower(), m.group("ding").lower())
        for s in SPIELT.finditer(text):
            if _instrument(s) != name or not _selbe(_figur(text, m.start(), figuren), _figur(text, s.end(), figuren)):
                continue
            dazwischen = text[min(m.end(), s.end()):max(m.start(), s.start())]
            wechsel = NIMMT if m.start() < s.start() else ABGELEGT
            if not re.search(wechsel + rf"[^.;]*\b(?:{re.escape(m.group('ding'))}|it)\b", dazwischen, re.I):
                funde.append({"art": "gespielt_liegt", "ding": m.group("ding"), "fund": m.group(0)})
                break
    return funde


def _konflikte_im_shot(text: str, figuren) -> list[dict]:
    funde = _gespielt_und_abgelegt(text, figuren)
    for m in RUHT.finditer(text):
        if any(m.group(0) in f["fund"] for f in funde):
            continue
        if not re.search(r"\b(?:hand|hands)$", m.group("ding"), re.I):
            funde.append({"art": "zwei_orte", "ding": m.group("ding"), "fund": m.group(0)})
    for s in SPIELT.finditer(text):
        wer, instrument = _figur(text, s.end(), figuren), _instrument(s)
        for h in HAELT.finditer(text):
            nomen = _nomen(h.group("ding"))
            if ZUBEHOER.search(h.group("ding")) or not _selbe(_figur(text, h.start(), figuren), wer):
                continue
            a, b = min(h.end(), s.start()), max(h.start(), s.end())
            dazwischen = text[a:b]
            if h.start() < s.start():   # erst trinken, dann abstellen, dann spielen
                if re.search(ABGELEGT + rf"[^.;]*\b(?:{re.escape(nomen)}|it)\b", dazwischen, re.I):
                    continue
            elif re.search(NIMMT + rf"[^.;]*$", text[max(0, h.start() - 25):h.start()], re.I):   # erst spielen, dann nehmen
                continue
            if not any(f["art"] == "drei_haende" and f["nomen"] == nomen for f in funde):
                funde.append({"art": "drei_haende", "ding": h.group("ding"), "nomen": nomen, "instrument": instrument,
                              "wer": wer, "fund": h.group(0)})
    return funde


def konflikte(prompt: str, figuren=None) -> list[dict]:
    return [dict(f, shot=i or 1) for i, text in enumerate(_shots(prompt)) for f in _konflikte_im_shot(text, figuren)]


def _flaeche(text: str, prompt: str) -> str:
    if m := FLAECHE.search(text) or FLAECHE.search(prompt):
        return "on the " + m.group("f").lower()
    if m := ORTSWORT.search(prompt):
        return "on the " + m.group(0).lower()
    return "on the floor"


def _ablegen(text: str, nomen: str, ort: str) -> str:
    """Der Gegenstand steht im ganzen Shot an einem festen Platz, statt in der Hand zu sein."""
    def neu(m):
        if _nomen(m.group("ding")) != nomen:
            return m.group(0)
        steht = " stands" if re.search(r"(?:spin|sway|swing|glow|vibrate|sloshe)s?\b", m.group("verb") or "", re.I) else ""   # Python 3.10: kein Backslash in f-Strings
        return f"{m.group('art')}{m.group('ding')}{steht} {ort}"
    halten = re.compile(r"\b(?:still\s+)?(?:holds?|holding|grips?|gripping|raises?|raising)\s+(?=" + HAELT.pattern.replace("?P<", "?P<x_") + ")", re.I)
    def verb_weg(m):
        ding = re.match(HAELT.pattern, text[m.end():], re.I)
        return "" if ding and _nomen(ding.group("ding")) == nomen else m.group(0)
    text = halten.sub(verb_weg, text)
    text = HAELT.sub(neu, text)
    # „the violin in his left hand and the drink on the bar“ -> eigener Satzteil, sonst liegt beides auf der Theke
    return re.sub(rf"\s+and (the (?:[\w'-]+ ){{0,4}}?{re.escape(nomen)} {re.escape(ort)})", r", \1", text, flags=re.I)


def _haltung(instrument: str) -> str:
    if instrument in ("violin", "viola"):
        return f" The {instrument} is under {{pron}} chin, the left hand on its neck and the right hand moving the bow."
    if instrument in MIT_BOGEN:
        return f" The left hand is on the neck of the {instrument}, the right hand moves the bow."
    return f" Both hands are on the {instrument}."


def reparieren(prompt: str, figuren=None) -> tuple[str, list[dict]]:
    """(neuer Prompt, Änderungen). Ohne eindeutigen Widerspruch bleibt der Text zeichengleich."""
    if not konflikte(prompt, figuren):
        return prompt, []
    aenderungen = []
    marken = []   # Dialoge und feste Sätze gegen Platzhalter tauschen, damit die Shots zusammenhängend bleiben
    offen = ""
    for t, frei in _stuecke(prompt):
        if frei:
            offen += t
        else:
            offen += f"\u27e6H{len(marken)}\u27e7"
            marken.append(t)
    kopf, trenner, klang = offen.partition("Soundscape:")
    teile = SHOT.split(kopf)
    for i in range(0, len(teile), 2):
        for f in _konflikte_im_shot(teile[i], figuren):
            alt = teile[i]
            if f["art"] == "gespielt_liegt":
                hand = re.search(HAND, f["fund"], re.I)
                ding = LIEGT.match(f["fund"])
                pron = "her" if re.search(r"\bher\b", f["fund"], re.I) else "his"
                teile[i] = teile[i].replace(f["fund"], f"{ding.group('vor')}{ding.group('ding')} {hand.group(0) if hand else f'in {pron} left hand'}")
                neu = "ist in der Hand, weil es gespielt wird"
            elif f["art"] == "zwei_orte":
                teile[i] = RUHT.sub(lambda m: m.group("art") + m.group("ding") + " " + m.group("liegt"), teile[i])
                neu = "liegt nur noch dort, nicht mehr in der Hand"
            else:
                teile[i] = _ablegen(teile[i], f["nomen"], _flaeche(teile[i], prompt))
                pron = "her" if re.search(r"\bher (?:left|right|other) hand|\bshe\b", alt, re.I) else "his"
                satz = _haltung(f["instrument"]).format(pron=pron)
                if satz.strip() not in teile[i] and (s := SPIELT.search(teile[i])):
                    ende = re.search(r"[.;](?=\s|$)", teile[i][s.end():])
                    p = s.end() + ende.end() if ende else len(teile[i])
                    davor = teile[i][:p].rstrip()
                    teile[i] = re.sub(r";$", ".", davor) + satz + re.sub(r"^(\s*)([a-z])", lambda m: m.group(1) + m.group(2).upper(), teile[i][p:])
                neu = "steht jetzt daneben, beide Hände sind am Instrument"
            if teile[i] != alt:
                aenderungen.append({"regel": "haende_voll", "alt": f["fund"], "neu": neu})
    fertig = "".join(teile) + trenner + klang
    return re.sub("\u27e6H(\\d+)\u27e7", lambda m: marken[int(m.group(1))], fertig), aenderungen


def warnung(prompt: str, figuren=None) -> dict | None:
    funde = konflikte(prompt, figuren)
    if not funde:
        return None
    f = next((x for x in funde if x["art"] == "drei_haende"), funde[0])
    text = (f"Drei Hände nötig: Beim Spielen ({f['instrument']}) sind beide Hände belegt, im selben Shot steht aber „{f['fund']}“. "
            "H3 malt dann eine dritte Hand. 🔧 stellt den Gegenstand ab."
            if f["art"] == "drei_haende" else
            f"Das Instrument wird gespielt und liegt gleichzeitig ab: „{f['fund']}“. 🔧 lässt es in der Hand."
            if f["art"] == "gespielt_liegt" else
            f"Ein Ding an zwei Orten: „{f['fund'].strip()} …“. H3 zeigt es dann doppelt oder springend. 🔧 lässt es nur noch liegen.")
    return {"regel": "haende_voll", "stufe": "rot", "fund": f["fund"], "stellen": list(dict.fromkeys(x["fund"] for x in funde)), "text": text}
