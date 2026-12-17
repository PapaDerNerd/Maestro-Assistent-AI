"""Read-only MCP client facade for Maestro Agent Access."""

from __future__ import annotations

import json
from typing import Any

from maestro_assistent_ai.domain.catalog import validate_catalog

from .config import McpProcessConfig
from .transport import StdioMcpTransport


class MaestroMcpClient:
    """Discover the live server and read status without exposing write tools."""

    PROTOCOL_VERSION = "2025-06-18"
    CLIENT_INFO = {"name": "Maestro-Assistent-AI", "version": "0.2.0"}

    def __init__(self, config: McpProcessConfig) -> None:
        self.transport = StdioMcpTransport(config)
        self.server_info: dict[str, Any] | None = None
        self.capabilities: dict[str, Any] = {}

    def connect(self) -> dict[str, Any]:
        result = self.transport.request(
            "initialize",
            {
                "protocolVersion": self.PROTOCOL_VERSION,
                "capabilities": {},
                "clientInfo": self.CLIENT_INFO,
            },
            timeout=self.transport.config.startup_timeout,
        )
        self.server_info = result.get("serverInfo", {})
        self.capabilities = result.get("capabilities", {})
        self.transport.notify("notifications/initialized")
        return result

    def _ensure_connected(self) -> None:
        if self.server_info is None:
            self.connect()

    def list_tools(self) -> list[dict[str, Any]]:
        self._ensure_connected()
        result = self.transport.request("tools/list", {})
        tools = result.get("tools", [])
        return tools if isinstance(tools, list) else []

    def list_resources(self) -> list[dict[str, Any]]:
        self._ensure_connected()
        result = self.transport.request("resources/list", {})
        resources = result.get("resources", [])
        return resources if isinstance(resources, list) else []

    def _read(self, name: str, arguments: dict[str, Any]) -> dict[str, Any]:
        if name not in ("get_status", "list_models", "list_operations", "describe_operation"):
            raise PermissionError("Werkzeug nicht freigegeben")
        available = {item.get("name") for item in self.list_tools() if isinstance(item, dict)}
        if name not in available:
            raise RuntimeError(f"Maestro bietet {name} nicht an")
        result = self.transport.request(
            "tools/call",
            {"name": name, "arguments": arguments},
            timeout=self.transport.config.request_timeout,
        )
        if not isinstance(result, dict) or result.get("isError"):
            raise RuntimeError(f"Maestro-Fehler bei {name}")
        return result

    def get_status(self) -> dict[str, Any]:
        return self._read("get_status", {})

    def list_models(self) -> dict[str, Any]:
        return self._read("list_models", {})

    def describe_operation(self, operation_id: str) -> dict[str, Any]:
        if not isinstance(operation_id, str) or not operation_id.strip():
            raise ValueError("operation_id fehlt")
        return read_payload(self._read("describe_operation", {"operation_id": operation_id}))

    def catalog(self) -> dict[str, Any]:
        rows: list[dict[str, Any]] = []
        total = None
        limit = 40
        while total is None or len(rows) < total:
            args = {"domain": "all", "offset": len(rows), "limit": limit}
            page = read_payload(self._read("list_operations", args))
            count, batch = page.get("count"), page.get("operations")
            if type(count) is not int or not 0 <= count <= 100_000:
                raise ValueError("Ungültige Kataloggröße")
            if total is None:
                total = count
                domains = page.get("domains", {})
            if count != total or not isinstance(batch, list) or len(batch) > limit:
                raise ValueError("Inkonsistente Katalogseite")
            if not batch and total:
                raise ValueError("Vorzeitiges Ende der Liste")
            rows.extend(batch)
        data = {
            "domain": "all",
            "count": total,
            "retrieved": len(rows),
            "domains": domains,
            "operations": rows,
        }
        validate_catalog(data)
        return data

    def close(self) -> None:
        self.transport.close()

    def __enter__(self) -> MaestroMcpClient:
        return self

    def __exit__(self, *_: object) -> None:
        self.close()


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
