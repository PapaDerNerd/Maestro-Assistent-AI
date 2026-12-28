"""Einzelnen Clip nachdrehen (Maestro: inspect_take -> record_take_review -> polish_take -> rejoin).

Ablauf laut Maestro-Doku (docs/Agent-Filmmaking.md):
1. inspect_take: Maestro prueft die fertige Datei und liefert einen Kontaktbogen (5 Standbilder).
2. record_take_review: konkrete Beobachtung speichern (needs_work).
3. create_polish_budget: einmal pro Projekt eine feste Obergrenze fuer Nachdrehs.
4. polish_take: genau EIN Nachdreh mit (optional) geaendertem Prompt -> eigener Job.
5. Nach Freigabe: rejoin = Video mit dem neuen Clip neu zusammenschneiden.
"""
from __future__ import annotations

import sprache

import json
import re

import planer
from mcp_client import MaestroFehler

PIPELINE_HOLEN = "api.get_director_pipelines_by_pid"
PIPELINE_REJOIN = "api.post_director_pipelines_by_pid_rejoin"

KATEGORIEN = {
    "composition": "Bildaufbau / Format (z. B. gedreht, abgeschnitten)",
    "subject_identity": "Figur sieht falsch aus",
    "action": "Handlung stimmt nicht",
    "motion": "Bewegung unnatürlich",
    "prompt_adherence": "Setzt den Prompt nicht um",
    "visual_quality": "Bildqualität (Artefakte, Matsch)",
    "lighting": "Licht / Farben",
    "continuity": "Passt nicht zum Clip davor/danach",
    "audio": "Ton",
    "other": "Sonstiges",
}


def pipeline_zustand(mcp, pid: str) -> dict:
    antwort = mcp.aufruf("execute_operation", {"operation_id": PIPELINE_HOLEN, "path_params": {"pid": pid}}, timeout=60)
    zustand = antwort.get("result", antwort) if isinstance(antwort, dict) else {}
    if not isinstance(zustand, dict) or "clips" not in zustand:
        raise MaestroFehler("Maestro hat den Projektstand nicht geliefert.")
    return zustand


def clip_info(zustand: dict, index: int) -> dict:
    clips = zustand.get("clips") or []
    if not 0 <= index < len(clips):
        raise MaestroFehler(f"Clip {index + 1} gibt es in diesem Projekt nicht.")
    clip = clips[index]
    datei = clip.get("video_filename") or clip.get("video_file") or clip.get("video_path") or ""
    datei = re.split(r"[\\/]", str(datei))[-1]
    if not datei:
        raise MaestroFehler(f"Clip {index + 1} hat noch kein fertiges Video.")
    return {"datei": datei, "prompt": clip.get("video_prompt") or "", "veraltet": bool(clip.get("video_stale"))}


def maestro_fassung(prompt: str) -> bool:
    """Maestros intern umgebaute H3-Fassung (subject_definitions / <Subject N>) statt unseres Prompts mit Namen."""
    return bool(re.search(r"subject_definitions|<Subject \d+>|\bSubject \d+ is\b", prompt or ""))


MAX_PRO_CLIP, MAX_GESAMT = 3, 12   # Nachdreh-Budget je Freigabe. Weitere gibt nur der Nutzer frei (budget_freigeben)


def vorlage(projekt: dict, index: int) -> dict:
    """Vorbereiteter Nachdreh (v1.23.1): {"prompt": …, "problem": …} oder {}."""
    v = (projekt.get("nachdreh_vorlagen") or {}).get(str(index)) or (projekt.get("buehne_neu") or {}).get(str(index)) or {}
    return v if isinstance(v, dict) and (v.get("prompt") or "").strip() else {}


def letzte_fassung(projekt: dict, index: int) -> dict | None:
    """Letzter fertiger Nachdreh dieses Clips (auch wenn noch nicht uebernommen)."""
    for v in reversed(projekt.get("nachdreh_verlauf") or []):
        if v.get("clip_index") == index and v.get("art") != "startbild" and v.get("status") in ("fertig", "uebernommen") and v.get("dateien"):
            return v
    return None


def uebernommene_fassung(projekt: dict, index: int) -> dict | None:
    """Der Nachdreh, der wirklich im Video steckt."""
    return next((v for v in reversed(projekt.get("nachdreh_verlauf") or [])
                 if v.get("clip_index") == index and v.get("status") == "uebernommen" and v.get("dateien")), None)


def budget_stand(projekt: dict, index: int) -> dict:
    ab = int(projekt.get("budget_ab") or 0)   # Nachdrehs vor der letzten Freigabe zaehlen nicht mehr
    verlauf = [v for v in (projekt.get("nachdreh_verlauf") or [])[ab:] if v.get("job_id") and v.get("art") != "startbild"]
    clip = sum(1 for v in verlauf if v.get("clip_index") == index)
    return {"clip_benutzt": clip, "clip_max": MAX_PRO_CLIP, "gesamt_benutzt": len(verlauf), "gesamt_max": MAX_GESAMT,
            "frei": max(0, MAX_GESAMT - len(verlauf))}


def budget_freigeben(projekt: dict) -> None:
    """Der Nutzer erlaubt ausdruecklich weitere Nachdrehs. Maestro bekommt dafuer beim naechsten Nachdreh ein neues Budget."""
    projekt["budget_ab"] = len(projekt.get("nachdreh_verlauf") or [])
    projekt.pop("polish_budget_id", None)


def pruefen(mcp, pid: str, index: int, eigener_prompt: str = "", datei: str = "", vorrang: bool = False,
            figuren=()) -> dict:
    """Schritt 1: Maestro schaut sich den Clip an (nur CPU, rendert nichts).
    Angezeigt und beim Nachdreh mitgeschickt wird unser eigener Prompt mit Figurennamen,
    wenn Maestro nur seine umgebaute Fassung gespeichert hat. Sonst scheitert der Nachdreh
    bei mehreren Figuren an "Reference identity 'character' matches multiple visible subjects"."""
    zustand = pipeline_zustand(mcp, pid)
    if str(zustand.get("status", "")).lower() in ("running", "queued"):
        raise MaestroFehler("Maestro rendert noch an diesem Projekt. Nachdrehen geht erst, wenn es fertig ist.")
    info = clip_info(zustand, index)
    if datei:   # neueste Fassung (Nachdreh) statt Maestros Original pruefen
        info["datei"] = datei
    paket = mcp.aufruf("inspect_take", {"body": {"asset": {"filename": info["datei"]}}}, timeout=600)
    if not isinstance(paket, dict) or not paket.get("review_id"):
        raise MaestroFehler("Maestro konnte den Clip nicht pruefen: " + str(paket)[:300])
    bild = None
    for b in paket.get("_bilder") or []:
        if b.get("data"):
            bild = f"data:{b.get('mime') or 'image/jpeg'};base64,{b['data']}"
            break
    technik = {k: paket.get(k) for k in ("duration", "width", "height", "fps", "has_audio", "warnings") if k in paket}
    anzeige = eigener_prompt.strip() if eigener_prompt and (vorrang or maestro_fassung(info["prompt"]) or not info["prompt"]) \
        else info["prompt"]
    import haende   # v2.4.0: dritte Hand und deutsche Einzelwörter gleich im Vorschlag beheben
    import prompt_sprache
    anzeige, korrektur = haende.reparieren(prompt_sprache.getraenk(anzeige, figuren), figuren)
    return {"clip_index": index, "datei": info["datei"], "prompt": anzeige, "maestro_prompt": info["prompt"],
            "korrektur": korrektur,
            "review_id": paket["review_id"],
            "kontaktbogen": bild, "technik": technik}


UEBERARBEITEN_SCHEMA = {
    "type": "object",
    "properties": {"video_prompt": {"type": "string"}, "prompt_de": {"type": "string"}},
    "required": ["video_prompt", "prompt_de"],
}


def figuren_info(projekt: dict, index=None) -> str:
    """Was ueber die Figuren bekannt ist: Darsteller-Beschreibungen und Regie-Konzept (Aussehen, Kleidung)."""
    import requisiten
    zeilen = []
    import drehbuch
    if index is not None:
        for d in (projekt.get("dialog_plan") or {}).get(str(index+1),[]):
            if d.get("emotion") not in (None,"neutral"):
                zeilen.append("Fixed performance cue (never spoken): "+drehbuch.zeilentext(d))
    mit_mikro = planer.mikro_relevant(projekt)
    konzept_figuren = {(f.get("name") or "").lower(): f.get("beschreibung") or ""
                       for f in ((projekt.get("konzept") or {}).get("figuren") or []) if isinstance(f, dict)}
    for b in projekt.get("bilder") or []:
        if b.get("rolle", "character") != "character":
            continue
        teile = [t for t in (b.get("beschreibung"), konzept_figuren.get(b["label"].lower())) if t]
        import steckbrief as sb
        b = b if mit_mikro else dict(b,mikro="")
        if sb.voll(b):   # festes Aussehen (+ Mikro-Regel) hat Vorrang vor allem anderen
            teile = [f"FIXED LOOK (inserted automatically; never change it): {sb.voll(b)}"] + teile
        zeilen.append(f"- {b['label']} (possessive pronoun: {requisiten.pronomen(projekt,b['label'])}): " + (" / ".join(teile) if teile else "(no written description; the look comes from the reference image)"))
    return "\n".join(zeilen)


ERFINDEN_VERBOTEN = (
    "\nSTRICT RULES FOR CHARACTERS:\n"
    "- Use every character name exactly as written in CHARACTERS (never shorten or change it).\n"
    "- Never invent clothing, colours, hair, accessories or body details. Use only what CHARACTERS, the CURRENT PROMPT "
    "or the user's problem text actually say. If the user says one character should wear the same outfit as another, "
    "copy that other character's outfit description word for word from CHARACTERS or the CURRENT PROMPT; if no outfit "
    "is written anywhere, write 'wearing exactly the same outfit as <Name>' instead of guessing details.\n"
    "- A changed outfit or look must be stated identically in EVERY [Shot N] where the character is visible, because "
    "otherwise the reference image wins.\n"
    "- Barriers (chains, ropes, railings, tables): if a character must not cross one, state where it is relative to the "
    "character and the camera (e.g. 'stays directly behind the chain; the chain stays between her and the camera') "
    "and that she never steps over, under or through it.\n")


def _system_text(regeln=planer.H3_REGELN) -> str:
    return ("You revise one MiniMax H3 video prompt for Maestro so that a reported problem disappears.\n"
            + regeln + "\n" + ERFINDEN_VERBOTEN
            + "\nKeep the [Shot N] markers, their time stamps, the characters' names and everything that was fine. "
              "Change only what is needed to fix the problem; make the fix explicit and visual. "
              "Answer JSON: video_prompt (English, the complete revised prompt) and prompt_de "
              "(one or two German sentences: what you changed).")


def _durchgehend(text):
    return any(m[0].startswith("At ") for m in planer.taktmarken(text))


def _takte_pruefen(alt, neu):
    if not _durchgehend(alt):
        return
    def struktur(text):
        return [(m[0], re.findall(r"<d>.*?</d>", teil, re.S))
                for m,teil in zip(planer.taktmarken(text), planer.takttexte(text))]
    if struktur(alt) != struktur(neu):
        raise ValueError("Keep the original dialogue beats and timestamps." if sprache.englisch()
                         else "Beim Nachdreh müssen Dialogtakte, Zeitmarken und Dialogtexte erhalten bleiben.")


def _nutzer_text(prompt: str, problem: str, format_: str, figuren: str) -> str:
    takt = ("Keep each At MM:SS.mmm, without a cut, marker exactly as written. "
            "Preserve the dialogue and final state in each beat. Do not add cuts or shot markers.\n"
            if _durchgehend(prompt) else "")
    return (takt + "Preserve speaker IDs, delivery cues, gestures, voice references and tagged dialogue verbatim.\n"
            f"FORMAT: {format_ or 'unknown'}\nCHARACTERS:\n{figuren or '(none given)'}\n"
            f"PROBLEM (from the user, German): {problem}\n\nCURRENT PROMPT:\n{prompt}")


def nachbearbeiten(neu: str, alt: str, format_: str, namen: list[str] | None) -> str:
    """Gemeinsame Pruefung nach jeder KI-Ueberarbeitung (Ollama, Claude, Gemini)."""
    import pruefung
    neu = planer.eine_zeile(neu) or alt
    neu, _ = pruefung.namen_reparieren(neu, namen)  # z. B. 'MrMc' -> 'MrMcRap'
    neu = planer.prompt_zeiten_saeubern(neu)
    _takte_pruefen(alt, neu)
    import drehbuch
    def repliken(text):
        zeilen = []
        for m in drehbuch.REPLIK.finditer(text):
            davor = text[:m.start()].rstrip()
            figur = next((n for n in sorted(namen or [], key=len, reverse=True)
                          if davor == n or davor.endswith(" " + n)),
                         davor.rsplit(None, 1)[-1] if davor else "")
            zeilen.append((figur,m[0]))
        return zeilen
    if (_durchgehend(alt) or re.search(r"\(S\d+\)\s+" + drehbuch.EMOTIONSREDE, alt, re.I)) and repliken(alt) != repliken(neu):
        raise ValueError("Retake changed delivery or dialogue." if sprache.englisch()
                         else "Nachdreh hat Emotion oder Dialog geändert. Bitte erneut prüfen.")
    satz = planer.FORMAT_SATZ.get(format_ or "")
    if satz and satz not in neu and not _durchgehend(alt):
        neu += " " + satz
    return neu


@sprache.ki_text
def ki_auftrag(prompt: str, problem: str, format_: str, figuren: str, ziel: str) -> str:
    """Auftrag zum Kopieren in Claude oder Gemini (kostenlos im Browser) – gleiche Regeln wie fuer Ollama."""
    import claude_bruecke
    name = claude_bruecke.ZIELE.get(ziel, claude_bruecke.ZIELE["claude"])["name"]
    auftrag = (f"Hallo {name}! Bitte überarbeite einen einzelnen Video-Prompt für das Modell MiniMax H3 (in Maestro). "
            "Der Clip soll neu gedreht werden, weil etwas nicht stimmt – Beschreibung unten unter PROBLEM. "
            "Antworte bitte NUR mit dem JSON-Block am Ende, ohne weiteren Text.\n\n"
            "=== TASK ===\n" + _system_text(claude_bruecke.H3_KURZ + "\n" + claude_bruecke.bildaufbau(format_)) + "\n\n" + claude_bruecke.REQUISITEN_REGELN + "\n\n"
            "=== INPUT ===\n" + _nutzer_text(prompt, problem, format_, figuren) + "\n\n"
            "=== ANSWER FORMAT (JSON only) ===\n"
            "```json\n{\n  \"video_prompt\": \"[Shot 1] ... Final state: ... [Shot 2] At 00:05.000, ... Final state: ...\",\n"
            "  \"prompt_de\": \"Kurz auf Deutsch, was geändert wurde.\"\n}\n```\n"
            "The video_prompt must be ONE line of English text (no line breaks inside the string). "
            "Do not use any other time expressions than the [Shot N] At MM:SS.mmm markers.")
    if _durchgehend(prompt):
        beispiel = " ".join(m[0]+" ... Final state: ..." for m in planer.taktmarken(prompt))
        auftrag = auftrag.replace("[Shot 1] ... Final state: ... [Shot 2] At 00:05.000, ... Final state: ...", beispiel)
        auftrag = auftrag.replace("the [Shot N] At MM:SS.mmm markers", "the original shot and continuous beat markers")
    return auftrag


def ki_antwort_lesen(text: str, alt: str, format_: str, namen: list[str] | None) -> dict:
    import claude_bruecke
    daten = claude_bruecke.json_lesen(text)
    neu = daten.get("video_prompt") or daten.get("prompt") or ""
    if not isinstance(neu, str) or "[Shot" not in neu:
        raise ValueError("In der Antwort fehlt „video_prompt“ mit [Shot 1] … – bitte die KI um den kompletten JSON-Block bitten.")
    return {"prompt": nachbearbeiten(neu, alt, format_, namen), "aenderung": planer.eine_zeile(daten.get("prompt_de"))}


def prompt_ueberarbeiten(ollama, prompt: str, problem: str, format_: str, figuren: str = "",
                         namen: list[str] | None = None) -> dict:
    antwort = ollama.json_chat(_system_text(), _nutzer_text(prompt, problem, format_, figuren),
                               UEBERARBEITEN_SCHEMA, temperatur=0.4, max_ausgabe=1500)
    return {"prompt": nachbearbeiten(antwort.get("video_prompt") or "", prompt, format_, namen),
            "aenderung": planer.eine_zeile(antwort.get("prompt_de"))}


def starten(mcp, projekt: dict, pruefung: dict, kategorie: str, problem: str, prompt: str) -> dict:
    """Schritte 2-4: Bewertung speichern, Budget sichern, genau einen Nachdreh starten."""
    if kategorie not in KATEGORIEN:
        kategorie = "other"
    problem = " ".join((problem or "").split())
    if len(problem) < 12:
        raise MaestroFehler("Bitte beschreibe kurz, was am Clip nicht stimmt (mindestens 12 Zeichen).")
    import prompt_sprache
    if prompt_sprache.deutsch((prompt or "").strip() or pruefung.get("prompt", ""), planer.namen(projekt)):
        raise MaestroFehler(prompt_sprache.FEHLER)
    import haende
    if voll := haende.warnung((prompt or "").strip() or pruefung.get("prompt", ""), planer.namen(projekt)):
        raise MaestroFehler(voll["text"].split(" 🔧")[0])
    alt = pruefung.get("prompt") or ""
    _takte_pruefen(alt, (prompt or "").strip() or alt)
    nr = pruefung["clip_index"] + 1
    mcp.aufruf("record_take_review", {
        "body": {"review_id": pruefung["review_id"], "review": {
            "verdict": "needs_work",
            "summary": f"Clip {nr} soll neu gedreht werden: {problem}"[:400],
            "observations": [{"category": kategorie, "severity": "high", "text": problem[:600]}],
        }},
        "request_id": planer.neue_request_id(f"review-{nr}"),
    })
    if not projekt.get("polish_budget_id"):
        budget = mcp.aufruf("create_polish_budget", {
            "max_renders": 12, "max_retakes_per_clip": 3,
            "request_id": planer.neue_request_id("budget")})
        projekt["polish_budget_id"] = budget.get("budget_id")
        if not projekt["polish_budget_id"]:
            raise MaestroFehler("Maestro hat kein Nachdreh-Budget angelegt: " + json.dumps(budget)[:300])
    request_id = planer.neue_request_id(f"polish-{nr}")
    koerper = {"budget_id": projekt["polish_budget_id"], "review_id": pruefung["review_id"],
               "pipeline_id": projekt["job_id"], "clip_index": pruefung["clip_index"]}
    gespeichert = (pruefung.get("maestro_prompt", pruefung.get("prompt")) or "").strip()
    prompt = (prompt or "").strip() or (pruefung.get("prompt") or "").strip()
    if prompt and prompt != gespeichert:
        koerper["prompt"] = prompt
    antwort = mcp.aufruf("polish_take", {"body": koerper, "request_id": request_id}, timeout=300)
    job = (antwort or {}).get("job_id") or ((antwort or {}).get("result") or {}).get("job_id")
    if not job:
        raise MaestroFehler("Maestro hat den Nachdreh nicht gestartet: " + json.dumps(antwort, ensure_ascii=False)[:500])
    return {"job_id": job, "request_id": request_id, "clip_index": pruefung["clip_index"]}


def status(mcp, job_id: str) -> dict:
    d = mcp.aufruf("get_job", {"job_id": job_id}, timeout=60)
    d = d if isinstance(d, dict) else {}
    dateien = [re.split(r"[\\/]", str(f))[-1] for f in (d.get("output_files") or [])]
    ergebnis = d.get("result") if isinstance(d.get("result"), dict) else {}
    if not dateien and ergebnis.get("filename"):
        dateien = [re.split(r"[\\/]", str(ergebnis["filename"]))[-1]]
    return {"status": str(d.get("status") or "unbekannt").lower(), "meldung": d.get("message") or "",
            "fehler": fehler_erklaeren(d.get("error")), "dateien": dateien, "fortschritt": d.get("progress")}


def speicher_voll(fehler) -> bool:
    return bool(re.search(r"insufficient VRAM|out of VRAM|out of system RAM|out[- ]of[- ]memory|Arbeitsspeicher war voll",
                          str(fehler or ""), re.I))


def fehler_erklaeren(fehler) -> str | None:
    if fehler and "binary transfers" in str(fehler):
        return ("Maestro 4.1.1 lässt das Neu-Zusammenschneiden über die Agent-Schnittstelle nicht zu (Maestro-Fehler). "
                "Der neue Clip liegt aber fertig im Ausgabeordner. Zusammenschneiden bitte in Maestro im Director-Projekt "
                "(„Rejoin“) – oder den Clip im Schnittprogramm austauschen.")
    if not fehler:
        return None
    text = str(fehler)
    try:
        text = json.loads(text).get("error", text)
    except (ValueError, AttributeError):
        pass
    if "Director Seamless" in text:
        return ("Dieses Projekt wurde mit der Einstellung 'Seamless' angelegt (Maestro-Standard). Das Modell "
                "H3 Fused kann das nicht, Maestro schaltet es beim ersten Render still ab, lehnt aber das "
                "Nachdrehen ab. Bei diesem Projekt geht Nachdrehen deshalb leider nicht. Neue Projekte ab "
                "Version 0.9.1 werden ohne Seamless angelegt, dort klappt es.  (Maestro: " + text[:200] + ")")
    if speicher_voll(text):
        return ("Grafik- oder Arbeitsspeicher war voll. Meist läuft nebenbei ein Spiel oder ein anderes großes Programm. "
                "Bitte schließen und den Clip noch einmal neu drehen.")
    if "active or uncertain work" in text:
        return "Maestro ist gerade beschaeftigt (anderer Render laeuft). Bitte warten, bis Maestro frei ist."
    return text[:600]


def uebernehmen(mcp, pid: str) -> dict:
    """Schritt 5: Video mit den aktuellen Clips neu zusammenschneiden."""
    try:
        antwort = mcp.aufruf("execute_operation", {"operation_id": PIPELINE_REJOIN, "path_params": {"pid": pid},
                                                   "request_id": planer.neue_request_id("rejoin")}, timeout=1800)
    except MaestroFehler as e:
        raise MaestroFehler(fehler_erklaeren(str(e)) or str(e)) from e
    ergebnis = antwort.get("result", antwort) if isinstance(antwort, dict) else {}
    if isinstance(ergebnis, dict) and ergebnis.get("error"):
        raise MaestroFehler("Neu zusammenschneiden fehlgeschlagen: " + str(ergebnis["error"])[:300])
    return ergebnis if isinstance(ergebnis, dict) else {"antwort": ergebnis}
