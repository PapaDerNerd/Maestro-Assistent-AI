import os
import sys
import unittest
from unittest.mock import Mock

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
import dialogplan
import eingaben_en
import handlung
import kurzregie
import nahtlos
import requisiten
import steckbrief

S, E = "Suse", "Erna"


def projekt(text, **mehr):
    text += f"\n{S}: Wer da?\n{E}: Komm raus!"
    return dict(dict(szenen=text, fenster=[{"index": 1}], requisit_namen={}, konzept={}, bilder=[dict(label=n, rolle="character") for n in (S, E)],
                     dialog_plan={"1": [dict(name=S, text="Wer da?"), dict(name=E, text="Komm raus!")]}), **mehr)


class Piratenfolge(unittest.TestCase):
    def test_koerperteile(self):
        for t in ("points with one hand at the ship", "raises one left arm and a single finger", "zeigt mit einer Hand auf das Meer"):
            self.assertEqual([], [k for k in requisiten.inventar(projekt(f"1. {S} {t}."))], t)
        self.assertIn("treasure chest", requisiten.inventar(projekt(f"1. {S} opens a single treasure chest.")))

    def test_blick_ist_kein_platz(self):
        self.assertEqual({}, dialogplan.ortsangaben(f"{S} steht da und blickt ernst auf Palmen", [S]))
        self.assertEqual("in front of", dialogplan.ortsangaben(f"{S} steht vor dem Busch und schaut auf Palmen", [S])[S][1])

    def pruefe(self, text, wert):
        p = projekt(text)
        dialogplan.entwurf(p, dict(requisiten=[], positionen=[], orte=[]))
        werte = [wert if z["figur"] == S else "in the background" for z in p["positionsliste"]]
        return dialogplan.pruefen(p, dict(motive=[], positionen=werte, ortsbezug=""))["standorte"]["1"]["1"][S]

    def test_richtung(self):
        busch = f"1. {S} steht auf dem Busch."
        self.assertEqual("stands beside the bush", self.pruefe(busch, "beside the bush"))
        self.assertEqual("stands beside Erna", self.pruefe(busch, "beside Erna"))
        for wert in ("beside Suse", "beside Bernd", "on Erna"):
            with self.assertRaises(ValueError):
                self.pruefe(busch, wert)
        with self.assertRaises(ValueError):   # Möbel gibt weiter das Drehbuch vor
            self.pruefe(f"1. {S} steht hinter der Theke.", "in front of the counter")

    def test_neben_figur(self):
        k = dict(positionen=["neben Erna", "next to Erna", "links von Erna"])
        eingaben_en.konzept(Mock(json_chat=Mock(side_effect=AssertionError)), k, [S, E])
        self.assertEqual(["beside Erna", "beside Erna", "to the left of Erna"], k["positionen"])

    def test_gehalten(self):
        g = [dict(name="food basket", aussehen="a woven food basket", lage="on the sand"), dict(name="old statue", aussehen="a stone statue", lage="at the left")]
        p = projekt(f"1. {E} holds the food basket. The statue holds a lantern.", gegenstaende=g, beats=[dict(en=f"{E} presses the food basket against her body")])
        self.assertTrue(kurzregie.bewegt("food basket", p))
        korb, statue = steckbrief.gegenstaende(p)
        satz = steckbrief.dinge_satz("food basket", [korb])
        self.assertIn("a woven food basket; it exists exactly once", satz)
        self.assertNotIn("never", satz)
        self.assertFalse(statue.get("beweglich"))

    def test_blick(self):
        a = dict(id="B1", en=f"{E} looks seriously towards the bushes")
        self.assertTrue(handlung.blickwechsel(dict(beats=[a]), 1))
        self.assertTrue(handlung.abgewandt([a], [S, E]))

    def test_artikel(self):
        self.assertTrue(handlung.im_clip([f"{E} presses the single food basket against her body."], f"{E} presses the food basket against her body"))
        self.assertFalse(handlung.im_clip([f"<d>{E} jumps</d> Final state: {E} jumps."], f"{E} jumps"))

    def test_nahtlos_pika(self):
        def modell(*da):
            m = Mock(aufruf=Mock(return_value=dict(models=[dict(model_type=x, is_downloaded=True, workflows=["video.frames"]) for x in da])))
            return nahtlos.modell_fuer(m, dict(modell="minimax_h3_ref2va_pika_flex"))
        self.assertEqual("minimax_h3_fused_turbo", modell("minimax_h3_fused_turbo", "ltx2_25"))
        self.assertEqual("minimax_h3_pika_flex", modell("minimax_h3_fused_turbo", "minimax_h3_pika_flex"))
        self.assertEqual("", modell("ltx2_25"))

    def test_bushe(self):
        self.assertEqual("the bush", steckbrief.ortsplan(dict(ortsplan=[dict(ding="the bushe", lage="at the beach")]))[0]["ding"])


if __name__ == "__main__":
    unittest.main()
