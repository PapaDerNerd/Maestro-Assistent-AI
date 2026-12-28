"""Clip nahtlos an den vorigen anschließen (Startbild)."""
import copy
import shutil
import subprocess
import tempfile
import unittest
from pathlib import Path
from unittest import mock

import eingaben_en
import nachdreh
import nahtlos
import planer
import schutz
import steckbrief

PROMPT = ("[Shot 1] At 00:00.000, Batman is in the background. Harley is in the foreground. Batman is on the left side of the frame, "
          "harley is on the right side. Stagger the characters in depth at their assigned positions, never side by side. "
          "Wide framing with full bodies and open space above. Harley wears the spare hand. Only harley moves her mouth for this line. "
          "Harley (S1) says cheekily, <d>[German] So fatman, nimm das!</d> At 00:04.000, without a cut, batman stays in place. "
          "The view pulls back smoothly to a wide shot of the whole scene. Joker laughs. Final state: batman is in the background. "
          "Vertical 9:16 portrait frame, upright and level. Soundscape: Quiet alley ambience; no music. "
          "Only the tagged lines are spoken, once each, with silence otherwise.")


def projekt():
    return dict(name="Batman", art="kurzfilm", job_id="p1", prompts=[{"video_prompt": PROMPT}] * 3,
                einstellungen=dict(model_type="minimax_h3_ref2va_fused_turbo", resolution="544x960"),
                bilder=[dict(label="harley", rolle="character", steckbrief="lego minifigure, blonde hair, pink pigtails; red jacket"),
                        dict(label="batman", rolle="character", steckbrief="lego minifigure, black cowl, black torso; black cape")],
                nebenfiguren={"Joker": "A single lego minifigure, green hair"})


class Maestro:
    def __init__(self, **antworten):
        self.rufe, self.antworten = [], antworten

    def aufruf(self, name, daten=None, timeout=0):
        self.rufe.append((name, daten))
        return self.antworten.get(name, {})

    def daten(self, name):
        return next(d for n, d in self.rufe if n == name)


def maestro():
    return Maestro(get_creation_defaults={"models": [dict(model_type="minimax_h3_fused_turbo", is_downloaded=True, workflows=["video.frames"])]},
                   get_creation_context=dict(context_id="k", model_type="minimax_h3_fused_turbo"),
                   prepare_authored_generation=dict(prepared_id="v1", params=dict(resolution="544x960")),
                   submit_authored_generation=dict(job_id="j9"))


class PromptTest(unittest.TestCase):
    def test_umschreiben(self):
        t = nahtlos.startbild_prompt(projekt(), 2)
        self.assertTrue(t.startswith(nahtlos.ANKER + "\n\nintegrated_multimodal_description: [Shot 1] "))
        for da in ("<d>[German] So fatman, nimm das!</d>", "Harley wears the spare hand.", "The camera pulls out with large amplitude",
                   "Joker = A single lego minifigure, green hair", "harley is the lego minifigure, blonde hair, pink pigtails",
                   "overall_soundscape: Quiet alley ambience.", "non_diegetic_music: N/A"):
            self.assertIn(da, t)
        for weg in ("without a cut", "Stagger", "Wide framing", "Fixed look", "identical in every clip", "red jacket", "Soundscape:", "<Audio"):
            self.assertNotIn(weg, t)

    def test_bearbeiten(self):
        p, t = projekt(), nahtlos.startbild_prompt(projekt(), 2)
        self.assertEqual(nahtlos.pruefe_prompt(p, 2, t.replace("Joker laughs.", "Joker waves.")), t.replace("Joker laughs.", "Joker waves."))
        for kaputt in (t.replace("nimm das", "nimm dies"), t.replace(nahtlos.ANKER, ""), "", t.replace("Joker laughs.", "Joker lacht laut und winkt den beiden zu.")):
            with self.subTest(kaputt=kaputt[:40]), self.assertRaises(ValueError):
                nahtlos.pruefe_prompt(p, 2, kaputt)

    def test_laengen(self):
        for sek, n in [(3, 124), (8, 192), (10.125, 243), (8.1, 209), (345 / 24, 345)]:
            self.assertEqual(nahtlos.bilder(sek), n)

    def test_stimme_in_worten(self):
        p = projekt()
        p["bilder"][0]["stimmtext"] = "a young, bright female voice"
        p["bilder"][1]["stimmtext"] = "a deep male voice"   # spricht in diesem Clip nicht
        satz = "Voices (identical in every clip): harley has a young, bright female voice. "
        einmal = steckbrief.alles_einfuegen(PROMPT, p)
        self.assertEqual(einmal.count(satz), 1)
        self.assertEqual(steckbrief.alles_einfuegen(einmal, p), einmal)
        self.assertIn("Voices: harley has a young, bright female voice.", nahtlos.startbild_prompt(p, 2))
        p["bilder"][0]["stimme"] = "x.wav"
        self.assertNotIn("Voices", steckbrief.alles_einfuegen(einmal, p))

    def test_stimme_wird_uebersetzt(self):
        client = mock.Mock()
        client.json_chat.return_value = {"english_translation": "A young, bright, cheeky female voice."}
        b = [dict(stimmtext="jung, hell, frech")]
        with mock.patch.dict(eingaben_en._CACHE, clear=True):
            eingaben_en.besetzung(client, b)
        self.assertEqual(b[0]["stimmtext"], "a young, bright, cheeky female voice")


class AblaufTest(unittest.TestCase):
    def setUp(self):
        self.p = projekt()
        self.p["_nahtlos"] = dict(clip_index=2, bild="b.png", bilder=192, vor="clip2.mp4", alt="clip3.mp4")
        for m in (mock.patch.object(planer, "hochladen", return_value="asset:1"),
                  mock.patch.object(schutz, "maestro_lage", return_value=dict(auftraege=[], belegt=False))):
            m.start()
            self.addCleanup(m.stop)

    def test_bis_zum_fertigen_auftrag(self):
        m, text = maestro(), nahtlos.startbild_prompt(self.p, 2)
        r = nahtlos.vorbereiten(m, self.p, text)
        body = m.daten("get_creation_context")["body"]
        self.assertEqual((body["workflow"], body["model_type"], body["resolution"], body["duration_seconds"]),
                         ("video.frames", "minimax_h3_fused_turbo", "544x960", 8.0))
        self.assertEqual(body["references"][0]["asset"], "asset:1")
        self.assertEqual(body["params"], {"multi_prompts_gen_type": 2, "sliding_window_size": round(body["duration_seconds"] * 24)})   # sonst rendert Maestro nur die erste Zeile
        self.assertNotIn("submit_authored_generation", [n for n, _ in m.rufe])   # Prüfen rendert nichts
        for falsch in ("", "v0"):
            with self.assertRaises(ValueError):
                nahtlos.starten(m, self.p, falsch, lambda: None)
        nd = nahtlos.starten(m, self.p, r["prepared_id"], lambda: None)
        self.assertEqual((nd["job_id"], nd["clip_index"], nd["status"], nd["vorher_datei"]), ("j9", 2, "rendert", "clip3.mp4"))
        self.assertEqual(self.p["nachdreh_verlauf"][-1]["job_id"], "j9")
        self.assertEqual(nachdreh.budget_stand(self.p, 2)["clip_benutzt"], 0)
        self.p["nachdreh_verlauf"][-1].update(status="fertig", dateien=["n.mp4"])
        self.assertIsNone(nachdreh.letzte_fassung(self.p, 2))   # sein Prompt passt nicht zum normalen Nachdreh
        with self.assertRaises(ValueError):   # läuft noch
            nahtlos.moeglich(self.p, 2)

    def test_unvollstaendiger_prompt_wird_nie_freigegeben(self):
        text = nahtlos.startbild_prompt(self.p, 2)
        gut = dict(prompt=text, multi_prompts_gen_type=2)
        for werte, ok in ((gut, True), (dict(prompt="[hidden]", multi_prompts_gen_type=2), True), ({}, True),
                          (dict(gut, multi_prompts_gen_type=0), False), (dict(gut, prompt=nahtlos.ANKER), False)):
            with self.subTest(werte=str(werte)[-60:]):
                m = maestro()
                m.antworten["prepare_authored_generation"] = dict(prepared_id="v1", prepared=dict(params=werte))
                self.p["_nahtlos"].pop("prepared_id", None)
                if ok:
                    nahtlos.vorbereiten(m, self.p, text)
                else:
                    with self.assertRaises(nahtlos.MaestroFehler):
                        nahtlos.vorbereiten(m, self.p, text)
                self.assertEqual("prepared_id" in self.p["_nahtlos"], ok)

    def test_belegt(self):
        m = maestro()
        r = nahtlos.vorbereiten(m, self.p, nahtlos.startbild_prompt(self.p, 2))
        with mock.patch.object(schutz, "maestro_lage", return_value=dict(auftraege=["x"], belegt=True)), self.assertRaises(ValueError):
            nahtlos.starten(m, self.p, r["prepared_id"], lambda: None)
        self.assertNotIn("nachdreh", self.p)

    def test_nicht_moeglich(self):
        for aendern, ci in ((dict(art="musikvideo"), 2), ({}, 0), ({}, 3), (dict(job_id=""), 2)):
            with self.subTest(aendern=aendern, ci=ci), self.assertRaises(ValueError):
                nahtlos.moeglich(dict(copy.deepcopy(self.p), **aendern), ci)

    @unittest.skipUnless(shutil.which("ffmpeg"), "ffmpeg fehlt")
    def test_letztes_sichtbares_bild(self):
        with tempfile.TemporaryDirectory() as t:
            clip = Path(t) / "a.mp4"
            # Helligkeit steigt mit der Bildnummer
            subprocess.run(["ffmpeg", "-v", "error", "-f", "lavfi", "-i", "color=black:s=64x64:r=24:d=3,format=gray,geq=lum='N*3'",
                            "-pix_fmt", "yuv420p", "-crf", "1", str(clip)], check=True)

            def hell(dauer):
                ziel = nahtlos.letztes_bild("ffmpeg", dict(datei=clip, dauer=dauer), Path(t) / "b.png")
                return subprocess.run(["ffmpeg", "-v", "error", "-i", str(ziel), "-f", "rawvideo", "-pix_fmt", "gray", "-"],
                                      capture_output=True, check=True).stdout[2000]
            self.assertAlmostEqual(hell(2.0), hell(None) - 24 * 3 * 255 / 219, delta=12)   # Bild 47 statt 71
            self.assertEqual(hell(3.0), hell(None))


if __name__ == "__main__":
    unittest.main()
