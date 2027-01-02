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
# 2.4.1 Test H: Stile für Musikvideos. Fünfter Eintrag: Regie-Vorgabe für die planende KI (EN), sechster für das deutsche Briefing.
# In den Clip-Prompt kommt nur der Baustein, sonst hätte jeder Clip Choreografie, Drop und Finale zugleich.
MUSIK = {
    "musical": ("🎭", "Musical", "Musical", "movie-musical mood, rich theatrical color grade, big expressive gestures, smooth wide camera moves",
        "scenes flow from everyday action into song and dance; the singer sings to the other characters, not only to the camera, and they answer with looks and movement; choruses are synchronized group choreography with clear formations; quiet verses stay intimate; the finale ends in a held group pose",
        "Aus Alltag wird Gesang und Tanz; die singende Figur singt die anderen an, sie antworten mit Blicken und Bewegung; Refrains als gemeinsame Choreografie mit klaren Formationen; Strophen intim; Finale mit gehaltener Schlusspose"),
    "pop": ("✨", "Pop", "Pop", "modern pop-video mood, clean fresh color grade, polished close-ups, smooth gliding camera",
        "strong performance close-ups with eye contact, one simple recurring move in the chorus, clear outfits and compositions, quick mood changes between verse and chorus",
        "Starke Nahaufnahmen mit Blickkontakt, eine einfache wiederkehrende Bewegung im Refrain, klare Bilder, deutlicher Wechsel zwischen Strophe und Refrain"),
    "rock": ("🎸", "Rock", "Rock", "raw rock-video mood, gritty high-contrast color grade, powerful stances, energetic handheld camera",
        "raw performance energy with firm stances and head movement, low camera angles, restless verses that break open in the chorus; instruments appear only when the project supplies them or a solo needs one",
        "Rohe Energie, feste Haltung, tiefe Kamerawinkel, Strophen gespannt, Refrain bricht aus; Instrumente nur wenn vorgegeben oder für ein Solo"),
    # 2.4.1 Test O: Pop und Rock zusammen gaben widersprüchliche Sätze („clean fresh“ und „gritty“, „smooth“ und „handheld“)
    "poprock": ("🎶", "Pop-Rock", "Pop rock", "sunny polished pop-rock video mood, clean fresh color grade, relaxed joyful band energy, smooth gliding camera",
        "the characters are the band: relaxed verses with one musician walking and playing, close looks at the player in instrumental parts, choruses that start held back and then burst open with the whole band; every instrument exists exactly once and always belongs to the same musician",
        "Die Figuren sind die Band: lässige Strophen mit einem gehenden, spielenden Musiker, in Instrumentalteilen nah am Spieler, Refrains erst zurückgehalten, dann bricht die ganze Band los; jedes Instrument gibt es genau einmal, es gehört immer derselben Figur"),
    "metal": ("🤘", "Metal", "Metal", "dark heavy-metal mood, cold desaturated color grade, fierce expressions, aggressive close camera",
        "fierce faces, headbanging and hard impacts, monumental framing, forces of nature such as wind, rain, dust or sparks where the location allows them",
        "Wilde Gesichter, Headbanging, monumentale Bilder, Naturgewalten wie Wind, Regen, Staub oder Funken, wo der Ort es hergibt"),
    "hiphop": ("🎤", "Hip-Hop", "Hip-hop", "confident hip-hop video mood, bold saturated color grade, cool relaxed attitude, low wide-angle camera",
        "performer raps straight into the camera with loose hand gestures, low wide angles, slow walk-and-talk moves, the crew reacts behind; attitude instead of a complicated plot",
        "Direkt in die Kamera mit lockeren Handgesten, tiefe Weitwinkel, langsames Gehen, Crew reagiert im Hintergrund; Haltung statt komplizierter Handlung"),
    "dance": ("💃", "Dance & Trance", "Dance & trance", "euphoric dance-video mood, vivid high-energy color grade, free full-body movement, rhythmic flowing camera",
        "build tension before the drop with stillness and close-ups, release it with wide shots and full-body dancing; breakdowns are calm and dreamlike; the energy comes from movement, not from show lights",
        "Vor dem Drop Spannung mit Ruhe und Nähe, danach Weite und Tanz; Breakdowns ruhig und traumhaft; Energie durch Bewegung, nicht durch Showlicht"),
    "schlager": ("🎉", "Schlager & Party", "Schlager & party", "cheerful sing-along party mood, sunny saturated color grade, open friendly faces, lively swaying camera",
        "warm smiles and eye contact, simple clapping and swaying to join in, a small playful gag per verse, the whole group celebrates together in the chorus",
        "Lächeln und Blickkontakt, Klatschen und Schunkeln zum Mitmachen, pro Strophe ein kleiner Gag, im Refrain feiert die ganze Gruppe"),
    "country": ("🪕", "Country", "Country", "heartfelt country-video mood, warm earthy color grade, honest natural acting, calm steady camera",
        "honest everyday storytelling with friends, family and craft, wide landscapes and close hands, relaxed performance, small gestures instead of big choreography",
        "Ehrliche Alltagsgeschichte mit Freunden, Familie und Handwerk, weite Landschaft und nahe Hände, kleine Gesten statt großer Choreografie"),
    "ballade": ("🎹", "Ballade", "Ballad", "intimate ballad mood, soft muted color grade, restrained honest emotion, slow close camera",
        "few long shots, one emotion per clip told through eyes and hands, much stillness, distance slowly turns into closeness, no dancing and no fast cuts",
        "Wenige lange Einstellungen, ein Gefühl pro Clip über Augen und Hände, viel Ruhe, aus Distanz wird Nähe, kein Tanz, keine schnellen Schnitte"),
    "nordisch": ("⚔️", "Nordisch & Folk", "Nordic & folk", "epic nordic folk mood, cool natural earthy color grade, proud determined faces, majestic slow camera",
        "community, ritual and journey instead of modern party behavior, stamping and drumming rhythm in the movement, wide nature and weathered faces, everything fits the historic era",
        "Gemeinschaft, Ritual und Reise statt moderner Party, stampfender Rhythmus, weite Natur, wettergegerbte Gesichter, alles passt zur Zeit"),
}
GENRES.update({k: v[:4] for k, v in MUSIK.items()})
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
    if "poprock" in genres or {"pop", "rock"} <= set(genres):   # Test O
        stelle = min(genres.index(g) for g in ("poprock", "pop", "rock") if g in genres)
        genres = [g for g in genres[:stelle]] + ["poprock"] + [g for g in genres[stelle:] if g not in ("poprock", "pop", "rock")]
    look = roh.get("look") if roh.get("look") in LOOKS else ""
    return genres[:MAX_GENRES], look


def aktiv(projekt: dict) -> bool:
    g, l = auswahl(projekt)
    return bool(g or l)


def look(projekt: dict) -> str:
    return auswahl(projekt)[1]


def solo(projekt: dict) -> bool:
    """2.5.0: „Musikvideo Solo“ gewählt. Bei „Keep On Walking“ machte der Pop-Rock-Stil aus einem Sänger eine Dreierband."""
    return projekt.get("besetzungsart") == "solo" and projekt.get("art") != "kurzfilm" and projekt.get("videoart") != "buehne"


SOLO_STIL = {"relaxed joyful band energy": "relaxed joyful energy"}
SOLO_REGIE = {"poprock": ("one singer carries the whole song: relaxed verses while walking or playing, close looks at the hands and the instrument in instrumental parts, choruses that start held back and then burst open through place, movement and camera, never through extra musicians",
                          "eine Person trägt den ganzen Song: lässige Strophen beim Gehen oder Spielen, in Instrumentalteilen nah an Händen und Instrument, Refrains beginnen verhalten und öffnen sich dann über Ort, Bewegung und Kamera, nicht über weitere Musiker")}
SOLO_REGEL = (" SOLO MUSIC VIDEO: exactly one performer sings and plays. Never invent a band, backing singers or other musicians. "
              "Any other character is part of the story, holds no instrument and never sings. ")
SOLO_REGEL_DE = ("SOLO-MUSIKVIDEO: Genau eine Person singt und spielt. Keine Band, keine Chorsänger und keine weiteren Musiker erfinden. "
                 "Andere Figuren gehören zur Geschichte, haben kein Instrument und singen nicht.")


def satz(projekt: dict) -> str:
    """'Style (identical in every clip): …. ' oder ''. Kein '. ' im Inneren (Satzende = Markenende)."""
    genres, lk = auswahl(projekt)
    teile = [GENRES[g][3] for g in genres] + ([LOOKS[lk][3]] if lk else [])
    if solo(projekt):
        for a, b in SOLO_STIL.items():
            teile = [t.replace(a, b) for t in teile]
    return f"{MARKE_STIL} {'; '.join(teile)}. " if teile else ""


def namen(projekt: dict, englisch: bool = False) -> str:
    """'🚀 Sci-Fi + 💥 Action · 📷 Realistisch' für Anzeige und Protokoll."""
    genres, lk = auswahl(projekt)
    i = 2 if englisch else 1
    text = " + ".join(f"{GENRES[g][0]} {GENRES[g][i]}" for g in genres)
    if lk:
        text += (" · " if text else "") + f"{LOOKS[lk][0]} {LOOKS[lk][i]}"
    return text


def regie(projekt: dict, deutsch: bool = False) -> str:
    """Wie die gewählten Musikstile erzählt werden, für die planende KI."""
    return "; ".join(SOLO_REGIE[g][deutsch] if g in SOLO_REGIE and solo(projekt) else MUSIK[g][5 if deutsch else 4] for g in auswahl(projekt)[0] if g in MUSIK)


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
            "and keep the fixed location, time of day and props unchanged"
            + (f". DIRECTION for this music style: {r}. Spread this over the song sections, one idea per clip" if (r := regie(projekt)) else ""))


def briefing_text(daten: dict) -> str:
    """Deutsche Zeile für den Briefing-Vorschlag."""
    n = namen(daten)
    r = regie(daten, True)
    return f"GEWÜNSCHTER STIL (Genre/Stimmung und Bild-Look, bitte im Briefing umsetzen): {n}" + (f"\nREGIE FÜR DIESEN MUSIKSTIL: {r}" if r else "") if n else ""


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
