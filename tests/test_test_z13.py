import json
import os
import sys
import tempfile
import unittest
from pathlib import Path

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
import export


class Auswahl(unittest.TestCase):
    def test_fertige_videos(self):
        with tempfile.TemporaryDirectory() as t:
            aus = Path(t)

            def lege(name, zeit, **meta):
                (aus / name).write_bytes(b"x")
                os.utime(aus / name, (zeit, zeit))
                if meta:
                    (aus / name).with_suffix(".meta.json").write_text(json.dumps(meta))

            lege("2026-12-27-16h13m14s_seed73_multiclip.mp4", 100, director_pipeline_id="P", director_artifact_kind="joined")
            lege("2026-12-27-18h42m26s_Skal_Nordlicht_neu_geschnitten.mp4", 200, director_pipeline_id="P", director_artifact_kind="joined", erstellt_von="x")
            lege("Skal_Nordlicht_final_3.mp4", 300)
            lege("Urlaub.mp4", 900)
            lege("2026-12-27-10h00m00s_seed5_clip.mp4", 400, director_pipeline_id="P", director_artifact_kind="clip")
            lege("2026-12-27-10h00m00s_seed6_ohne_info.mp4", 401)
            lege("Skal_Nordlicht_final_3_upscaled.mp4", 402)
            lege("2026_Skal_Nordlicht_export_youtube_1080p.mp4", 403, director_artifact_kind="joined", export={"format": "original"})
            lege("bild.png", 404)
            projekt = dict(name="Skal Nordlicht", job_id="P", schnitte=[dict(datei="2026-12-27-18h42m26s_Skal_Nordlicht_neu_geschnitten.mp4")])
            v = export.auswahl(dict(ausgabe_ordner=t), projekt)
            self.assertEqual([("Skal_Nordlicht_final_3.mp4", "projekt", "eigen"),
                              ("2026-12-27-18h42m26s_Skal_Nordlicht_neu_geschnitten.mp4", "projekt", "schnitt"),
                              ("2026-12-27-16h13m14s_seed73_multiclip.mp4", "projekt", "maestro"),
                              ("Urlaub.mp4", "andere", "eigen")], [(x["name"], x["gruppe"], x["art"]) for x in v])
            self.assertEqual({"andere"}, {x["gruppe"] for x in export.auswahl(dict(ausgabe_ordner=t), {})})
            self.assertEqual([], export.auswahl(dict(ausgabe_ordner=t + "/fehlt"), projekt))


if __name__ == "__main__":
    unittest.main()
