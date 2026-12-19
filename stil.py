"""Stil-Auswahl (seit v1.33.0): Genre/Stimmung (mehrere) und Bild-Look (einer).

Der gewählte Stil wird als fester englischer Satz wortgleich in Shot 1 jedes Clips eingesetzt
("Style (identical in every clip): …") und als Vorgabe an Briefing, Regie-Konzept und Prompt-Planer
gegeben. Die Bausteine beschreiben nur Stimmung, Farbgebung und Kamera – keine Lichtquellen, Orte oder
Gegenstände. So bleiben fester Ort, Tageszeit und Requisiten unberührt.
Ohne Auswahl ändert sich nichts.
"""
from __future__ import annotations

import re

MARKE_STIL = "Style (identical in every clip):"
MAX_GENRES = 3

# id: (Emoji, Deutsch, Englisch, Baustein für den Prompt)
GENRES = {
    "romantisch": ("💛", "Romantisch", "Romantic", "romantic mood, warm soft color grade, gentle intimate camera, tender looks"),
    "scifi": ("🚀", "Sci-Fi", "Sci-Fi", "science-fiction mood, cool blue and cyan color grade with neon accents, sleek high-tech feel"),
    "western": ("🤠", "Western", "Western", "western mood, warm dusty sepia color grade, wide steady framing, calm tension"),
    "action": ("💥", "Action", "Action", "action-film energy, dynamic handheld camera, fast decisive movement, punchy contrast"),
    "komoedie": ("😂", "Komödie", "Comedy", "light comedic tone, bright cheerful color grade, playful expressive reactions"),
    "horror": ("👻", "Horror", "Horror", "eerie horror mood, deep shadows, cold desaturated color grade, slow creeping camera"),
    "fantasy": ("🧙", "Fantasy", "Fantasy", "magical fantasy mood, soft glowing color grade, dreamy warm highlights"),
    "krimi": ("🕵️", "Krimi", "Crime", "crime-thriller mood, moody low-key color grade, hard shadows, tense steady camera"),
}
LOOKS = {
    "realistisch": ("📷", "Realistisch", "Realistic", "photorealistic live-action film look, natural skin and real materials"),
    "anime": ("🌸", "Anime", "Anime", "2D anime style for every person and object, clean cel shading, bold outlines, vivid flat colors"),
    "animation3d": ("🎬", "3D-Animation", "3D animation", "stylized 3D animated film look for every person and object, soft rounded shapes, smooth rendered materials"),
    "retro": ("📼", "Retro", "Retro", "retro 1980s VHS film look, soft grain, slightly faded warm colors"),
}

# Wörter im Handlungstext, die dem gewählten Look widersprechen (H3 folgt sonst mal dem einen, mal dem anderen)
_ANIME = r"\banime\b|\bcel[- ]shad\w*|\bmanga\b"
_TRICK = r"\b3d[- ]animat\w*|\bcartoon\w*|\banimated (?:film|movie|style|look)\b|\bpixar\b"
_ECHT = r"\bphoto-?realistic\w*|\bhyper-?realistic\w*|\blive[- ]action\b"
_SCHARF = r"\b(?:4k|8k|ultra[- ]sharp|crisp modern digital)\b"
WIDERSPRUCH = {
    "realistisch": _ANIME + "|" + _TRICK,
    "anime": _ECHT + "|" + _TRICK,
    "animation3d": _ECHT + "|" + _ANIME,
    "retro": _SCHARF,
}


def auswahl(projekt: dict) -> tuple[list[str], str]:
    """(Genres, Look) aus projekt['stil'] – unbekannte Einträge fallen weg, höchstens MAX_GENRES Genres."""
    roh = (projekt or {}).get("stil") or {}
    if isinstance(roh, str):   # Formular speichert JSON-Text
        import json
        try:
            roh = json.loads(roh) if roh.strip() else {}
        except ValueError:
            roh = {}
    if not isinstance(roh, dict):
        return [], ""
    genres = []
    for g in roh.get("genres") or []:
        if g in GENRES and g not in genres:
            genres.append(g)
    look = roh.get("look") if roh.get("look") in LOOKS else ""
    return genres[:MAX_GENRES], look


def aktiv(projekt: dict) -> bool:
    g, l = auswahl(projekt)
    return bool(g or l)


def look(projekt: dict) -> str:
    return auswahl(projekt)[1]


def satz(projekt: dict) -> str:
    """'Style (identical in every clip): …. ' oder ''. Kein '. ' im Inneren (Satzende = Markenende)."""
    genres, lk = auswahl(projekt)
    teile = [GENRES[g][3] for g in genres] + ([LOOKS[lk][3]] if lk else [])
    return f"{MARKE_STIL} {'; '.join(teile)}. " if teile else ""


def namen(projekt: dict, englisch: bool = False) -> str:
    """'🚀 Sci-Fi + 💥 Action · 📷 Realistisch' für Anzeige und Protokoll."""
    genres, lk = auswahl(projekt)
    i = 2 if englisch else 1
    text = " + ".join(f"{GENRES[g][0]} {GENRES[g][i]}" for g in genres)
    if lk:
        text += (" · " if text else "") + f"{LOOKS[lk][0]} {LOOKS[lk][i]}"
    return text


def anweisung(projekt: dict) -> str:
    """Englische Vorgabe für Konzept und Prompt-Planer (in planer.figuren_text)."""
    s = satz(projekt)
    if not s:
        return ""
    genres, lk = auswahl(projekt)
    teil = ("genre/mood " + " + ".join(GENRES[g][2] for g in genres)) if genres else ""
    if lk:
        teil += ("; " if teil else "") + "visual look " + LOOKS[lk][2]
    return (f"VISUAL STYLE chosen by the user ({teil}) – inserted automatically into every clip as "
            f"\"{s.strip()}\"; let story, acting, mood, color and camera fit it, never write a different visual look, "
            "and keep the fixed location, time of day and props unchanged")


def briefing_text(daten: dict) -> str:
    """Deutsche Zeile für den Briefing-Vorschlag."""
    n = namen(daten)
    return f"GEWÜNSCHTER STIL (Genre/Stimmung und Bild-Look, bitte im Briefing umsetzen): {n}" if n else ""


def widersprueche(prompt: str, lk: str) -> list[str]:
    """Stellen im Prompt (ohne den eingefügten Stil-Satz), die dem gewählten Look widersprechen."""
    muster = WIDERSPRUCH.get(lk)
    if not muster:
        return []
    text = entfernen(prompt or "")
    return [m.group(0) for m in re.finditer(muster, text, re.I)]


def bereinigen(prompt: str, lk: str) -> tuple[str, list[str]]:
    """Widersprechende Look-Wörter samt Komma entfernen. Der Stil-Satz selbst bleibt unberührt."""
    muster = WIDERSPRUCH.get(lk)
    if not muster or not prompt:
        return prompt, []
    i = prompt.find(MARKE_STIL)
    stil_teil = ""
    if i >= 0:
        rest = prompt[i:]
        m = re.search(r"\.\s", rest)
        ende = i + (m.end() if m else len(rest))
        stil_teil, prompt = prompt[i:ende], prompt[:i] + "\x00" + prompt[ende:]
    funde = []

    def weg(m):
        funde.append(m.group(0).strip(" ,"))
        return ""
    # ganze Beiwort-Gruppe: "a photorealistic, " / ", anime style" / "in cartoon style"
    wort = rf"(?:{muster})(?:[- ](?:style|look|film|movie|render(?:ing)?))?"
    prompt = re.sub(rf"\s*,\s*(?:in\s+(?:an?\s+)?)?{wort}(?=\s*[,.;])", weg, prompt, flags=re.I)
    prompt = re.sub(rf"\b(?:in\s+(?:an?\s+)?)?{wort}\s*,?\s*", weg, prompt, flags=re.I)
    prompt = re.sub(r"[ \t]{2,}", " ", prompt).replace(" ,", ",").replace(" .", ".")
    if stil_teil:
        prompt = prompt.replace("\x00", stil_teil)
    return prompt, funde


def entfernen(prompt: str) -> str:
    """Prompt ohne den eingefügten Stil-Satz."""
    i = (prompt or "").find(MARKE_STIL)
    if i < 0:
        return prompt or ""
    rest = prompt[i:]
    m = re.search(r"\.\s", rest)
    ende = i + (m.end() if m else len(rest))
    return (prompt[:i] + prompt[ende:]).replace("  ", " ")


def nur_look(text, projekt):
    """Ersetze ausschließlich die feste Stilvorgabe außerhalb der Rede."""
    teile = re.split(r"(<d>.*?</d>)", text, flags=re.I | re.S)
    regel = re.compile(re.escape(MARKE_STIL) + r"[^.<>]*\.")
    neu = satz(projekt).rstrip()
    if any(regel.search(t) for t in teile[::2]):
        teile[::2] = [regel.sub(lambda m: neu, t) for t in teile[::2]]
    elif neu:
        start = re.match(r"\s*\[Shot 1\](?: At 00:00\.000,)?\s*", teile[0], re.I)
        i = start.end() if start else 0
        teile[0] = teile[0][:i] + neu + " " + teile[0][i:]
    return "".join(teile)
