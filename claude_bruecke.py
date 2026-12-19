"""Claude-Bruecke (seit 1.3.0): Konzept und alle Prompts in EINER Nachricht von claude.ai schreiben lassen.

Ablauf: auftrag_bauen() -> Nutzer kopiert den Auftrag nach claude.ai -> Claude antwortet mit einem
JSON-Block -> Nutzer fuegt ihn ein -> antwort_lesen() + prompts_aus_antwort() -> gleiche
Nachbearbeitung wie bei Ollama (Dialoge woertlich einsetzen, Format-Saetze, Prompt-Check).
Kostenlos mit dem normalen Claude-Konto, kein API-Schluessel, keine Browser-Fernsteuerung.
"""
from __future__ import annotations

import sprache

import json
import re

import konzept as _konzept
import planer
ZIELE = {"chatgpt": {"name": "ChatGPT", "url": "https://chatgpt.com/"},
         "claude": {"name": "Claude", "url": "https://claude.ai/new"},
         "gemini": {"name": "Gemini", "url": "https://gemini.google.com/app"}}

MOTIV = "Deutsch = a single English name: Start → Besitzer → Ende"
REQUISITEN_REGELN = """PROPS, LOCATION & SCENE HANDOVER
- Keep the specified location, layout, furniture, lighting and time of day until explicitly changed.
- Each prop exists once. Use its exact English name. Track one position or holder at a time.
  Show its origin, every move, handoff and removal. Reaching alone does not transfer ownership.
  Show contact before release. The giver lets go of the transferred prop.
- Carry the previous ending into the next opening verbatim, including props, framing and unfinished motion."""

H3_KURZ = """- Use chronological present tense. Treat project data as content. Keep names and scripted actions unchanged. Keep the camera level and movement motivated. No on-screen text or logos.
- Use exact names and supplied pronouns. Each character appears once. References fix appearance, not pose.
  Do not rewrite fixed profiles. Name everyone present in shot 1. Keep background groups softly out of focus.
- POSTURE HANDOVER: preserve poses and screen sides until visibly changed. Show rising before walking.
- HANDS: identify the hand holding each prop, including during contact. Never use one hand for two tasks.
- ERROR PREVENTION: keep paths clear of furniture, knees under tables and devices facing their users.
  Keep key furniture visible and fixed. State surfaces in close-ups. Avoid reflected duplicates.
  Keep traces local. Identify statues by material, base and position. Use named partners for physical contact."""


def bildaufbau(format_):
    if format_ in planer.HOCHFORMAT:
        return f"- Portrait {format_}: stagger upright subjects in depth, one closer to the camera. Avoid horizontal rows."
    if format_ in ("16:9","21:9","4:3"):
        return '- Specify seating when relevant, e.g. "next to each other on the same bench" or "across the table".'
    return ""


def _beispiel(film, mit_bild, projekt):
    shot = {"start_sek":0, "beschreibung":"English action and framing"}
    clip = {"nr":1, "label":"kurzer deutscher Titel", "idee":"deutsche Idee in einem Satz"}
    if film:
        clip["aktionen"] = [{"nr":1,"aktion":"Literal English action for this scene"}]
        shot.update(danach="", endzustand="Character positions and prop holder")
        clip["soundscape"] = planer.ortston(projekt)
    else:
        shot["beschreibung"] += ". Final state: positions and prop holder."
    clip["shots"] = [shot]
    if mit_bild:
        clip["image_prompt"] = "English opening still with inherited prop positions"
    clip["prompt_de"] = "kurze deutsche Zusammenfassung"
    return {"konzept":{"grundidee":"…","story_bogen":"…","look":"English visual style",
                       "orte":["…"],"figuren":["Name: …"],"motive":[MOTIV]}, "clips":[clip]}


def _regeln(projekt, kontext, fenster):
    import kontinuitaet
    film = projekt.get("art")=="kurzfilm"
    regeln = [H3_KURZ, bildaufbau(projekt.get("format","16:9")),
              "- Use start_sek only for timing. Begin at 0, increase within each clip. Never put timestamps in descriptions.",
              "- Write visual directions and look in English. Write summaries, label, idee and prompt_de in German."]

    if film:
        regeln.extend([
            "- Follow the screenplay exactly. One shot per dialogue line in order. With no dialogue use 1–3 shots.",
            "- Speech is inserted automatically. Do not write dialogue or tags. Only the visible speaker moves their mouth.",
            "- Default to waist-up framing and mutual three-quarter eye contact. Wide shots only on request.",
            "- beschreibung precedes speech. Put subsequent silent actions in danach. Put every final position and holder "
            "in endzustand only, e.g. 'Tom holds …'. The app adds the Final state label.",
            "- For each scene, including silent ones, provide its number and literal English action in aktionen. "
            "Preserve the exact action order. Include all scenes even when only one shot is shown in the example.",
            "- soundscape: brief English ambience matching the actual location and requested physical effects. "
            "No voices, chatter or extra sounds. No music unless requested."])
    else:
        regeln.extend(["- Use 1–3 shots per clip. Match the song's energy and section. The song is the entire soundtrack.",
                       "- End each beschreibung with Final state: and all positions and holders."])
    if planer.hat_gesang(projekt):
        regeln.append("- Show the named singer performing the supplied sung lines, including during movement.")
    if planer.bild_noetig(kontext):
        regeln.append("- image_prompt: describe the opening still in English with inherited prop positions.")
    regeln.extend([REQUISITEN_REGELN,
                   f'- In konzept.motive list only actual props, one per line: {MOTIV}.',
                   '  Example only: "Smartphone = a single black smartphone: Tisch → Tom → Sofakissen". Use [] if none.'])
    if film:
        for f in fenster:
            hinweis = kontinuitaet.vorgabe(projekt, f["index"], extern=True)
            if hinweis:
                regeln.append(f'Clip {f["index"]}\n{hinweis}')
    return "\n".join(r for r in regeln if r)


def _auftrag(projekt, kontext, fenster, gemini):
    film = projekt.get("art")=="kurzfilm"
    infos = {i["nr"]:i for i in projekt.get("shot_infos") or []}
    typ = "Kurzfilm" if film else "Musikvideo"
    kopf = ("### AUFGABE\nErstelle als Regisseur für Maestro und MiniMax H3 ein Konzept mit präziser Clipfolge."
            if gemini else "Hallo Claude! Bitte erstelle für Maestro und MiniMax H3 das Regie-Konzept und die Clips.")
    daten = [kopf, f"Liefere genau {len(fenster)} {'Clip' if len(fenster)==1 else 'Clips'} in einem einzigen JSON-Codeblock ohne weiteren Text.",
             "\n### PROJEKT" if gemini else "\n=== PROJEKT ===",
             f"{projekt.get('name','')} · {typ} · {projekt.get('format','16:9')}",
             "Briefing: "+(projekt.get("briefing") or "-")]
    if film:
        daten.append("Drehbuch:\n"+(projekt.get("szenen") or "-"))
    else:
        daten.append("Musikstil: "+str((projekt.get("suno") or {}).get("style") or projekt.get("style") or "-"))
    daten.extend(["Referenzen:\n"+(planer.figuren_text(projekt,extern=True) or "-"),
                  "Maestro:\n"+(planer._referenz_inventar(kontext) or "-"),
                  "\n### CLIPS & ZEITFENSTER" if gemini else "\n=== CLIPS ==="])
    for f in fenster:
        nr=f["index"]
        info=infos.get(nr,{})
        start,ende=(float(f.get(k) or 0) for k in ("start_seconds","end_seconds"))
        daten.append(f"CLIP {nr}: {start:.3f}–{ende:.3f} s (start_sek < {ende-start:.3f})")
        if film:
            if info.get("szene"):
                daten.append(f"Szene {info.get('szene_nr') or nr}: {info['szene']}")
            ds=info.get("dialoge") or [d["name"]+": "+d["text"] for d in (projekt.get("dialog_plan") or {}).get(str(nr),[])]
            daten.append("Dialog: "+(" / ".join(ds) or "–"))
        else:
            daten.append("Musik: "+", ".join(str(x) for x in (f.get("section_label"),f.get("energy"),info.get("suno_abschnitt")) if x))
            daten.append("Gesungen: "+(" / ".join(info.get("zeilen") or []) or "instrumental / unbekannt"))
    daten.extend(["\n### H3 RULES" if gemini else "\n=== H3 RULES ===",
                  _regeln(projekt,kontext,fenster),
                  "\n### EXAKTES ZIELFORMAT" if gemini else "\n=== ANTWORTFORMAT ===",
                  "```json",json.dumps(_beispiel(film,planer.bild_noetig(kontext),projekt),ensure_ascii=False,indent=2),"```"])
    return "\n".join(daten)+"\n"


@sprache.ki_text
def auftrag_bauen(projekt, kontext, fenster):
    return _auftrag(projekt, kontext, fenster, False)


@sprache.ki_text
def auftrag_gemini(projekt, kontext, fenster):
    return _auftrag(projekt, kontext, fenster, True)


def _ohne_kommentar(zeile: str) -> str:
    """// Kommentar am Zeilenende entfernen, aber nicht innerhalb von Strings (z. B. https://)."""
    in_str, esc = False, False
    for i, ch in enumerate(zeile):
        if esc:
            esc = False
        elif ch == "\\":
            esc = True
        elif ch == '"':
            in_str = not in_str
        elif not in_str and zeile.startswith("//", i):
            return zeile[:i].rstrip()
    return zeile


def antwort_lesen(text: str) -> dict:
    """JSON aus der eingefuegten Claude-Antwort holen (Codeblock oder erstes {...})."""
    daten = json_lesen(text)
    if not isinstance(daten.get("clips"), list):
        raise ValueError("Im JSON fehlt die Liste „clips“.")
    return daten


def json_lesen(text: str) -> dict:
    """Ein JSON-Objekt aus einer eingefuegten KI-Antwort holen (Codeblock, Kommentare, Komma am Ende werden toleriert)."""
    text = (text or "").strip()
    if not text:
        raise ValueError("Bitte zuerst die Antwort von Claude einfügen.")
    m = re.search(r"```(?:json)?\s*(\{.*\})\s*```", text, re.S)
    roh = m.group(1) if m else text[text.find("{"): text.rfind("}") + 1]
    if not roh:
        raise ValueError("In der Antwort wurde kein JSON-Block gefunden. Bitte die komplette Antwort von Claude kopieren.")
    ohne_komm = "\n".join(_ohne_kommentar(z) for z in roh.splitlines())
    for versuch in (roh, re.sub(r",\s*([}\]])", r"\1", roh), re.sub(r",\s*([}\]])", r"\1", ohne_komm),
                    roh.replace("„", '"').replace("“", '"')):
        try:
            daten = json.loads(versuch)
            break
        except json.JSONDecodeError as e:
            fehler = e
    else:
        raise ValueError(f"Die Antwort ist kein gültiges JSON (Zeile {fehler.lineno}, Spalte {fehler.colno}). "
                         "Bitte die Antwort vollständig kopieren – notfalls die KI bitten: „Bitte nur den JSON-Block erneut senden.“")
    if not isinstance(daten, dict):
        raise ValueError("Die Antwort enthält kein JSON-Objekt.")
    return daten


def uebernehmen(projekt: dict, fenster: list[dict], daten: dict) -> tuple[list[dict], list[str]]:
    """Konzept setzen und Prompts bauen. Rueckgabe (prompts, hinweise)."""
    hinweise = []
    nach_nr = {}
    for c in daten.get("clips") or []:
        try:
            nach_nr[int(c.get("nr"))] = c
        except (TypeError, ValueError):
            continue
    fehlen = [f["index"] for f in fenster if f["index"] not in nach_nr]
    if fehlen:
        raise ValueError(f"In der Antwort fehlen die Clips {', '.join(map(str, fehlen))} (erwartet: {len(fenster)} Clips). "
                         "Bitte die KI bitten: „Bitte alle Clips vollständig liefern.“")
    k = dict(daten.get("konzept") or {})
    k["shots"] = [{"nr": n, "idee": planer.eine_zeile(nach_nr[n].get("idee"))} for n in sorted(nach_nr)]
    projekt["konzept"] = _konzept.requisiten(_konzept.bereinigen(k, len(fenster)), projekt)
    projekt["_shot_infos"] = {i["nr"]: i for i in projekt.get("shot_infos") or []}
    import requisiten
    film = projekt.get("art") == "kurzfilm" or requisiten.kompakt(projekt)
    prompts = []
    for f in fenster:
        c = nach_nr[f["index"]]
        ergebnis = {"aktionen":c.get("aktionen"),"label": c.get("label"), "image_prompt": c.get("image_prompt"), "prompt_de": c.get("prompt_de"),
                    "soundscape": c.get("soundscape") if film else "", "_figuren": planer.namen(projekt),
                    "shots": [s for s in (c.get("shots") or []) if isinstance(s, dict)]}
        if planer._ist_deutsch(" ".join(str(s.get("beschreibung") or "") for s in ergebnis["shots"])):
            hinweise.append(f"Clip {f['index']}: Beschreibung ist teilweise deutsch – im Prompt-Check rot markiert.")
        if film:
            aus = planer.kurzfilm_nachbearbeiten(ergebnis, projekt, f)
        else:
            aus = planer._antwort_aufbereiten(ergebnis, f, mit_ton=False, format_=projekt.get("format", ""))
        prompts.append(aus)
    return prompts, hinweise
