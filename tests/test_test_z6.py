import io
import os
import sys
import unittest
import zipfile

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
import aktualisieren


class UpdateSchutz(unittest.TestCase):
    def test_python_bleibt_unberuehrt(self):
        puffer = io.BytesIO()
        with zipfile.ZipFile(puffer, "w") as z:
            for n in ("app.py", "static/versionen.js", "zustand.py", "python-pfad.txt", "python/python.py", "START.bat"):
                z.writestr("x/" + n, 'VERSION = "9.9.9"')
        ziele = [rel for _, rel in aktualisieren.pruefen(puffer.getvalue())["dateien"]]
        self.assertIn("START.bat", ziele)
        self.assertNotIn("python-pfad.txt", ziele)
        self.assertFalse([z for z in ziele if z.startswith("python/")])


if __name__ == "__main__":
    unittest.main()
