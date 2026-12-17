import json
from pathlib import Path

import pytest

from maestro_assistent_ai.domain import project


@pytest.fixture
def film():
    return {
        **project.empty(),
        "Titel": "Rückkehr",
        "Projektart": "Kurzfilm",
        "Dauer": "1:30",
        "Format": "9:16",
        "Figuren": "Tom",
        "Referenzbilder": "keine",
        "Handlung": "Er wartet.",
        "Bildlook": "Filmisch",
        "Stil 1": "Düster",
    }


@pytest.mark.parametrize("kind", project.KINDS)
def test_round_trip(kind, tmp_path, film):
    film.update(Projektart=kind, Song="C:/Musik/song.wav", Songtext="A\nB", Tempo="96")
    path = tmp_path / "film.json"
    project.save(path, film)
    assert project.load(path) == film
    assert not project.questions(film)
    assert json.loads(path.read_text(encoding="utf-8"))["saved_at"]


def test_questions(film):
    assert not project.questions(film)
    film["Projektart"] = "Musikvideo"
    assert len(project.questions(film)) == 3
    film["Stil 2"] = "dÜster"
    assert len(project.questions(film)) == 4


def test_backup(tmp_path, film):
    path = tmp_path / "film.json"
    backup = tmp_path / "film.json.bak"
    project.save(path, film)
    project.save(path, project.empty())
    assert project.load(backup) == film
    path.write_bytes(b"bad")
    with pytest.raises(ValueError):
        project.save(path, film)
    assert project.load(backup) == film and path.read_bytes() == b"bad"


def test_failed_replace(tmp_path, film, monkeypatch):
    path = tmp_path / "film.json"
    project.save(path, film)
    replace = Path.replace

    def fail(source, dest):
        if dest == path:
            raise OSError("locked")
        return replace(source, dest)

    monkeypatch.setattr(Path, "replace", fail)
    with pytest.raises(OSError):
        project.save(path, project.empty())
    assert project.load(path) == film


def test_other_format(tmp_path):
    path = tmp_path / "other.json"
    path.write_bytes(b'{"schema":"future"}')
    with pytest.raises(ValueError):
        project.save(path, project.empty())
    assert path.read_bytes() == b'{"schema":"future"}'


def test_editor(tmp_path, monkeypatch, film):
    tk = pytest.importorskip("tkinter")
    from tkinter import ttk

    from maestro_assistent_ai.ui import project as ui

    try:
        root = tk.Tk()
    except tk.TclError:
        pytest.skip("Display required")
    try:
        monkeypatch.chdir(tmp_path)
        editor = ui.Editor(root, ttk.Notebook(root))
        editor.reset(film)
        editor.texts["Songtext"].insert("1.0", "Test")
        monkeypatch.setattr(ui.messagebox, "askyesnocancel", lambda *_: None)
        editor.new()
        assert editor.values()["Songtext"] == "Test"
        path = tmp_path / "film.json"
        project.save(path, film)
        monkeypatch.setattr(ui.filedialog, "asksaveasfilename", lambda **_: str(path))
        assert editor.save()
        path.write_bytes(b"{")
        monkeypatch.setattr(ui.filedialog, "askopenfilename", lambda **_: str(path))
        monkeypatch.setattr(ui.messagebox, "askyesno", lambda *_: True)
        monkeypatch.setattr(ui.messagebox, "showinfo", lambda *_: None)
        editor.open()
        assert editor.values() == film
        assert editor.path is None and editor.baseline is None
        assert path.read_bytes() == b"{"
    finally:
        root.destroy()
