"""Local configuration for Maestro's owner-generated MCP STDIO command.

The command must be copied from Maestro Agent Access. Never construct paths,
client IDs, or credentials from assumptions and never commit local config.
"""
from __future__ import annotations

import json
import os
from dataclasses import dataclass
from pathlib import Path


class McpConfigurationError(ValueError):
    """Raised when the local MCP command is missing or unsafe."""


@dataclass(frozen=True, slots=True)
class McpProcessConfig:
    command: tuple[str, ...]
    working_directory: Path | None = None
    startup_timeout: float = 30.0
    request_timeout: float = 20.0

    def __post_init__(self) -> None:
        if not self.command or not self.command[0].strip():
            raise McpConfigurationError("Der von Maestro erzeugte Startbefehl fehlt.")
        if any(not isinstance(part, str) or not part for part in self.command):
            raise McpConfigurationError("Der MCP-Startbefehl enthält ein ungültiges Argument.")
        if self.startup_timeout <= 0 or self.request_timeout <= 0:
            raise McpConfigurationError("Zeitlimits müssen größer als null sein.")

    @classmethod
    def from_environment(cls) -> "McpProcessConfig":
        """Read a JSON string array copied from the local setup instructions.

        MAESTRO_MCP_COMMAND is local machine configuration, not a repository
        setting. The value is passed to subprocess with shell=False.
        """
        raw = os.environ.get("MAESTRO_MCP_COMMAND", "").strip()
        if not raw:
            raise McpConfigurationError(
                "MAESTRO_MCP_COMMAND ist nicht gesetzt. Bitte den Local-MCP-"
                "Startbefehl aus Maestro → Settings → Agent Access übernehmen."
            )
        try:
            parts = json.loads(raw)
        except json.JSONDecodeError as exc:
            raise McpConfigurationError(
                "MAESTRO_MCP_COMMAND muss ein JSON-Array aus einzelnen Argumenten sein."
            ) from exc
        if not isinstance(parts, list) or not parts or not all(
            isinstance(item, str) and item for item in parts
        ):
            raise McpConfigurationError(
                "Der MCP-Startbefehl muss ein nicht leeres Array aus Textargumenten sein."
            )
        cwd = os.environ.get("MAESTRO_MCP_CWD", "").strip()
        return cls(
            command=tuple(parts),
            working_directory=Path(cwd).expanduser() if cwd else None,
        )
