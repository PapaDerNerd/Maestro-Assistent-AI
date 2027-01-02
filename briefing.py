"""Briefing-Vorschlag aus dem Songtext (seit v1.9.2) – mit Ollama, Claude oder Gemini.

Liefert einen deutschen Text fuer das Feld "Briefing: Stimmung, Story, Look, Ort", den der Nutzer
danach frei bearbeiten kann. Beim Kurzfilm wird aus Story-Idee bzw. Szenen ein Story-Briefing.
"""
from __future__ import annotations

import sprache

import re

import claude_bruecke
import planer

SCHEMA = {"type": "object", "properties": {"briefing": {"type": "string"}, "titel_idee": {"type": "string"}},
          "required": ["briefing"]}

REGELN = """Du schreibst ein BRIEFING (Deutsch) für ein KI-Musikvideo bzw. einen KI-Kurzfilm, das danach Szene für Szene
mit dem Videomodell MiniMax H3 gerendert wird. Jeder Clip (ca. 10 Sekunden) wird einzeln erzeugt.

Das Briefing hat 6–10 Sätze und deckt ab:
1. Stimmung & Aussage: worum es im Song/der Story wirklich geht (in eigenen Worten, keine Liedzeilen zitieren).
2. Story-Bogen: Anfang – Steigerung – Höhepunkt – Ende, passend zum Songaufbau (Intro, Strophen, Refrain, Bridge, Outro).
3. Ort: EIN Hauptschauplatz (höchstens zwei), konkret beschrieben. Der Ort bleibt im ganzen Video gleich, außer der
   Song verlangt ausdrücklich einen Wechsel.
4. Look: Licht, Farben, Kamera-Stil, Epoche/Ästhetik (z. B. 80er-VHS, warmes Abendlicht).
5. Figuren: was sie tun, wie sie zueinander stehen. Nur die genannten Figuren verwenden; ihr Aussehen/ihre Kleidung
   NICHT neu erfinden (das kommt aus den Referenzbildern bzw. den Steckbriefen).
6. Wiederkehrende Requisiten: höchstens 2–3, jeweils genau EIN Exemplar, mit fester Beschreibung.

Vermeide: Schrift/Text im Bild, große Menschenmengen im Vordergrund, schnelle Ortswechsel, Liedtext-Zitate.
Schreibe flüssigen Fließtext ohne Überschriften und ohne Aufzählungszeichen."""


def _daten_text(d: dict) -> str:
    film = d.get("art") == "kurzfilm"
    figuren = [f"- {f.get('label')}" + (f": {f['beschreibung']}" if f.get("beschreibung") else "")
               for f in d.get("figuren") or [] if f.get("label")]
    orte = [f"- {f.get('label')}" + (f": {f['steckbrief']}" if f.get("steckbrief") else "") for f in d.get("orte") or [] if f.get("label")]
    teile = [f"PROJEKTART: {'Kurzfilm' if film else 'Musikvideo'}", f"FORMAT: {d.get('format') or '16:9'}"]
    if d.get("name"):
        teile.append(f"TITEL: {d['name']}")
    if d.get("style"):
        teile.append(f"MUSIKSTIL (Suno): {d['style']}")
    import baukasten
    if vorgabe := baukasten.anweisung(d):
        teile.append(vorgabe)
    import licht
    ort = {**d, "bilder": [{"rolle": "scene", **o} for o in d.get("orte") or [] if isinstance(o, dict)]}
    if licht.meiden(ort):   # Test V
        teile.append("LICHT: Nur Lichtquellen nennen, die zu Ort und Zeit gehören (Sonne, Feuer, Fackeln, Lampen). Elektronische Musik oder "
                     "Rave bedeutet NICHT Neon, Laser, Scheinwerfer oder Discolicht. Solche Lichter gar nicht erwähnen, auch nicht als abwesend.")
    elif namen := licht.ausgeschlossen(ort):
        teile.append(f"LICHT: Der Nutzer schließt aus: {namen}. Gar nicht erwähnen, auch nicht als abwesend.")
    import stil
    if stil.briefing_text(d):   # v1.33.0
        teile.append(stil.briefing_text(d))
    if stil.solo(d):   # 2.5.0
        teile.append(stil.SOLO_REGEL_DE)
    if d.get("videoart") == "buehne" and not film:
        teile.append("VIDEOART: BÜHNENAUFTRITT. Die Figur performt den ganzen Song live auf der Bühne vor Gästen. Keine Geschichte aus dem Songtext, "
                     "kein anderer Ort, keine Getränke in der Hand. Der Text gibt nur die Stimmung vor. Beschreibe Bühne, Licht, Ausstrahlung und Publikum.")
    if figuren:
        teile.append("FIGUREN (Referenzbilder vorhanden):\n" + "\n".join(figuren))
    if orte:
        teile.append("SCHAUPLATZ (Bild vorhanden, NUR diesen Ort verwenden, keinen anderen erfinden):\n" + "\n".join(orte))
    if d.get("briefing"):
        teile.append("BISHERIGE IDEEN DES NUTZERS (aufgreifen und verbessern):\n" + d["briefing"])
    if film:
        teile.append("STORY-IDEE / SZENEN:\n" + (d.get("szenen") or "(keine)"))
    else:
        teile.append("SONGTEXT:\n" + (d.get("liedtext") or "(kein Text – nur aus Titel und Stil ableiten)"))
    return "\n\n".join(teile)


def pruefen(d: dict) -> None:
    film = d.get("art") == "kurzfilm"
    if film and not (d.get("szenen") or d.get("briefing") or "").strip():
        raise ValueError("Für einen Vorschlag bitte zuerst eine Story-Idee oder Szenen eintragen.")
    if not film and len((d.get("liedtext") or "").strip()) < 20 and not d.get("style"):
        raise ValueError("Für einen Vorschlag bitte zuerst den Liedtext (oder wenigstens den Suno-Style) eintragen.")


def mit_ollama(ollama, d: dict) -> dict:
    pruefen(d)
    drehbuch_da = d.get("art") == "kurzfilm" and (d.get("szenen") or "").strip()
    treue = ("\n\nDas Drehbuch steht fest. Übernimm Handlung und Ort genau. Erfinde keine Orte, Möbel, Requisiten oder Ereignisse dazu."
             if drehbuch_da else "")
    antwort = ollama.json_chat(REGELN + treue + '\n\nAntworte als JSON: {"briefing": "...", "titel_idee": "..."}',
                               _daten_text(d), SCHEMA, temperatur=0.3 if drehbuch_da else 0.8, max_ausgabe=1200)
    return {"briefing": ohne_erfundene_orte(aufraeumen(antwort.get("briefing", "")), d), "titel_idee": planer.eine_zeile(antwort.get("titel_idee"))}


@sprache.ki_text
def auftrag(d: dict, ziel: str) -> dict:
    pruefen(d)
    info = claude_bruecke.ZIELE.get(ziel, claude_bruecke.ZIELE["claude"])
    text = (f"Hallo {info['name']}! Bitte schreibe mir ein Briefing für ein Video-Projekt. "
            "Antworte NUR mit dem JSON-Block am Ende.\n\n=== AUFGABE ===\n" + REGELN
            + "\n\n=== PROJEKT ===\n" + _daten_text(d)
            + '\n\n=== ANTWORTFORMAT (nur JSON) ===\n```json\n{\n  "briefing": "Fließtext, 6–10 Sätze, Deutsch",\n'
              '  "titel_idee": "optional: kurzer Projekttitel"\n}\n```')
    return {"auftrag": text, **info}


def antwort_lesen(text: str) -> dict:
    """JSON-Block bevorzugt; sonst den Text selbst nehmen (falls die KI das Format ignoriert)."""
    try:
        daten = claude_bruecke.json_lesen(text)
        briefing = daten.get("briefing") or ""
        titel = daten.get("titel_idee") or ""
    except ValueError:
        if "{" in text:
            raise
        briefing, titel = text, ""
    briefing = aufraeumen(briefing)
    if len(briefing) < 40:
        raise ValueError("Die Antwort enthält kein brauchbares Briefing – bitte den kompletten Text bzw. JSON-Block einfügen.")
    return {"briefing": briefing, "titel_idee": planer.eine_zeile(titel)}


def ohne_erfundene_orte(text: str, d: dict) -> str:
    """Sätze mit einer Bar, Theke o. Ä. streichen, die weder im Drehbuch noch in den Ortsangaben stehen."""
    if not d.get("orte") or d.get("art") != "kurzfilm":
        return text
    import dialogplan
    quelle = " ".join([d.get("szenen") or "", *(str(o.get(k) or "") for o in d["orte"] for k in ("label", "steckbrief"))])
    fremd = []
    for de, en, alias, _ in dialogplan.ELEMENTE:
        woerter = "|".join(re.escape(w) for w in (de, en, *alias.split("|")) if w)
        if not re.search(rf"(?<!\w)(?:{woerter})", quelle, re.I):
            fremd.append(rf"(?<!\w){re.escape(de)}(?:theke|-\w+)?(?!\w)")
    muster = re.compile("|".join(fremd)) if fremd else None
    saetze = re.split(r"(?<=[.!?])\s+", text)
    rest = [s for s in saetze if not (muster and muster.search(s))]
    return " ".join(rest) if rest else text


def aufraeumen(text: str) -> str:
    text = re.sub(r"```(?:json)?|```", "", str(text or "")).strip()
    text = re.sub(r"^\s*(?:[-*•]|\d+\.)\s+", "", text, flags=re.M)        # Aufzaehlungszeichen entfernen
    text = re.sub(r"^\s*#+\s*", "", text, flags=re.M)                     # Ueberschriften
    return re.sub(r"\n{3,}", "\n\n", text).strip()
