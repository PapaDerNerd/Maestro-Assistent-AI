import json
from unittest.mock import Mock

import pytest

from maestro_assistent_ai import catalog
from maestro_assistent_ai.domain.catalog import review, validate_catalog

ROW = {"operation_id": "example", "domain": "editor", "method": "GET", "scope": "manage"}
DATA = {"count": 1, "retrieved": 1, "operations": [ROW]}


@pytest.fixture
def client(monkeypatch, tmp_path):
    monkeypatch.chdir(tmp_path)
    instance = catalog.MaestroMcpClient(catalog.McpProcessConfig(command=("fake",)))
    instance.transport = Mock()
    instance.list_tools = Mock(
        return_value=[
            {"name": n}
            for n in (
                "list_operations",
                "list_models",
                "describe_operation",
                "execute_operation",
                "submit_authored_generation",
            )
        ]
    )
    monkeypatch.setattr(catalog, "connect", lambda: instance)
    return instance


def test_refresh_and_offline_search(client, capsys):
    request = client.transport.request
    request.side_effect = [
        {"structuredContent": {"count": 2, "operations": [ROW]}},
        {
            "content": [
                {
                    "type": "text",
                    "text": json.dumps({"count": 2, "operations": [{"operation_id": "other"}]}),
                }
            ]
        },
    ]
    catalog.main(["refresh"])
    assert [c.args[1]["arguments"]["offset"] for c in request.call_args_list] == [0, 1]
    capsys.readouterr()
    catalog.main(["search", "EXAM", "--domain", "Editor", "--scope", "manage"])
    output = capsys.readouterr().out
    assert "example" in output and "Änderung" in output and "other" not in output
    assert request.call_count == 2


@pytest.mark.parametrize(
    "second",
    [
        {"structuredContent": {"count": 2, "operations": []}},
        {"structuredContent": {"count": 3, "operations": [ROW]}},
        {"structuredContent": {"count": 2, "operations": [ROW]}},
        {"content": [{"type": "text", "text": "invalid"}]},
        {"isError": True},
    ],
)
def test_bad_refresh_keeps_cache(client, second):
    catalog.save(DATA)
    client.transport.request.side_effect = [
        {"structuredContent": {"count": 2, "operations": [ROW]}},
        second,
    ]
    with pytest.raises(SystemExit):
        catalog.main(["refresh"])
    assert json.loads(catalog.CACHE.read_text()) == DATA


def test_import_and_describe(client):
    path = catalog.Path("export.json")
    path.write_text(json.dumps(DATA), encoding="utf-8-sig")
    catalog.main(["import", str(path)])
    with pytest.raises(SystemExit):
        catalog.main(["describe", "unknown"])
    client.transport.request.assert_not_called()
    client.transport.request.return_value = {"structuredContent": ROW}
    catalog.main(["describe", "example"])
    assert client.transport.request.call_args.args[1] == {
        "name": "describe_operation",
        "arguments": {"operation_id": "example"},
    }


@pytest.mark.parametrize("name", ["execute_operation", "submit_authored_generation", "unknown"])
def test_block_unapproved_tools(client, name):
    with pytest.raises(PermissionError):
        client._read(name, {})
    client.transport.request.assert_not_called()


def test_models(client):
    client.transport.request.return_value = {"structuredContent": {"models": []}}
    catalog.main(["models"])
    assert client.transport.request.call_args.args[1] == {"name": "list_models", "arguments": {}}


def test_incomplete_export():
    with pytest.raises(ValueError):
        validate_catalog({**DATA, "count": 280})


def test_get_is_not_permission():
    assert "gesperrt" in review({**ROW, "scope": "admin"})
    assert "gesperrt" in review({**ROW, "scope": "unknown"})
    assert "gesperrt" in review({**ROW, "scope": "observe", "method": "POST"})
