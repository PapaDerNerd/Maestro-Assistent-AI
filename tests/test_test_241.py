"""Test A zu 2.4.1: Bericht vom 28.12.2026 (Test Z11, Pika Flex, 14,4-s-Clips)."""
import unittest
from unittest.mock import Mock

import drehbuch
import handlung
import kurzregie as k
import nahtlos
import steckbrief
from mcp_client import MaestroFehler

F = ["Figur 1", "Figur 2"]


def zerlegt(text, namen):
    return k.mit_subjekt(k.teilsaetze(text, namen), namen)


class Bericht(unittest.TestCase):
    def test_nummerierte_namen(self):
        self.assertEqual(["Figur 1", "Suse", "Suse_Schrubber", ""], [drehbuch.kurzname(n) for n in ("Figur 1", "Suse Schrubber", "Suse_Schrubber", "")])
        self.assertEqual([("Figur 2 looks at the bush", "Figur 2"), ("Figur 1 pulls her sword", "Figur 1")],
                         zerlegt("Figur 2 looks at the bush. Figur 1 pulls her sword.", F))
        self.assertEqual("Figur 2 looks at Figur 1", k.namen_angleichen("Figur 2 looks at Figur 1", F))
        s = drehbuch.zerlegen("1. Strand.\nFigur 1: Zeig dich.\nFigur 2: Komm raus.", F)
        self.assertEqual(F, [d["name"] for x in s for d in x["dialoge"]])

    def test_ort_und_handlung(self):
        n = ["Suse_Schrubber", "Erna_Nudelklotz"]
        for t in ("Beach with palm trees and a bush", "On the beach between the palm trees", "The pirate ship is anchored in the background"):
            self.assertTrue(k._nur_ort(t, n), t)
        for t in ("The two women walk along the beach", "The stones fall onto the chest", "Erna_Nudelklotz waves", "They dig in the sand"):
            self.assertFalse(k._nur_ort(t, n), t)

    def test_schiff_zieht_kein_schwert(self):
        n = ["Suse_Schrubber", "Erna_Nudelklotz"]
        for t in ("Suse_Schrubber kneels. The pirate ship lies at anchor. She pulls the pirate sword.",
                  "Suse_Schrubber kniet. Das Schiff liegt vor Anker, zieht das Schwert."):
            self.assertEqual("Suse_Schrubber", zerlegt(t, n)[-1][1])
        self.assertNotIn("Tom lacht", [x for x, _ in zerlegt("Tom reicht Mia den Ball. Sie lacht.", ["Tom", "Mia"])])

    def test_besetzte_figur_ist_keine_nebenfigur(self):
        p = dict(bilder=[dict(label="Figur_1", rolle="character", pfad=r"C:\Bilder\Erna_Nudelklotz.png")], beats=[],
                 konzept=dict(figuren=[dict(name="Erna Nudelklotz", beschreibung="Köchin"), dict(name="Erna", beschreibung="Köchin"),
                                       dict(name="Kapitän", beschreibung="Pirat")]))
        self.assertEqual([("Kapitän", "Pirat")], steckbrief.nebenfiguren_konzept(p))

    def test_nahtlos_lange_clips(self):
        self.assertEqual("", nahtlos.zerlegt(dict(timeline=dict(window_count=1)), 345))
        self.assertIn("10.1 s", nahtlos.zerlegt(dict(timeline=dict(window_count=2, window_frames=243)), 345))
        m = Mock(aufruf=Mock(side_effect=[dict(models=[]), dict(timeline=dict(window_count=2, window_frames=243))]))
        self.assertTrue(nahtlos.laenge_pruefen(m, dict(einstellungen=dict(resolution="704x1280")), 345))
        self.assertEqual(345, m.aufruf.call_args[0][1]["body"]["params"]["sliding_window_size"])
        m = Mock(aufruf=Mock(side_effect=[dict(models=[]), MaestroFehler("weg")]))
        self.assertEqual("", nahtlos.laenge_pruefen(m, {}, 345))

    def test_zu_wenig_text(self):
        kurz = [dict(name="Suse", text="Da läuft jemand weg. Ich höre es genau.")]
        self.assertIn("14 s", handlung.leerlauf([], kurz, 14.4))
        self.assertEqual("", handlung.leerlauf([], kurz, 5.2))
        self.assertEqual("", handlung.leerlauf([], [], 14.4))


    def test_blick_bleibt(self):
        import planer
        a, b = "Suse_Schrubber", "Erna_Nudelklotz"
        t = f"1. {a} and {b} look at the bush.\n{a}: Zeig dich, Landratte.\n{b}: Kommen Sie raus."
        p = dict(art="kurzfilm", hybrid=True, szenen=t, briefing="", format="9:16", beat_script=t, konzept=dict(motive=[], shots=[]),
                 bilder=[dict(label=x, rolle="character", pfad=x) for x in (a, b)], fenster=[dict(index=1, start_seconds=0, end_seconds=10.1)],
                 beats=[dict(id="B1", szene=1, nach=0, text="", en=f"{a} and {b} look at the bush", zeit="teil", pflicht=True, voraus=[], gast=False)])
        p["dialog_plan"] = {str(k): v for k, v in handlung.verteilen(p, handlung.struktur(p), p["fenster"]).items()}
        prompt = planer.kurzfilm_nachbearbeiten({}, p, p["fenster"][0])["video_prompt"]
        self.assertEqual(2, prompt.count("keeps the eyes on the bush while speaking"))
        self.assertNotIn("face each other", prompt)


if __name__ == "__main__":
    unittest.main()
