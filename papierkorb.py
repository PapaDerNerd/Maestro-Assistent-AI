"""Gelöschte Projekte (2.4.0). Sie wandern in daten/papierkorb und lassen sich von dort zurückholen.

Videos liegen bei Maestro, Bilder und Songs im Medienordner. Beides bleibt beim Löschen unberührt."""
from __future__ import annotations

import re
import shutil
import time
from pathlib import Path

import planer
import sprache

KENNUNG = re.compile(r"([A-Za-z0-9_-]{1,60})__(\d{8}-\d{6})(?:-\d+)?")


def _msg(de: str, en: str) -> str:
    return en if sprache.englisch() else de


def ordner() -> Path:
    return planer.PROJEKTE.parent / "daten" / "papierkorb"


def _verschieben(von: Path, nach: Path) -> None:
    nach.parent.mkdir(parents=True, exist_ok=True)
    try:
        von.rename(nach)   # ganz oder gar nicht, kein halb verschobenes Projekt
    except OSError as e:
        raise ValueError(_msg("Das Projekt ist gerade in Benutzung, zum Beispiel im Explorer geöffnet. Bitte schließen und noch einmal versuchen.",
                              "The project is in use, for example open in Explorer. Please close it and try again.")) from e


def liste() -> list[dict]:
    if not ordner().is_dir():
        return []
    aus = []
    for p in ordner().iterdir():
        if p.is_dir() and (m := KENNUNG.fullmatch(p.name)):
            aus.append(dict(id=p.name, name=m[1], zeit=time.mktime(time.strptime(m[2], "%Y%m%d-%H%M%S"))))
    return sorted(aus, key=lambda x: (x["zeit"], x["id"]), reverse=True)


def loeschen(name: str) -> dict:
    name = str(name or "")
    quelle = planer.PROJEKTE / name
    if not name or name != planer.sicherer_name(name) or not any((quelle / x).is_file() for x in ("eingaben.json", "projekt.json")):
        raise ValueError(_msg("Projekt nicht gefunden.", "Project not found."))
    kennung = f"{name}__{time.strftime('%Y%m%d-%H%M%S')}"
    ziel, n = ordner() / kennung, 1
    while ziel.exists():
        n += 1
        ziel = ordner() / f"{kennung}-{n}"
    _verschieben(quelle, ziel)
    return dict(id=ziel.name, name=name)


def _eintrag(kennung: str) -> dict:
    e = next((x for x in liste() if x["id"] == kennung), None)
    if not e:
        raise ValueError(_msg("Projekt nicht im Papierkorb gefunden.", "Project not found in the trash."))
    return e


def zurueckholen(kennung: str) -> dict:
    e = _eintrag(kennung)
    ziel = planer.PROJEKTE / e["name"]
    if ziel.exists():
        raise ValueError(_msg(f"Es gibt schon ein Projekt „{e['name']}“. Bitte zuerst das vorhandene löschen.",
                              f"A project named {e['name']} already exists. Please delete that one first."))
    _verschieben(ordner() / e["id"], ziel)
    return e


def leeren() -> int:
    """Endgültig. Nur Ordner, die der Assistent selbst hierher verschoben hat."""
    alle = liste()
    for e in alle:
        shutil.rmtree(ordner() / e["id"], ignore_errors=True)
    return len(alle) - len(liste())
