"""Validation and review hints for Maestro metadata. No execution permissions."""

from typing import Any


def validate_catalog(data: dict[str, Any]) -> list[dict[str, Any]]:
    if not isinstance(data, dict) or data.get("domain", "all") != "all":
        raise ValueError("Gesamtkatalog erwartet")
    rows = data.get("operations")
    if not isinstance(rows, list):
        raise ValueError("Operationsliste fehlt")
    for field in ("count", "retrieved"):
        if type(data.get(field)) is not int or data[field] != len(rows):
            raise ValueError(f"Unvollständiger Katalog ({field})")
    seen = set()
    for row in rows:
        key = row.get("operation_id") if isinstance(row, dict) else None
        if not isinstance(key, str) or not key.strip() or key in seen:
            raise ValueError("Fehlende oder doppelte operation_id")
        seen.add(key)
    return rows


def review(row: dict[str, Any]) -> str:
    """Describe minimum review requirements, never grant access from metadata."""
    scope = row.get("scope")
    if scope == "admin":
        return "gesperrt (Admin)"
    if scope == "generate":
        return "Freigabe und Budget prüfen"
    if scope == "manage":
        return "Änderung prüfen"
    if scope == "observe" and row.get("method") in ("GET", "HEAD"):
        return "Lesekandidat, Funktion prüfen"
    return "gesperrt (unklar)"
