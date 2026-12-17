"""Decode structured or JSON text responses independently of the MCP client."""

import json
from typing import Any


def read_payload(result: dict[str, Any]) -> dict[str, Any]:
    value = result.get("structuredContent")
    if value is None:
        for item in result.get("content", []):
            if isinstance(item, dict) and item.get("type") == "text":
                try:
                    value = json.loads(item.get("text", ""))
                except (ValueError, TypeError):
                    continue
                if isinstance(value, dict):
                    break
    if not isinstance(value, dict):
        raise ValueError("Maestro liefert kein JSON-Objekt")
    return value
