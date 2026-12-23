"""Bildgruppen in Galerie und Bildauswahl."""
import json
import os
import tempfile
import unittest
from pathlib import Path
from unittest import mock

import bildgruppen
import planer


class BildgruppenTest(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self.tmp.cleanup)
        self.wurzel = Path(self.tmp.name) / "Musik"
        p = mock.patch.object(planer, "PROJEKTE", Path(self.tmp.name) / "projekte")
        p.start()
        self.addCleanup(p.stop)
        bildgruppen._PROJEKT.clear()

    def test_vorschlag_aus_namen(self):
        for name, soll in [("Charaktere/Bernd.png", "person"), ("Bilder/Ort_Gluehweinbude_leer.png", "ort"),
                           ("Charaktere/rote Tasse.png", "ding"), ("Bilder/IMG_1234.png", "offen"),
                           ("Bernd_Oberkoerper.png", "person"), ("Edit_this_image_wet_alley_No_people.png", "ort"),
                           (r"Bilder\\Kulissen\\a1.png", "ort"), ("GasseNacht.png", "ort")]:
            with self.subTest(name=name):
                self.assertEqual(bildgruppen.aus_namen(name), soll)

    def test_eigene_wahl_vor_projekt_vor_namen(self):
        bild = str(self.wurzel / "Charaktere" / "Gasse.png")
        self.assertEqual(bildgruppen.medien(self.wurzel, [bild])[bild], "ort")
        planer._json_speichern(planer.PROJEKTE / "A" / "projekt.json", dict(bilder=[dict(pfad=bild, rolle="object")]))
        self.assertEqual(bildgruppen.medien(self.wurzel, [bild])[bild], "ding")
        bildgruppen.setzen("medien", [bildgruppen.schluessel(self.wurzel, bild)], "person")
        self.assertEqual(bildgruppen.medien(self.wurzel, [bild])[bild], "person")
        self.assertEqual(planer.projekte_liste(), ["A"])   # Die Zuordnung im selben Ordner ist kein Projekt

    def test_projektaenderung_wird_gesehen(self):
        datei = planer.PROJEKTE / "A" / "projekt.json"
        planer._json_speichern(datei, dict(bilder=[dict(pfad="x", rolle="object")]))
        self.assertEqual(bildgruppen.aus_projekten(), {"x": "ding"})
        planer._json_speichern(datei, dict(bilder=[dict(pfad="x", rolle="scene")]))
        os.utime(datei, ns=(1, 1))
        self.assertEqual(bildgruppen.aus_projekten(), {"x": "ort"})

    def test_ausgabe_und_ungueltige_werte(self):
        bildgruppen.setzen("ausgabe", ["a.png"], "ort")
        liste = [dict(name="a.png", typ="bild"), dict(name="b.png", typ="bild"), dict(name="c.mp4", typ="video")]
        bildgruppen.ausgabe(liste)
        self.assertEqual([d.get("gruppe") for d in liste], ["ort", "offen", None])
        self.assertEqual([d.get("gruppe_fest") for d in liste], [True, False, None])
        for args in (("x", ["a"], "ort"), ("ausgabe", ["a"], "x"), ("ausgabe", "a", "ort")):
            with self.subTest(args=args), self.assertRaises(ValueError):
                bildgruppen.setzen(*args)

    def test_kaputte_datei_stoert_nicht(self):
        planer.PROJEKTE.mkdir(parents=True)
        (planer.PROJEKTE / "bildgruppen.json").write_text("[1", encoding="utf-8")
        self.assertEqual(bildgruppen.laden(), {"ausgabe": {}, "medien": {}})
        (planer.PROJEKTE / "bildgruppen.json").write_text(json.dumps({"medien": {"a": "quatsch", "b": "ort"}}), encoding="utf-8")
        self.assertEqual(bildgruppen.laden()["medien"], {"b": "ort"})


if __name__ == "__main__":
    unittest.main()
