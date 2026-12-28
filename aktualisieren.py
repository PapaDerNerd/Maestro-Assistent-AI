"""Update-Knopf (seit v1.9.0): neue Version als ZIP einspielen – mit Sicherung und Neustart.

Ablauf:
1. ZIP pruefen (muss app.py, zustand.py und static/versionen.js enthalten, keine Pfade ausserhalb).
2. Sicherung anlegen: sicherungen/sicherung_<Datum>_v<alt>.zip mit Programmdateien UND deinen Daten
   (projekte, config.json, darsteller.json, presets, daten). Die letzten 10 Sicherungen bleiben erhalten.
3. Nur Programmdateien ueberschreiben (*.py, *.bat, *.txt, static/, tests/). Deine Daten werden nie angefasst.
4. Assistent startet sich neu.
"""
from __future__ import annotations

import io
import os
import re
import subprocess
import sys
import threading
import time
import zipfile
from pathlib import Path

import datenordner

BASIS = Path(__file__).resolve().parent
SICHERUNGEN = BASIS / "sicherungen"
MAX_GROESSE = 60 * 1024 * 1024
BEHALTEN = 10

# Was gesichert wird (Daten + Programm) und was ein Update ueberschreiben darf (nur Programm)
DATEN = ["projekte", "presets", "daten", "config.json", "darsteller.json"]
PROGRAMM_ENDUNGEN = {".py", ".bat", ".txt", ".md", ".ico"}
PROGRAMM_ORDNER = {"static", "tests", "werkzeuge"}
NIE_UEBERSCHREIBEN = {"config.json", "darsteller.json", "python-pfad.txt"}
GESCHUETZTE_ORDNER = {"projekte", "presets", "daten", "logs", "sicherungen", "whisper-env", "cuda-libs", "python", "__pycache__"}


class UpdateFehler(Exception):
    pass


def _version_aus(text: str) -> str:
    m = re.search(r'^VERSION = "([\d.]+)"', text, re.M)
    return m.group(1) if m else ""


def _wurzel(namen: list[str]) -> str:
    """Gemeinsamer Oberordner im ZIP (z. B. 'MaestroAssistent/') oder ''."""
    for n in namen:
        if n.endswith("app.py") and n.count("/") <= 1:
            return n[: -len("app.py")]
    raise UpdateFehler("Das ZIP enthält keine app.py – ist es wirklich ein Maestro-Assistent-Update?")


def pruefen(roh: bytes) -> dict:
    if len(roh) > MAX_GROESSE:
        raise UpdateFehler("Die Datei ist zu groß für ein Update.")
    try:
        z = zipfile.ZipFile(io.BytesIO(roh))
    except zipfile.BadZipFile:
        raise UpdateFehler("Das ist keine gültige ZIP-Datei.")
    namen = [n for n in z.namelist() if not n.endswith("/")]
    wurzel = _wurzel(namen)
    pflicht = [wurzel + "app.py", wurzel + "static/versionen.js"]
    fehlt = [p for p in pflicht if p not in namen]
    if fehlt:
        raise UpdateFehler("Im ZIP fehlt: " + ", ".join(fehlt))
    neu = ""
    for kandidat in (wurzel + "zustand.py", wurzel + "app.py"):
        if kandidat in namen:
            neu = neu or _version_aus(z.read(kandidat).decode("utf-8", "replace"))
    dateien = []
    for n in namen:
        if not n.startswith(wurzel):
            continue
        rel = n[len(wurzel):]
        teile = Path(rel).parts
        if not teile or ".." in teile or Path(rel).is_absolute() or ":" in rel:
            raise UpdateFehler(f"Unzulässiger Pfad im ZIP: {n}")
        if teile[0] in GESCHUETZTE_ORDNER or rel in NIE_UEBERSCHREIBEN:
            continue
        if teile[0] in PROGRAMM_ORDNER or (len(teile) == 1 and Path(rel).suffix.lower() in PROGRAMM_ENDUNGEN):
            dateien.append((n, rel))
    return {"zip": z, "dateien": dateien, "neu": neu}


def sichern(alte_version: str) -> Path:
    SICHERUNGEN.mkdir(exist_ok=True)
    ziel = SICHERUNGEN / f"sicherung_{time.strftime('%Y-%m-%d_%H-%M-%S')}_v{alte_version}.zip"
    with zipfile.ZipFile(ziel, "w", zipfile.ZIP_DEFLATED) as z:
        daten = datenordner.ORDNER if datenordner.fest() else BASIS
        # Mit festem Datenordner werden dessen Daten gesichert, nicht die alten Kopien im Programmordner
        for pfad in [p for p in BASIS.iterdir() if daten == BASIS or p.name not in DATEN] + (
                [daten / n for n in DATEN if (daten / n).exists()] if daten != BASIS else []):
            rel = pfad.name
            if pfad.is_file() and (pfad.suffix.lower() in PROGRAMM_ENDUNGEN or rel in DATEN):
                z.write(pfad, rel)
            elif pfad.is_dir() and (rel in PROGRAMM_ORDNER or rel in DATEN):
                for datei in pfad.rglob("*"):
                    if datei.is_file() and "__pycache__" not in datei.parts:
                        z.write(datei, datei.relative_to(pfad.parent).as_posix())
    alte = sorted(SICHERUNGEN.glob("sicherung_*.zip"))
    for weg in alte[:-BEHALTEN]:
        weg.unlink(missing_ok=True)
    return ziel


def einspielen(roh: bytes, alte_version: str) -> dict:
    info = pruefen(roh)
    sicherung = sichern(alte_version)
    basis = BASIS.resolve()
    for name, rel in info["dateien"]:
        ziel = (basis / rel).resolve()
        if basis not in ziel.parents:
            raise UpdateFehler(f"Unzulässiger Zielpfad: {rel}")
        ziel.parent.mkdir(parents=True, exist_ok=True)
        tmp = ziel.with_name(ziel.name + ".neu")
        tmp.write_bytes(info["zip"].read(name))
        # Python prüft bei .pyc-Dateien Zeitstempel in ganzen Sekunden und Dateigröße.
        if ziel.suffix == ".py" and ziel.is_file():
            alt, neu = ziel.stat(), tmp.stat()
            if alt.st_size == neu.st_size and int(alt.st_mtime) == int(neu.st_mtime):
                os.utime(tmp, (neu.st_atime, int(neu.st_mtime) - 2))
        os.replace(tmp, ziel)
    return {"ok": True, "alt": alte_version, "neu": info["neu"], "dateien": len(info["dateien"]),
            "sicherung": sicherung.name}


def sicherungen() -> list[dict]:
    if not SICHERUNGEN.exists():
        return []
    return [{"name": p.name, "groesse_mb": round(p.stat().st_size / 1e6, 1)}
            for p in sorted(SICHERUNGEN.glob("sicherung_*.zip"), reverse=True)]


def neu_starten(verzoegerung: float = 1.0) -> None:
    """Neuen Prozess starten (wartet, bis der Port frei ist) und diesen beenden."""
    def lauf():
        time.sleep(verzoegerung)
        argumente = [sys.executable, str(BASIS / "app.py"), "--kein-browser", "--neustart"]
        flags = getattr(subprocess, "CREATE_NEW_CONSOLE", 0)
        subprocess.Popen(argumente, cwd=str(BASIS), creationflags=flags)
        os._exit(0)
    threading.Thread(target=lauf, daemon=True).start()


def selbsttest(timeout: int = 600) -> dict:
    """Die automatischen Tests in einem eigenen Prozess laufen lassen (beruehrt keine echten Daten)."""
    try:
        r = subprocess.run([sys.executable, str(BASIS / "tests" / "test_assistent.py")], cwd=str(BASIS),
                           capture_output=True, text=True, encoding="utf-8", errors="replace", timeout=timeout,
                           creationflags=getattr(subprocess, "CREATE_NO_WINDOW", 0))
    except subprocess.TimeoutExpired:
        return {"ok": False, "zusammenfassung": "Zeitüberschreitung beim Selbsttest", "ausgabe": ""}
    ausgabe = (r.stdout or "") + (r.stderr or "")
    gelaufen = re.search(r"Ran (\d+) tests?", ausgabe)
    uebersprungen = re.search(r"skipped=(\d+)", ausgabe)
    zusammenfassung = (f"{gelaufen.group(1) if gelaufen else '?'} Tests, "
                       + ("alle bestanden" if r.returncode == 0 else "FEHLER gefunden")
                       + (f" ({uebersprungen.group(1)} übersprungen)" if uebersprungen else ""))
    return {"ok": r.returncode == 0, "zusammenfassung": zusammenfassung, "ausgabe": ausgabe[-12000:]}
