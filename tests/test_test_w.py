import os
import sys
import unittest

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
import cliplaenge
import drehbuch
import handlung

NAMEN = ["Suse", "Erna"]
SATZ = "Das hier ist die alte Schatzkarte von meinem Vater und wir beide finden heute den Schatz"   # 16 Wörter


def skript(zeilen=11, stumm=2, satz=SATZ):
    teile = [f"{i + 1}. Suse and Erna stand on the deck.\n{NAMEN[i % 2]}: {satz}." for i in range(zeilen)]
    return "\n".join(teile + [f"{zeilen + i + 1}. The ship sails on." for i in range(stumm)])


def film(text, dauer, beats=True, **mehr):
    p = {"art": "kurzfilm", "name": "T", "dauer": dauer, "szenen": text, "aufloesung": "704x1280",
         "modell": "minimax_h3_ref2va_pika_flex", "bilder": [{"label": n, "rolle": "character", "pfad": n} for n in NAMEN], **mehr}
    struktur = drehbuch.zerlegen(text, NAMEN)
    if beats:
        p["beats"] = [dict(id=f"B{i}", en="Suse nods", text="x", szene=i, nach=0, typ="Aktion", zeit="solo", pflicht=True, voraus=[], sekunden=1.0)
                      for i in range(1, len(struktur) + 1)]
    return p, struktur


def maestro(dauer, grenze=124):
    n = -(-round(dauer * 24) // grenze)
    return {"model_type": "minimax_h3_ref2va_pika_flex", "execution_profile": {"effective_max_frames": grenze}}, cliplaenge.fenster(n, grenze)


class ClipLaenge(unittest.TestCase):
    def pruefe(self, beats):
        p, s = film(skript(), 92, beats)
        kontext, liste = maestro(92)
        self.assertEqual(18, len(liste))   # wie im Bericht
        if beats:
            with self.assertRaises(ValueError):
                handlung.verteilen(dict(p), s, liste)
        log = []
        self.assertTrue(cliplaenge.anpassen(p, kontext, liste, s, 12, 64, log.append))
        neu = maestro(p["dauer"], p["max_shot_frames"])[1]
        self.assertTrue(cliplaenge.passt(p, s, neu))
        self.assertEqual(0, (p["max_shot_frames"] - 124) % 17)
        self.assertLessEqual(p["max_shot_frames"], 345)
        self.assertEqual(92, p["dauer_wunsch"])
        self.assertRegex(" ".join(log), "Achtung|Note")
        return p

    def test_piratenfolge_mit_handlungen(self):
        self.pruefe(True)

    def test_piratenfolge_ohne_handlungen(self):
        self.pruefe(False)

    def test_passender_plan_bleibt(self):
        p, s = film(skript(2, 0), 25, True)
        kontext, liste = maestro(25, 311)
        self.assertFalse(cliplaenge.anpassen(p, kontext, liste, s, 12, 64, lambda t: self.fail(t)))
        self.assertNotIn("max_shot_frames", p)

    def test_abschaltbar_und_nur_kurzfilm(self):
        for mehr in ({"cliplaenge": "maestro"}, {"art": "musikvideo"}):
            p, s = film(skript(), 92, True, **mehr)
            kontext, liste = maestro(92)
            self.assertFalse(cliplaenge.anpassen(p, kontext, liste, s, 12, 64, lambda t: None))

    def test_zu_lange_zeile_wird_benannt(self):
        p, s = film(skript(3, 0, SATZ + " " + SATZ + " " + SATZ), 30, True)
        kontext, liste = maestro(30)
        log = []
        self.assertFalse(cliplaenge.anpassen(p, kontext, liste, s, 12, 64, log.append))
        self.assertRegex(" ".join(log), r"(höchstens|at most) 1\d\.\d s")

    def test_dialog_landet_nicht_im_letzten_clip(self):
        text = "1. Suse and Erna stand on the deck.\n" + "\n".join(f"{NAMEN[i % 2]}: {SATZ}." for i in range(4))
        plan, warn = drehbuch.verteilen(drehbuch.zerlegen(text, NAMEN), cliplaenge.fenster(5, 124))
        self.assertEqual([1, 1, 1, 1, 0], [len(plan[i]) for i in range(1, 6)])
        self.assertTrue(warn)   # die Zeilen bleiben für 5,2 s zu lang

    def test_lange_clips(self):
        for beats in (True, False):
            p, s = film(skript(), 92, beats, cliplaenge="lang")
            kontext, liste = maestro(92)
            self.assertTrue(cliplaenge.anpassen(p, kontext, liste, s, 12, 64, lambda t: None))
            neu = maestro(p["dauer"], p["max_shot_frames"])[1]
            self.assertTrue(cliplaenge.passt(p, s, neu))
            self.assertLess(len(neu), 11)
            self.assertGreater(p["max_shot_frames"], 210)

    def test_parameter_geht_an_maestro(self):
        import planung
        from unittest.mock import Mock, patch
        m = Mock()
        m.aufruf.return_value = {"context_id": "c"}
        p = {"art": "kurzfilm", "bilder": [], "briefing": "x", "szenen": "", "dauer": 47, "max_shot_frames": 192}
        with patch.object(planung, "mcp", return_value=m), patch.object(planung, "melden"):
            planung.kontext_holen(p)
        body = [a.args[1]["body"] for a in m.aufruf.call_args_list if a.args[0] == "get_creation_context"][-1]
        self.assertEqual(192, body["params"]["director_max_shot_frames"])


if __name__ == "__main__":
    unittest.main()
