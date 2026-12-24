"""Ortsbild lesen, ohne dass sich das Bildmodell verläuft (kulisse.vorschlag)."""
import tempfile
import unittest
from pathlib import Path
from unittest import mock

import kulisse
import steckbrief
from ollama_client import Ollama, OllamaAntwortFehler


class GrenzenTest(unittest.TestCase):
    def setUp(self):
        t = tempfile.TemporaryDirectory()
        self.addCleanup(t.cleanup)
        self.o = Path(t.name)
        (self.o / "bar.jpg").write_bytes(b"x")
        m = mock.patch.object(steckbrief, "_bild_laden", return_value=("", "b64"))
        m.start()
        self.addCleanup(m.stop)

    def lesen(self, *antworten):
        ki = mock.Mock()
        ki.bild_json_chat.side_effect = list(antworten)
        return kulisse.vorschlag(dict(aktion="image", bild=str(self.o / "bar.jpg")), str(self.o), None, lambda: ki), ki

    def test_zu_viel_wird_gekuerzt(self):
        cups = dict(name="cups", aussehen="various", lage="tables", haltung="standing")
        jar = dict(name="tip jar", aussehen="white", lage="bar counter", haltung="upright")
        stage = dict(name="Stage", aussehen="dark", lage="back", haltung="")
        r, ki = self.lesen(dict(ortsplan=[dict(ding="stage", lage="back center")] + [dict(ding=f"sign {i}", lage="wall") for i in range(14)],
                                gegenstaende=[cups] * 30 + [jar, stage]))
        self.assertEqual(len(r["ortsplan"]), 10)
        self.assertEqual([g["name"] for g in r["gegenstaende"]], ["cups", "tip jar"])
        s = ki.bild_json_chat.call_args[0][3]["properties"]
        self.assertEqual((s["ortsplan"]["maxItems"], s["gegenstaende"]["maxItems"]), (10, 8))

    def test_zweiter_versuch(self):
        r, ki = self.lesen(OllamaAntwortFehler("kaputt"), dict(ortsplan=[dict(ding="stage", lage="back")], gegenstaende=[]))
        self.assertEqual((len(r["ortsplan"]), ki.bild_json_chat.call_count), (1, 2))
        ki.entladen.assert_called_once()

    def test_kurze_fehlermeldung(self):
        o = Ollama("http://x", "m")
        with mock.patch.object(o, "_post", return_value=dict(message=dict(content='{"a": [' + '"cups",' * 900))), self.assertRaises(OllamaAntwortFehler) as f:
            o.bild_json_chat("", "", [], {})
        self.assertLess(len(str(f.exception)), 260)


if __name__ == "__main__":
    unittest.main()
