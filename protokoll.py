"""Protokoll pro Projekt (seit v1.9.0).

Jedes Projekt bekommt eine Datei projekte/<Name>/protokoll.jsonl (eine Zeile pro Eintrag):
Meldungen, Fehler, Prompts, Render- und Nachdreh-Ereignisse mit Zeit. Daraus lassen sich Fehler
nachvollziehen, ohne Screenshots, und Renderzeiten auswerten.
"""
from __future__ import annotations

import json
import threading
import time
from pathlib import Path

import planer

MAX_BYTES = 3 * 1024 * 1024        # danach wird die Datei als protokoll.alt.jsonl beiseitegelegt
_SPERRE = threading.Lock()

ARTEN = {
    "info": "Meldung", "fehler": "Fehler", "plan": "Planung", "prompt": "Prompt", "render": "Rendern",
    "nachdreh": "Nachdreh", "schnitt": "Schnitt", "test": "Testlauf",
}


def datei(name: str) -> Path:
    return planer.PROJEKTE / planer.sicherer_name(name or "Projekt") / "protokoll.jsonl"


def eintragen(projekt: dict | None, art: str, text: str, **daten) -> None:
    """Fehler beim Schreiben duerfen die eigentliche Arbeit nie stoeren."""
    name = (projekt or {}).get("name")
    if not name:
        return
    zeile = {"zeit": time.strftime("%Y-%m-%d %H:%M:%S"), "art": art, "text": str(text)[:4000]}
    if daten:
        zeile["daten"] = daten
    try:
        pfad = datei(name)
        with _SPERRE:
            pfad.parent.mkdir(parents=True, exist_ok=True)
            if pfad.exists() and pfad.stat().st_size > MAX_BYTES:
                alt = pfad.with_name("protokoll.alt.jsonl")
                alt.unlink(missing_ok=True)
                pfad.rename(alt)
            with open(pfad, "a", encoding="utf-8") as f:
                f.write(json.dumps(zeile, ensure_ascii=False, default=str) + "\n")
    except OSError:
        pass


def lesen(name: str, anzahl: int = 500, art: str = "") -> list[dict]:
    pfad = datei(name)
    if not pfad.exists():
        return []
    eintraege = []
    with open(pfad, encoding="utf-8", errors="replace") as f:
        for zeile in f:
            try:
                e = json.loads(zeile)
            except ValueError:
                continue
            if not art or e.get("art") == art:
                eintraege.append(e)
    return eintraege[-anzahl:]


def als_text(name: str) -> str:
    zeilen = [f"Protokoll – {name}", "=" * 60]
    for e in lesen(name, 100000):
        zeilen.append(f"{e['zeit']}  [{ARTEN.get(e.get('art'), e.get('art'))}]  {e['text']}")
        if e.get("daten"):
            zeilen.append("    " + json.dumps(e["daten"], ensure_ascii=False, default=str)[:3000])
    return "\n".join(zeilen) + "\n"
