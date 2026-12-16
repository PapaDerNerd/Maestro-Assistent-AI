"""Read-only MCP client facade for Maestro Agent Access."""
from __future__ import annotations

from typing import Any

from .config import McpProcessConfig
from .transport import StdioMcpTransport


class MaestroMcpClient:
    """Discover the live server and read status without exposing write tools."""

    PROTOCOL_VERSION = "2025-06-18"
    CLIENT_INFO = {"name": "Maestro-Assistent-AI", "version": "0.1.0"}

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

    def get_status(self) -> dict[str, Any]:
        """Call only Maestro's documented read-only get_status tool."""
        available = {item.get("name") for item in self.list_tools() if isinstance(item, dict)}
        if "get_status" not in available:
            raise RuntimeError(
                "Die verbundene Maestro-Installation stellt das erwartete "
                "read-only Werkzeug 'get_status' nicht bereit."
            )
        result = self.transport.request(
            "tools/call",
            {"name": "get_status", "arguments": {}},
            timeout=self.transport.config.request_timeout,
        )
        if result.get("isError"):
            raise RuntimeError("Maestro hat die Statusabfrage als Fehler zurückgegeben.")
        return result

    def close(self) -> None:
        self.transport.close()

    def __enter__(self) -> "MaestroMcpClient":
        return self

    def __exit__(self, *_: object) -> None:
        self.close()
