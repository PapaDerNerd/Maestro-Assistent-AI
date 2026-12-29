"""Werkstatt (seit 1.0.0): Maestros eingebaute Zusatzfunktionen ueber Agent Access.

- faehigkeiten(): welche Maestro-Funktionen sind installiert (get_creation_defaults)
- Stimme erzeugen: Workflow audio.speech, bevorzugt Qwen3 TTS Voice Design
  (Stimme per Beschreibung, Sprache Deutsch) -> landet im Ordner "Stimmen"
- Bild bearbeiten: Workflow image.edit (z. B. FLUX 2 Klein) -> neues Referenzbild
- Titelkarten (title.card) laufen ueber den Director-Plan (planer/app), nicht hier.

Ablauf wie immer: get_creation_context -> prepare_authored_generation -> Tabelle zeigen ->
erst nach OK submit_authored_generation -> get_job -> Datei in den Medienordner kopieren.
"""
from __future__ import annotations

import bildgruppen
import lernzeit
import sprache
from ollama_client import OllamaFehler
from urllib.error import HTTPError

import re
import shutil
import threading
import time
from pathlib import Path

import prompt_sprache
import planer
import schutz
from mcp_client import MaestroFehler

FUNKTIONEN = [
    {"id": "director.story", "name": "Kurzfilme / Musikvideos (H3)", "nutzen": "Grundfunktion des Assistenten"},
    {"id": "audio.speech", "name": "Stimmen erzeugen (Sprachmodelle)", "nutzen": "Stimmproben per Beschreibung erzeugen",
     "empfohlen": "qwen3_tts_voicedesign"},
    {"id": "image.edit", "name": "Bilder bearbeiten", "nutzen": "Referenzbilder ändern (Outfit, Hintergrund, Ganzkörper)"},
    {"id": "image.generate", "name": "Bilder erzeugen", "nutzen": "neue Figuren/Orte als Referenz erzeugen"},
    {"id": "title.card", "name": "Titelkarten (Vor-/Abspann)", "nutzen": "exakter Text, auf dem Prozessor gerendert"},
]

STIMM_MODELL = "qwen3_tts_voicedesign"
DOWNLOAD_HINWEIS = ("Dein Maestro lässt Modell-Downloads über die Agent-Schnittstelle noch nicht zu – das geht erst ab "
                    "Maestro 4.3.0 (Issue #240). Bitte Maestro in Pinokio aktualisieren oder direkt in Maestro laden: "
                    "Zahnrad (Einstellungen) → „Enabled Models“ aufklappen → Modell suchen → Download-Symbol ⬇ klicken.")
SPERRE = threading.Lock()
ZUSTAND: dict = {}


def bildmodell(cfg: dict, workflow: str) -> str:
    """Vom Nutzer gewähltes Maestro-Bildmodell, leer = Maestro entscheidet (2.4.1 Test L, Wunsch von Digioso)."""
    wert = str(cfg.get("maestro_bild_bearbeiten" if workflow == "image.edit" else "maestro_bild_erzeugen") or "").strip()
    return wert if re.fullmatch(r"[A-Za-z0-9_.\-]{1,200}", wert) else ""


def modell_fehler(modell: str, e) -> MaestroFehler:
    return MaestroFehler(f"Maestro konnte das gewählte Bildmodell „{modell}“ nicht verwenden: {str(e)[:300]} "
                         "Wähle in der Werkstatt unter „Bildmodelle“ ein anderes oder „Maestro-Standard“.")


def faehigkeiten(mcp) -> dict:
    d = mcp.aufruf("get_creation_defaults", timeout=60) or {}
    modelle = d.get("models") or []
    import benchmark
    import hardware
    try:
        hw = benchmark.hardware()
    except (OSError, ValueError, RuntimeError, IndexError):
        hw = {}
    zeilen = []
    for f in FUNKTIONEN:
        if f["id"] == "title.card":
            zeilen.append({**f, "installiert": ["eingebaut"], "ladbar": []})
            continue
        ziel = "video.references" if f["id"] == "director.story" else f["id"]
        passend = [m for m in modelle if ziel in (m.get("workflows") or [])]
        zeile = dict(f)
        if ziel in ("image.edit", "image.generate"):
            tipp = hardware.bildempfehlung(hw, ziel, passend)
            zeile.update(bildtipp=tipp, empfohlen=tipp.get("empfohlen"), alternative=tipp.get("alternative"))
        zeilen.append({
            **zeile,
            "installiert": [{"id": m["model_type"], "name": m.get("name") or m["model_type"]} for m in passend if m.get("is_downloaded")],
            "ladbar": [{"id": m["model_type"], "name": m.get("name") or m["model_type"]} for m in passend if not m.get("is_downloaded")],
        })
    return {"funktionen": zeilen}


def herunterladen(mcp, model_type: str) -> dict:
    if not re.fullmatch(r"[A-Za-z0-9_.\-]{1,120}", model_type or ""):
        raise MaestroFehler("Ungültiger Modellname.")
    op = schutz._op_id(mcp, "api.post_models_by_model_type_download")
    try:
        return mcp.aufruf("execute_operation", {"operation_id": op, "path_params": {"model_type": model_type},
                                                 "request_id": planer.neue_request_id("download")}, timeout=60)
    except MaestroFehler as e:
        if "binary transfers" in str(e) or "access_denied" in str(e):
            raise MaestroFehler(DOWNLOAD_HINWEIS) from e
        raise


def download_status(mcp) -> dict:
    op = schutz._op_id(mcp, "api.get_models_downloads_status")
    d = mcp.aufruf("execute_operation", {"operation_id": op}, timeout=30)
    d = d.get("result", d) if isinstance(d, dict) else {}
    return d.get("downloads") or {}


def _vorbereiten(mcp, art: str, body: dict, prompt: str, ziel: Path, info: list) -> dict:
    try:
        kontext = mcp.aufruf("get_creation_context", {"body": body}, timeout=120)
    except MaestroFehler as e:
        if body.get("workflow", "").startswith("image.") and body.get("model_type"):
            raise modell_fehler(body["model_type"], e) from e
        raise
    if not isinstance(kontext, dict) or "context_id" not in kontext:
        raise MaestroFehler("Unerwartete Antwort von Maestro: " + str(kontext)[:400])
    vorbereitet = mcp.aufruf("prepare_authored_generation", {
        "context_id": kontext["context_id"], "plan": {"context_id": kontext["context_id"], "prompt": prompt},
        "request_id": planer.neue_request_id("werkstatt-prepare")}, timeout=120)
    tabelle = [["Funktion", art], ["Modell", kontext.get("model_type") or ""]] + info + planer.einstellungen_tabelle(vorbereitet)
    ZUSTAND.clear()
    ZUSTAND.update(art=art, workflow=body["workflow"], status="wartet_auf_ok", prepared_id=vorbereitet.get("prepared_id"),
                   tabelle=tabelle, ziel=str(ziel), start=0.0, job_id=None, fehler="", datei="")
    if body.get("workflow","").startswith("image."):
        ZUSTAND["_zeitprofil"]=lernzeit.bildprofil(body["workflow"],kontext,vorbereitet,body)
    elif body.get("workflow") == "audio.speech":
        ZUSTAND["_zeitprofil"] = dict(lernzeit.basis("audio.speech"), modell=body["model_type"],
                                      sprache=body["params"]["model_mode"], laenge=len(prompt)//50)
    if not ZUSTAND["prepared_id"]:
        raise MaestroFehler("Maestro hat keine prepared_id geliefert.")
    return oeffentlich()


def stimme_pruefen(mcp, ollama, cfg: dict, name: str, beschreibung: str, text: str, sprache: str = "german",
                   modell: str = "") -> dict:
    name = planer.sicherer_name(name or "Stimme")
    if not beschreibung.strip() or not text.strip():
        raise MaestroFehler("Bitte Stimmbeschreibung und Probesatz eingeben.")
    anweisung = _englisch(ollama, beschreibung,
                          "Rewrite as a short English voice-design instruction for a TTS model "
                          "(gender, age, pitch, timbre, accent, tempo, mood). One or two sentences.", "Stimme")
    check = {"video_prompt": anweisung}
    _check(ollama, check, "Stimme")
    anweisung = check["video_prompt"]
    ziel = Path(cfg["medien_ordner"]) / "Stimmen" / f"{name}.wav"
    body = {"workflow": "audio.speech", "brief": f"Voice sample for {name}",
            "model_type": modell or STIMM_MODELL,
            "params": {"alt_prompt": anweisung, "model_mode": sprache or "auto"}}
    return _vorbereiten(mcp, "Stimme erzeugen", body, text.strip(), ziel,
                        [["Stimmbeschreibung (an Maestro)", anweisung], ["Deutsch", check["prompt_de"] or prompt_sprache.KEIN_DE], ["Probesatz", text.strip()],
                         ["Sprache", sprache], ["Speichern als", str(ziel)]])


def bildgroesse(pfad: Path) -> tuple[int, int] | None:
    """Breite/Hoehe aus PNG-, JPEG- oder WEBP-Kopf lesen (ohne Zusatzpakete)."""
    try:
        with open(pfad, "rb") as f:
            kopf = f.read(32)
            if kopf[:2] == b"\xff\xd8":
                return _jpeg_groesse(f)
    except OSError:
        return None
    if kopf[:8] == b"\x89PNG\r\n\x1a\n":
        return int.from_bytes(kopf[16:20], "big"), int.from_bytes(kopf[20:24], "big")
    if kopf[:4] == b"RIFF" and kopf[8:12] == b"WEBP":
        art = kopf[12:16]
        if art == b"VP8X":
            return 1 + int.from_bytes(kopf[24:27], "little"), 1 + int.from_bytes(kopf[27:30], "little")
        if art == b"VP8 ":
            return int.from_bytes(kopf[26:28], "little") & 0x3FFF, int.from_bytes(kopf[28:30], "little") & 0x3FFF
        if art == b"VP8L":
            b = kopf[21:25]
            return 1 + (((b[1] & 0x3F) << 8) | b[0]), 1 + (((b[3] & 0x0F) << 10) | (b[2] << 2) | ((b[1] & 0xC0) >> 6))
    return None


def _jpeg_groesse(f) -> tuple[int, int] | None:
    """Von Abschnitt zu Abschnitt springen. KI-Bilder tragen vorn oft ueber 64 KB Herkunftsdaten (C2PA)."""
    f.seek(2)
    while True:
        c = f.read(1)
        while c and c != b"\xff":
            c = f.read(1)
        while c == b"\xff":   # Fuellbytes
            c = f.read(1)
        if not c or c[0] in (0xD9, 0xDA):   # Dateiende oder Beginn der Bilddaten
            return None
        if c[0] == 0x01 or 0xD0 <= c[0] <= 0xD8:   # Marken ohne Laenge
            continue
        laenge = int.from_bytes(f.read(2), "big")
        if laenge < 2:
            return None
        if 0xC0 <= c[0] <= 0xCF and c[0] not in (0xC4, 0xC8, 0xCC):
            d = f.read(5)
            return (int.from_bytes(d[3:5], "big"), int.from_bytes(d[1:3], "big")) if len(d) == 5 else None
        f.seek(laenge - 2, 1)


def zielaufloesung(groesse: tuple[int, int] | None, lange_seite: int = 1024, spiel: int = 128) -> str | None:
    """Gleiches Seitenverhaeltnis wie das Ausgangsbild, Vielfache von 16. Was nicht passt, fuellt Maestro mit grauen
    Balken auf, deshalb gewinnt die Groesse mit dem kleinsten Rand (bei Gleichstand die groessere)."""
    if not groesse or not all(groesse):
        return None
    b, h = groesse
    beste = None
    for lang in range(lange_seite, lange_seite - spiel - 1, -16):
        faktor = lang / max(b, h)
        zb, zh = max(256, round(b * faktor / 16) * 16), max(256, round(h * faktor / 16) * 16)
        skala = min(zb / b, zh / h)
        rand = max(zb - int(b * skala + 1e-6), zh - int(h * skala + 1e-6))
        if beste is None or rand < beste[0]:
            beste = (rand, f"{zb}x{zh}")
    return beste[1]


BEREICHE = {"clothing": "clothing (outfit)", "hair": "hairstyle", "background": "background",
            "accessories": "accessories", "pose": "pose", "lighting": "lighting", "other": "requested detail"}


def _aenderung_verstehen(ollama, wunsch: str) -> dict:
    """Nur die gewuenschte Aenderung uebersetzen – ohne Kleidung/Personenmerkmale zu erfinden."""
    try:
        d = ollama.json_chat(
            "You translate a user's image-edit wish into English for the image editor FLUX.2 Klein. "
            "Return the AREA that changes (clothing, hair, background, accessories, pose, lighting or other) and NEW: "
            "a concrete English description of only the new look of that area (max 45 words). "
            "Use only what the user asked for; do not invent extra garments, do not add gender-specific items "
            "(e.g. crop top, skirt, tight jeans) unless the user said so, do not describe the person. "
            "If the wish is vague (e.g. 'a new matching 90s outfit'), keep NEW short and generic, e.g. "
            "'a different colourful 90s Eurodance rave outfit', instead of listing invented garments.",
            f"User wish (German or English):\n{wunsch}",
            {"type": "object", "properties": {"area": {"type": "string"}, "new": {"type": "string"}},
             "required": ["area", "new"]}, temperatur=0.2, max_ausgabe=300)
        if not isinstance(d,dict) or not isinstance(d.get("new"),str) or not d["new"].strip():
            raise ValueError("Invalid JSON")
        bereich = str(d.get("area") or "other").strip().lower()
        return {"bereich": bereich if bereich in BEREICHE else "other", "neu": planer.eine_zeile(d.get("new")) or wunsch}
    except (OllamaFehler, OSError, ValueError) as e:
        if _direkt(wunsch):
            return {"bereich":"other","neu":wunsch}
        raise _fehler("Bild",e) from e


def _darsteller_zu(pfad: Path) -> dict | None:
    for d in planer.darsteller_liste():
        if str(d.get("bild") or "").lower() == str(pfad).lower():
            return d
    return None


def bild_pruefen(mcp, ollama, cfg: dict, quelle: str, wunsch: str, name: str, als_referenz: bool,
                 modell: str = "", melden=print, anweisung_eigen: str = "", ort: bool = False) -> dict:
    pfad = Path(quelle)
    if not pfad.is_file():
        raise MaestroFehler("Bild nicht gefunden.")
    if not wunsch.strip() and not anweisung_eigen.strip():
        raise MaestroFehler("Bitte beschreiben, was am Bild geändert werden soll.")
    groesse = bildgroesse(pfad)
    mehrfach = bool(groesse and groesse[0] / max(1, groesse[1]) >= 1.35)   # breites Bild: oft Turnaround mit mehreren Ansichten
    if anweisung_eigen.strip():
        anweisung = " ".join(anweisung_eigen.split())
    elif ort:   # Ort oder Gegenstand: keine Person erwähnen, sonst malt FLUX eine hinein
        neu = _englisch(ollama, wunsch, "Translate this image-edit instruction to English. Keep every detail, add nothing.")
        anweisung = (f"Edit this image: {neu.rstrip('. ')}. Keep the composition, camera angle, framing, architecture, signs, "
                     "decoration, lighting and everything not mentioned exactly as they are.")
        if not re.search(r"\bno (?:other )?people\b", anweisung, re.I):
            anweisung += " No people."
    else:
        a = _aenderung_verstehen(ollama, wunsch)
        darsteller = _darsteller_zu(pfad)
        beschreibung = _englisch(ollama, darsteller["beschreibung"], "Translate to English, keep it short.") \
            if darsteller and darsteller.get("beschreibung") else ""
        person = f"the person in the image ({beschreibung})" if beschreibung else "the person in the image"
        bereich = BEREICHE[a["bereich"]]
        anweisung = (f"Edit this image: change only the {bereich} of {person} to: {a['neu'].rstrip('. ')}. "
                     "Keep exactly the same person: identical face, identity, skin tone, hairstyle and hair colour, "
                     "glasses and other accessories, body shape and proportions"
                     + ("" if a["bereich"] == "pose" else ", and the same pose") + ". ")
        if mehrfach:
            anweisung += ("Keep the same multi-view layout: every view shows the same person with the same change, "
                          "same framing, same background. ")
        elif als_referenz:
            anweisung += "Full body visible, standing upright, facing the camera. "
        if a["bereich"] != "background":
            anweisung += ("Keep the background and lighting." if not als_referenz or mehrfach else
                          "Plain light-grey studio background, soft even lighting.")
        anweisung += " No other people, no text."
    check = {"video_prompt": anweisung}
    _check(ollama, check, "Bild")
    anweisung = check["video_prompt"]
    modell = modell or bildmodell(cfg, "image.edit")
    ref = planer.hochladen(mcp, pfad, melden)
    name = planer.sicherer_name(name or pfad.stem + "_neu")
    ziel = pfad.parent / f"{name}.png"
    body = {"workflow": "image.edit", "brief": anweisung,
            "references": [{"id": "bild-1", "type": "image", "role": "image to edit", "asset": ref}],
            "params": planer.bildvorlagen(modell=modell)}
    aufloesung = zielaufloesung(groesse)
    if aufloesung:
        body["resolution"] = aufloesung
    if modell:
        body["model_type"] = modell
    zeilen = [["Ausgangsbild", str(pfad) + (f" ({groesse[0]}×{groesse[1]})" if groesse else "")],
              ["Änderung (an Maestro)", anweisung], ["Deutsch", check["prompt_de"] or prompt_sprache.KEIN_DE], ["Speichern als", str(ziel)]]
    if not aufloesung:
        zeilen.append(["Hinweis", "Die Bildgröße ließ sich nicht lesen. Maestro erzeugt dann ein quadratisches Bild, eventuell mit grauen Balken. "
                                  "Speichere das Bild am besten vorher als PNG oder JPG."])
    if mehrfach and not ort:
        zeilen.append(["Hinweis", "Breites Bild (vermutlich mehrere Ansichten) – das Layout bleibt erhalten. "
                                  "Für ein einzelnes Ganzkörper-Referenzbild danach in einem zweiten Schritt "
                                  "„nur die Vorderansicht als Ganzkörperbild“ wünschen."])
    erg = _vorbereiten(mcp, "Bild bearbeiten", body, anweisung, ziel, zeilen)
    erg["anweisung"] = anweisung
    ZUSTAND["_gruppe"] = "ort" if ort else bildgruppen.medien(cfg.get("medien_ordner") or "", [str(pfad)])[str(pfad)]
    return erg


def neues_bild(mcp, ollama, cfg, name, beschreibung):
    """Text zu Bild über den regulären Freigabeweg der Werkstatt."""
    name = planer.sicherer_name(name.strip())
    if not beschreibung.strip() or not cfg.get("medien_ordner"):
        raise ValueError("Bitte Bildbeschreibung und Medienordner angeben.")
    import bildgen
    ordner = Path(cfg["medien_ordner"]) / "Bilder"
    if re.fullmatch(r"CON|PRN|AUX|NUL|COM[1-9]|LPT[1-9]", name, re.I):
        name = "Bild_" + name
    ziel = bildgen.freier_name(ordner, name, ".png")
    if _direkt(beschreibung):
        prompt = planer.eine_zeile(beschreibung)
        check = {"video_prompt":prompt}
        _check(ollama,check,"Bild")
        antwort = {"en":prompt,"de":check["prompt_de"] or prompt_sprache.KEIN_DE}
    else:
        antwort = _chat(ollama, "Bild",
            "Translate the user's description into a precise English image prompt. Preserve all details, "
            "names, object counts, style and layout. Do not invent details. Also give its German translation.",
            beschreibung, {"type": "object", "properties": {"en": {"type": "string"}, "de": {"type": "string"}},
                       "required": ["en", "de"]}, temperatur=0.15, max_ausgabe=900)
    if not isinstance(antwort, dict) or not all(isinstance(antwort.get(k), str) for k in ("en", "de")):
        raise ValueError("Die KI-Antwort ist unvollständig. Bitte erneut analysieren.")
    prompt, de = (planer.eine_zeile(antwort.get(k)) for k in ("en", "de"))
    if not prompt or not de:
        raise ValueError("Die KI-Antwort ist unvollständig. Bitte erneut analysieren.")
    if prompt_sprache.deutsch(prompt):
        check = {"video_prompt": prompt}
        _check(ollama, check, "Bild")
        prompt, de = check["video_prompt"], check["prompt_de"] or de
    modell = bildmodell(cfg, "image.generate")
    return _vorbereiten(mcp, "Bild erzeugen", {"workflow": "image.generate", "brief": prompt, "references": [],
                                               **({"model_type": modell} if modell else {})},
                         prompt, ziel, [["Bildbeschreibung (EN)", prompt], ["Deutsch", de], ["Speichern als", str(ziel)]])


def _fehler(art, exc):
    en = sprache.englisch()
    ursache = exc.__cause__ or exc
    if isinstance(ursache, HTTPError):
        detail = ursache.read(2048).decode("utf-8", "replace") if ursache.fp else ""
        grund = f"Ollama HTTP {ursache.code} {detail[:180]}"
    else:
        grund = str(exc).split("JSON geliefert:")[0][:200]
    if re.search(r"\bmodell?.*(not found|does not exist|fehlt|nicht gefunden)", grund, re.I):
        grund = "Ollama model missing. Install or select the configured model." if en else "Ollama-Modell fehlt. Modell installieren oder in den Einstellungen wechseln."
    elif isinstance(ursache, TimeoutError):
        grund = "Ollama timed out." if en else "Zeitüberschreitung bei Ollama."
    elif not isinstance(ursache, HTTPError) and (isinstance(ursache, OSError) or "nicht erreichbar" in grund):
        grund = "Ollama unavailable. Start Ollama." if en else "Ollama nicht erreichbar. Bitte Ollama starten."
    elif "JSON" in grund:
        grund = "Invalid JSON from Ollama." if en else "Ollama hat ungültiges JSON geliefert."
    label = ("Voice description" if art=="Stimme" else "Image description") if en else ("Stimmbeschreibung" if art=="Stimme" else "Bildbeschreibung")
    hilfe = "Enter the description in English or retry." if en else "Beschreibung auf Englisch eingeben oder erneut prüfen."
    return MaestroFehler(f"{label} · {grund} {hilfe}")


def _direkt(text):
    # Bei unklarer Sprache übersetzen, statt unprüfbaren Text weiterzureichen.
    return (not planer._ist_deutsch(text) and not prompt_sprache.deutsch(text)
            and not re.search(r"[äöüß]|stimme\b", text, re.I)
            and bool(re.search(r"\b(?:a|an|the|of|with|and|voice|male|female|deep|soft|low|high|young|elderly|red|blue|white|black|green|portrait|photo|image)\b", text, re.I)))


def _chat(ollama, art, *args, **kwargs):
    try:
        d = ollama.json_chat(*args, **kwargs)
        if not isinstance(d,dict):
            raise ValueError("Invalid JSON")
        return d
    except (OllamaFehler, OSError, ValueError) as e:
        raise _fehler(art,e) from e


def _check(ollama, check, art):
    try:
        if prompt_sprache.pruefen(ollama, check, streng=True):
            raise ValueError("English translation incomplete." if sprache.englisch() else "Die englische Übersetzung ist unvollständig.")
    except (OllamaFehler, OSError, ValueError) as e:
        raise _fehler(art,e) from e


def _englisch(ollama, text: str, auftrag: str, art="Bild") -> str:
    text = " ".join(text.split())
    if _direkt(text):
        return text
    d = _chat(ollama, art, "You write precise English instructions for generative AI models.",
                             f"{auftrag}\n\nUser text (German or English):\n{text}",
                             {"type": "object", "properties": {"text": {"type": "string"}}, "required": ["text"]},
                             temperatur=0.2, max_ausgabe=300)
    if not isinstance(d.get("text"),str) or not d["text"].strip():
        raise _fehler(art, ValueError("Invalid JSON"))
    return planer.eine_zeile(d["text"])


def starten(mcp, ollama, bestaetigt: str) -> dict:
    if not bestaetigt or bestaetigt != ZUSTAND.get("prepared_id"):
        raise MaestroFehler("Freigabe veraltet. Bitte erneut prüfen lassen.")
    if ZUSTAND.get("status") != "wartet_auf_ok":
        raise MaestroFehler("Nichts zum Starten vorhanden. Bitte zuerst prüfen lassen.")
    lage = schutz.maestro_lage(mcp)
    if lage["auftraege"] or lage["belegt"]:
        raise MaestroFehler("Maestro arbeitet gerade. Bitte warten, bis der laufende Auftrag fertig ist.")
    try:
        ollama.entladen()
    except Exception:
        pass
    antwort = mcp.aufruf("submit_authored_generation", {
        "prepared_id": ZUSTAND["prepared_id"], "request_id": f"submit-{ZUSTAND['prepared_id']}"}, timeout=120)
    job = _job_id(antwort)
    if not job:
        raise MaestroFehler("Maestro hat keine Job-ID geliefert.")
    ZUSTAND.update(status="laeuft", job_id=job, start=time.time())
    lernzeit.start_job(job,ZUSTAND.get("_zeitprofil"))
    return oeffentlich()


def _job_id(daten) -> str | None:
    if isinstance(daten, dict):
        for k in ("job_id", "task_id", "id"):
            if isinstance(daten.get(k), (str, int)):
                return str(daten[k])
        for v in daten.values():
            r = _job_id(v)
            if r:
                return r
    return None


def _ausgabe_finden(cfg: dict, roh: str) -> Path | None:
    p = Path(str(roh))
    if p.is_file():
        return p
    app = Path(cfg.get("maestro_app_ordner") or ".")
    for basis in (app, app / "outputs", Path(cfg.get("ausgabe_ordner") or app / "outputs")):
        k = basis / str(roh)
        if k.is_file():
            return k
    name = re.split(r"[\\/]", str(roh))[-1]
    for basis in (Path(cfg.get("ausgabe_ordner") or ""), app / "outputs"):
        if basis and basis.is_dir():
            for k in basis.rglob(name):
                return k
    return None


def status(mcp, cfg: dict) -> dict:
    if ZUSTAND.get("status") != "laeuft" or not ZUSTAND.get("job_id"):
        return oeffentlich()
    d = mcp.aufruf("get_job", {"job_id": ZUSTAND["job_id"]}, timeout=60)
    d = d if isinstance(d, dict) else {}
    st = str(d.get("status") or "").lower()
    ZUSTAND["fortschritt"] = d.get("progress")
    if st in ("failed", "error", "cancelled", "canceled", "crashed", "interrupted"):
        ZUSTAND.update(status="fehler", fehler=str(d.get("error") or d.get("message") or st))
    elif st in ("completed", "complete", "done", "finished", "succeeded"):
        dateien = d.get("output_files") or []
        quelle = next((q for q in (_ausgabe_finden(cfg, f) for f in dateien) if q), None)
        if quelle and ZUSTAND.get("art") == "Bild erzeugen" and quelle.suffix.lower() not in {".png", ".jpg", ".jpeg", ".webp"}:
            quelle = None
        if not quelle:
            ZUSTAND.update(status="fehler", fehler="Fertig, aber die Datei wurde nicht gefunden: " + ", ".join(map(str, dateien)))
        else:
            ziel = Path(ZUSTAND["ziel"])
            if ziel.suffix.lower() != quelle.suffix.lower():
                ziel = ziel.with_suffix(quelle.suffix.lower())
            ziel.parent.mkdir(parents=True, exist_ok=True)
            n = 2
            basis = ziel
            while ziel.exists():
                ziel = basis.with_name(f"{basis.stem}_{n}{basis.suffix}")
                n += 1
            shutil.copy2(quelle, ziel)
            ZUSTAND.update(status="fertig", datei=str(ziel))
            if gruppe := ZUSTAND.pop("_gruppe", ""):
                try:
                    bildgruppen.setzen("medien", [k for k in [bildgruppen.schluessel(cfg.get("medien_ordner") or "", ziel)] if k], gruppe)
                    bildgruppen.setzen("ausgabe", [quelle.name], gruppe)
                except OSError:
                    pass   # Die Gruppe ist nur Ordnung, das Bild ist fertig
    return oeffentlich()


def oeffentlich() -> dict:
    p = ZUSTAND.get("_zeitprofil")
    if p and ZUSTAND["status"]=="wartet_auf_ok":
        ZUSTAND["zeitprognose"]=lernzeit.prognose(p)
    elif p and ZUSTAND["status"]=="laeuft":
        ZUSTAND["zeitprognose"]=lernzeit.job(ZUSTAND.get("job_id"))
    elif p:
        lernzeit.job(ZUSTAND.get("job_id"),ZUSTAND["status"]=="fertig")
        ZUSTAND.pop("zeitprognose",None)
    return {k: ZUSTAND.get(k) for k in ("zeitprognose","workflow","art", "status", "prepared_id", "tabelle", "ziel", "job_id", "fehler", "datei", "start", "fortschritt")}
