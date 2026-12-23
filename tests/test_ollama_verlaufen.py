"""Ollama verläuft sich in einer Endlosantwort (dialogplan.entwurf_fragen)."""
import unittest
from unittest import mock

import dialogplan
from ollama_client import OllamaAntwortFehler


class VerlaufenTest(unittest.TestCase):
    def setUp(self):
        self.p = dict(x=1)
        for name, wert in (("namen", {"Apfel": "", "Bar": "bar"}), ("raster", [dict(clip=1, shot=1)])):
            m = mock.patch.object(dialogplan, name, return_value=wert)
            m.start()
            self.addCleanup(m.stop)

    def test_grenzen(self):
        s = dialogplan.schema(self.p)["properties"]
        self.assertEqual({k: v["maxItems"] for k, v in s.items()}, dict(orte=6, requisiten=7, positionen=1))
        self.assertNotIn("maxItems", dialogplan.schema()["properties"]["orte"])

    def test_zweiter_versuch(self):
        ki, log = mock.Mock(), []
        ki.json_chat.side_effect = [OllamaAntwortFehler("abgeschnitten"), dict(requisiten=[], positionen=[], orte=["gut"])]
        self.assertEqual(dialogplan.entwurf_fragen(ki, self.p, "x", log.append)["orte"], ["gut"])
        self.assertEqual([c[1]["temperatur"] for c in ki.json_chat.call_args_list], [0, .4])
        self.assertLess(ki.json_chat.call_args[1]["max_ausgabe"], 2500)

    def test_ohne_antwort_weiter(self):
        ki, log = mock.Mock(), []
        ki.json_chat.side_effect = OllamaAntwortFehler("abgeschnitten")
        self.assertEqual(dialogplan.entwurf_fragen(ki, self.p, "x", log.append), dict(orte=[], requisiten=[], positionen=[]))
        self.assertEqual(len(log), 2)


if __name__ == "__main__":
    unittest.main()
