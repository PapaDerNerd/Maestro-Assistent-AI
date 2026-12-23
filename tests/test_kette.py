"""Kurzfilm von Anfang an nahtlos rendern (kette.py)."""
import copy
import shutil
import subprocess
import tempfile
import unittest
from pathlib import Path
from unittest import mock

import galerie
import kette
import kontinuitaet
import nachbearbeitung
import nahtlos
import planer
import render
import schutz
import zustand
from mcp_client import MaestroFehler


def text(wer):
    return f"[Shot 1] At 00:00.000, {wer}. Final state: Harley stands. Soundscape: Quiet; no music."


def projekt():
    return dict(name="Kette", art="kurzfilm", status="wartet_auf_ok", prepared_id="v1", format="9:16", aufloesung="544x960",
                einstellungen=dict(model_type="minimax_h3_ref2va_fused_turbo", resolution="544x960"),
                prompts=[{"video_prompt": text("Harley waves")}, {"video_prompt": text("Harley nods")}, {"video_prompt": text("Harley laughs")}],
                fenster=[dict(index=i + 1, start_seconds=i, end_seconds=i + 1) for i in range(3)],
                clips_anzeige=[dict(nr=i + 1, zeit=f"{i}.0-{i + 1}.0 s") for i in range(3)],
                bilder=[dict(label="Harley", rolle="character", pfad="h.png"), dict(label="Joker", rolle="character", pfad="j.png")],
                nachdreh_verlauf=[dict(job_id="alt", clip_index=1, status="uebernommen", dateien=["alt.mp4"])])


class Maestro:
    """Jeder Auftrag ist beim ersten Nachfragen fertig und schreibt eine echte kleine Videodatei."""
    def __init__(self, ordner):
        self.ordner, self.rufe, self.jobs, self.scheitert, self.aufl, self.dauer = ordner, [], [], set(), "544x960", 1.2

    def namen(self):
        return [n for n, _ in self.rufe]

    def aufruf(self, name, daten=None, timeout=0):
        self.rufe.append((name, daten))
        if name == "get_creation_defaults":
            return {"models": [dict(model_type="minimax_h3_fused_turbo", is_downloaded=True, workflows=["video.frames"])]}
        if name == "get_creation_context":
            return dict(context_id="k", model_type="minimax_h3_fused_turbo")
        if name == "prepare_authored_generation":
            return dict(prepared_id=f"p{len(self.rufe)}", params=dict(resolution=self.aufl))
        if name == "submit_authored_generation":
            job = f"j{len(self.jobs) + 1}"
            self.jobs.append(job)
            subprocess.run(["ffmpeg", "-v", "error", "-y", "-f", "lavfi", "-i", f"color=c=0x{len(self.jobs) * 20:02x}3040:s=64x96:r=24:d={self.dauer}",
                            "-f", "lavfi", "-i", f"sine=d={self.dauer}", "-shortest", "-pix_fmt", "yuv420p", str(self.ordner / f"{job}.mp4")], check=True)
            return dict(job_id=job)
        if name == "get_job":
            j = daten["job_id"]
            return dict(status="failed", error="kaputt") if j in self.scheitert else dict(status="completed", output_files=[f"{j}.mp4"])
        if name == "execute_operation":
            pid = daten["path_params"].get("pid")
            return {"result": dict(status="failed" if pid in self.scheitert else "completed", error="kaputt" if pid in self.scheitert else None,
                                   clips=[dict(video_filename=f"{pid}.mp4")], progress={}, cancelled=True)}
        return {}


@unittest.skipUnless(shutil.which("ffmpeg"), "ffmpeg fehlt")
class KetteTest(unittest.TestCase):
    def setUp(self):
        t = tempfile.TemporaryDirectory()
        self.addCleanup(t.cleanup)
        self.ordner = Path(t.name)
        self.m = Maestro(self.ordner)
        self.p = zustand.AKTUELL
        alt = copy.deepcopy(dict(self.p))
        self.addCleanup(lambda: (self.p.clear(), self.p.update(alt)))
        self.p.clear()
        self.p.update(projekt())
        ollama = mock.Mock()
        self.einzel = []
        self.einzelclip_echt = render.einzelclip

        def einzelclip(p, ci, dauer, aufl, refiner, ohne_proben=False):
            self.assertTrue(ohne_proben)   # sonst spricht H3 den Probesatz nach
            self.einzel.append(ci)
            return dict(vorbereitet=self.m.aufruf("prepare_authored_generation"), prompt=dict(video_prompt="REF"))
        for ziel, name, wert in ((kette, "mcp", lambda: self.m), (render, "mcp", lambda: self.m), (nachbearbeitung, "mcp", lambda: self.m),
                                 (kette, "ollama", lambda: ollama), (render, "einzelclip", einzelclip), (kette, "TAKT", 0.01),
                                 (kontinuitaet, "pruefe_freigabe", mock.Mock()), (galerie, "ordner", lambda cfg: self.ordner),
                                 (planer, "PROJEKTE", self.ordner / "projekte"), (planer, "projekt_speichern", mock.Mock()),
                                 (planer, "hochladen", mock.Mock(return_value="asset:1")), (nachbearbeitung, "anfaenge_pruefen", mock.Mock(return_value={})),
                                 (schutz, "maestro_lage", mock.Mock(return_value=dict(auftraege=[], belegt=False)))):
            m = mock.patch.object(ziel, name, wert)
            m.start()
            self.addCleanup(m.stop)
        render.TEST.clear()

    def start(self, modus="pause", neu=()):
        kette.anlegen("v1", modus, list(neu))
        kette.laufen(0)

    def film(self):
        return [Path(c["datei"]).name for c in nachbearbeitung.aktuelle_clips(self.p, lambda *_: None)]

    def test_freigabe(self):
        for kw in (dict(prepared_id="v0"), dict(modus="x")):
            with self.assertRaises(MaestroFehler):
                kette.anlegen(**dict(dict(prepared_id="v1", modus="pause", neu=[]), **kw))
        self.p["status"] = "fertig"
        with self.assertRaises(MaestroFehler):
            kette.anlegen("v1", "pause", [])
        self.assertNotIn("kette", self.p)
        self.assertEqual(self.m.jobs, [])

    def test_ohne_startbild_modell_startet_nichts(self):
        self.p["einstellungen"]["model_type"] = "ltx"
        with self.assertRaises(MaestroFehler):
            kette.anlegen("v1", "pause", [])
        kette.anlegen("v1", "pause", [2, 3])   # nur Referenzclips brauchen keines

    def test_durchlauf(self):
        self.start("durch")
        self.assertEqual(self.einzel, [0])
        self.assertEqual(self.film(), ["j1.mp4", "j2.mp4", "j3.mp4"])   # die Fassung aus dem früheren Render ist weg
        self.assertEqual([v.get("anschluss_an") for v in self.p["nachdreh_verlauf"]], [None, "j1.mp4", "j2.mp4"])
        self.assertEqual((self.p["kette"]["status"], self.p["status"]), ("fertig", "fertig"))
        self.assertTrue((self.ordner / self.p["schnitte"][-1]["datei"]).is_file())
        self.assertEqual(kette.stand()["prozent"], 100)

    def test_pause_nach_jedem_clip(self):
        self.start()
        st = kette.stand()
        self.assertEqual((len(self.m.jobs), st["kette"]["status"], st["kette"]["fertig"], st["kette"]["datei"]), (1, "wartet", 1, "j1.mp4"))
        kette.laufen(kette.weiter())
        self.assertEqual((len(self.m.jobs), self.p["kette"]["clip"]), (2, 3))
        with self.assertRaises(MaestroFehler):
            kette.weiter(ab=4)
        kette.laufen(kette.weiter())
        self.assertEqual(self.film(), ["j1.mp4", "j2.mp4", "j3.mp4"])

    def test_noch_mal_loest_folgeclips(self):
        self.start("durch")
        kette.laufen(kette.weiter(ab=2, modus="pause"))
        self.assertEqual((kette.fertige(self.p), self.p["kette"]["status"], self.p["kette"]["clip"]), (2, "wartet", 3))
        self.assertEqual(self.p["nachdreh_verlauf"][-1]["anschluss_an"], "j1.mp4")
        nachbearbeitung.fassung_waehlen("j2")   # zurück zur alten Fassung: Clip 3 passt wieder
        kette.anschluss(self.p)
        self.assertEqual(self.film(), ["j1.mp4", "j2.mp4", "j3.mp4"])
        self.assertEqual(self.p["kette"]["status"], "fertig")
        ci = kette.weiter(ab=3)
        self.p["kette"]["stopp"] = True
        kette.laufen(ci)
        self.assertEqual((self.film()[2], self.p["kette"]["status"]), ("j3.mp4", "fertig"))   # der Film bleibt vollständig

    def lang(self):
        s = 124 / 24   # Länge, die H3 genau trifft
        self.m.dauer = 5.3
        self.p["fenster"] = [dict(index=i + 1, start_seconds=i * s, end_seconds=(i + 1) * s) for i in range(3)]

    def test_krumme_laenge_nur_ab_hier(self):
        self.start("durch")
        self.assertEqual(kette.stand()["kette"]["nur"], [3])
        with self.assertRaises(MaestroFehler):
            kette.weiter(ab=1, nur=True)
        self.assertEqual(self.p["status"], "fertig")

    def test_nur_ein_clip_neu(self):
        self.lang()
        self.start("durch")
        for ab, erwartet in ((1, ["j4.mp4", "j2.mp4", "j3.mp4"]), (2, ["j4.mp4", "j5.mp4", "j3.mp4"]), (1, ["j6.mp4", "j5.mp4", "j3.mp4"])):
            t = kette.prompt_fuer(ab - 1, True)
            self.assertIn("Picture 2 (from Shot 1) aligns with the 5.17-second mark", t)
            ci = kette.weiter(ab=ab, nur=True)
            st = kette.stand()
            self.assertTrue(st["kette"]["einer"])
            self.assertIn(f"lip {ab} ", st["status_de"])
            self.assertLess(st["prozent"], 96)
            kette.laufen(ci)
            self.assertFalse(kette.stand()["kette"]["einer"])
            body = [d for n, d in self.m.rufe if n == "get_creation_context"][-1]["body"]
            self.assertEqual([x["role"] for x in body["references"]], ["first frame", "last frame"])
            self.assertEqual(self.film(), erwartet)
            self.assertEqual(self.p["kette"]["status"], "fertig")
            self.assertNotIn("einzeln", self.p["kette"])
        self.assertEqual(self.einzel, [0])
        self.assertEqual(len(self.p["schnitte"]), 4)
        kette.laufen(kette.weiter(ab=3, nur=True))   # letzter Clip: normal ab dem vorigen
        self.assertEqual([x["role"] for x in [d for n, d in self.m.rufe if n == "get_creation_context"][-1]["body"]["references"]], ["first frame"])
        self.assertEqual(self.film(), ["j6.mp4", "j5.mp4", "j7.mp4"])

    def test_nur_ein_clip_mit_eigenem_prompt(self):
        self.lang()
        self.start("durch")
        neu = kette.prompt_fuer(0, True).replace("Harley waves", "Harley shrugs")
        kette.laufen(kette.weiter(ab=1, nur=True, prompt=neu))
        self.assertEqual(self.p["nachdreh_verlauf"][-1]["prompt"], neu)

    def test_neuer_einstieg_bleibt_gueltig(self):
        self.start("durch", neu=[3])
        self.assertEqual(self.einzel, [0, 2])
        kette.laufen(kette.weiter(ab=2, modus="pause"))
        self.assertEqual(self.film(), ["j1.mp4", "j4.mp4", "j3.mp4"])   # Clip 3 hängt nicht an Clip 2
        self.assertEqual(self.p["kette"]["status"], "fertig")

    def test_fehler_und_weiter(self):
        self.m.scheitert.add("j2")
        with self.assertRaises(MaestroFehler):
            self.start("durch")
        self.assertEqual((self.p["kette"]["status"], self.p["status"], kette.fertige(self.p)), ("fehler", "fertig", 1))
        self.assertIn("kaputt", kette.stand()["fehler"])
        kette.laufen(kette.weiter())
        self.assertEqual(self.film(), ["j1.mp4", "j3.mp4", "j4.mp4"])
        self.assertIsNone(kette.stand()["fehler"])

    def test_falsche_aufloesung_rendert_nicht(self):
        self.m.aufl = "960x960"
        with self.assertRaises(MaestroFehler):
            self.start()
        self.assertEqual((self.m.jobs, self.p["status"]), ([], "fehler"))

    def test_abbrechen(self):
        for quelle, op in (("referenz", "api.post_director_pipeline_by_pid_stop"), (None, "api.post_cancel_by_job_id")):
            with self.subTest(op=op):
                self.p.update(projekt())
                kette.anlegen("v1", "durch", [])
                self.p["nachdreh"] = dict(job_id="x", clip_index=0, quelle=quelle, status="rendert", start=1)
                kette.abbrechen()
                self.assertEqual(self.m.rufe[-1][1]["operation_id"], op)
                kette.laufen(0)
                self.assertEqual((self.p["kette"]["status"], self.p["status"], self.m.jobs), ("gestoppt", "fehler", []))
                self.assertNotIn("stopp", self.p["kette"])
        with self.assertRaises(MaestroFehler):
            kette.abbrechen()

    def test_nach_neustart_weiter_warten(self):
        kette.anlegen("v1", "pause", [])
        self.m.aufruf("submit_authored_generation")
        self.p.update(job_start=0, nachdreh=dict(job_id="j1", clip_index=0, quelle="referenz", status="rendert", start=1))
        self.p["nachdreh_verlauf"] = [dict(self.p["nachdreh"])]
        self.assertEqual(kette.stand()["kette"]["status"], "unterbrochen")
        kette.laufen(kette.weiter())
        self.assertEqual((self.m.jobs, kette.fertige(self.p)), (["j1"], 1))   # kein zweiter Auftrag

    def test_eigener_prompt(self):
        self.start()
        t = kette.prompt_fuer(1)
        self.assertTrue(t.startswith(nahtlos.ANKER))
        with self.assertRaises(ValueError):
            kette.weiter(prompt="quatsch")
        self.assertEqual(self.p["status"], "fertig")
        neu = t.replace("Harley nods", "Harley shrugs")
        kette.laufen(kette.weiter(prompt=neu))
        self.assertEqual(self.p["nachdreh_verlauf"][-1]["prompt"], neu)
        self.assertEqual(kette.prompt_fuer(0), self.p["prompts"][0]["video_prompt"])

    def test_prompt_eines_referenzclips(self):
        self.start()
        alt = self.p["prompts"][0]["video_prompt"]
        with self.assertRaises(MaestroFehler):
            kette.weiter(1, prompt=alt + " <d>[German] Neu</d>")
        self.assertEqual(self.p["prompts"][0]["video_prompt"], alt)
        neu = alt.replace("Harley waves", "Harley bows")
        with mock.patch.object(kontinuitaet, "pruefe_freigabe", side_effect=MaestroFehler("rot")), self.assertRaises(MaestroFehler):
            kette.weiter(1, prompt=neu)
        self.assertEqual(self.p["prompts"][0]["video_prompt"], alt)   # abgelehnt: der alte Prompt bleibt
        kette.weiter(1, prompt=neu)
        self.assertEqual(self.p["prompts"][0]["video_prompt"], neu)

    def test_neustarts(self):
        self.assertEqual(kette.neustarts(self.p), {})
        self.p["prompts"][1]["video_prompt"] = text("Harley nods. Joker enters")
        self.assertEqual(list(kette.neustarts(self.p)), [1])
        self.assertIn("Joker", kette.neustarts(self.p)[1])
        self.p["fenster"][2]["end_seconds"] = 20
        self.assertEqual(list(kette.neustarts(self.p)), [1, 2])
        with self.assertRaises(MaestroFehler):
            kette.anlegen("v1", "pause", [2])
        self.assertFalse(kette.vorschlag(dict(self.p, art="musikvideo"))["moeglich"])

    def test_stehender_gast_bleibt(self):
        p = dict(self.p, nebenfiguren={"Joker": "A lego minifigure"}, bilder=self.p["bilder"][:1],
                 prompts=[self.p["prompts"][0], {"video_prompt": text("Joker stands on a platform. Harley floats up")}])
        self.assertIn("Joker stays on a platform until the last frame. Final state:", nahtlos.startbild_prompt(p, 1))

    def test_einzelclip_ohne_stimmproben(self):
        echt = self.einzelclip_echt
        self.p["bilder"][0]["stimme"] = "h.wav"
        self.p["prompts"][0]["video_prompt"] = "[Shot 1] Harley (S1) says in the voice referenced from <Audio 1>, <d>[German] Na?</d>"
        gesehen = []

        def kontext(p):
            gesehen.append(p["bilder"][0]["stimme"])
            return dict(context_id="k")
        with mock.patch.object(render, "kontext_holen", kontext), \
                mock.patch.object(planer, "fenster_aus_kontext", lambda k: [{}]), \
                mock.patch.object(planer, "bildfelder_anpassen"), mock.patch.object(planer, "plan_bauen"), \
                mock.patch("steckbrief.alles_einfuegen", lambda t, p: t), mock.patch("prompt_sprache.pruefen", lambda *a: False):
            ohne = echt(self.p, 0, 1, "", False, ohne_proben=True)["prompt"]["video_prompt"]
            mit = echt(self.p, 0, 1, "", False)["prompt"]["video_prompt"]
        self.assertEqual(gesehen, ["", "h.wav"])
        self.assertNotIn("<Audio", ohne)
        self.assertIn("Harley (S1) says, <d>[German] Na?</d>", ohne)
        self.assertIn("<Audio 1>", mit)
        self.assertEqual(self.p["bilder"][0]["stimme"], "h.wav")   # das Projekt behält die Probe

    def test_nur_der_genannte_spricht(self):
        self.p["bilder"].append(dict(label="Batman", rolle="character", pfad="b.png"))
        self.p["prompts"][0]["video_prompt"] = text("Harley raises both arms. Batman (S1) says, <d>[German] Was wird das?</d> "
                                                    "Harley (S2) says, <d>[German] Mein Finger</d>")
        t = nahtlos.startbild_prompt(self.p, 0)
        self.assertIn("Batman speaks the first words of the clip. Until then Harley acts silently with a closed mouth. Every tagged line", t)
        self.assertLess(t.index("closed mouth"), t.index("raises both arms"))
        self.assertNotIn("first words", nahtlos.startbild_prompt(self.p, 1))   # ohne Dialog

    def test_neue_figur_steht_nicht_im_startbild(self):
        self.p["bilder"][1]["steckbrief"] = "green hair, purple suit"
        self.p["prompts"][1]["video_prompt"] = text("Harley nods. Joker enters")
        t = nahtlos.startbild_prompt(self.p, 1)
        self.assertIn("In <Picture 1>, Harley.", t)
        self.assertIn("Appearing later: Joker = green hair, purple suit.", t)


if __name__ == "__main__":
    unittest.main()
