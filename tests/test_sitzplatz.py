"""Café-Test vom 23.12.2026: nummerierte Dialogzeile, Hinsetzen, Platzwechsel, beide Figuren."""
import unittest

import drehbuch
import kurzregie as k
import requisiten

CAFE = """1. Cafe zur Mittagszeit, Tante_Marie sitzt allein an einem Tisch und schaut auf ihre Kaffeetasse
2. Onkel_Bernd kommt an den Tisch, die beiden sehen sich an
Onkel_Bernd: Entschuldigung, ist hier noch frei?
3. Tante_Marie: Ja, setz dich gerne.
4. Onkel_Bernd setzt sich ihr gegenüber.
5. Reaktion: beide lächeln sich an, die Kamera fährt langsam zurück"""
N = ["Tante_Marie", "Onkel_Bernd"]


class KI:
    """Antwortet wie Ollama, nur fest."""
    ANTWORT = (("Kaffeetasse", "Tante_Marie looks at her coffee mug"), ("kommt an", "Onkel_Bernd approaches the table"),
               ("sehen sich", "Tante_Marie and Onkel_Bernd look at each other"), ("lächeln", "Tante_Marie and Onkel_Bernd smile at each other"))

    def __init__(self):
        self.fragen = []

    def json_chat(self, system, nutzer, schema, **_):
        import json
        aus = {}
        for i, t in json.loads(nutzer)["clauses"].items():
            self.fragen.append(t)
            aus[i] = dict(actions=[next(en for wort, en in self.ANTWORT if wort in t)], type="action", result="")
        return aus


class CafeTest(unittest.TestCase):
    def test_nummerierte_dialogzeile(self):
        s = drehbuch.zerlegen(CAFE, N)
        self.assertEqual(len(s), 5)
        self.assertEqual(s[2], dict(text="", dialoge=[dict(name="Tante_Marie", text="Ja, setz dich gerne.")]))
        self.assertEqual(s[4]["dialoge"], [])   # "Reaktion:" ist keine Figur
        s = drehbuch.zerlegen("1. Onkel_Bernd (frech): Na?", N)
        self.assertEqual(s[0]["dialoge"][0]["emotion"], "frech")
        # Unbekannte Namen bleiben Handlung
        self.assertEqual(drehbuch.zerlegen("1. Kamera: Schwenk nach links", N)[0]["dialoge"], [])

    def test_handlungen(self):
        ki = KI()
        liste, ruhend = k.planen(ki, dict(szenen=CAFE, namen=N))
        self.assertEqual([(a["szene"], a["en"]) for a in liste], [
            (1, "Tante_Marie looks at her coffee mug"), (2, "Onkel_Bernd approaches the table"),
            (2, "Tante_Marie and Onkel_Bernd look at each other"),
            (4, "Onkel_Bernd pulls out the empty chair opposite Tante_Marie and sits down on it"),
            (5, "Tante_Marie and Onkel_Bernd smile at each other"), (5, "The view pulls back smoothly to a wide shot of the whole scene")])
        self.assertEqual([a.get("zustand") for a in liste if a.get("zustand")],
                         ["Onkel_Bernd stands at the table", "Onkel_Bernd sits opposite Tante_Marie"])
        self.assertNotIn("setz dich", " ".join(ki.fragen))   # Rede wird nie zur Handlung
        self.assertIn("Tante_Marie und Onkel_Bernd lächeln sich an", ki.fragen)

    def test_neuer_platz(self):
        for en, soll in (("Tom approaches the table", "Tom stands at the table"), ("Tom walks over to the bar", "Tom stands at the bar"),
                         ("Tom sits down on the sofa", "Tom sits on the sofa"), ("Tom sits down", "Tom is seated"),
                         ("Tom stands up", "Tom stands upright"), ("Tom looks at the table", ""), ("Mia approaches the table", "")):
            self.assertEqual(k.neuer_platz(en, "Tom"), soll)

    def test_auftritt(self):
        p = dict(bilder=[dict(label=n, rolle="character") for n in N],
                 beats=[dict(id="B1", en="Tante_Marie looks at her mug"), dict(id="B2", en="Onkel_Bernd steps into the frame"),
                        dict(id="B3", en="Onkel_Bernd walks toward the table")],
                 beat_plan=[dict(id="B1", clip=1, takt=1), dict(id="B2", clip=2, takt=1), dict(id="B3", clip=2, takt=1)])
        self.assertEqual([requisiten.noch_draussen(p, *x) for x in ((1, 1), (2, 1), (2, 2), (3, 1))], [{"Onkel_Bernd"}, {"Onkel_Bernd"}, set(), set()])
        p["beats"].insert(0, dict(id="B0", en="Onkel_Bernd waves"))   # war schon zu sehen
        p["beat_plan"].insert(0, dict(id="B0", clip=1, takt=1))
        self.assertEqual(requisiten.noch_draussen(p, 1, 1), set())
        self.assertEqual(k.neuer_platz("Tom walks toward the table", "Tom"), "Tom stands at the table")

    def test_nur_ein_auftritt(self):
        vor = ["The camera stays steady", "Marie sits at the table", "Bernd steps into the frame", "Bernd walks toward the table"]
        self.assertEqual(requisiten.auftritt_klaeren(vor, {"Bernd"}, ["Marie"]), [
            "The camera stays steady", "At first only Marie is in the picture", "Marie sits at the table",
            "Bernd steps into the frame from the right side", "Bernd walks toward the table"])
        self.assertIn("Bernd steps into the frame from the left", requisiten.auftritt_klaeren(["Bernd steps into the frame from the left"], {"Bernd"}, []))

    def test_sitzt_schon(self):
        self.assertEqual(requisiten.sitzt_schon(["Marie sits at the table", "Tom is seated", "Bernd sits down on the sofa", "Bernd sits on the chair", "Marie looks up"],
                                                ["Bernd sits on the chair"]),
                         ["Marie is already seated at the table", "Tom is already seated", "Bernd sits down on the sofa", "Bernd sits on the chair", "Marie looks up"])

    def test_ausschnitt(self):
        self.assertTrue(requisiten.sitzt_und_steht(["Marie sits at the table", "Bernd stands at the window"]))
        self.assertFalse(requisiten.sitzt_und_steht(["Marie sits at the table", "Bernd sits opposite Marie"]))


if __name__ == "__main__":
    unittest.main()
