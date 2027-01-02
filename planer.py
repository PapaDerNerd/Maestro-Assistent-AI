"""Ablauf: Dateien hochladen -> Kontext holen -> Prompts schreiben -> pruefen -> rendern."""
from __future__ import annotations

import base64
import hashlib
import json
import re
import time
import uuid
from datetime import datetime
from pathlib import Path

import datenordner
from mcp_client import MaestroFehler

BASIS = datenordner.ORDNER
CACHE_DATEI = BASIS / "daten" / "uploads.json"
STATS_DATEI = BASIS / "daten" / "renderzeiten.json"
PROJEKTE = BASIS / "projekte"
PRESETS = BASIS / "presets"

AUDIO_ENDUNGEN = {".mp3", ".wav", ".flac", ".m4a", ".ogg"}
BILD_ENDUNGEN = {".png", ".jpg", ".jpeg", ".webp"}


def _json_laden(pfad: Path, standard):
    for kandidat in (pfad, pfad.with_name(pfad.name + ".bak")):   # v1.31.0: beschaedigt -> letzte Sicherung
        try:
            return json.loads(kandidat.read_text(encoding="utf-8"))
        except FileNotFoundError:
            continue
        except (OSError, json.JSONDecodeError, UnicodeDecodeError):
            if kandidat == pfad:
                print(f"{pfad.name} ist beschädigt – lese die Sicherung {pfad.name}.bak")
            continue
    return standard


def _json_speichern(pfad: Path, daten, indent: int = 2) -> None:
    """v1.31.0: sicher speichern – erst in eine temporaere Datei schreiben, dann ersetzen; die vorige Fassung
    bleibt als .bak. Ein Absturz mitten im Schreiben beschaedigt so nie die eigentliche Datei."""
    import os
    import shutil
    import threading
    pfad.parent.mkdir(parents=True, exist_ok=True)
    tmp = pfad.with_name(f"{pfad.name}.{os.getpid()}.{threading.get_ident()}.tmp")
    with open(tmp, "w", encoding="utf-8") as f:
        f.write(json.dumps(daten, ensure_ascii=False, indent=indent))
        f.flush()
        os.fsync(f.fileno())
    try:
        if pfad.is_file() and pfad.stat().st_size > 0:
            shutil.copy2(pfad, pfad.with_name(pfad.name + ".bak"))
    except OSError:
        pass
    for versuch in range(10):   # Windows: Virenscanner/OneDrive halten die Datei manchmal kurz fest
        try:
            os.replace(tmp, pfad)
            return
        except PermissionError:
            if versuch == 9:
                try:
                    tmp.unlink()
                except OSError:
                    pass
                raise
            time.sleep(0.1 * (versuch + 1))


def sicherer_name(text: str) -> str:
    return re.sub(r"[^A-Za-z0-9_-]+", "_", text).strip("_")[:60] or "projekt"


ROLLEN_EN = {"character": "character", "scene": "location/scene reference (not a person)",
             "style": "style/look reference (not a person)", "object": "object/prop reference (exists once, not a person)"}


def hat_gesang(p):
    if p.get("gesang") or any(i.get("zeilen") for i in p.get("shot_infos") or []):
        return True
    lyrics = re.sub(r"\[[^\]]*\]", "", p.get("liedtext") or "").strip()
    if lyrics and not re.fullmatch(r"instrumental(?: only)?", lyrics, re.I):
        return True
    text = " ".join(str(p.get(k) or "") for k in ("briefing","szenen","style"))+" "+str((p.get("suno") or {}).get("style") or "")
    text = re.sub(r"\b(?:kein\w*|ohne|no|without)\s+(?:gesang|vocals?|singing)\b","",text,flags=re.I)
    return bool(re.search(r"\b(?:singt|singen|sings?|singing|rappt|raps|gesang|vocals?)\b",text,re.I))


def mikro_relevant(p):
    if hat_gesang(p) or any(b.get("mikro") in ("hand","staender","buehne") for b in p.get("bilder") or []):
        return True
    text = [p.get("briefing"),p.get("szenen"),p.get("style")]
    text.extend(b.get(k) for b in p.get("bilder") or [] for k in ("beschreibung","steckbrief"))
    text.extend((p.get("konzept") or {}).get("motive") or [])
    text.extend(g.get("name") for g in p.get("gegenstaende") or [] if isinstance(g,dict))
    return bool(re.search(r"\b(?:handmikro\w*|mikro(?:fon\w*|ständer)?|microphones?|mics?)\b",
                          " ".join(str(x or "") for x in text),re.I))


def figuren_text(projekt: dict, extern=False) -> str:
    """'Tom (character: Anfuehrer), Anna (character), Hafen (location ...)' - in Besetzungs-Reihenfolge."""
    import requisiten
    mit_mikro = not extern or mikro_relevant(projekt)
    teile = []
    for b in projekt.get("bilder") or []:
        rolle = ROLLEN_EN.get(b.get("rolle"), b.get("rolle") or "character")
        zusatz = f": {b['beschreibung']}" if b.get("beschreibung") else ""
        if b.get("rolle", "character") == "character":
            import steckbrief as sb
            if eine_zeile(b.get("steckbrief")):
                zusatz += f"; FIXED LOOK (inserted automatically, never describe it differently): {eine_zeile(b['steckbrief'])}"
            if extern:
                zusatz += "; possessive pronoun: "+requisiten.pronomen(projekt,b["label"])
            if mit_mikro and sb.MIKRO.get(b.get("mikro") or ""):
                zusatz += f"; MICROPHONE RULE: {sb.MIKRO[b['mikro']]}"
        elif eine_zeile(b.get("steckbrief")):
            zusatz += f"; FIXED LOCATION (inserted automatically, stay inside it in every clip): {eine_zeile(b['steckbrief'])}"
        teile.append(f"{b['label']} ({rolle}{zusatz})")
    import steckbrief as sb
    if mit_mikro and sb.ohne_mikro(projekt):
        teile.append("NO MICROPHONES anywhere in this video (no handheld mics, no stands, never a prop)")
    import baukasten
    if vorgabe := baukasten.anweisung(projekt):
        teile.append(vorgabe)
    import stil
    if stil.aktiv(projekt):   # v1.33.0: gewaehlter Stil als Vorgabe fuer Konzept und Prompts
        teile.append(stil.anweisung(projekt))
    if stil.solo(projekt):   # 2.5.0
        teile.append(stil.SOLO_REGEL.strip())
    import singen
    if vorgabe := singen.anweisung(projekt):   # 2.4.1 Test I: wer singt
        teile.append(vorgabe)
    import licht
    if vorgabe := licht.regel(projekt):   # Test V: keine Neonröhren und Lichtstrahlen in der Wikingerszene
        teile.append(vorgabe)
    plan = sb.ortsplan(projekt)
    if plan:   # v1.30.0: fester Ortsplan
        teile.append("FIXED LAYOUT of the location (never write another side): " + "; ".join(f"{e['ding']} {e['lage']}" for e in plan))
    for g in sb.gegenstaende(projekt):   # v1.29.0: feste Gegenstaende – im Text nur der kurze Name
        if g.get("beweglich"):   # 2.4.1 Test O: umgehängte Gitarre
            teile.append(f"{g['name']} (always the same one: {g['aussehen']}; exists exactly once, moves with the person who plays it)")
            continue
        teile.append(f"{g['name']} (FIXED OBJECT, described automatically – in the action write only \"{g['name']}\"; "
                     f"it stays {g['lage'] or 'at the same place'} in every clip and never moves)")
    return ("\n" if extern else ", ").join(teile)


def eine_zeile(text: str) -> str:
    return re.sub(r"\s+", " ", str(text or "")).strip()


# Zeitangaben, die eine KI in die Bildbeschreibung schreibt ("At 7.0s, …", "(at 12 seconds)", "[Shot 2]").
# Maestro liest jedes "At <Zeit>" als Shot-Zeitmarke und bricht bei falschem Format den Render ab
# ("visual timecode '7.0' is malformed"). Gueltige Marken setzt nur h3_prompt_bauen selbst.
FREMDE_ZEIT = re.compile(
    r"(?:\(\s*)?\b(?:at|from|until|by|around|after|before)\s+"
    r"(?:\d+[:.]\d+(?:[:.]\d+)?\s*(?:s|sec|secs|seconds?)?|\d+\s*(?:s|sec|secs|seconds?))\b(?:\s*\))?\s*,?\s*",
    re.I)
# H3 unterscheidet einen Kameraschnitt von einer Aktion innerhalb derselben Einstellung.
TAKT_ZEIT = r"At \d{2}:[0-5]\d\.\d{3},"
OHNE_SCHNITT = r"\b" + TAKT_ZEIT + r" without a cut,"
EIGENE_MARKE = re.compile(r"\[Shot \d+\](?: " + TAKT_ZEIT + r")?|" + OHNE_SCHNITT)


def taktmarken(text):
    """Marken mit Originalpositionen, auch wenn im gesprochenen Text Zeiten vorkommen."""
    maske = re.sub(r"<d>.*?</d>", lambda m: " " * len(m[0]), text or "", flags=re.S | re.I)
    return list(EIGENE_MARKE.finditer(maske))


def takttexte(text):
    marken = taktmarken(text)
    return [text[m.end():marken[i+1].start() if i+1 < len(marken) else None].strip()
            for i,m in enumerate(marken)]


def zeiten_saeubern(text: str) -> str:
    """Fremde Zeitangaben aus einer Beschreibung entfernen (Dialoge <d>…</d> bleiben unberuehrt)."""
    teile = re.split(r"(<d>.*?</d>)", str(text or ""), flags=re.S)
    for i in range(0, len(teile), 2):
        t = re.sub(r"\[Shot \d+\]\s*", "", teile[i])
        t = FREMDE_ZEIT.sub("", t)
        t = re.sub(r"(^|[.!?]\s+)([a-z])", lambda m: m.group(1) + m.group(2).upper(), t)
        teile[i] = t
    return eine_zeile("".join(teile))


def prueftext(prompt):
    """In Maestro-Exporten wiederholen die Referenzdaten Shot-Nummern.
    Nur die Regie lesen. Der Export selbst wird nie umgeschrieben."""
    if not (prompt or "").lstrip().startswith("subject_definitions:"):
        return prompt
    _, trenner, detail = prompt.partition("detailed_description:")
    if not trenner or "[Shot 1]" not in detail:
        return prompt
    shot = detail.partition("[Shot 1]")[2].partition("overall_soundscape:")[0]
    # Maestro setzt die technischen Subject-Zuordnungen vor den festen Look.
    intro, marke, rest = shot.partition("Fixed look (identical in every clip):")
    if marke and "<Subject " in intro and "[Shot " not in intro and "<d>" not in intro:
        shot = marke + rest
    return "[Shot 1] " + shot.strip()


def prompt_zeiten_saeubern(prompt: str) -> str:
    """Kompletten H3-Prompt saeubern, aber die eigenen Marken "[Shot N] At MM:SS.mmm," behalten."""
    stuecke, letzte, aus = taktmarken(prompt), 0, []
    for m in stuecke:
        aus.append(zeiten_saeubern(prompt[letzte:m.start()]))
        aus.append(m.group(0))
        letzte = m.end()
    aus.append(zeiten_saeubern(prompt[letzte:]))
    return eine_zeile(" ".join(x for x in aus if x))


# ---------------------------------------------------------------- Uploads
def hochladen(mcp, pfad: Path, melden) -> str:
    """Laedt eine Datei zu Maestro hoch und gibt die Referenz 'asset:<id>' zurueck."""
    daten = pfad.read_bytes()
    sha = hashlib.sha256(daten).hexdigest()
    cache = _json_laden(CACHE_DATEI, {})
    if sha in cache:
        return cache[sha]
    melden(f"Lade {pfad.name} hoch ({len(daten) // 1024} KB) ...")
    start = mcp.aufruf("upload_asset_begin", {"filename": pfad.name, "size": len(daten), "sha256": sha})
    zustand = str(start.get("state") or "")
    if zustand == "imported" and start.get("reference"):
        cache[sha] = start["reference"]
        _json_speichern(CACHE_DATEI, cache)
        return start["reference"]
    upload_id = start["upload_id"]
    schritt = 1024 * 1024
    # "ready" = Datei liegt vollstaendig bei Maestro, wurde aber (z. B. nach einem Abbruch) noch nicht
    # ins Backend uebernommen -> keine Daten senden, nur den Abschluss (Import) erneut anstossen.
    anfang = len(daten) if zustand == "ready" else int(start.get("received") or 0)
    if zustand == "ready":
        melden(f"{pfad.name} liegt schon bei Maestro, schließe die Übernahme ab ...")
    for offset in range(anfang, len(daten), schritt):
        stueck = base64.b64encode(daten[offset:offset + schritt]).decode("ascii")
        mcp.aufruf("upload_asset_chunk", {
            "upload_id": upload_id, "offset": offset, "data_base64": stueck,
            "request_id": f"chunk-{upload_id}-{offset}",
        })
    fertig = mcp.aufruf("upload_asset_complete", {"upload_id": upload_id,
                                                   "request_id": f"done-{upload_id}-{int(time.time())}"})
    ref = fertig.get("reference") or f"asset:{fertig.get('asset_id') or start['asset_id']}"
    cache[sha] = ref
    _json_speichern(CACHE_DATEI, cache)
    return ref


def upload_cache_leeren() -> None:
    _json_speichern(CACHE_DATEI, {})


# ---------------------------------------------------------------- Prompts
# Antwortformat fuer Ollama. Den eigentlichen H3-Prompt baut der Code daraus zusammen,
# damit Shot-Marker, Zeitstempel und Dialog-Syntax immer exakt Maestros Format entsprechen
# (siehe Maestro: services/llm_guides/enhance/minimax_h3_ref2va_video.md).
PROMPT_SCHEMA = {
    "type": "object",
    "properties": {
        "label": {"type": "string"},
        "shots": {"type": "array", "items": {"type": "object", "properties": {
            "start_sek": {"type": "number"},
            "beschreibung": {"type": "string"},
            "dialog_name": {"type": "string"},
            "dialog_text": {"type": "string"},
        }, "required": ["start_sek", "beschreibung"]}},
        "soundscape": {"type": "string"},
        "image_prompt": {"type": "string"},
        "prompt_de": {"type": "string"},
    },
    "required": ["label", "shots", "image_prompt", "prompt_de"],
}

# Gekürzte Promptregeln, abgeleitet aus der Maestro-Anleitung für MiniMax H3.
# https://github.com/Blizaine/Maestro/blob/main/app/services/llm_guides/enhance/minimax_h3_video.md
H3_REGELN = """How MiniMax H3 prompts work (official Maestro guide, condensed):
- Characters with a FIXED LOOK: the assistant inserts their exact look into every clip. Do NOT describe their
  clothing, hair or accessories yourself (no "wearing …", no colours of their outfit) – only actions and positions.
- LOCATION: the assistant inserts a fixed location sentence into every clip. Keep every clip inside that place;
  never switch to an empty studio, plain backdrop or another room unless the briefing asks for it.
- Devices with a front and a back (keyboard, synthesizer, piano, DJ deck, mixing desk, drum kit): ALWAYS state the
  orientation, e.g. "the keys face MrMcRap2, who stands behind it; the camera sees its back panel". Never upside down.
- Hand props (microphone, glass, phone): avoid passing them around. A hand prop changes hands at most once in the
  whole video; better every performer keeps their own. Respect each character's MICROPHONE RULE; with "no
  microphones" never mention a microphone or stand at all, not even as a prop or in the final state.
- Describe the FINISHED clip in present tense and chronological order: location, composition,
  subjects, lighting, action, motivated camera movement, cuts, reactions and a concrete FINAL STATE.
- A clip may contain 1 to 3 camera shots. The first shot starts at 0 s. Every later shot needs a
  start time inside the clip duration. Leave time for each action; do not finish everything early.
- Preserve blocking through cuts: a new angle starts from the physical result of the previous shot
  (nobody re-enters or sits down again). Carry states (holding a glass, door open) visibly.
- Characters from reference pictures keep their APPEARANCE only, not pose, background or framing.
  Refer to them by their exact names. Scene/style references are places/looks, never people.
  Never replace names with "the couple", "the pair", "the lovers", "the two of them" or "both of them" – H3 then
  invents an extra couple. Write the names instead (e.g. "Raven and Tom embrace").
- HANDS: if a character holds a prop AND holds someone's hand, put the prop in the OUTER hand and name both hands
  and the sides, e.g. "Raven stands on the left of the frame, the rose in her right hand (outer hand); her left
  hand holds Tom's right hand". Never one hand for both – H3 then lets the prop float or fuses the hands.
- TWO HANDS ONLY: give every character a hand plan per shot. Playing an instrument (violin, guitar, piano, drums …) needs
  BOTH hands: then glass, microphone and phone stand on a named surface, never in a hand. Singing with a hand-held
  microphone or drinking means the instrument lies on a named surface. A prop is EITHER in a hand OR on a surface,
  never both. To change, show it: "Rick sets the glass on the bar, then lifts the violin under his chin".
- POSTURE HANDOVER: each clip starts in exactly the posture and place where the previous clip's last "Final state"
  left the characters (seated stays seated, kneeling stays kneeling). If they should stand or walk, show it first
  ("Raven and Tom rise from the table, then walk …"). A jump in posture is only allowed with a change of location.
- ERROR PREVENTION (from rendered videos):
  * Name every character who is at the location in shot 1, also in the background ("Raven stands at the table in
    the background"). An unnamed character disappears.
  * Small traces stay small: dirt, clay, blood or paint "only on his soles / hands, the floor stays clean".
  * No mirror reflections or reflections in glass/water showing people – H3 duplicates them.
  * Seating: say exactly who sits where ("next to each other on the same bench, same side of the table, Raven on the
    left"; or "across the table from each other").
  * Paths around furniture: "walk around the table end, never through it".
  * Furniture the scene plays at stays "visible at the side of the frame" in close-ups and push-ins.
  * Putting a prop down: "her hand holds it until it touches the floor, then she lets go".
  * Embraces while holding a prop: say who holds it "the whole time" and that the other's hands are empty.
  * Close-ups of a prop name its surface ("on the floor, no table, no ledge").
  * Unique furniture: "exactly one candelabra in the whole scene".
  * Sitting at a table: "their knees are under the tabletop and their bodies stay fully behind the table edge,
    never passing through the table".
  * SINGING: in every clip with sung lyrics the singer visibly sings ("Michael sings …"), also while walking or
    gesturing – otherwise H3 renders no lip-sync.
  * Life-size figures/statues (Santa, mannequin, angel): always name material and base ("carved wooden statue on a
    round wooden base, visible wood grain") – otherwise H3 turns them into a real person and duplicates them.
  * Never write negated people ("not a person", "no people") – describe positively what is visible.
  * Positions of OBJECTS always by frame side ("on the right side of the frame"), never "on his right".
  * Groups: describe them positively, e.g. "spread out in small clusters of two or three at different depths,
    chatting with each other, turned partly away from the camera" – never write "not in a line"/"not looking at the
    camera" (H3 then renders exactly that).
  * Unique furniture gets a fixed SHAPE in every clip ("one round high wooden standing table on a single central
    post"); the location text uses the singular when there is only one.
  * Statues/figures get a full fixed look (face, beard, colours, hands) and a fixed frame side ("on the left side
    of the frame"), word for word the same in every clip.
  * Time of day and light stay the same in every clip ("it is night in every shot and the sky stays dark").
  * Fixed objects (statues, figures) are introduced ONCE per shot: either a short name ("the Santa statue") or the
    full description, never both in the same shot. Their place is exact and identical in every clip ("at the
    stall's right front corner"), never "at its corner" or "nearby"; their pose never changes.
  * Large fixed elements of the location (stalls, rides, trees, stages) keep the side they have in the location image
    in every clip; never write the opposite side ("carousel on the right" when the image shows it on the left).
  * Supporting characters do what the scene implies (at a bar or market they hold and sip drinks), with props that
    look clearly different from the main character's single props.
  * Physical contact (arm around, arm in arm, hug, dance, holding hands) only with a NAMED person who has a fixed
    look ("Jonas, the man in the navy parka") – never with "one friend"/"a guest": each clip is rendered alone and
    H3 invents a different person in the next clip. Keep using that name in every following clip.
  * FLOW: the clips form one continuous take unless a cut is wanted. Shot 1 of the next clip starts in the SAME
    framing and camera direction in which the previous clip ended (ended on a close-up -> start as a close-up, then
    pull back if needed). If a movement is unfinished at the end of a clip ("Final state: Michael walking left"),
    the next clip continues it mid-motion ("Michael, still walking left, …"). New wide/establishing shots only at a
    change of song section; then begin Shot 1 with "Cut:".
  * Fixed furniture: a bench or chairs at a table exist in EVERY clip with that table (also when empty), never only
    in the clips where someone sits.
  * SCREEN SIDES: every "Final state" names each character's side of the frame ("Viktor on the left side of the
    frame, Raven on the right") and fixed landmarks keep their side (fireplace and doorway left, windows right).
    The next clip keeps these sides; a character changes sides only by visibly walking across.
- Keep one instance of each character (no duplicates in the background).
- CROWDS AND GROUPS (guests, friends, dancers): faces of small background people render badly. In wide shots keep
  groups in the background, softly out of focus (shallow depth of field). At most two supporting people are sharp,
  and then large in frame (medium shot or closer). Prefer medium shots of the main character with a few blurred
  guests behind over wide shots full of sharp faces. Call a group by its fixed name (e.g. "the Party Friends").
- Positive, performable visual direction. No on-screen text, subtitles, logos or brand names.
- FORMAT matters: for vertical 9:16 or 3:4, compose for a tall frame: one or two upright subjects,
  staging in depth (toward/away from camera), vertical elements; no wide side-by-side lines,
  no panoramas, no lateral tracking of a long row (H3 then tends to tip the image sideways).
  Two people in a vertical frame: NEVER "next to each other" or "side by side". Stage them facing each
  other at different depths (one nearer the camera, over-the-shoulder) or as a tight medium close-up.
- Camera stays LEVEL: no camera roll, no dutch angle, no tilting or rotating the frame, no spinning.
  Camera moves are simple: slow push-in, pull-back, pan or a steady follow.
- Each clip is generated on its own: describe recurring props and costumes the SAME way every time
  (e.g. "a red-and-white striped candy cane"), otherwise they change between clips.
- Max. one or two story beats per shot. Prefer fewer, clearer actions over many small ones.
- End each shot with "Final state: ..." stating each character position and who holds each prop.
- WRITE EVERYTHING IN ENGLISH (beschreibung, soundscape), even if the user writes German.
- Economical: enough detail to stage the clip, no padding, no repeated rules."""

SYSTEM_PROMPT = """You are an experienced music video director writing shots for MiniMax H3 in Maestro.
""" + H3_REGELN + """
Music video specifics:
- The user's song is the soundtrack and drives the performance. No dialogue, no added music.
- Match the energy and section of the music; cut on strong moments in high-energy parts,
  hold longer shots in calm parts.
Answer fields (JSON):
- shots: 1-3 entries, each with start_sek (seconds from clip start) and beschreibung (English).
- label: short German title (2-5 words). prompt_de: short German summary of the whole clip."""

SYSTEM_KURZFILM = """You are an experienced film director writing shots for a short film rendered by MiniMax H3
in Maestro. H3 also generates the sound of each clip.
""" + H3_REGELN + """
Short film specifics:
- Tell the story: each clip continues from the previous clip's final state, no recaps.
- Dialogue is inserted automatically by the program, word for word. NEVER write spoken words or
  quotes yourself and leave dialog fields empty. If DIALOGUE IN THIS CLIP is given, stage it: the
  speaker is clearly visible (face and mouth unobstructed), the listener reacts, and the shot
  leaves enough time for the words. If there is none, nobody speaks.
- soundscape: target-scene ambience and synchronized physical effects in English (quiet wind,
  footsteps on the specified surface). NO voices, chatter, murmuring or talking in the soundscape -
  H3 turns that into unintelligible speech. No music unless asked.
- Lip movement only for the character who is currently speaking a dialogue line. Nobody else talks.
- In dialogue scenes the characters face each other and look at each other (eye contact, three-quarter
  profile or over-the-shoulder framing), never into the camera.
Answer fields (JSON):
- shots: 1-3 entries with start_sek, beschreibung (English), no dialogue fields.
- soundscape,
  label (German, 2-5 words), prompt_de (short German summary)."""


def _zeitmarke(sek: float) -> str:
    m, s = divmod(max(0.0, sek), 60)
    return f"{int(m):02d}:{s:06.3f}"


def _sprache(text: str) -> str:
    deutsch = re.search(r"[äöüß]|\b(ich|du|nicht|und|ist|der|die|das|hier|noch)\b", text.lower())
    return "German" if deutsch else "English"


HOCHFORMAT = {"9:16", "3:4"}
FORMAT_SATZ = {
    "9:16": "Vertical 9:16 portrait frame: everything upright and correctly oriented, never rotated or sideways, "
            "people stand upright with heads at the top of the frame, "
            "level camera with no roll or tilt, subjects composed vertically with depth.",
    "3:4": "Vertical 3:4 portrait frame: everything upright and correctly oriented, never rotated or sideways.",
    "16:9": "Horizontal 16:9 widescreen frame, correctly oriented.",
    "21:9": "Ultra-wide 21:9 cinematic frame, correctly oriented.",
}


def h3_prompt_bauen(antwort: dict, dauer: float, mit_ton: bool, format_: str = "") -> str:
    """Setzt die Shots im offiziellen H3-Stil zusammen: [Shot 1] ... [Shot 2] At MM:SS.mmm, ..."""
    shots = [s for s in (antwort.get("shots") or []) if eine_zeile(s.get("beschreibung")) or s.get("dialoge")]
    if not antwort.get("_dialogtakt") and not any(s.get("dialoge") for s in shots):
        shots = shots[:3]
    if not shots:
        shots = [{"start_sek": 0, "beschreibung": antwort.get("video_prompt") or "A cinematic shot."}]
    teile, letzte = [], 0.0
    grenze = max(0.5, dauer - 1.0)
    sprecher: dict[str, str] = {}  # Name -> S1, S2 ... (offizielle H3-Sprecher-IDs, je Clip)
    alle = " ".join(x["text"] for sh in shots for x in (sh.get("dialoge") or []))
    clip_sprache = ""
    if alle:
        import drehbuch
        clip_sprache = antwort.get("_projektsprache") or drehbuch.sprache(alle)
    kurz = mit_ton and antwort.get("_dialogtakt") and any(
        x.get("emotion") not in (None, "neutral") for s in shots for x in s.get("dialoge") or [])
    hat_dialog = False
    for i, s in enumerate(shots):
        text = (zeiten_saeubern(_ohne_rede(s.get("beschreibung"))) or "The speaker in clear view").rstrip(".") + "."
        if mit_ton and s.get("dialoge"):
            import drehbuch
            stuecke = []
            for x in s["dialoge"]:
                sid = sprecher.setdefault(x["name"].lower(), f"S{len(sprecher) + 1}")
                klang = drehbuch.KLANG.get(x.get("emotion"))
                if kurz and klang:
                    stuecke.append(klang.format(name=x["name"]))
                if antwort.get("_kurzfilm"):
                    pronomen = antwort.get("_pronomen",{}).get(x["name"],"their")
                    if pronomen=="their" and x.get("emotion") not in (None,"neutral"):
                        stuecke.append(f"Only {x['name']}'s mouth moves for this line. All listeners keep their mouths closed.")
                    else:
                        stuecke.append(f"Only {x['name']} moves {pronomen} mouth for this line. All listeners keep their mouths closed.")
                tag = antwort.get("_dialogsprache") or drehbuch.erkennen(x["text"]) or clip_sprache
                stuecke.append(drehbuch.als_h3(x, sid, tag, (antwort.get("_stimmen") or {}).get(x["name"].lower(), 0), antwort.get("_pronomen",{}).get(x["name"])))
            if (not kurz and i+1<len(shots) and len(s["dialoge"])==1 and not s.get("danach")
                    and s.get("stille_vor_rede") and antwort.get("_dialogtakt")):
                stuecke.append(f"{x['name']} finishes the line once and waits silently.")
            if s.get("danach"):
                stuecke.append(zeiten_saeubern(_ohne_rede(s["danach"])).rstrip(".") + ".")
            ende = re.search(r"\bFinal state:", text, re.I)
            pos = ende.start() if ende else len(text)
            text = " ".join(filter(None, [text[:pos].strip(), *stuecke, text[pos:]]))
            hat_dialog = True
        elif s.get("dialog_text") and mit_ton:
            name = eine_zeile(s.get("dialog_name")) or "The character"
            worte = eine_zeile(s["dialog_text"]).strip('"„“ ')
            text += f" {name} says, <d>[{_sprache(worte)}] {worte}</d>"
        if i == 0:
            marke = "At 00:00.000, " if antwort.get("_dialogtakt") else ""
            teile.append(f"[Shot 1] {marke}{text}")
            continue
        try:
            start = float(s.get("start_sek") or 0)
        except (TypeError, ValueError):
            start = 0
        if antwort.get("_dialogtakt"):
            grenze = dauer
        if start <= letzte + (0 if antwort.get("_dialogtakt") else 0.8) or start >= grenze:
            start = letzte + (grenze - letzte) / (len(shots) - i + 1)
        if start >= grenze:
            teile[-1] += " " + text  # passt nicht mehr: an den vorherigen Shot anhaengen
            continue
        letzte = start
        if s.get("_ohne_schnitt") and antwort.get("_dialogtakt"):
            teile.append(f"At {_zeitmarke(start)}, without a cut, {text}")
        else:
            teile.append(f"[Shot {len(teile) + 1}] At {_zeitmarke(start)}, {text}")
    if format_ in HOCHFORMAT and teile and not kurz:
        teile[0] = EIGENE_MARKE.sub(lambda m: m[0]+" Upright vertical portrait shot.", teile[0], count=1)
    figuren = [n for n in (antwort.get("_figuren") or []) if n and re.search(rf"\b{re.escape(n)}\b", " ".join(teile))]
    if figuren and not antwort.get("_gast"):
        teile[-1] += (f" {figuren[0]} appears exactly once; no other person joins in the foreground." if len(figuren) == 1 else
                      f" {', '.join(figuren[:-1])} and {figuren[-1]} each appear exactly once; no other person joins them in the foreground.")
        if kurz and not antwort.get("_nebenrollen"):
            teile[-1] += " No other people are visible in the background."
    prompt = " ".join(teile)
    if kurz and format_ in HOCHFORMAT:
        prompt += f" Vertical {format_} portrait frame, upright and level."
    elif format_ in FORMAT_SATZ:
        prompt += " " + FORMAT_SATZ[format_]
    if mit_ton:
        klang = _ohne_stimmen(antwort.get("soundscape"))
        if klang:
            prompt += " Soundscape: " + klang.rstrip(".") + "."
        if kurz and hat_dialog:
            if not antwort.get("_blickwechsel") and "look at each other in three-quarter profile" not in prompt:
                prompt += " Speakers maintain eye contact, not looking at the camera."
            # Maestro erkennt diesen Präfix und hängt keine zweite Schweigeregel an.
            prompt += " Only the tagged lines are spoken, once each, with silence otherwise."
        elif antwort.get("_kurzfilm") and hat_dialog and antwort.get("_blickwechsel"):
            prompt += " Only the written dialogue lines are spoken; everyone else stays quiet."
        elif antwort.get("_kurzfilm"):
            prompt += (" While talking, the characters look at each other and keep eye contact, never into the camera."
                       " Only the written dialogue lines are spoken; everyone else stays quiet." if hat_dialog
                       else " No dialogue: nobody speaks in this clip.")
    return prompt


STIMM_WOERTER = re.compile(
    r"[^,.;]*\b(voices?|chatter|chatting|murmur\w*|talk\w*|conversations?|whisper\w*|speech|speaking|"
    r"crowd noise|people laughing|laugh\w*|giggl\w*|chuckl\w*|Lachen|Kichern|Stimmen|Gemurmel|Gespräch\w*|Unterhaltung\w*|reden|flüster\w*)\b[^,.;]*[,.;]?", re.I)


def _ohne_stimmen(text) -> str:
    """Hintergrundstimmen aus der Geraeuschkulisse entfernen: H3 macht daraus unverstaendliches Gerede."""
    t = STIMM_WOERTER.sub("", eine_zeile(text))
    return re.sub(r"\s*([,.;])\s*([,.;])+", r"\1", t).strip(" ,;")


def _ohne_rede(text) -> str:
    """Woertliche Rede in der Bildbeschreibung entfernen (wird sonst evtl. gesprochen)."""
    text = re.sub(r"<d\b[^>]*>.*?</d>", "", eine_zeile(text), flags=re.I)
    t = re.sub(r'(,?\s*(and\s+)?(says|asks|whispers|replies|sagt|fragt)\s*,?\s*)?["„“»][^"“”«]{3,}["“”«]', "", eine_zeile(text))
    return re.sub(r"\s{2,}", " ", t).strip()


def _clip_dauer(fenster: dict) -> float:
    s, e = fenster.get("start_seconds"), fenster.get("end_seconds")
    if isinstance(s, (int, float)) and isinstance(e, (int, float)) and e > s:
        return float(e - s)
    return float(fenster.get("duration_frames") or 120) / 24.0


DEUTSCH_MUSTER = re.compile(r"\b(der|die|das|und|ist|nicht|mit|sich|ihre?|seine?|wird|eine?n?|auf|zu|im)\b", re.I)


def _ist_deutsch(text: str) -> bool:
    woerter = re.findall(r"[A-Za-zÄÖÜäöüß]+", text or "")
    if len(woerter) < 4:
        return False
    treffer = len(DEUTSCH_MUSTER.findall(text))
    return treffer / len(woerter) > 0.08


UEBERSETZ_SCHEMA = {"type": "object", "properties": {
    "beschreibungen": {"type": "array", "items": {"type": "string"}},
    "soundscape": {"type": "string"}, "image_prompt": {"type": "string"}},
    "required": ["beschreibungen", "soundscape", "image_prompt"]}


def bild_noetig(kontext):
    schema = ((kontext.get("timeline") or {}).get("plan_schema") or {})
    return bool(schema.get("image_prompt_required"))


def bildvorlagen(hauptmotiv: bool = True, modell: str = "") -> dict:
    """Einstellung, mit der Maestro Vorlagenbilder benutzt. Entscheidend ist "I" in video_prompt_type, auch bei Bildern (wgp.py).
    Agent Access setzt nur image_prompt_type. Das bewirkt nichts, und FLUX malte Fremde (Startbild vom 23.12.2026).
    hauptmotiv: Das erste Bild ist der Ort oder das zu bearbeitende Bild, danach folgen Personen und Gegenstände."""
    nur_liste = modell.lower().startswith(("ideogram46", "ming"))   # Test L: diese Modelle kennen „erstes Bild = Hauptmotiv“ nicht
    return {"video_prompt_type": "KI" if hauptmotiv and not nur_liste else "I", "image_prompt_type": ""}


def bildfelder_anpassen(p, kontext):
    if not bild_noetig(kontext):
        for key in ("image_prompt", "image_de", "_quelle_image_prompt"):
            p.pop(key, None)


def _ohne_bildfeld(schema):
    return {**schema, "properties": {k: v for k, v in schema["properties"].items() if k != "image_prompt"},
            "required": [k for k in schema["required"] if k != "image_prompt"]}


def _regie_antwort(ollama, kontext, system, nutzer, dialogzahl=0):
    schema = PROMPT_SCHEMA
    if dialogzahl:
        system = system.replace("1-3 entries with start_sek, beschreibung (English)", f"exactly {dialogzahl} entries with beschreibung, danach and endzustand")
        system += ("\nOne shot per supplied dialogue line, in order. Never write the speech yourself. "
                   "beschreibung: framing and actions BEFORE the line only. danach: action AFTER that line, "
                   "or empty. endzustand: exact final positions and prop ownership AFTER the action, "
                   "without the Final state label. All three fields in English. Reaching is not taking.")
        item = {"type":"object", "properties":{key: {"type":"string"} for key in
                ("beschreibung","danach","endzustand")}, "required":["beschreibung","danach","endzustand"]}
        schema = {**schema, "properties": {**schema["properties"], "shots": {
            "type":"array", "items":item, "minItems":dialogzahl, "maxItems":dialogzahl}}}
    if "SCRIPT ACTIONS BY SCENE" in nutzer:
        # Separate action translations survive a single unstructured model shot.
        schema = {**schema,"properties":{**schema["properties"],"aktionen":{
            "type":"array","items":{"type":"object","properties":{
                "nr":{"type":"integer"},"aktion":{"type":"string"}},"required":["nr","aktion"]}}},
            "required":[*schema["required"],"aktionen"]}
    if bild_noetig(kontext):
        system += "\n- image_prompt: one English line for the opening still frame."
    else:
        schema = _ohne_bildfeld(schema)
    ergebnis = ollama.json_chat(system, nutzer, schema, max_ausgabe=1500)
    bildfelder_anpassen(ergebnis, kontext)
    return englisch_sichern(ollama, ergebnis)


def englisch_sichern(ollama, ergebnis: dict, melden=None) -> dict:
    """qwen3:8b antwortet bei deutschen Eingaben gern auf Deutsch. H3 braucht Englisch: nachuebersetzen."""
    shots = [x for x in (ergebnis.get("shots") or []) if isinstance(x, dict)]
    texte = [str(x.get("beschreibung") or "") for x in shots]
    alles = " ".join(texte + [str(ergebnis.get("soundscape") or ""), str(ergebnis.get("image_prompt") or "")])
    if not _ist_deutsch(alles):
        return ergebnis
    if melden:
        melden("Prompt war auf Deutsch – lasse ihn ins Englische übersetzen ...")
    daten = {"beschreibungen": texte, "soundscape": ergebnis.get("soundscape") or ""}
    schema = _ohne_bildfeld(UEBERSETZ_SCHEMA)
    if "image_prompt" in ergebnis:
        daten["image_prompt"] = ergebnis["image_prompt"]
        schema = UEBERSETZ_SCHEMA
    nutzer = ("Translate into natural English for a video model. Keep names, meaning and order exactly. "
              "Return one translated string per item in 'beschreibungen'.\n\n"
              + json.dumps(daten, ensure_ascii=False))
    try:
        neu = ollama.json_chat("You are a precise German-to-English translator.", nutzer, schema,
                               temperatur=0.2, max_ausgabe=1500)
    except Exception:
        return ergebnis
    for x, t in zip(shots, neu.get("beschreibungen") or []):
        if eine_zeile(t):
            x["beschreibung"] = t
    for feld in ("soundscape", "image_prompt"):
        if feld in daten and eine_zeile(neu.get(feld)):
            ergebnis[feld] = neu[feld]
    return ergebnis


def _antwort_aufbereiten(antwort: dict, fenster: dict, mit_ton: bool, format_: str = "") -> dict:
    return {
        "label": eine_zeile(antwort.get("label")),
        "video_prompt": h3_prompt_bauen(antwort, _clip_dauer(fenster), mit_ton, format_),
        **({"image_prompt": eine_zeile(antwort["image_prompt"])} if antwort.get("image_prompt") else {}),
        "prompt_de": eine_zeile(antwort.get("prompt_de")),
    }


def _referenz_inventar(kontext: dict) -> str:
    """Maestros Referenz-Zuordnung (<Subject N> ist ... aus <Picture N>), damit Namen stimmen."""
    text = kontext.get("reference_context") or (kontext.get("guides") or {}).get("reference_context") or ""
    return str(text)[:2500]


def namen(projekt: dict) -> list[str]:
    return [b.get("label", "") for b in projekt.get("bilder") or [] if b.get("rolle", "character") == "character"]


def szenen_liste(text: str, figurennamen: list[str] | None = None) -> list[str]:
    """Eine Szene pro Zeile; Nummerierungen werden entfernt.
    Dialogzeilen ('Tom: ...') gehoeren zur Szene davor und zaehlen nicht als eigene Szene."""
    import drehbuch
    return [sz["text"] or "Dialogszene" for sz in drehbuch.zerlegen(text, figurennamen)]


def szenen_fuer_shot(szenen: list[str], nr: int, gesamt: int, plan: dict | None = None) -> tuple[str, str]:
    """Verteilt die Szenen gleichmaessig auf die Shots, oder nach plan (drehbuch.zuordnen, passend zum Dialog).
    Gibt (Nummern, Text) zurueck."""
    if plan and szenen and len(plan) == gesamt and all(i < len(szenen) for t in plan.values() for i in t):
        teile = plan.get(str(nr)) or []
        return ", ".join(str(i + 1) for i in teile), " | ".join(szenen[i] for i in teile)
    if not szenen:
        return "", ""
    m = len(szenen)
    von = (nr - 1) * m // gesamt
    bis = max(von + 1, nr * m // gesamt)
    teile = list(range(von, min(bis, m)))
    nummern = ", ".join(str(i + 1) for i in teile)
    return nummern, " | ".join(szenen[i] for i in teile)


def _modell_hinweise(kontext: dict, max_zeichen: int = 1500) -> str:
    guides = kontext.get("guides") or {}
    teile = []
    for key, wert in guides.items():
        if key == "reference_context" or not wert:
            continue
        teile.append(f"[{key}]\n{wert if isinstance(wert, str) else json.dumps(wert, ensure_ascii=False)}")
    text = "\n\n".join(teile)
    return text[:max_zeichen]


def prompt_schreiben(ollama, kontext, projekt, fenster, vorher, gesamt) -> dict:
    import requisiten
    if projekt.get("art") == "kurzfilm" or requisiten.kompakt(projekt):
        return _prompt_kurzfilm(ollama, kontext, projekt, fenster, vorher, gesamt)
    figuren = figuren_text(projekt) or "keine"
    musik = {k: fenster.get(k) for k in ("section_label", "energy", "bpm", "music_cues",
                                          "suggested_prompt_hint", "lyrics", "percussion_activity")
             if fenster.get(k) not in (None, "", [])}
    alle = (kontext.get("timeline") or {}).get("windows") or [fenster]
    dauer = max(float(w.get("end_seconds") or 0) for w in alle) or 1.0
    von = 100 * float(fenster.get("start_seconds") or 0) / dauer
    bis = 100 * float(fenster.get("end_seconds") or 0) / dauer
    info = projekt.get("_shot_infos", {}).get(fenster["index"], {})
    sz = projekt.get("suno") or {}
    if info.get("zeilen") or projekt.get("ausrichtung"):
        text_block = ("SUNG IN THIS SHOT (time-aligned lyrics, " + (info.get("suno_abschnitt") or "instrumental") + "):\n"
                      + ("\n".join(info.get("zeilen") or []) or "- no vocals here (instrumental)")
                      + "\nUse the imagery of these lines. Never show lyrics as on-screen text.")
    else:
        text_block = ("LYRICS (not time-aligned; estimate the part from the relative position below; "
                      "never show lyrics as on-screen text):\n" + (projekt.get('liedtext') or '-'))
    konzept_block = ""
    if projekt.get("konzept"):
        import konzept as _k
        konzept_block = ("DIRECTOR'S CONCEPT (follow it strictly, keep look and characters consistent):\n"
                         + _k.als_text(projekt["konzept"])
                         + "\nIDEA FOR THIS SHOT (German, translate the idea into the prompt): "
                         + (_k.shot_idee(projekt["konzept"], fenster["index"]) or "-") + "\n")
    if projekt.get("_buehne_regeln"):
        konzept_block += projekt["_buehne_regeln"] + "\n"
    import singen
    import bausteine
    lippen = "\n".join(filter(None, (singen.clip_text(projekt, fenster), bausteine.clip_text(projekt, fenster))))
    nutzer = f"""SONG / BRIEFING:
{projekt['briefing']}
MUSIC STYLE: {sz.get('style') or '-'}

{konzept_block}
{text_block}

CHARACTERS / REFERENCES: {figuren}
FORMAT: {projekt.get('format', '16:9')}
{lippen}
THIS CLIP: {fenster['index']} of {gesamt}, from {fenster.get('start_seconds', 0):.1f}s to {fenster.get('end_seconds', 0):.1f}s
CLIP DURATION: {_clip_dauer(fenster):.1f} s (all shot start times must be below this)
REFERENCE INVENTORY FROM MAESTRO (who is who):
{_referenz_inventar(kontext) or '- none'}
(position in song: {von:.0f}% to {bis:.0f}% of {dauer:.0f}s total)
MUSIC ANALYSIS FOR THIS SHOT: {json.dumps(musik, ensure_ascii=False)}
PREVIOUS CLIP (continue from its final state): {vorher or '- (first clip)'}

MODEL GUIDE EXCERPT:
{_modell_hinweise(kontext)}
"""
    ergebnis = _regie_antwort(ollama, kontext, SYSTEM_PROMPT, nutzer)
    ergebnis["_figuren"] = namen(projekt)
    return _antwort_aufbereiten(ergebnis, fenster, mit_ton=False, format_=projekt.get("format", ""))


def _prompt_kurzfilm(ollama, kontext, projekt, fenster, vorher, gesamt) -> dict:
    import drehbuch
    figuren = figuren_text(projekt) or "none"
    szenen = szenen_liste(projekt.get("szenen", ""), namen(projekt))
    nummern, szene = szenen_fuer_shot(szenen, fenster["index"], gesamt, projekt.get("szenen_plan"))
    dialoge = (projekt.get("dialog_plan") or {}).get(str(fenster["index"])) or []
    dialog_block = ("DIALOGUE IN THIS CLIP (inserted automatically, word for word - do not write it yourself; "
                    "stage it: speaker clearly visible, face and mouth unobstructed, speaker looks at the listener (not into the camera), listener reacts, leave about "
                    f"{sum(len(d['text'].split()) for d in dialoge) / 2.8:.0f} s for speaking):\n"
                    + "\n".join(drehbuch.zeilentext(d) for d in dialoge)) if dialoge else "DIALOGUE IN THIS CLIP: none (nobody speaks)"
    uebersicht = "\n".join(f"{i}. {t}" for i, t in enumerate(szenen, start=1)) or "- (no scene list, invent from the story)"
    konzept_block = ""
    if projekt.get("konzept"):
        import konzept as _k
        konzept_block = ("DIRECTOR'S CONCEPT (the screenplay overrides conflicting ideas):\n" + _k.als_text(projekt["konzept"])
                         + "\nIDEA FOR THIS SHOT (German, translate the idea into the prompt): "
                         + (_k.shot_idee(projekt["konzept"], fenster["index"]) or "-") + "\n")
    nutzer = f"""TITLE: {projekt.get('name', '')}
STORY / BRIEFING:
{projekt['briefing']}

ALL SCENES (in order):
{uebersicht}

CHARACTERS / REFERENCES: {figuren}
FORMAT: {projekt.get('format', '16:9')}

{konzept_block}
THIS CLIP: {fenster['index']} of {gesamt}, from {fenster.get('start_seconds', 0):.1f}s to {fenster.get('end_seconds', 0):.1f}s
CLIP DURATION: {_clip_dauer(fenster):.1f} s (all shot start times must be below this)
REFERENCE INVENTORY FROM MAESTRO (who is who):
{_referenz_inventar(kontext) or '- none'}
SCENE FOR THIS CLIP ({nummern or '-'}): {szene or 'continue the story logically'}
{dialog_block}
The listed scene and dialogue take priority over the concept and briefing. Keep the exact sequence.
Do not add a punchline, speech, reactions or an ending. Keep positions relative to furniture fixed.
Show each unique prop once. Show its start position before lifting it. Reaching for an object is NOT
taking it. Only a scripted handover changes the holder, leaving the previous holder empty-handed.
End each shot with Final state: positions of all characters and the single location of each prop.
PREVIOUS CLIP (continue from its final state): {vorher or '- (first clip, establish place and characters)'}

MODEL GUIDE EXCERPT:
{_modell_hinweise(kontext)}
"""
    import kontinuitaet
    nutzer += "\n" + kontinuitaet.vorgabe(projekt, fenster["index"])
    ergebnis = _regie_antwort(ollama, kontext, SYSTEM_KURZFILM, nutzer, len(dialoge))
    return kurzfilm_nachbearbeiten(ergebnis, projekt, fenster)


def _dialogshots(shots, dialoge, dauer):
    """Sprechreihenfolge und Zeitfenster bleiben unter Kontrolle des Assistenten."""
    import drehbuch
    gewichte = [max(1.0, drehbuch.sprechdauer([d])) for d in dialoge]
    quelle = list(shots)
    # Ältere Kopierantworten können mehrere Figuren in einer Beschreibung bündeln.
    if len(quelle) == 1 and len(dialoge) > 1:
        teile = re.split(r"(?<=[.!?])\s+(?=" + "|".join(re.escape(d["name"])+r"\b" for d in dialoge[1:]) + ")",
                         eine_zeile(quelle[0].get("beschreibung")))
        if len(teile) == len(dialoge):
            quelle = [{"beschreibung": t} for t in teile]
            for key in ("danach", "endzustand"):
                quelle[-1][key] = shots[0].get(key)
    aus = []
    for i, d in enumerate(dialoge):
        x = quelle[i] if i < len(quelle) else {}
        name = d["name"]
        beschreibung = re.sub(r"\bfinal state\s*:", "Final state:", _ohne_rede(x.get("beschreibung")), flags=re.I)
        vor, _, ende = beschreibung.partition("Final state:")
        nach = _ohne_rede(x.get("danach"))
        # Auch eine freie Antwort mit explizitem "then" chronologisch einordnen.
        if not nach:
            teile = re.split(r"\s*,?\s+(?:and\s+)?then\s+|\s+after (?:speaking|replying),?\s+", vor, maxsplit=1, flags=re.I)
            if len(teile) == 2:
                vor, nach = teile
                vor = re.sub(r",?\s+(?:answers|replies|responds),?$", "", vor, flags=re.I)
                if re.match(r"(?:reaches|takes|picks|hands|lifts|turns|moves|puts|gives|smiles)\b", nach, re.I):
                    nach = name + " " + nach
        if i == len(dialoge)-1:
            for extra in quelle[len(dialoge):]:
                zusatz, _, schluss = _ohne_rede(extra.get("beschreibung")).partition("Final state:")
                nach = " ".join(filter(None,[nach, zusatz.strip(), _ohne_rede(extra.get("danach"))]))
                ende = schluss or extra.get("endzustand") or ende
        ende = _ohne_rede(ende or x.get("endzustand"))
        ende = re.sub(r"^Final state:\s*", "", ende, flags=re.I).strip(" .")
        if not ende:
            ende = f"{name} remains in the last visible position, all props stay where last shown"
        vor = vor.strip(" ,.") or f"The camera frames {name}"
        aus.append(dict(start_sek=dauer*sum(gewichte[:i])/sum(gewichte), dialoge=[d],
                        beschreibung=vor + ". Final state: " + ende + ".", danach=nach))
    return aus


def ortston(projekt):
    ort = " ".join(str(b.get(feld) or "") for b in projekt.get("bilder") or [] if b.get("rolle")=="scene"
                   for feld in ("label","steckbrief","beschreibung")).strip()
    if not ort:
        ort = " ".join(str(projekt.get(k) or "") for k in ("szenen","briefing"))
    for muster,klang in [(r"\b(?:bar|pub|kneipe)\b","Warm bar room ambience"),
                         (r"\b(?:markt|weihnachtsmarkt|market|wald|forest|park)\b","Soft outdoor breeze"),
                         (r"\b(?:beach|strand|ocean|meer)\b","Gentle waves on the shore")]:
        if re.search(muster,ort,re.I):
            return klang
    return "Subtle natural ambience of the specified location"


def _kurzer_ton(text, projekt, nummern=""):
    import baukasten
    ton = baukasten.ton(projekt, nummern)
    if ton == "no background sound":
        return "No background sound; no music"
    vorgabe = " ".join(str(projekt.get(k) or "") for k in ("briefing","szenen"))
    vorgabe += " " + ton
    def gewollt(muster):
        return re.search(muster, vorgabe, re.I) and not re.search(
            r"\b(?:kein\w*|ohne|no|without|avoid)\b[^.!?\n]{0,40}(?:" + muster + ")", vorgabe, re.I)
    musik = gewollt(r"\b(?:mus(?:ik|ic)|hintergrundmusik|soundtrack|lied|song|melod\w*)\b")
    glas = gewollt(r"(?:klirr|gl[a\u00e4]serkling|anst[o\u00f6][\u00dfs]|clink|tinkl|clank)")
    aus = []
    for t in re.split(r"[,.;\n]+|\s+and\s+", _ohne_stimmen(text)):
        t = t.strip()
        if not t or len(t)>100 or re.search(r"\b(?:no|never|unless|avoid|without|should|must|soundscape)\b",t,re.I):
            continue
        if not musik and re.search(r"music|melod|song|soundtrack|orchestr|jingle|carol|piano|guitar|violin|score",t,re.I):
            continue
        if not glas and re.search(r"glass|clink|clank|tinkl|klirr|chink|rattl|clatter",t,re.I):
            continue
        if t.casefold() not in [a.casefold() for a in aus]:
            aus.append(t)
    if not aus:
        aus.append(ortston(projekt))
    return (", ".join(aus[:2]) or "Quiet ambient room tone")+("" if musik else "; no music")


def kurzfilm_nachbearbeiten(ergebnis: dict, projekt: dict, fenster: dict) -> dict:
    """Gemeinsam fuer Ollama und Claude-Bruecke: Dialoge woertlich einsetzen, Stimmen, Format."""
    szenen = szenen_liste(projekt.get("szenen", ""), namen(projekt))
    gesamt = len(projekt.get("fenster") or []) or 1
    nummern, _ = szenen_fuer_shot(szenen, fenster["index"], gesamt, projekt.get("szenen_plan"))
    import drehbuch
    for d in (projekt.get("dialog_plan") or {}).get(str(fenster["index"])) or []:
        d["text"] = drehbuch.ohne_regie(d["text"])   # Pläne vor 2.4.1 enthielten Regieklammern noch als Rede
    dialoge = (projekt.get("dialog_plan") or {}).get(str(fenster["index"])) or []
    ergebnis["_figuren"] = list(dict.fromkeys(namen(projekt) + [d["name"] for d in dialoge]))
    import steckbrief
    ergebnis["_nebenrollen"] = bool(steckbrief.nebenfiguren(projekt) or steckbrief.nebenfiguren_konzept(projekt))
    # Dialoge nie von der KI: deren Felder leeren und die echten Zeilen auf die Shots verteilen
    shots = [x for x in (ergebnis.get("shots") or []) if isinstance(x, dict)] or [{"start_sek": 0, "beschreibung": ""}]
    for x in shots:
        x.pop("dialog_name", None)
        x.pop("dialog_text", None)
        x["dialoge"] = []
    # Keine von der KI eingeschleusten Dialog-Tags in Ton, Bild oder Ersatzprompt.
    for feld in ("video_prompt", "image_prompt", "soundscape"):
        if ergebnis.get(feld):
            ergebnis[feld] = _ohne_rede(ergebnis[feld])
    import requisiten
    ergebnis["_pronomen"] = {n:requisiten.pronomen(projekt,n) for n in ergebnis["_figuren"]}
    geruest = requisiten.ablauf(projekt,fenster["index"])
    if geruest:
        import dynamik, handlung
        # Mit nur einer Figur gibt es keinen Blickkontakt. Der Satz lud H3 ein, ein Gegenüber zu erfinden.
        ergebnis["_blickwechsel"]=handlung.blickwechsel(projekt,fenster["index"]) or len([n for n in namen(projekt) if n])==1 and not any(b.get("gast") for b in projekt.get("beats") or [])
        ergebnis["_gast"]=any(a.get("gast") for a in handlung.clipaktionen(projekt,fenster["index"])) or any(dynamik.takt(projekt,x).get("gast") for x in requisiten.ablauf(projekt,fenster["index"],einzeln=True))
        shots = requisiten.geruest(projekt,fenster["index"],shots,_clip_dauer(fenster),ergebnis.get("aktionen"))
        ergebnis["_dialogtakt"] = True
    elif projekt.get("hybrid"):
        raise ValueError("Script and shots do not match.")
    elif dialoge:
        shots = _dialogshots(shots, dialoge, _clip_dauer(fenster))
        ergebnis["_dialogtakt"] = True
    ton = ergebnis.get("soundscape")
    if requisiten.kompakt(projekt):
        import baukasten
        ton = baukasten.ton(projekt, nummern)
    ergebnis["soundscape"] = _kurzer_ton(ton, projekt, nummern)
    ergebnis["shots"] = shots
    import drehbuch
    ergebnis["_dialogsprache"] = drehbuch.auswahl(projekt)
    ergebnis["_projektsprache"] = drehbuch.projektsprache(projekt)
    ergebnis["_kurzfilm"] = True
    ergebnis["_stimmen"] = projekt.get("stimmen_audio") or {}
    aus = _antwort_aufbereiten(ergebnis, fenster, mit_ton=True, format_=projekt.get("format", ""))
    import kontinuitaet
    if geruest and any(w["stufe"]=="rot" for w in kontinuitaet.bericht(
            projekt,fenster["index"],aus["video_prompt"])["hinweise"]):
        ergebnis["shots"] = requisiten.geruest(projekt,fenster["index"],[],_clip_dauer(fenster))
        aus = _antwort_aufbereiten(ergebnis, fenster, mit_ton=True, format_=projekt.get("format", ""))
    for feld in ("video_prompt", "image_prompt"):
        if aus.get(feld):
            aus[feld] = kontinuitaet.normalisieren(projekt, aus[feld])
    aus["video_prompt"] = kontinuitaet.kamera_beruhigen(projekt, aus["video_prompt"])
    aus["szene"] = f"Szene {nummern}" if nummern else ""
    return aus


# ---------------------------------------------------------------- Plan
def fenster_aus_kontext(kontext: dict) -> list[dict]:
    tl = kontext.get("timeline") or {}
    fenster = tl.get("windows") or (tl.get("director_timeline") or {}).get("windows") or []
    if not fenster:
        raise MaestroFehler("Maestro hat keine Zeitfenster (Shots) geliefert. Song bzw. Laenge pruefen.")
    return fenster


def plan_bauen(kontext: dict, fenster: list[dict], prompts: list[dict]) -> dict:
    tl = kontext.get("timeline") or {}
    schema = tl.get("plan_schema") or {}
    mit_bild = bild_noetig(kontext)
    durchgehend = (tl.get("continuity_mode") or "continuous") == "continuous"
    mit_timeline_id = "timeline_id" in (schema.get("clip_fields") or ["timeline_id"])
    clips, vorher = [], None
    for f, p in zip(fenster, prompts):
        clip = {
            "id": f["id"],
            "start_frame": f["start_frame"],
            "end_frame": f["end_frame"],
            "duration_frames": f["duration_frames"],
            "previous_clip_id": vorher if durchgehend else None,
            "video_prompt": eine_zeile(p["video_prompt"]),
            "label": p.get("label") or f["id"],
        }
        if mit_timeline_id:
            clip["timeline_id"] = f["id"]
        if f.get("reference_ids"):
            clip["reference_ids"] = list(f["reference_ids"])
        if mit_bild:
            clip["image_prompt"] = eine_zeile(p.get("image_prompt") or p["video_prompt"])
        clips.append(clip)
        vorher = f["id"]
    return {"context_id": kontext["context_id"], "clips": clips}


def entwurfsfehler(mcp, fehlertext: str) -> str:
    m = re.search(r"draft_id[\"']?\s*[:=]?\s*[\"']?([0-9A-Za-z-]{8,})", fehlertext)
    if not m:
        return fehlertext
    try:
        entwurf = mcp.aufruf("get_authored_draft", {"draft_id": m.group(1)})
        return fehlertext + "\n\nDetails:\n" + json.dumps(entwurf, ensure_ascii=False, indent=2)[:4000]
    except MaestroFehler:
        return fehlertext


# ---------------------------------------------------------------- Bewertung
def _flach(daten, praefix="", aus=None, tiefe=0):
    aus = {} if aus is None else aus
    if isinstance(daten, dict) and tiefe < 3:
        for k, v in daten.items():
            if k in ("clips", "windows", "guides", "plan", "_bilder") or k.startswith("agent_"):
                continue
            _flach(v, f"{praefix}{k}.", aus, tiefe + 1)
    elif not isinstance(daten, (dict, list)):
        aus[praefix.rstrip(".")] = daten
    return aus


WICHTIGE_SCHLUESSEL = ("model_type", "resolution", "duration_seconds", "video_length", "num_inference_steps",
                       "guidance_scale", "seed", "flow_shift", "audio_path", "workflow", "fps",
                       "sliding_window_size", "activated_loras", "loras_multipliers", "prepared_id")


def einstellungen_tabelle(vorbereitet: dict) -> list[list]:
    flach = _flach(vorbereitet)
    zeilen = []
    for k, v in flach.items():
        kurz = k.rsplit(".", 1)[-1]
        if kurz in WICHTIGE_SCHLUESSEL and v not in (None, ""):
            wert = str(v)
            if kurz == "audio_path":
                wert = Path(wert).name
            zeilen.append([kurz, wert])
    gesehen, ergebnis = set(), []
    for k, v in zeilen:
        if k not in gesehen:
            gesehen.add(k)
            ergebnis.append([k, v])
    return ergebnis


def director_seed(vorbereitet):
    seed = dict(einstellungen_tabelle(vorbereitet)).get("seed")
    return seed if seed not in (None, "", "-1") else "Director −1 · zufällig je Clip, kein fester Seed"


def bildpunkte(aufloesung) -> int:
    m = re.fullmatch(r"(\d{3,4})x(\d{3,4})", str(aufloesung or ""))
    return int(m[1]) * int(m[2]) if m else 0


def renderzeit_schaetzen(fenster: list[dict], faktor: float = 1.0, aufloesung: str = "", modell: str = "") -> str:
    """Test 2.4.1-A: geschätzt 50 Minuten, gebraucht 99. Ein kleiner Testclip zählte wie ein 720p-Film. Jetzt zählen Größe und Modell."""
    stats, punkte = _json_laden(STATS_DATEI, []), bildpunkte(aufloesung)
    genau = [s for s in stats if punkte and s.get("pixel") == punkte and s.get("modell", "") == modell]
    aehnlich = [dict(s, sek_pro_frame=s["sek_pro_frame"] * punkte / s["pixel"])
                for s in stats if punkte and s.get("pixel") and s.get("modell", "") == modell]
    stats = genau or aehnlich or stats
    frames = sum(int(f.get("native_duration_frames") or f.get("duration_frames") or 0) for f in fenster)
    if not stats:
        return f"unbekannt ({frames} Frames); wird nach dem ersten fertigen Render gelernt"
    werte = sorted(s["sek_pro_frame"] for s in stats[-10:])
    spf = werte[len(werte) // 2]
    minuten = frames * spf * faktor / 60
    zusatz = f", mit Self Refiner ×{faktor:.2f}" if faktor != 1.0 else ""
    if punkte and not genau:
        zusatz += ", grob: diese Größe wurde noch nicht gerendert"
    if minuten >= 60:   # v1.31.0: "ca. 6 Std. 38 Min." statt "398 Minuten"
        std, rest = divmod(round(minuten), 60)
        return f"ca. {std} Std. {rest} Min. ({frames} Frames, Basis: {len(werte)} fruehere Renders{zusatz})"
    return f"ca. {minuten:.0f} Minuten ({frames} Frames, Basis: {len(werte)} fruehere Renders{zusatz})"


def renderzeit_merken(sekunden: float, frames: int, aufloesung: str = "", modell: str = "") -> None:
    if frames <= 0 or sekunden <= 0:
        return
    stats = _json_laden(STATS_DATEI, [])
    stats.append({"datum": datetime.now().isoformat(timespec="seconds"),
                  "sek_pro_frame": sekunden / frames, "frames": frames,
                  **({"pixel": bildpunkte(aufloesung), "modell": modell} if bildpunkte(aufloesung) else {})})
    _json_speichern(STATS_DATEI, stats[-30:])


# ---------------------------------------------------------------- Projekte
def projekt_speichern(projekt: dict) -> None:
    ordner = PROJEKTE / sicherer_name(projekt["name"])
    _json_speichern(ordner / "projekt.json", projekt)


def projekt_laden(name: str) -> dict | None:
    return _json_laden(PROJEKTE / sicherer_name(name) / "projekt.json", None)


DARSTELLER = BASIS / "darsteller.json"


def darsteller_liste() -> list[dict]:
    return _json_laden(DARSTELLER, []) or []


def darsteller_speichern(eintrag: dict) -> list[dict]:
    name = " ".join(str(eintrag.get("name") or "").split())[:60]
    if not name or not eintrag.get("bild"):
        raise ValueError("Name und Bild werden gebraucht.")
    neu = {"name": name, "bild": str(eintrag["bild"]), "rolle": eintrag.get("rolle") or "character",
           "beschreibung": str(eintrag.get("beschreibung") or "")[:300], "stimme": str(eintrag.get("stimme") or ""),
           "stimmtext": eine_zeile(eintrag.get("stimmtext"))[:300],
           "steckbrief": eine_zeile(eintrag.get("steckbrief"))[:1200],
           "pronomen": eintrag.get("pronomen") if eintrag.get("pronomen") in ("his","her","their") else "",
           "mikro": eintrag.get("mikro") if eintrag.get("mikro") in ("kein", "hand", "staender") else "",
           "gespeichert": datetime.now().strftime("%d.%m.%Y")}
    liste = [d for d in darsteller_liste() if d.get("name", "").lower() != name.lower()]
    liste.append(neu)
    liste.sort(key=lambda d: d["name"].lower())
    _json_speichern(DARSTELLER, liste)
    return liste


def darsteller_loeschen(name: str) -> list[dict]:
    liste = [d for d in darsteller_liste() if d.get("name", "").lower() != (name or "").lower()]
    _json_speichern(DARSTELLER, liste)
    return liste


def eingaben_speichern(name: str, daten: dict) -> str:
    """Formular-Eingaben eines Projekts (ohne Plan) speichern."""
    ordner = PROJEKTE / sicherer_name(name or "Projekt")
    daten = dict(daten)
    daten["gespeichert"] = datetime.now().strftime("%d.%m.%Y %H:%M")
    _json_speichern(ordner / "eingaben.json", daten)
    return ordner.name


def eingaben_laden(name: str) -> dict | None:
    ordner = PROJEKTE / sicherer_name(name)
    return _json_laden(ordner / "eingaben.json", None)


def eingaben_liste() -> list[dict]:
    if not PROJEKTE.exists():
        return []
    aus = []
    for p in PROJEKTE.iterdir():
        e, pj = p / "eingaben.json", p / "projekt.json"
        if e.exists() or pj.exists():
            zeit = max(x.stat().st_mtime for x in (e, pj) if x.exists())
            aus.append({"name": p.name, "zeit": zeit, "eingaben": e.exists(), "plan": pj.exists()})
    return sorted(aus, key=lambda x: -x["zeit"])


def projekte_liste() -> list[str]:
    if not PROJEKTE.exists():
        return []
    return sorted(p.name for p in PROJEKTE.iterdir() if (p / "projekt.json").exists())


def preset_speichern(projekt: dict) -> Path:
    stempel = datetime.now().strftime("%Y-%m-%d_%H-%M")
    pfad = PRESETS / f"{stempel}_{sicherer_name(projekt['name'])}.json"
    _json_speichern(pfad, {
        "datum": stempel,
        "projekt": projekt["name"],
        "workflow": "director.story" if projekt.get("art") == "kurzfilm" else "director.music_video",
        "art": projekt.get("art", "musikvideo"),
        "dauer_sek": projekt.get("dauer"),
        "szenen": projekt.get("szenen"),
        "song": projekt.get("song"),
        "bilder": projekt.get("bilder"),
        "modell": projekt.get("modell"),
        "aufloesung": projekt.get("aufloesung"),
        "einstellungen": projekt.get("einstellungen"),
        "clips": projekt.get("clips_anzeige"),
        "konzept": projekt.get("konzept"),
    })
    return pfad


def neue_request_id(praefix: str) -> str:
    return f"{praefix}-{int(time.time())}-{uuid.uuid4().hex[:8]}"
