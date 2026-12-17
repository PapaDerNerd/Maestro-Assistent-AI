"""Regression tests for the Windows launcher's isolated Python invocation."""

import shutil
import subprocess
import sys
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[1]


@pytest.mark.parametrize("variant", ["normal", "old_name", "missing"])
def test_isolated_start(tmp_path, variant):
    tk = pytest.importorskip("tkinter")
    try:
        window = tk.Tk()
    except tk.TclError:
        pytest.skip("Display required")
    window.destroy()
    target = tmp_path / "Maestro Assistent AI"
    shutil.copytree(ROOT / "src", target / "src", ignore=shutil.ignore_patterns("__pycache__"))
    shutil.copy(ROOT / "start_desktop.py", target)
    client = target / "src/maestro_assistent_ai/adapters/maestro_mcp/client.py"
    if variant == "old_name":
        source = client.read_text(encoding="utf-8")
        client.write_text(
            source.replace("as read_payload", "as _payload")
            .replace("return read_payload(", "return _payload(")
            .replace("= read_payload(", "= _payload("),
            encoding="utf-8",
        )
    elif variant == "missing":
        client.unlink()
    check = """
import runpy, tkinter as tk
def verify(root):
    root.update()
    assert "Maestro Assistent AI" in root.title()
    tabs = next(w for w in root.winfo_children() if w.winfo_class()=="TNotebook")
    assert [tabs.tab(i,"text") for i in tabs.tabs()] == ["Projekt","Technik","Hilfe"]
    tech = root.nametowidget(tabs.tabs()[1])
    print(tech.winfo_class())
    root.destroy()
tk.Tk.mainloop=verify
runpy.run_path("start_desktop.py",run_name="__main__")
"""
    result = subprocess.run(
        [sys.executable, "-I", "-S", "-X", "utf8", "-c", check],
        cwd=target,
        capture_output=True,
        text=True,
        timeout=15,
    )
    assert result.returncode == 0, result.stderr
    assert result.stdout.strip() == ("TFrame" if variant == "missing" else "TNotebook")
