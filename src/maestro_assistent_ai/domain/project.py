"""Portable offline briefing format."""

import json
from datetime import datetime
from pathlib import Path
from tempfile import NamedTemporaryFile

from maestro_assistent_ai import __version__

KINDS = ("Musikvideo", "Kurzfilm", "Promo")
FORMATS = ("16:9", "9:16")
FIELDS = (
    "Titel",
    "Projektart",
    "Format",
    "Dauer",
    "Tempo",
    "Song",
    "Songtext",
    "Handlung",
    "Figuren",
    "Referenzbilder",
    "Bildlook",
    "Stil 1",
    "Stil 2",
    "Stil 3",
)


def empty():
    return dict.fromkeys(FIELDS, "")


def validate(values):
    if (
        not isinstance(values, dict)
        or set(values) != set(FIELDS)
        or not all(isinstance(v, str) and "\x00" not in v for v in values.values())
    ):
        raise ValueError("Ungültige Projektfelder.")
    for key, options in (("Projektart", KINDS), ("Format", FORMATS)):
        if values[key] and values[key] not in options:
            raise ValueError(f"Unbekannter Wert für {key}.")


def questions(values):
    required = [
        "Titel",
        "Projektart",
        "Format",
        "Dauer",
        "Handlung",
        "Figuren",
        "Referenzbilder",
        "Bildlook",
    ]
    if values["Projektart"] == "Musikvideo":
        required.append("Song")
    if values["Song"].strip() or values["Projektart"] == "Musikvideo":
        required.extend(["Songtext", "Tempo"])
    issues = [f"Was soll unter „{key}“ stehen?" for key in required if not values[key].strip()]
    styles = [values[f"Stil {i}"].strip().casefold() for i in range(1, 4)]
    if not any(styles):
        issues.append("Welches Genre oder welche Stimmung passt?")
    if len(set(filter(None, styles))) != sum(bool(v) for v in styles):
        issues.append("Welche unterschiedlichen Stile möchtest du verwenden?")
    return issues


def decode(raw):
    record = json.loads(raw.decode("utf-8-sig"))
    if not isinstance(record, dict) or record.get("schema") != "maestro-ai/briefing/1":
        raise ValueError("Unbekanntes Projektformat. Erwartet wird ein AI-Briefing der Version 1.")
    values = record.get("briefing")
    validate(values)
    return values


def load(path):
    return decode(path.read_bytes())


def atomic(path, raw):
    with NamedTemporaryFile(dir=path.parent, delete=False) as handle:
        temp = Path(handle.name)
    try:
        temp.write_bytes(raw)
        temp.replace(path)
    finally:
        temp.unlink(missing_ok=True)


def save(path, values):
    validate(values)
    if path.suffix.lower() != ".json":
        raise ValueError("Bitte einen Dateinamen mit .json wählen.")
    record = {
        "schema": "maestro-ai/briefing/1",
        "version": __version__,
        "saved_at": datetime.now().astimezone().isoformat(),
        "briefing": values,
    }
    raw = json.dumps(record, ensure_ascii=False, indent=2).encode()
    if path.exists():
        previous = path.read_bytes()
        decode(previous)  # Do not replace unrelated files or rotate corrupt data into backup.
        atomic(path.with_suffix(".json.bak"), previous)
    atomic(path, raw)
