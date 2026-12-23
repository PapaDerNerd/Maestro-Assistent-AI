"""Fester Datenordner (datenordner.py)."""
import json
import os
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path
from unittest import mock

import datenordner as d

WURZEL = Path(__file__).resolve().parent.parent


class DatenordnerTest(unittest.TestCase):
    def setUp(self):
        t = tempfile.TemporaryDirectory()
        self.addCleanup(t.cleanup)
        self.t = Path(t.name).resolve()
        self.app, self.ziel = self.t / "App 1", self.t / "Meine Dätén"
        (self.app / "projekte" / "P").mkdir(parents=True)
        (self.app / "daten").mkdir()
        (self.app / "config.json").write_text('{"client_id": "x"}', encoding="utf-8")
        (self.app / "app.py").write_text("", encoding="utf-8")
        (self.app / "projekte" / "P" / "projekt.json").write_text(json.dumps(
            dict(song=str(self.app / "daten" / "s.wav"), fremd="C:\\Musik\\a.mp3")), encoding="utf-8")
        for name, wert in (("APP", self.app), ("ORDNER", self.app), ("ZEIGER", self.t / "zeiger" / "datenordner.txt")):
            m = mock.patch.object(d, name, wert)
            m.start()
            self.addCleanup(m.stop)

    def test_in_tests_nie_die_echten_daten(self):
        self.assertTrue(d._im_test())

    def test_einrichten(self):
        self.assertFalse(d.einrichten(f' "{self.ziel}" ')["vorhanden"])
        self.assertEqual(d.gewaehlt(), self.ziel)
        self.assertTrue((self.app / "config.json").is_file())   # kopiert, nicht verschoben
        self.assertFalse((self.ziel / "app.py").exists())
        p = json.loads((self.ziel / "projekte" / "P" / "projekt.json").read_text(encoding="utf-8"))
        self.assertEqual(p, dict(song=str(self.ziel / "daten" / "s.wav"), fremd="C:\\Musik\\a.mp3"))
        # Zweite Version: benutzt die vorhandenen Daten, ohne sie zu überschreiben
        (self.ziel / "config.json").write_text("neu", encoding="utf-8")
        self.assertTrue(d.einrichten(str(self.ziel))["vorhanden"])
        self.assertEqual((self.ziel / "config.json").read_text(encoding="utf-8"), "neu")

    def test_ungeeignete_ordner(self):
        voll = self.t / "voll"
        voll.mkdir()
        (voll / "brief.txt").write_text("wichtig", encoding="utf-8")
        for wert in ("", "relativ", str(self.app), str(self.app / "x"), str(self.t), str(voll)):
            with self.assertRaises(d.DatenFehler, msg=wert):
                d.einrichten(wert)
        self.assertIsNone(d.gewaehlt())
        self.assertTrue((voll / "brief.txt").is_file())

    def test_abbruch_beim_kopieren(self):
        with mock.patch.object(d.shutil, "copytree", side_effect=OSError("voll")), self.assertRaises(d.DatenFehler):
            d.einrichten(str(self.ziel))
        self.assertIsNone(d.gewaehlt())
        self.assertEqual(list(self.ziel.iterdir()), [])   # ein zweiter Versuch ist möglich
        d.einrichten(str(self.ziel))

    def test_projekte_nachholen(self):
        d.einrichten(str(self.ziel))
        (self.app / "projekte" / "Q").mkdir()
        (self.app / "projekte" / "Q" / "projekt.json").write_text("{}", encoding="utf-8")
        self.assertEqual(d.nur_im_programm(), [])
        with mock.patch.object(d, "ORDNER", self.ziel):
            self.assertEqual(d.nur_im_programm(), ["Q"])
            self.assertEqual(d.nachholen(), ["Q"])
            self.assertEqual(d.nur_im_programm(), [])

    def start(self, code):
        """Echter Programmstart mit eigenem Benutzerordner."""
        umgebung = dict(os.environ, LOCALAPPDATA=str(self.t / "benutzer"), PYTHONPATH=str(WURZEL), PYTHONIOENCODING="utf-8")
        return subprocess.run([sys.executable, "-c", code], capture_output=True, text=True, encoding="utf-8", env=umgebung, cwd=self.t, timeout=60)

    def test_naechster_start_findet_den_ordner(self):
        zeig = "import zustand, planer, zeiten; print(zustand.CONFIG['client_id']); print(planer.PROJEKTE); print(zeiten.DATEI)"
        zeiger = self.t / "benutzer" / "Maestro Assistent AI" / "datenordner.txt"
        with mock.patch.object(d, "ZEIGER", zeiger):
            d.einrichten(str(self.ziel))
        r = self.start(zeig)
        self.assertEqual(r.stdout.split("\n")[:3], ["x", str(self.ziel / "projekte"), str(self.ziel / "daten" / "zeiten.json")], r.stderr)
        # Laufwerk weg: kein Start mit leeren Daten
        self.ziel.rename(self.t / "weg")
        r = self.start("import app; app.main()")
        self.assertEqual(r.returncode, 1, r.stderr)
        self.assertIn("nicht erreichbar", r.stdout)


if __name__ == "__main__":
    unittest.main()
