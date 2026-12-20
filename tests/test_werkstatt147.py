"""Werkstatt ohne echte Modellaufrufe und Positionsauswahl mit simuliertem Planer."""
import io
import unittest
from unittest.mock import Mock, patch
from urllib.error import HTTPError

import dialogplan
import werkstatt
from ollama_client import OllamaFehler
from mcp_client import MaestroFehler
from test_dialogplan import projekt, antwort, SOFA, BECHER


@patch("sprache.englisch", return_value=False)
class WerkstattTest(unittest.TestCase):
    def test_offline(self, _):
        mcp, ki = Mock(), Mock()
        ki.json_chat.side_effect = OllamaFehler("Ollama nicht erreichbar")
        with self.assertRaisesRegex(MaestroFehler, "Stimmbeschreibung.*nicht erreichbar.*Englisch"):
            werkstatt.stimme_pruefen(mcp, ki, {}, "A", "Eine warme Stimme", "Hallo!")
        with self.assertRaisesRegex(MaestroFehler, "Bildbeschreibung.*nicht erreichbar"):
            werkstatt.neues_bild(mcp, ki, {"medien_ordner":"."}, "A", "Ein roter Becher")
        with self.assertRaisesRegex(MaestroFehler, "Bildbeschreibung.*nicht erreichbar"):
            werkstatt._aenderung_verstehen(ki, "ein neues Kleid")
        mcp.aufruf.assert_not_called()

    def test_modell(self, _):
        def fehlend(*args, **kwargs):
            body = io.BytesIO(b'{"error":"model qwen not found"}')
            raise OllamaFehler("Ollama nicht erreichbar") from HTTPError("http://localhost",404,"Not found",{},body)
        ki = Mock()
        ki.json_chat.side_effect = fehlend
        with self.assertRaisesRegex(MaestroFehler, "Stimmbeschreibung.*Modell fehlt"):
            werkstatt.stimme_pruefen(Mock(),ki,{},"B","Tiefe Stimme","Hallo")

    def test_zweite_pruefung(self, _):
        ki = Mock()
        ki.json_chat.side_effect = [{"text":"Eine tiefe Stimme"}, OllamaFehler("Ollama nicht erreichbar")]
        with self.assertRaisesRegex(MaestroFehler, "Stimmbeschreibung.*nicht erreichbar"):
            werkstatt.stimme_pruefen(Mock(),ki,{},"B","Tiefe Stimme","Hallo")

    def test_englisch_ohne_ollama(self, _):
        mcp, ki = Mock(), Mock()
        ki.json_chat.side_effect = OllamaFehler("Ollama nicht erreichbar")
        mcp.aufruf.side_effect = [{"context_id":"K"},{"prepared_id":"P"}]*2
        with patch.dict(werkstatt.ZUSTAND,clear=True):
            for fn, args in [(werkstatt.stimme_pruefen, ("Deep warm voice","Hallo!")),
                             (werkstatt.neues_bild, ("A red cup",))]:
                z=fn(mcp,ki,{"medien_ordner":"."},"Test",*args)
                self.assertEqual(z["status"],"wartet_auf_ok")
                self.assertIn("n", z["zeitprognose"])
                self.assertNotIn("Prompt", str(z["tabelle"]))
        self.assertEqual(mcp.aufruf.call_count,4)

    def test_szene(self, _):
        p=projekt(SOFA.replace("Jan steht neben dem Sofa.",""))
        q=dialogplan.fragen(p)[0]["optionen"]
        self.assertIn("Jan sitzt auf dem Sofa",q)
        self.assertFalse(any("Theke" in s for s in q))
        p=projekt(BECHER)
        p["bilder"].append(dict(rolle="scene",label="Raum",steckbrief="A room with a window."))
        dialogplan.entwurf(p,antwort(p))
        optionen={o["en"]:o["rel"] for o in p["positionsliste"][1]["auswahl"]}
        self.assertIn("behind",optionen["counter"])
        self.assertNotIn("on",optionen["window"])
        self.assertNotIn("sofa",optionen)
