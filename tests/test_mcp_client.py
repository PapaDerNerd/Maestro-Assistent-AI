from maestro_assistent_ai.adapters.maestro_mcp.client import MaestroMcpClient
from maestro_assistent_ai.adapters.maestro_mcp.config import McpProcessConfig


class FakeTransport:
    def __init__(self, _config):
        self.config = _config
        self.calls = []

    def request(self, method, params=None, **_kwargs):
        self.calls.append((method, params))
        if method == "initialize":
            return {"serverInfo": {"name": "fake-maestro"}, "capabilities": {}}
        if method == "tools/list":
            return {"tools": [{"name": "get_status"}]}
        if method == "tools/call":
            return {"content": [{"type": "text", "text": "{\"status\":\"idle\"}"}]}
        raise AssertionError(f"Unexpected method: {method}")

    def notify(self, method, params=None):
        self.calls.append((method, params))

    def close(self):
        pass


def test_status_uses_only_read_only_tool(monkeypatch):
    monkeypatch.setattr(
        "maestro_assistent_ai.adapters.maestro_mcp.client.StdioMcpTransport",
        FakeTransport,
    )
    client = MaestroMcpClient(McpProcessConfig(command=("fake",)))
    result = client.get_status()

    assert result["content"][0]["text"] == '{"status":"idle"}'
    assert [call[0] for call in client.transport.calls] == [
        "initialize",
        "notifications/initialized",
        "tools/list",
        "tools/call",
    ]
    assert client.transport.calls[-1][1] == {
        "name": "get_status",
        "arguments": {},
    }


def test_status_fails_closed_when_tool_is_missing(monkeypatch):
    class NoStatusTransport(FakeTransport):
        def request(self, method, params=None, **kwargs):
            if method == "tools/list":
                return {"tools": [{"name": "execute_operation"}]}
            return super().request(method, params, **kwargs)

    monkeypatch.setattr(
        "maestro_assistent_ai.adapters.maestro_mcp.client.StdioMcpTransport",
        NoStatusTransport,
    )
    client = MaestroMcpClient(McpProcessConfig(command=("fake",)))
    try:
        client.get_status()
    except RuntimeError as exc:
        assert "get_status" in str(exc)
    else:
        raise AssertionError("Expected read-only status discovery to fail closed")
