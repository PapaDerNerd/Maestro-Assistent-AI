import os
import sys
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
import papierkorb
import planer
import render
import routen_projekt


class Antwort:
    def _json(self, daten, code=200):
        self.daten, self.code = daten, code
        return True


class Url:
    query = ""

    def __init__(self, path):
        self.path = path


class Papierkorb(unittest.TestCase):
    def setUp(self):
        t = tempfile.TemporaryDirectory()
        self.addCleanup(t.cleanup)
        self.basis = Path(t.name)
        for p in (patch.object(planer, "PROJEKTE", self.basis / "projekte"), patch.object(routen_projekt, "AKTUELL", {}), patch.object(render, "TEST", {})):
            p.start()
            self.addCleanup(p.stop)
        for n in ("Film A", "Film B"):
            planer.eingaben_speichern(n, dict(name=n))

    def post(self, pfad, **body):
        h = Antwort()
        routen_projekt.post(h, Url(pfad), body)
        return h.code, h.daten

    def test_loeschen_und_zurueck(self):
        code, r = self.post("/api/projekt_loeschen", name="Film_A", bestaetigt=True)
        self.assertEqual((200, False), (code, r["offen"]))
        self.assertEqual(["Film_B"], [x["name"] for x in planer.eingaben_liste()])
        self.assertEqual(["Film_A"], [x["name"] for x in papierkorb.liste()])
        self.assertEqual(200, self.post("/api/projekt_zurueckholen", id=r["id"])[0])
        self.assertEqual("Film A", planer.eingaben_laden("Film A")["name"])
        self.assertEqual([], papierkorb.liste())

    def test_nur_mit_bestaetigung(self):
        for pfad in ("/api/projekt_loeschen", "/api/papierkorb_leeren"):
            self.assertEqual(400, self.post(pfad, name="Film_A")[0])
        self.assertEqual(2, len(planer.eingaben_liste()))

    def test_fremde_pfade(self):
        (self.basis / "config.json").write_text("{}")
        for n in ("", ".", "..", "../projekte", "../config.json", "Film A", "gibt_es_nicht", str(self.basis)):
            self.assertEqual(400, self.post("/api/projekt_loeschen", name=n, bestaetigt=True)[0], n)
        for i in ("", "..", "../../projekte/Film_A"):
            self.assertEqual(400, self.post("/api/projekt_zurueckholen", id=i)[0], i)
        self.assertEqual(2, len(planer.eingaben_liste()))

    def test_offenes_projekt(self):
        routen_projekt.AKTUELL.update(name="Film A", status="rendert")
        self.assertEqual(409, self.post("/api/projekt_loeschen", name="Film_A", bestaetigt=True)[0])
        self.assertEqual(200, self.post("/api/projekt_loeschen", name="Film_B", bestaetigt=True)[0])
        routen_projekt.AKTUELL["status"] = "fertig"
        code, r = self.post("/api/projekt_loeschen", name="Film_A", bestaetigt=True)
        self.assertEqual((200, True, {}), (code, r["offen"], routen_projekt.AKTUELL))

    def test_name_vergeben_und_zweimal(self):
        a = papierkorb.loeschen("Film_A")
        planer.eingaben_speichern("Film A", dict(name="neu"))
        with self.assertRaises(ValueError):
            papierkorb.zurueckholen(a["id"])
        b = papierkorb.loeschen("Film_A")
        self.assertNotEqual(a["id"], b["id"])
        self.assertEqual(2, len(papierkorb.liste()))

    def test_leeren(self):
        papierkorb.loeschen("Film_A")
        (papierkorb.ordner() / "Eigenes").mkdir()
        self.assertEqual((200, 1), (lambda r: (r[0], r[1]["anzahl"]))(self.post("/api/papierkorb_leeren", bestaetigt=True)))
        self.assertTrue((papierkorb.ordner() / "Eigenes").is_dir())
        self.assertEqual(["Film_B"], [x["name"] for x in planer.eingaben_liste()])


if __name__ == "__main__":
    unittest.main()
