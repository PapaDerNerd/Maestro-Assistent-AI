"""Whisper finden (Maestros Python oder eigene Umgebung).

Teil des Maestro Assistenten (aus app.py ausgelagert in v1.9.0)."""
from __future__ import annotations

import importlib.util
import os
import subprocess
import sys
from pathlib import Path
from zustand import BASIS, CONFIG, DATEN, LOGS
# ------------------------------------------------------------ Liedtext-Timing (Whisper)
WHISPER_ENV = BASIS / "whisper-env"
_MAESTRO_WHISPER: dict = {}


def _maestro_pythons() -> list[Path]:
    """Maestro hat mehrere Umgebungen; faster-whisper liegt (bei Sol-Start) in env-sol."""
    app = Path(CONFIG["maestro_app_ordner"])
    aus = []
    for env in ("env-sol", "env"):
        for kandidat in (app / env / "Scripts" / "python.exe", app / env / "bin" / "python"):
            if kandidat.exists():
                aus.append(kandidat)
    return aus


def _hat_whisper(py: Path) -> bool:
    if str(py) not in _MAESTRO_WHISPER:
        if not any((py.parent.parent / lib / "site-packages" / "faster_whisper").is_dir()
                   for lib in ("Lib", "lib")) and not list(py.parent.parent.glob("lib/python3*/site-packages/faster_whisper")):
            _MAESTRO_WHISPER[str(py)] = False
            return False
        flags = 0x08000000 if os.name == "nt" else 0
        try:
            r = subprocess.run([str(py), "-c", "import faster_whisper"], capture_output=True,
                               timeout=180, creationflags=flags)
            _MAESTRO_WHISPER[str(py)] = r.returncode == 0
            if r.returncode != 0:
                with open(LOGS / "fehler.log", "a", encoding="utf-8") as f:
                    f.write(f"Whisper-Test {py}: {r.stderr.decode('utf-8', 'replace')[-800:]}\n")
        except (OSError, subprocess.TimeoutExpired):
            _MAESTRO_WHISPER[str(py)] = False
    return _MAESTRO_WHISPER[str(py)]


def _maestro_python() -> Path | None:
    for py in _maestro_pythons():
        if _hat_whisper(py):
            return py
    return None


def _maestro_hat_whisper() -> bool:
    return _maestro_python() is not None


def whisper_python() -> str:
    """Reihenfolge: eigene Umgebung (falls angelegt) -> Maestros Python -> laufendes Python."""
    for kandidat in (WHISPER_ENV / "Scripts" / "python.exe", WHISPER_ENV / "bin" / "python"):
        if kandidat.exists() and (WHISPER_ENV / "ok.txt").exists():
            return str(kandidat)
    if _maestro_hat_whisper():
        return str(_maestro_python())
    return sys.executable


def whisper_quelle() -> str:
    py = whisper_python()
    if str(WHISPER_ENV) in py:
        return "eigene Umgebung (whisper-env)"
    if _maestro_python() and py == str(_maestro_python()):
        return "Maestros Python (keine Installation noetig)"
    return "System-Python"


def whisper_vorhanden() -> bool:
    if whisper_python() != sys.executable:
        return True
    return importlib.util.find_spec("faster_whisper") is not None


def gpu_dateien_vorhanden() -> bool:
    return any(o.is_dir() and (any(o.rglob("cublas*.dll")) or any(o.rglob("libcublas*.so*")))
               for o in {BASIS / "cuda-libs" / "nvidia", DATEN / "cuda-libs" / "nvidia"})
