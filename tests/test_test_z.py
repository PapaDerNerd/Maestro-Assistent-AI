import os
import sys
import unittest

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
import suno


def w(text, start):
    return [{"wort": x, "start": start + i * .4, "ende": start + i * .4 + .3} for i, x in enumerate(text.split())]


class IntroIstKeinGesang(unittest.TestCase):
    ZEILEN = [{"text": "The shields are put away, the beer is flowing fast", "abschnitt": "Verse"},
              {"text": "We survived another raid, let the night outlast", "abschnitt": "Verse"}]

    def test_falsches_wort_im_intro(self):
        z = suno.zuordnen(self.ZEILEN, w("all the try", 1.0) + w("shields are put away the beer is flowing fast", 42.1)
                          + w("we survived another raid let the night outlast", 46.0), 210)["zeilen"]
        self.assertGreater(z[0]["start"], 40)
        self.assertTrue(z[0]["sicher"] and z[1]["sicher"])

    def test_normale_pause_bleibt(self):
        z = suno.zuordnen(self.ZEILEN[:1], w("The shields are put away", 10) + w("the beer is flowing fast", 16), 60)["zeilen"]
        self.assertAlmostEqual(10, z[0]["start"], 1)
        self.assertGreater(z[0]["ende"], 17)


if __name__ == "__main__":
    unittest.main()
