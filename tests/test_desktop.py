import json
import time
from unittest.mock import MagicMock

import pytest

from maestro_assistent_ai import catalog
from maestro_assistent_ai.ui import service

ROWS = [
    {"operation_id": "editor_1", "domain": "editor", "scope": "manage", "method": "GET"},
    {"operation_id": "project_2", "domain": "director", "scope": "observe", "method": "GET"},
]
DATA = {"count": 2, "retrieved": 2, "operations": ROWS}


@pytest.fixture
def backend(tmp_path, monkeypatch):
    monkeypatch.chdir(tmp_path)
    connect = MagicMock()
    monkeypatch.setattr(catalog, "connect", connect)
    client = connect.return_value.__enter__.return_value
    client.catalog.return_value = DATA
    client.get_status.return_value = {"structuredContent": {"cpu": {"percent": 32}}}
    client.list_models.return_value = {
        "content": [
            {
                "type": "text",
                "text": json.dumps(
                    {"models": [{"family": "Sample", "name": "Example", "is_t2v": True}]}
                ),
            }
        ]
    }
    return connect


def test_persistent_restrictions(backend):
    service.store({"get_status"})
    assert service.permissions() == {"get_status"}
    for tool in ("list_operations", "list_models", "describe_operation", "execute_operation"):
        with pytest.raises(PermissionError):
            service.fetch(tool)
    backend.assert_not_called()
    assert service.fetch("get_status")["cpu"]["percent"] == 32


def test_invalid_preferences_block_reads(backend):
    service.store(set())
    service.ACCESS.write_text('["execute_operation"]')
    with pytest.raises(ValueError):
        service.fetch("list_models")
    backend.assert_not_called()


def test_import_and_inspection(backend, tmp_path):
    path = tmp_path / "local.json"
    path.write_text(json.dumps(DATA), encoding="utf-8-sig")
    assert service.load(path) == ROWS
    assert service.load(catalog.CACHE) == ROWS
    with pytest.raises(ValueError):
        service.fetch("describe_operation", "missing")
    backend.assert_not_called()
    service.fetch("describe_operation", "editor_1")
    backend.return_value.__enter__.return_value.describe_operation.assert_called_once_with(
        "editor_1"
    )


def test_live_reads(backend):
    assert service.fetch("list_models")[0]["name"] == "Example"
    assert service.fetch("list_operations") == ROWS
    assert service.load(catalog.CACHE) == ROWS


def test_window(backend):
    tk = pytest.importorskip("tkinter")
    try:
        root = tk.Tk()
    except tk.TclError:
        pytest.skip("GUI test requires a display")
    from maestro_assistent_ai.ui.__main__ import Desktop

    app = Desktop(root)

    def settle():
        deadline = time.monotonic() + 4
        while app.busy and time.monotonic() < deadline:
            root.update()
            time.sleep(0.01)
        root.update()
        assert not app.busy

    try:
        root.geometry("890x560")
        for tool in ("get_status", "list_models", "list_operations"):
            app.actions[tool].invoke()
            settle()
        assert app.meters["CPU"][3]["value"] == 32
        assert "Text zu Video" in app.models.detail.get("1.0", "end")
        app.ops.query.set("PROJECT")
        settle()
        assert app.ops.selected() == ROWS[1]
        app.ops.filters["domain"].set("editor")
        app.ops.render()
        settle()
        assert app.ops.selected() is None
        app.flags["list_models"].set(False)
        app.persist()
        assert app.actions["list_models"].instate(["disabled"])
        assert "list_models" not in service.permissions()
    finally:
        app.pool.shutdown()
        root.destroy()
