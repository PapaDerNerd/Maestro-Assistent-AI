"""Desktop-only access preferences and read operations."""

import json
from pathlib import Path

from maestro_assistent_ai import catalog
from maestro_assistent_ai.adapters.maestro_mcp.payload import read_payload
from maestro_assistent_ai.domain.catalog import validate_catalog

ACCESS = Path("data/desktop-access.json")
TOOLS = {
    "get_status": "Verbindung und Systemstatus prüfen",
    "list_models": "Modellübersicht abrufen",
    "list_operations": "Katalog aktualisieren",
    "describe_operation": "Live-Schema einer Operation abrufen",
}


def permissions():
    if not ACCESS.exists():
        return set(TOOLS)
    names = json.loads(ACCESS.read_text(encoding="utf-8"))
    if not isinstance(names, list) or not all(isinstance(n, str) and n in TOOLS for n in names):
        raise ValueError("Ungültige Desktop-Berechtigungen")
    return set(names)


def store(names):
    if not set(names) <= TOOLS.keys():
        raise ValueError("Unzulässiges Werkzeug")
    ACCESS.parent.mkdir(parents=True, exist_ok=True)
    temp = ACCESS.with_suffix(".tmp")
    temp.write_text(json.dumps(sorted(names)), encoding="utf-8")
    temp.replace(ACCESS)


def load(path):
    data = json.loads(path.read_text(encoding="utf-8-sig"))
    rows = validate_catalog(data)
    if path != catalog.CACHE:
        catalog.save(data)
    return rows


def fetch(tool, key=None):
    if tool not in TOOLS or tool not in permissions():
        raise PermissionError("Zugriff in den Desktop-Berechtigungen gesperrt")
    if tool == "describe_operation" and not any(
        item["operation_id"] == key for item in load(catalog.CACHE)
    ):
        raise ValueError("Operation fehlt im lokalen Katalog")
    with catalog.connect() as client:
        if tool == "get_status":
            return read_payload(client.get_status())
        if tool == "list_models":
            models = read_payload(client.list_models()).get("models")
            if not isinstance(models, list) or not all(isinstance(m, dict) for m in models):
                raise ValueError("Maestro liefert keine Modellliste")
            return models
        if tool == "list_operations":
            data = client.catalog()
            catalog.save(data)
            return data["operations"]
        if tool == "describe_operation":
            return client.describe_operation(key)
        raise PermissionError("Unbekannte Aktion")
