import os
import unittest

SEITE = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "static", "index.html")


class ProjektOeffnen(unittest.TestCase):
    def test_automatisch_und_modell_kommen_zurueck(self):
        with open(SEITE, encoding="utf-8") as f:
            s = f.read()
        self.assertNotIn("if (d.aufloesung) $('aufloesung')", s)   # leer = Automatisch ging sonst verloren
        self.assertIn("wertBehalten('aufloesung', d.aufloesung)", s)
        self.assertIn("wertBehalten('modell', d.modell)", s)


if __name__ == "__main__":
    unittest.main()
