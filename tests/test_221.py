"""Ortsplan vor der ersten Planung. Keine echten Render- oder KI-Aufrufe."""
import unittest
from unittest.mock import Mock, patch
import dialogplan, ki_regie, kulisse, planung, steckbrief
from test_dialogplan import projekt, antwort, MARKT


class KulisseTest(unittest.TestCase):
    def setUp(self):
        self.p = projekt(MARKT)
        self.p.update(kulisse_fest=True, ortsplan=[dict(ding="obelisk", lage="on the left")],
                      gegenstaende=[dict(name="the clock", aussehen="brass dial", lage="on the wall",
                                         haltung="", bild="privat.png")])

    def test_regie_und_konzept(self):
        for text in [ki_regie.kopieren(self.p)["auftrag"], dialogplan.auftrag(self.p)]:
            self.assertIn("obelisk", text)
            self.assertIn("brass dial", text)
            self.assertNotIn("privat.png", text)
        dialogplan.entwurf(self.p, antwort(self.p))
        for z in self.p["positionsliste"]:
            self.assertIn("obelisk", [o["en"] for o in z["auswahl"]])

    def test_ohne_ortsbild_bis_zur_pruefung(self):
        prompts = [dict(video_prompt="[Shot 1] At 00:00.000, A smile.")]
        with patch.object(planung, "_fertig_pruefen"), patch.object(planung, "melden"):
            planung.vorbereiten(self.p, {}, self.p["fenster"], prompts)
        text = prompts[0]["video_prompt"]
        self.assertIn("the obelisk on the left", text)
        self.assertIn("brass dial", text)
        self.assertEqual(steckbrief.alles_einfuegen(text, self.p), text)
        self.p.update(ortsplan=[], gegenstaende=[])
        self.assertNotIn("obelisk", steckbrief.alles_einfuegen(text, self.p))

    def test_uebersetzung(self):
        client = Mock()
        d = dict(self.p, aktion="translate")
        client.json_chat.return_value = kulisse.textdaten(self.p)
        d["ortsplan"] = [dict(ding="Obelisk", lage="links")]
        r = kulisse.vorschlag(d, "", lambda: client, None)
        self.assertEqual(r["ortsplan"][0]["lage"], "on the left")
        self.assertNotIn("privat.png", str(client.json_chat.call_args))
        client.json_chat.return_value["ortsplan"] = []
        with self.assertRaises(ValueError):
            kulisse.vorschlag(d, "", lambda: client, None)

    def test_bild(self):
        client = Mock()
        client.bild_json_chat.return_value = kulisse.textdaten(self.p)
        d = dict(aktion="image", bild="bild.png")
        with self.assertRaises(ValueError):
            kulisse.vorschlag(d, "andere", None, lambda: client)
        with patch.object(steckbrief, "_bild_laden", return_value=(None,"bild")):
            r = kulisse.vorschlag(d, ".", None, lambda: client)
        self.assertEqual(r["ortsplan"], self.p["ortsplan"])
        client.entladen.assert_called_once()

    def test_korrektur_ohne_verlust_des_entwurfs(self):
        import json
        self.p["formularstand"] = json.dumps(dict(ortsplan=[], name="Test"))
        with patch("planer.eingaben_laden", return_value=dict(ortsplan=[], name="Test", briefing="Neu")), \
                patch("planer.eingaben_speichern") as speichern:
            kulisse.korrektur(self.p, "ortsplan")
            neu = speichern.call_args.args[1]
            self.assertEqual(neu["briefing"], "Neu")
            self.assertEqual(neu["ortsplan"], self.p["ortsplan"])
            self.assertNotIn("briefing", json.loads(self.p["formularstand"]))
