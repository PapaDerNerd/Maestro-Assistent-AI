import os
import sys
import unittest

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
import dialogplan
import dynamik

SZENE = ("Bernd steht hinter einem Holztisch und zeigt auf den leeren Teller auf dem Tisch. Dino sitzt auf dem Tisch und schaut zu Bernd hoch, "
         "bunte Zuckerstreusel kleben an seiner Schnauze.")


def projekt():
    return dict(art="kurzfilm", name="x", briefing="", szenen="1. " + SZENE + "\nBernd: Wer war das?\nDino: Keine Ahnung.", fenster=[dict(index=1)],
                requisit_namen={}, konzept={}, bilder=[dict(label=n, rolle="character", steckbrief="x") for n in ("Bernd", "Dino")],
                dialog_plan={"1": [dict(name="Bernd", text="Wer war das?"), dict(name="Dino", text="Keine Ahnung.")]})


class Ollama:
    modell = "qwen3:8b"

    def __init__(self, vor, en):
        self.vor, self.en, self.aufrufe = vor, en, []

    def json_chat(self, system, nutzer, form, **_):
        felder = form["properties"]
        if "bogen" in felder:
            return dict(bogen="Verhör.")
        if "en" in felder:
            self.aufrufe.append(nutzer)
            return dict(en=self.en)
        return dict(regie=[dict(nr=1, vor=self.vor, nach="", kamera="", gast=False, hinweis="")])


class Regie(unittest.TestCase):
    def planen(self, *a):
        o = Ollama(*a)
        return dynamik.planen(projekt(), o, dict(vram_gb=8), lambda _: None)["regie"][0], o

    def test_deutsch_wird_uebersetzt(self):
        z, o = self.planen("Bernd steht da und zeigt auf den leeren Teller.", "Bernd stands there and points at the empty plate.")
        self.assertEqual("Bernd points at the empty plate", z["vor"])
        self.assertEqual("", z["hinweis"])
        self.assertEqual(1, len(o.aufrufe))

    def test_englisch_ohne_zusatzfrage(self):
        z, o = self.planen("Bernd points at the empty plate.", "x")
        self.assertEqual("Bernd points at the empty plate", z["vor"])
        self.assertFalse(o.aufrufe)

    def test_uebersetzung_bleibt_deutsch(self):
        z, _ = self.planen("Bernd zeigt auf den leeren Teller.", "Bernd zeigt auf den leeren Teller.")
        self.assertEqual("", z["vor"])
        self.assertIn("zeigt auf", z["hinweis"])

    def test_ohne_platz(self):
        n = ["Bernd", "Dino"]
        self.assertEqual("Bernd points at the plate. Dino looks innocently up at Bernd, colorful sugar sprinkles stuck to his snout.", dynamik.ohne_platz(
            "Bernd stands behind the wooden table and points at the plate. Dino sits on the table next to the plate and looks innocently up at Bernd, colorful sugar sprinkles stuck to his snout.", n))
        self.assertEqual("", dynamik.ohne_platz("Bernd sits at the table. Dino is seated at the table.", n))
        for t in ("Bernd sits down on the chair and laughs.", "Dino stands up.", "Dino jumps down and runs to the door."):
            self.assertIn(t.split()[-1], dynamik.ohne_platz(t, n), t)
        self.assertEqual("Dino stands up.", dynamik.ohne_platz("Dino stands up.", n))
        self.assertEqual("Bernd sits down on the chair and laughs.", dynamik.ohne_platz("Bernd sits down on the chair and laughs.", n))

    def test_hinweis_ohne_technik(self):
        self.assertEqual("Teller im Blick behalten.", dynamik.ohne_technik(
            "Static locked-off camera at eye level. Teller im Blick behalten. Final state: the plate rests on the table, Bernd remains in place."))
        self.assertEqual("", dynamik.ohne_technik(""))

    def test_hinweis_streusel(self):
        p = projekt()
        dialogplan.entwurf(p, dict(requisiten=[], positionen=[], orte=[], bogen="", regie=[dict(nr=1, vor="", nach="", gast=False, kamera="", hinweis="")]))
        self.assertIn("Zuckerstreusel", p["dynamik"]["regie"][0]["hinweis"])


class AlterPlan(unittest.TestCase):
    """Update-Test 2.3.1 auf 2.4.0: Ein Plan ohne die neuen Felder gilt nicht als geändert."""

    def test_felder_gleich(self):
        import json
        import re
        from pathlib import Path
        import planung
        html = (Path(__file__).resolve().parent.parent / "static/index.html").read_text(encoding="utf-8")
        js = dict(re.findall(r"(\w+):'([^']*)'", re.search(r"const NEUE_FELDER = \{([^}]*)\}", html)[1]))
        self.assertEqual(planung.NEUE_FELDER, js)

    def test_look_aendern(self):
        import json
        from unittest.mock import patch
        import planer
        import planung
        alt = dict(name="Alt", art="kurzfilm", stil="")
        for extra, ok in ((planung.NEUE_FELDER, True), (dict(planung.NEUE_FELDER, licht="aus"), False)):
            p = dict(name="Alt", formularstand=json.dumps(alt), prompts=[dict(video_prompt="x")], clips_anzeige=[dict(video_prompt="x")], plan={})
            with patch.object(planung, "AKTUELL", p), patch.object(planer, "projekt_speichern"), patch.object(planer, "eingaben_speichern"):
                lauf = lambda: planung.variante(dict(daten=dict(alt, **extra), basis=json.dumps(alt)), False)
                if ok:
                    lauf()
                    self.assertEqual("an", json.loads(p["formularstand"])["licht"])
                else:
                    with self.assertRaises(ValueError):
                        lauf()


if __name__ == "__main__":
    unittest.main()
