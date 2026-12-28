"""Startbild von Clip 1 vor dem Rendern (startbild.py)."""
import tempfile
import unittest
from pathlib import Path
from unittest import mock

import aussen
import planer
import startbild
import werkstatt
from mcp_client import MaestroFehler


class StartbildTest(unittest.TestCase):
    def setUp(self):
        t = tempfile.TemporaryDirectory()
        self.addCleanup(t.cleanup)
        self.o = Path(t.name)
        for n in ("marie", "bernd", "cafe"):
            (self.o / f"{n}.png").write_bytes(b"x")
        self.p = dict(name="Café", art="kurzfilm", status="wartet_auf_ok", prepared_id="film", format="16:9", aufloesung="960x544",
                      bilder=[dict(label="Marie", rolle="character", pfad=str(self.o / "marie.png"), steckbrief="grey wavy hair"),
                              dict(label="Bernd", rolle="character", pfad=str(self.o / "bernd.png"), steckbrief="wool blazer"),
                              dict(label="cafe", rolle="scene", pfad=str(self.o / "cafe.png"), steckbrief="cozy cafe")],
                      beats=[dict(id="B1", en="Marie looks at her mug"), dict(id="B2", en="Bernd steps into the frame")],
                      beat_plan=[dict(id="B1", clip=1, takt=1), dict(id="B2", clip=1, takt=1)],
                      prompts=[dict(video_prompt="[Shot 1] At 00:00.000, At first only Marie is in the picture. Marie is already seated at the table. "
                                    "Medium wide framing. The camera stays steady. Marie looks at her mug. Bernd steps into the frame from the right side. "
                                    "Bernd stands at the table. Only Bernd moves his mouth for this line. Bernd (S1) says, <d>[German] Hallo.</d> Final state: Marie sits.")])

    def test_nur_was_am_anfang_zu_sehen_ist(self):
        b = startbild.bauen(self.p)
        self.assertEqual([Path(x).name for x in b["bilder"]], ["cafe.png", "marie.png"])   # Ort zuerst
        self.assertEqual((b["figuren"], b["spaeter"]), (["Marie"], ["Bernd"]))
        self.assertIn("Marie is the person from the second image", b["prompt"])
        self.assertIn("Marie is already seated at the table", b["prompt"])
        self.assertIn("Remove every person who appears in the first image", b["prompt"])
        for wort in ("steps", "Bernd", "camera stays", "Hallo", "Final"):
            self.assertNotIn(wort, b["prompt"])

    def test_gaeste_behalten(self):
        t = startbild.bauen(self.p, True)["prompt"]
        self.assertIn("Keep the other people from the first image", t)
        self.assertNotIn("Remove every person", t)
        self.assertNotIn("Exactly 1 person", t)

    def test_draussen_ohne_ortsbild(self):
        self.p.update(beats=[], prompts=[dict(video_prompt=f"[Shot 1] At 00:00.000, {aussen.MARKE}. Marie and Bernd are side by side.")])
        b = startbild.bauen(self.p)
        self.assertFalse(b["ort"])
        self.assertEqual(b["figuren"], ["Marie", "Bernd"])
        self.assertIn("Marie is the person from the first image", b["prompt"])

    def test_ohne_figur(self):
        self.p["prompts"][0]["video_prompt"] = "[Shot 1] At 00:00.000, An empty street."
        with self.assertRaises(MaestroFehler):
            startbild.bauen(self.p)

    def test_auftrag_rendert_nichts_und_laesst_den_film_in_ruhe(self):
        m = mock.Mock()
        m.aufruf.side_effect = lambda name, *a, **k: dict(context_id="k", model_type="flux2_klein_9b") if name == "get_creation_context" else dict(prepared_id="bild1")
        with mock.patch.object(planer, "hochladen", side_effect=lambda mcp, pfad, melden=None: pfad.name), mock.patch.dict(werkstatt.ZUSTAND, clear=True):
            e = startbild.pruefen(m, dict(medien_ordner=str(self.o)), self.p)
        body = m.aufruf.call_args_list[0][0][1]["body"]
        self.assertEqual([(r["asset"], r["role"]) for r in body["references"]], [("cafe.png", "location"), ("marie.png", "character")])
        self.assertEqual((body["workflow"], body["params"], body["resolution"]), ("image.edit", {"video_prompt_type": "KI", "image_prompt_type": ""}, "1024x576"))
        self.assertNotIn("submit_authored_generation", [c[0][0] for c in m.aufruf.call_args_list])
        self.assertEqual((e["prepared_id"], self.p["prepared_id"], self.p["status"]), ("bild1", "film", "wartet_auf_ok"))


if __name__ == "__main__":
    unittest.main()
