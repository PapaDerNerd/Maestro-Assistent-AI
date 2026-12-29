"""Startbild ansehen, bevor gerendert wird: Maestro setzt Ortsbild und Figuren zum ersten Bild von Clip 1 zusammen.

Nur eine Vorschau. Am Render ändert sie nichts. FLUX nimmt das Ortsbild als erste Vorlage, danach die Figuren („KI“)."""
from __future__ import annotations

import re
from pathlib import Path

import handlung
import planer
import requisiten
import steckbrief
import stil
import werkstatt
from mcp_client import MaestroFehler

ORDINAL = ("first", "second", "third", "fourth", "fifth", "sixth")
MAX_BILDER = 5   # mehr Vorlagen verwirren das Bildmodell und kosten Grafikspeicher
# Sätze, die einen Zustand beschreiben. Bewegungen gehören nicht in ein Standbild.
ZUSTAND = re.compile(r"(?:is|are|stands?|sits?|holds?|hangs?|leans?|kneels?|lies|waits?|looks?|wears?)\b", re.I)
AUSSCHNITT = re.compile(r"\b(?:framing|two-shot|(?:wide|medium|close|full)[\w -]* shot|close-up)\b", re.I)


def _figuren(p: dict, text: str) -> list[dict]:
    """Figuren mit Bild, die im ersten Bild schon zu sehen sind."""
    weg = requisiten.noch_draussen(p, 1, 1) if p.get("beats") else set()
    return [b for b in p.get("bilder") or [] if b.get("rolle", "character") == "character" and b.get("label")
            and b["label"] not in weg and Path(str(b.get("pfad") or "")).is_file() and steckbrief._kommt_vor(b["label"], text)]


def anfang(text: str, namen: list[str]) -> list[str]:
    """Die Sätze aus dem Clip-Prompt, die das erste Bild beschreiben."""
    text = re.sub(r"^\s*\[Shot 1\]\s*(?:At 00:00\.000,)?\s*", "", text)
    text = re.split(r"<d>|\bOnly [^.]{1,60} moves\b|Final state:|\[Shot 2\]", text)[0]
    aus, bewegt = [], set()
    for satz in re.split(r"(?<=[.!?])\s+", text):
        s = satz.strip(" .")
        if not s or re.search(r"\b(?:camera|view)\b", s, re.I):
            continue
        s = re.sub(r"^The very first frame already shows ", "", s)
        if satz.startswith("The very first frame") or s.startswith(("The scene takes place", "At first only")) or AUSSCHNITT.search(s):
            if not s.startswith("At first only"):
                aus.append(s)
            continue
        wer = [n for n in namen if re.search(r"(?<!\w)" + re.escape(n) + r"(?!\w)", s)]
        vorn = next((n for n in wer if s.startswith(n + " ")), "")
        rest = s[len(vorn) + 1:] if vorn else ""
        if len(wer) > 1 and (m := re.match(re.escape(wer[0]) + r" and " + re.escape(wer[1]) + " ", s) or re.match(re.escape(wer[1]) + r" and " + re.escape(wer[0]) + " ", s)):
            rest = s[m.end():]
        if vorn and vorn not in bewegt and ZUSTAND.match(rest):
            aus.append(s)
        else:
            bewegt.update(wer)
    return aus


def bauen(p: dict, gaeste: bool = False) -> dict:
    """{prompt, bilder: [Pfad], figuren: [Name], spaeter: [Name], ort: bool}"""
    if not p.get("prompts"):
        raise MaestroFehler(handlung.msg("Bitte zuerst einen Plan mit Prompts erstellen.", "Please create a plan with prompts first."))
    import aussen
    voll = p["prompts"][0].get("video_prompt") or ""
    text = steckbrief._alten_satz_weg(voll)
    figuren = _figuren(p, text)
    if not figuren:
        raise MaestroFehler(handlung.msg("Im ersten Bild ist keine Figur mit Referenzbild zu sehen.", "No character with a reference image is visible in the first frame."))
    ort = None if aussen.im_prompt(voll) else next((b for b in p.get("bilder") or [] if b.get("rolle") == "scene"
                                                    and Path(str(b.get("pfad") or "")).is_file()), None)
    vorlagen = ([ort] if ort else []) + figuren
    if len(vorlagen) > MAX_BILDER:
        raise MaestroFehler(handlung.msg("Zu viele Figuren für ein Startbild (höchstens vier).", "Too many characters for a start image (four at most)."))
    briefe = steckbrief.steckbriefe(p)
    saetze = anfang(text, [b["label"] for b in p.get("bilder") or [] if b.get("rolle", "character") == "character" and b.get("label")])
    teile = []
    if ort:
        teile.append("Use the first image as the location. Keep its architecture, furniture, decoration, camera height and lighting")
    elif orte := steckbrief.orte(p) if not aussen.im_prompt(voll) else {}:
        teile.append("Location: " + next(iter(orte.values())).rstrip(". "))
    wie = {}
    for i, b in enumerate(figuren, 1 if ort else 0):
        n = b["label"]
        wie[n] = f"the person from the {ORDINAL[i]} image"
        teile.append(f"{n} is {wie[n]}: identical face, hair, age, build and clothing" + (f" ({briefe[n].rstrip('. ')})" if briefe.get(n) else ""))
    teile += saetze
    wer = " and ".join(wie)
    if gaeste and ort:
        teile.append(f"{wer} {'is' if len(wie) == 1 else 'are'} in the foreground, shown once" + (" each" if len(wie) > 1 else "")
                     + ", at a natural size in the scene, touching the ground or their seat")
        teile.append("Keep the other people from the first image where they are, softly out of focus in the background. "
                     "None of them looks like " + " or ".join(wie))
    else:
        teile.append(f"Exactly {len(wie)} {'person' if len(wie) == 1 else 'people'} in the picture: {wer}, shown once"
                     + (" each" if len(wie) > 1 else "") + ", at a natural size in the scene, touching the ground or their seat")
    if ort and not gaeste:   # Auf dem Foto der Bar saßen zwei Gäste. "Exactly 1 person" allein ließ sie im Bild (23.12.2026)
        teile.append("Remove every person who appears in the first image and show the empty place behind them instead")
    look = next((m[1] for m in [re.search(re.escape(stil.MARKE_STIL) + r"\s*(.*?)\.\s", voll + " ")] if m), "")
    teile.append((look[:1].upper() + look[1:]) if look else "One single film still")
    teile.append("One single continuous picture, no collage, no text")
    alle = [n for n in planer.namen(p) if n]
    return {"prompt": ". ".join(t.strip(" .") for t in teile) + ".", "bilder": [b["pfad"] for b in vorlagen], "figuren": list(wie),
            "spaeter": [n for n in alle if n not in wie and steckbrief._kommt_vor(n, text)], "ort": bool(ort)}


def groesse(p: dict) -> str | None:
    m = re.fullmatch(r"(\d{3,4})x(\d{3,4})", str((p.get("einstellungen") or {}).get("resolution") or p.get("aufloesung") or ""))
    zahlen = (int(m[1]), int(m[2])) if m else {"9:16": (544, 960), "3:4": (768, 1024), "4:3": (1024, 768), "1:1": (1024, 1024)}.get(p.get("format"), (960, 544))
    return werkstatt.zielaufloesung(zahlen, spiel=0)   # Filmformat: glatte 1024 passen besser zu Ortsbildern in 16:9


def pruefen(mcp, cfg: dict, p: dict, melden=print, gaeste: bool = False) -> dict:
    """Auftrag prüfen lassen. Erzeugt noch nichts, das macht erst werkstatt.starten mit der Freigabe."""
    b = bauen(p, gaeste)
    if not cfg.get("medien_ordner"):
        raise MaestroFehler(handlung.msg("Bitte zuerst den Medienordner in den Einstellungen eintragen.", "Please set the media folder in the settings first."))
    refs = [{"id": f"bild-{i}", "type": "image", "role": "location" if i == 1 and b["ort"] else "character",
             "asset": planer.hochladen(mcp, Path(pfad), melden)} for i, pfad in enumerate(b["bilder"], 1)]
    modell = werkstatt.bildmodell(cfg, "image.edit")
    body = {"workflow": "image.edit", "brief": b["prompt"], "references": refs, "resolution": groesse(p),
            "params": planer.bildvorlagen(b["ort"], modell), **({"model_type": modell} if modell else {})}
    ziel = Path(cfg["medien_ordner"]) / "Startbilder" / f"{planer.sicherer_name(p.get('name') or 'Film')}_Startbild.png"
    erg = werkstatt._vorbereiten(mcp, "Startbild", body, b["prompt"], ziel, [["Vorlagen", ", ".join(Path(x).name for x in b["bilder"])]])
    werkstatt.ZUSTAND["_gruppe"] = "offen"
    return {**erg, "prompt": b["prompt"], "figuren": b["figuren"], "spaeter": b["spaeter"]}
