"""Uebersetzt Maestros Status-Meldungen in verstaendliches Deutsch."""
from __future__ import annotations

import re

STATUS = {
    "queued": "wartet", "running": "läuft", "completed": "fertig", "failed": "fehlgeschlagen",
    "cancelled": "abgebrochen", "crashed": "abgestürzt", "interrupted": "unterbrochen",
    "held": "angehalten", "unknown": "unbekannt",
}

# Phase -> (Titel, Erklaerung fuer Laien)
PHASEN = {
    "queued": ("In der Warteschlange", "Das Projekt wartet, bis Maestro frei ist."),
    "resuming": ("Wird fortgesetzt", "Maestro setzt ein unterbrochenes Projekt fort."),
    "planning": ("Plant die Szenen", "Maestro legt die Shots und ihren Ablauf fest."),
    "polishing_prompts": ("Verfeinert die Prompts", "Die Beschreibungen der Shots werden für das Videomodell aufbereitet."),
    "generating_images": ("Erzeugt Startbilder", "Für jeden Shot wird zuerst ein Standbild berechnet."),
    "images": ("Startbilder prüfen", "Die Startbilder sind fertig und warten auf Prüfung."),
    "preparing_video": ("Erzeugt die Videoclips",
                        "Maestro lädt das Videomodell und berechnet die Clips nacheinander. "
                        "Das ist der längste Teil."),
    "generating_video": ("Erzeugt die Videoclips", "Die Clips werden nacheinander berechnet. Das ist der längste Teil."),
    "videos": ("Clips fertig", "Alle Clips sind berechnet."),
    "rejoin": ("Schneidet das Video zusammen", "Die Clips werden mit deinem Song zum fertigen Video zusammengefügt."),
    "inpaint": ("Bessert nach", "Einzelne Bildbereiche werden nachgebessert."),
    "completed": ("Fertig", "Dein Video ist fertig. Du findest es in Maestro unter Director bzw. in der Galerie."),
    "failed": ("Fehlgeschlagen", "Etwas ist schiefgegangen. Die Meldung unten nennt den Grund."),
    "cancelled": ("Abgebrochen", "Das Projekt wurde abgebrochen."),
    "interrupted": ("Unterbrochen", "Maestro wurde beendet. Das Projekt kann in Maestro fortgesetzt werden."),
}

MELDUNGEN = [
    (r"Generating video for clip (\d+) of (\d+)", r"Berechne Video für Clip \1 von \2"),
    (r"Finished video for clip (\d+)", r"Video für Clip \1 fertig"),
    (r"Generating start image for clip (\d+) of (\d+)", r"Berechne Startbild für Clip \1 von \2"),
    (r"Finished start image for clip (\d+)", r"Startbild für Clip \1 fertig"),
    (r"Shot (\d+): generating start image.*", r"Shot \1: berechne Startbild"),
    (r"Shot (\d+): keyframe (\d+)/(\d+)", r"Shot \1: Schlüsselbild \2 von \3"),
    (r"Using .*; no shot images needed", "Nutzt deine Referenzbilder direkt, keine Startbilder nötig"),
    (r"Waiting for GPU.*", "Wartet, bis die Grafikkarte frei ist"),
    (r"Waiting for the active Director project", "Wartet auf ein anderes laufendes Director-Projekt"),
    (r"Planning with LLM.*", "Plant mit dem Sprachmodell"),
    (r"Joining (\d+) .*clips", r"Füge \1 Clips zusammen"),
    (r"Generating start images.*", "Berechne Startbilder"),
    (r"Generating establishing image", "Berechne Eröffnungsbild"),
    (r"All images generated", "Alle Startbilder fertig"),
    (r"Generating video.*", "Berechne Video"),
    (r"Generating\.\.\.", "Berechne"),
    (r"Director project running", "Director-Projekt läuft"),
    (r"Starting Director project", "Starte Director-Projekt"),
    (r"Starting.*", "Starte"),
    (r"Done!?", "Fertig!"),
    (r"Queued", "In der Warteschlange"),
    (r"Ready", "Bereit"),
    (r"Cancelled", "Abgebrochen"),
    (r"Interrupted when Maestro stopped.*", "Unterbrochen, weil Maestro beendet wurde; kann fortgesetzt werden"),
    (r"Generation aborted \(safety policy\)", "Abgebrochen (Sicherheitsrichtlinie des Modells)"),
    (r"(?i).*denois.*", "Berechnet die Bilder Schritt für Schritt (Entrauschen)"),
    (r"(?i).*encoding prompt.*", "Verarbeitet den Prompt"),
    (r"(?i).*loading model.*|.*loading.*", "Lädt das Modell"),
    (r"(?i).*vae.*decod.*|.*decoding.*", "Wandelt das Ergebnis in Videobilder um"),
    (r"(?i).*saving.*", "Speichert den Clip"),
    (r"(?i)error: (.*)", r"Fehler: \1"),
]


def status(text: str | None) -> str:
    return STATUS.get((text or "").lower(), text or "unbekannt")


def phase(text: str | None) -> tuple[str, str]:
    if not text:
        return "–", ""
    return PHASEN.get(text.lower(), (text.replace("_", " "), ""))


def meldung(text: str | None) -> str:
    if not text:
        return ""
    t = str(text).strip()
    for muster, ersatz in MELDUNGEN:
        if re.fullmatch(muster, t):
            return re.sub(muster, ersatz, t)
    return t  # unbekannte Meldung bleibt im Original


def dauer(sekunden) -> str:
    if not isinstance(sekunden, (int, float)) or sekunden < 0:
        return ""
    s = int(sekunden)
    h, rest = divmod(s, 3600)
    m, s = divmod(rest, 60)
    if h:
        return f"{h} Std {m:02d} Min"
    if m:
        return f"{m} Min {s:02d} s"
    return f"{s} s"
