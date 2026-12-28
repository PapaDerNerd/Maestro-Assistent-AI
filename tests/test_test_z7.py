import os
import shutil
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
import anfang


def prompt(*zeiten, text="Sven waits, lips closed."):
    return "[Shot 1] " + text + "".join(f" [Shot {i + 2}] At 00:{z:06.3f}, x." for i, z in enumerate(zeiten))


class UngeplanterAnfang(unittest.TestCase):
    # gemessene Schnitte aus „Skal to the Gods Nordlicht“
    def test_echte_clips(self):
        falsch = {1: ([1.167, 4.75], [4.8]), 9: ([0.083, 4.375, 8.375], [4.3, 7.4]), 14: ([0.542, 3.292, 4.708, 7.708], [3.3, 6.6]),
                  16: ([1.667], []), 21: ([0.875, 8.75], [5])}
        gut = {2: ([3.583, 6.333], [3.6]), 7: ([2.917], [2.9]), 8: ([6.708], [3, 6.4]), 10: ([3.208, 4.833, 5.542], [3.2, 6.4]), 20: ([3.167], [3]), 4: ([7.917], [5.4])}
        for nr, (z, plan) in falsch.items():
            self.assertEqual(z[0], anfang.ungeplant(z, prompt(*plan)), nr)
        for nr, (z, plan) in gut.items():
            self.assertIsNone(anfang.ungeplant(z, prompt(*plan)), nr)

    def test_weg(self):
        b = {"art": "schnitt", "laenge": 10.1}
        self.assertEqual("rueckwaerts", anfang.weg({**b, "bis": .54, "genau": .542, "schnitt_danach": 3.3}))
        self.assertEqual("strecken", anfang.weg({**b, "bis": 1.17, "genau": 1.167, "schnitt_danach": 4.75}))
        self.assertEqual("strecken", anfang.weg({**b, "bis": 1.67, "genau": 1.667, "schnitt_danach": None}))
        self.assertEqual("standbild", anfang.weg({**b, "bis": 2.5, "genau": 2.5, "schnitt_danach": 3.4}))
        self.assertEqual("rueckwaerts", anfang.weg({**b, "bis": .9, "genau": .9, "schnitt_danach": 5.0, "rede": True}))
        self.assertEqual("", anfang.filter_text({**b, "bis": 2.75, "genau": 2.75, "schnitt_danach": 7.25, "rede": True}))

    def test_ohne_prompt_wie_bisher(self):
        self.assertIsNone(anfang.befund({"roh": None, "schnitte": [1.2, 5.0], "laenge": 10}))
        self.assertEqual("schnitt", anfang.befund({"roh": {"art": "schnitt", "bis": 1.2}, "schnitte": [1.2], "laenge": 10})["art"])


@unittest.skipUnless(shutil.which("ffmpeg"), "ffmpeg fehlt")
class MitFfmpeg(unittest.TestCase):
    def test_laenge_bleibt_und_nichts_steht(self):
        with tempfile.TemporaryDirectory() as o:
            quelle = Path(o) / "a.mp4"
            subprocess.run(["ffmpeg", "-v", "error", "-y", "-f", "lavfi", "-i", "color=white:s=160x96:r=24:d=0.5", "-f", "lavfi", "-i", "testsrc2=s=160x96:r=24:d=4.5",
                            "-filter_complex", "[0:v][1:v]concat=n=2:v=1", "-pix_fmt", "yuv420p", str(quelle)], check=True)
            b = anfang.befund(anfang.messen("ffmpeg", quelle), prompt())
            self.assertAlmostEqual(.5, b["bis"], 1)
            for f in (anfang.filter_text(b, "1"), anfang.filter_text({**b, "bis": 1.0, "genau": 1.0}, "2")):
                r = subprocess.run(["ffmpeg", "-v", "error", "-i", str(quelle), "-filter_complex", f"[0:v]setpts=PTS-STARTPTS,{f}fps=24,tpad=stop_mode=clone:stop=3,"
                                    "trim=duration=5,scale=32:18,format=gray[v]", "-map", "[v]", "-f", "rawvideo", "-"], capture_output=True, check=True)
                bilder = [r.stdout[i:i + 576] for i in range(0, len(r.stdout), 576)]
                self.assertEqual(120, len(bilder))
                self.assertLess(sum(bilder[0]) / 576, 220)   # kein weißer Anfang mehr


if __name__ == "__main__":
    unittest.main()
