"""Bildgruppen für Galerie und Bildauswahl: person, ort, ding, offen (Sonstiges).

Die eigene Zuordnung liegt im Ordner „projekte“ und wandert so beim Versionswechsel mit. Ohne eigene Zuordnung
schlägt der Assistent eine Gruppe vor: zuerst aus den Projekten, danach aus Datei- und Ordnernamen."""
import json
import re
import threading
from pathlib import Path

import planer

GRUPPEN = ("person", "ort", "ding", "offen")
ROLLE = {"character": "person", "scene": "ort", "object": "ding", "style": "offen"}
SPERRE = threading.Lock()
_PROJEKT = {}   # Name -> (Änderungszeit, Rollen), damit die Liste schnell bleibt
WORTE = {
    "ort": "ort orte location locations kulisse kulissen szene szenen scene scenes hintergrund hintergründe hintergruende background "
           "backgrounds place places gasse straße strasse street alley bude stand markt küche kueche kitchen wohnzimmer zimmer raum room "
           "haus house wald forest strand beach stadt city park bar café cafe bühne buehne stage landschaft landscape",
    "person": "person personen people figur figuren charakter charaktere character characters darsteller portrait porträt oberkörper "
              "oberkoerper ganzkörper ganzkoerper mann frau man woman boy girl junge mädchen maedchen",
    "ding": "gegenstand gegenstände gegenstaende object objects objekt objekte prop props requisit requisiten becher tasse mug",
}
WORT = {w: g for g, liste in WORTE.items() for w in liste.split()}


def _datei() -> Path:
    return planer.PROJEKTE / "bildgruppen.json"


def laden() -> dict:
    try:
        d = json.loads(_datei().read_text(encoding="utf-8"))
    except (OSError, ValueError):
        d = {}
    d = d if isinstance(d, dict) else {}
    return {b: {str(k): v for k, v in d[b].items() if v in GRUPPEN} if isinstance(d.get(b), dict) else {}
            for b in ("ausgabe", "medien")}


def schluessel(wurzel, pfad) -> str:
    """Pfad relativ zum Medienordner, damit ein verschobener Medienordner die Zuordnung nicht verliert."""
    try:
        return Path(pfad).relative_to(Path(wurzel)).as_posix()
    except ValueError:
        return ""


def setzen(bereich: str, namen: list, gruppe: str) -> int:
    if bereich not in ("ausgabe", "medien") or gruppe not in GRUPPEN or not isinstance(namen, list):
        raise ValueError("Unbekannte Bildgruppe.")
    namen = [n for n in namen if isinstance(n, str) and 0 < len(n) <= 500][:2000]
    with SPERRE:
        d = laden()
        d[bereich].update(dict.fromkeys(namen, gruppe))
        planer._json_speichern(_datei(), d)
    return len(namen)


def aus_namen(pfad: str) -> str:
    """Dateiname vor Ordner, der nächste Ordner vor dem übernächsten."""
    teile = [t for t in re.split(r"[\\/]", pfad) if t]
    for i, teil in enumerate(reversed(teile)):
        if not i:
            teil = re.sub(r"\.\w+$", "", teil)
        teil = re.sub(r"(?i)\bno[ _-]+(?:other[ _-]+)?people\b", " ", teil)
        for wort in re.findall(r"[a-zäöüßé]+", re.sub(r"([a-zäöüß])([A-ZÄÖÜ])", r"\1 \2", teil).casefold()):
            if wort in WORT:
                return WORT[wort]
    return "offen"


def aus_projekten() -> dict:
    """{Pfad: Gruppe} aus den Besetzungen aller Projekte. Das zuletzt gelesene Projekt zählt."""
    aus = {}
    for name in planer.projekte_liste():
        try:
            stand = (planer.PROJEKTE / name / "projekt.json").stat().st_mtime_ns
        except OSError:
            continue
        if _PROJEKT.get(name, (0,))[0] != stand:
            _PROJEKT[name] = (stand, {str(b["pfad"]): ROLLE.get(b.get("rolle") or "character", "offen")
                                      for b in (planer.projekt_laden(name) or {}).get("bilder") or []
                                      if isinstance(b, dict) and b.get("pfad")})
        aus.update(_PROJEKT[name][1])
    return aus


def medien(wurzel, pfade: list) -> dict:
    eigene, projekte = laden()["medien"], aus_projekten()
    aus = {}
    for p in pfade:
        k = schluessel(wurzel, p)
        aus[p] = eigene.get(k) or projekte.get(p) or aus_namen(k or p)
    return aus


def ausgabe(dateien: list) -> None:
    """Ergänzt die Galerieeinträge um 'gruppe' und 'gruppe_fest' (selbst zugeordnet)."""
    eigene = laden()["ausgabe"]
    for d in dateien:
        if d.get("typ") == "bild":
            d["gruppe"] = eigene.get(d["name"]) or aus_namen(d["name"])
            d["gruppe_fest"] = d["name"] in eigene
