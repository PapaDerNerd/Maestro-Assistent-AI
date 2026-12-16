import json

import pytest

from maestro_assistent_ai.adapters.maestro_mcp.config import (
    McpConfigurationError,
    McpProcessConfig,
)


def test_config_accepts_explicit_argument_vector():
    config = McpProcessConfig(command=("python", "maestro_mcp.py", "--client", "local-id"))
    assert config.command[-2:] == ("--client", "local-id")


def test_environment_requires_json_array(monkeypatch):
    monkeypatch.setenv("MAESTRO_MCP_COMMAND", json.dumps(["python", "server.py", "--client", "id"]))
    config = McpProcessConfig.from_environment()
    assert config.command[0] == "python"


@pytest.mark.parametrize("value", ["", "python server.py", "{}", '["python", ""]', "[1, 2]"])
def test_environment_rejects_invalid_command(monkeypatch, value):
    monkeypatch.setenv("MAESTRO_MCP_COMMAND", value)
    with pytest.raises(McpConfigurationError):
        McpProcessConfig.from_environment()
