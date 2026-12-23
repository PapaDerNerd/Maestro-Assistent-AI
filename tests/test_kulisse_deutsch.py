"""Deutsche Lesehilfe im Ortsplan (kulisse.deutsch)."""
import tempfile
import unittest
from pathlib import Path
from unittest import mock

import kulisse


class DeutschTest(unittest.TestCase):
    def setUp(self):
        t = tempfile.TemporaryDirectory()
        self.addCleanup(t.cleanup)
        m = mock.patch.object(kulisse, "_deutsch_datei", lambda: Path(t.name) / "deutsch.json")
        m.start()
        self.addCleanup(m.stop)

    def test_uebersetzen_und_merken(self):
        ki = mock.Mock()
        ki.json_chat.return_value = {"1": "Zapfhahn aus Messing.", "2": ""}
        self.assertEqual(kulisse.deutsch(["brass beer tap"], None), {})   # beim Rendern kein Aufruf
        self.assertEqual(kulisse.deutsch(["brass beer tap", "right wall", "neben der großen Theke", ""], ki), {"brass beer tap": "Zapfhahn aus Messing"})
        self.assertNotIn("Theke", ki.json_chat.call_args[0][1])
        self.assertEqual(kulisse.deutsch(["Brass beer tap"], None), {"Brass beer tap": "Zapfhahn aus Messing"})
        self.assertEqual(ki.json_chat.call_count, 1)


if __name__ == "__main__":
    unittest.main()
