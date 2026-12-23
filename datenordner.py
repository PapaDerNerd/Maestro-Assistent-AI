"""Fester Datenordner für Projekte, Einstellungen und Messwerte. Ohne ihn liegt alles wie bisher im Programmordner.

Eine kleine Textdatei im Windows-Benutzerordner („Zeiger“) nennt den Datenordner. Jede Version liest sie beim Start,
deshalb muss nach dem Entpacken einer neuen Version nichts mehr kopiert werden.
Beim Einrichten wird kopiert, nie verschoben: Die Daten im Programmordner bleiben als Sicherung liegen.
Nur Standardbibliothek und keine eigenen Module, weil auch whisper_ausrichten.py mit Maestros Python darauf zugreift."""
from __future__ import annotations

import json
import os
import shutil
import sys
from pathlib import Path

APP = Path(__file__).resolve().parent
ZEIGER = Path(os.environ.get("LOCALAPPDATA") or Path.home() / ".config") / "Maestro Assistent AI" / "datenordner.txt"
MARKE = "maestro-assistent-daten.txt"   # liegt erst nach vollständigem Kopieren im Datenordner
INHALT = ("projekte", "presets", "daten", "modelle", "cuda-libs", "config.json", "config.json.bak", "darsteller.json", "darsteller.json.bak")


class DatenFehler(Exception):
    pass


def _im_test() -> bool:
    start = sys.argv[0] if sys.argv else ""
    return "unittest" in start or "pytest" in start or "tests" in Path(start).parts


def gewaehlt() -> Path | None:
    """Eingerichteter Datenordner, auch wenn er gerade nicht erreichbar ist."""
    try:
        text = ZEIGER.read_text(encoding="utf-8-sig").strip()
    except (OSError, UnicodeDecodeError):
        return None
    return Path(text) if text else None


def _bestimmen() -> tuple[Path, Path | None]:
    if _im_test():
        return APP, None
    ziel = gewaehlt()
    if not ziel:
        return APP, None
    return (ziel, None) if (ziel / MARKE).is_file() else (APP, ziel)


# FEHLT: eingerichtet, aber nicht erreichbar. app.py startet dann nicht, sonst entstünden zwei Datenstände.
ORDNER, FEHLT = _bestimmen()


def fest() -> bool:
    return ORDNER != APP


def vorschlag() -> str:
    return str(APP.parent / "Maestro Assistent Daten")


def _groesse(pfad: Path) -> int:
    if pfad.is_file():
        return pfad.stat().st_size
    return sum(p.stat().st_size for p in pfad.rglob("*") if p.is_file())


def _pfade_anpassen(ziel: Path) -> None:
    """Gespeicherte Verweise auf den alten Programmordner zeigen danach auf den Datenordner."""
    for datei in (ziel / "projekte").rglob("*.json"):
        try:
            text = datei.read_text(encoding="utf-8")
        except (OSError, UnicodeDecodeError):
            continue
        neu = text
        for name in ("projekte", "daten", "presets"):
            alt, ersatz = (json.dumps(str(o / name), ensure_ascii=False)[1:-1] for o in (APP, ziel))
            neu = neu.replace(alt, ersatz)
        if neu != text:
            tmp = datei.with_name(datei.name + ".tmp")
            tmp.write_text(neu, encoding="utf-8")
            os.replace(tmp, datei)


def einrichten(wert: str) -> dict:
    """Daten in den gewählten Ordner kopieren und ihn für alle Versionen festlegen. Danach neu starten.
    Liegen dort schon Daten des Assistenten, werden sie unverändert benutzt."""
    wert = str(wert or "").strip().strip('"')
    ziel = Path(wert)
    if not wert or not ziel.is_absolute():
        raise DatenFehler("Bitte einen vollständigen Pfad angeben, z. B. F:\\Maestro Assistent Daten.")
    ziel = ziel.resolve()
    if ziel == APP or APP in ziel.parents or ziel in APP.parents:
        raise DatenFehler("Der Datenordner muss außerhalb des Programmordners liegen.")
    if (ziel / MARKE).is_file():
        _merken(ziel)
        return {"vorhanden": True, "ordner": str(ziel)}
    try:
        if ziel.exists() and (not ziel.is_dir() or any(ziel.iterdir())):
            raise DatenFehler("Der Ordner ist nicht leer. Bitte einen neuen oder leeren Ordner wählen.")
        neu = not ziel.exists()
        ziel.mkdir(parents=True, exist_ok=True)
        teile = [APP / n for n in INHALT if (APP / n).exists()]
        bedarf = sum(map(_groesse, teile))
        if shutil.disk_usage(ziel).free < bedarf + 200 * 1024 ** 2:
            if neu:
                ziel.rmdir()
            raise DatenFehler("Auf dem Laufwerk ist zu wenig Platz.")
    except OSError as e:
        raise DatenFehler(f"Der Ordner lässt sich nicht anlegen: {e}")
    try:
        for quelle in teile:
            if quelle.is_dir():
                shutil.copytree(quelle, ziel / quelle.name, ignore=shutil.ignore_patterns("*.tmp", "__pycache__"))
            else:
                shutil.copy2(quelle, ziel / quelle.name)
        (ziel / "projekte").mkdir(exist_ok=True)
        _pfade_anpassen(ziel)
        (ziel / MARKE).write_text("Maestro Assistent AI\n", encoding="utf-8")
        _merken(ziel)
    except OSError as e:
        for quelle in teile:   # nur die eigenen Kopien, der Ordner war leer
            kopie = ziel / quelle.name
            shutil.rmtree(kopie, ignore_errors=True) if kopie.is_dir() else kopie.unlink(missing_ok=True)
        (ziel / MARKE).unlink(missing_ok=True)
        raise DatenFehler(f"Kopieren fehlgeschlagen: {e}. Deine bisherigen Daten sind unverändert.")
    return {"vorhanden": False, "ordner": str(ziel)}


def _merken(ziel: Path) -> None:
    ZEIGER.parent.mkdir(parents=True, exist_ok=True)
    tmp = ZEIGER.with_name(ZEIGER.name + ".tmp")
    tmp.write_text(str(ziel), encoding="utf-8")
    os.replace(tmp, ZEIGER)


def nur_im_programm() -> list[str]:
    """Projekte, die im Programmordner liegen, aber nicht im Datenordner."""
    if not fest() or not (APP / "projekte").is_dir():
        return []
    return sorted(p.name for p in (APP / "projekte").iterdir()
                  if (p / "projekt.json").is_file() and not (ORDNER / "projekte" / p.name).exists())


def nachholen() -> list[str]:
    namen = nur_im_programm()
    for name in namen:
        ziel = ORDNER / "projekte" / name
        teil = ziel.with_name(name + ".kopie")
        shutil.rmtree(teil, ignore_errors=True)
        try:
            shutil.copytree(APP / "projekte" / name, teil)
            os.replace(teil, ziel)
        except OSError as e:
            shutil.rmtree(teil, ignore_errors=True)
            raise DatenFehler(f"Kopieren fehlgeschlagen: {e}. Deine bisherigen Daten sind unverändert.")
    if namen:
        _pfade_anpassen(ORDNER)
    return namen


def stand() -> dict:
    return {"fest": fest(), "ordner": str(ORDNER), "vorschlag": vorschlag(), "nur_im_programm": nur_im_programm()}


if __name__ == "__main__":   # für Whisper-GPU-einrichten.bat
    if os.name == "nt":
        sys.stdout.reconfigure(encoding="oem")
    print(ORDNER)
