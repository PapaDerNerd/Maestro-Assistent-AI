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


    def test_regie_im_dialog(self):
        s = drehbuch.zerlegen("1. Bar.\nSven (rufend): Schwach… aber hell. (sieht Rick an) Morgen!\nRick: (lacht)\nRick: Um 8 (20) Uhr.", ["Rick", "Sven"])
        self.assertEqual(["Schwach… aber hell. Morgen!", "Um 8 (20) Uhr."], [d["text"] for d in s[0]["dialoge"]])
        self.assertEqual("rufend", s[0]["dialoge"][0]["emotion"])

    def test_begriffe(self):
        from prompt_sprache import begriffe
        self.assertEqual("Rick gives Sven a burning handheld sparkler", begriffe("eine brennende Wunderkerze", "Rick gives Sven a burning wonder candle"))
        self.assertEqual("two handheld sparklers", begriffe("zwei Wunderkerzen", "two sparklers"))
        self.assertEqual("lights a small tabletop firework fountain", begriffe("eine winzige Tischfontäne", "lights a tiny table fountain"))
        self.assertEqual("a candle", begriffe("eine Kerze", "a candle"))
        self.assertEqual("a candle and a sparkler", begriffe("eine Kerze und eine Wunderkerze", "a candle and a sparkler"))
        self.assertEqual("a handheld sparkler", begriffe("Wunderkerze", begriffe("Wunderkerze", "a miracle candle")))

    def test_abgebrochene_verbindung_ist_still(self):
        import contextlib
        import io
        import app
        for fehler, still in ((ConnectionAbortedError(10053, "weg"), True), (ValueError("echt"), False)):
            aus = io.StringIO()
            with contextlib.redirect_stderr(aus):
                try:
                    raise fehler
                except Exception:
                    app.Server.handle_error(Mock(spec=app.Server) if still else object.__new__(app.Server), None, ("127.0.0.1", 1))
            self.assertEqual(still, not aus.getvalue())

    def test_maestro_nicht_gestartet(self):
        from mcp_client import MCPClient
        m = MCPClient.__new__(MCPClient)
        m.starten = Mock()
        m._anfrage = Mock(return_value=dict(isError=True, content=[dict(type="text", text="Error executing tool x: Maestro is stopped or not ready. Inspect")]))
        with self.assertRaises(MaestroFehler) as e:
            m.aufruf("x")
        self.assertIn("Pinokio", str(e.exception))

    def test_deutsch_vor_clip_1(self):
        import kette
        from unittest.mock import patch
        prompt = nahtlos.ANKER + "\n\nintegrated_multimodal_description: [Shot 1] {} Suse (S1) says, <d>[German] Leer.</d>"
        p = dict(bilder=[dict(label="Suse", rolle="character", pfad="")], prompts=[dict(video_prompt="<d>[German] Leer.</d>")] * 3)
        texte = {1: prompt.format("Suse looks at the bush."), 2: prompt.format("Das Schiff liegt im Hintergrund.")}
        with patch.object(nahtlos, "startbild_prompt", side_effect=lambda _, ci: texte[ci]), patch.object(kette, "melden"):
            ki = Mock(json_chat=Mock(return_value=dict(texte=["The ship lies in the background."])))
            with patch.object(kette, "ollama", return_value=ki):
                neu = kette.sprache_vorab(p, [1, 2])
            self.assertEqual(["2"], list(neu))
            self.assertIn("The ship lies in the background.", neu["2"])
            self.assertIn("<d>[German] Leer.</d>", neu["2"])
            with patch.object(kette, "ollama", return_value=Mock(json_chat=Mock(return_value={}))), self.assertRaises(MaestroFehler) as e:
                kette.sprache_vorab(p, [1, 2])
        self.assertIn("Clip 3", str(e.exception))
        self.assertIn("Das Schiff liegt im Hintergrund", str(e.exception))

    def test_zu_wenig_text_passend(self):
        rede = [dict(name="Suse", text="Da läuft jemand weg. Ich höre es genau, Suse, dort zwischen den Palmen.")]
        self.assertEqual("", handlung.leerlauf([], rede, 10.1, True))
        self.assertTrue(handlung.leerlauf([], rede, 14.4))
        self.assertNotEqual(handlung.leerlauf([], rede, 14.4), handlung.leerlauf([], rede, 14.4, True))

    def test_renderzeit_nach_groesse(self):
        import tempfile
        from pathlib import Path
        from unittest.mock import patch
        import planer
        f = [dict(duration_frames=240)]
        with tempfile.TemporaryDirectory() as d, patch.object(planer, "STATS_DATEI", Path(d) / "r.json"):
            planer.renderzeit_merken(240, 240, "544x960", "h3")
            self.assertIn("ca. 4 Minuten", planer.renderzeit_schaetzen(f, 1.0, "544x960", "h3"))
            self.assertIn("ca. 7 Minuten", planer.renderzeit_schaetzen(f, 1.0, "704x1280", "h3"))
            planer.renderzeit_merken(600, 240, "704x1280", "h3")
            self.assertIn("ca. 10 Minuten", planer.renderzeit_schaetzen(f, 1.0, "704x1280", "h3"))
            self.assertIn("ca. 4 Minuten", planer.renderzeit_schaetzen(f, 1.0, "544x960", "h3"))

    def test_verteilte_bewegung_sperrt_nicht(self):
        import kontinuitaet
        import planer
        a, b = "Suse", "Erna"
        t = f"1. {a} compares the map.\n{b}: Gibt es was zu essen?"
        p = dict(art="kurzfilm", hybrid=True, szenen=t, briefing="", format="9:16", beat_script=t, konzept=dict(motive=[], shots=[]),
                 bilder=[dict(label=x, rolle="character", pfad=x) for x in (a, b)], fenster=[dict(index=1, start_seconds=0, end_seconds=10.1)],
                 beats=[dict(id="B1", szene=1, nach=0, text="x", en=f"{a} looks at the map. {a} looks at the footprints", zeit="teil", pflicht=True, voraus=[], gast=False)])
        p["dialog_plan"] = {str(k): v for k, v in handlung.verteilen(p, handlung.struktur(p), p["fenster"]).items()}
        handlung.budget(p)
        prompt = planer.kurzfilm_nachbearbeiten({}, p, p["fenster"][0])["video_prompt"]
        stufen = lambda x: [w["stufe"] for w in kontinuitaet.bericht(p, 1, x)["hinweise"] if "B1" in str(w)]
        self.assertEqual([], stufen(prompt))
        self.assertNotIn("rot", stufen(prompt.replace(f"{a} looks at the map.", f"{a} looks at the map. {b} smiles.")))
        self.assertIn("rot", stufen(prompt.replace(f"{a} looks at the map.", "")))

    def test_wunderkerze_wird_uebergeben(self):
        import bewegung
        import kontinuitaet
        import planer
        from unittest.mock import patch
        en = {"Rick nimmt eine brennende Wunderkerze von der Theke": "Rick takes a burning wonder candle from the counter",
              "Rick drückt Sven die Wunderkerze in die Hand": "Rick pushes the wonder candle into Sven's hand",
              "Sven starrt sie ehrfürchtig an": "Sven stares at the wonder candle reverently", "Rick dreht sich um": "Rick turns his head",
              "Auf der Theke sprüht eine winzige Tischfontäne Funken": "The table fountain sprays tiny table fountain sparks"}
        t = ("1. Rick nimmt eine brennende Wunderkerze von der Theke. Rick drückt Sven die Wunderkerze in die Hand. Sven starrt sie ehrfürchtig an.\n"
             "Rick: Hier, dein neues Schwert.\n2. Auf der Theke sprüht eine winzige Tischfontäne Funken. Rick dreht sich um.\nRick: Tschüss.")
        namen = {"Wunderkerze": "wonder candle", "Funken": "sparks"}
        p = dict(art="kurzfilm", hybrid=True, szenen=t, briefing="", format="9:16", beat_script=t, requisit_namen=dict(namen), konzept=dict(motive=[], shots=[]),
                 bilder=[dict(label=x, rolle="character", pfad=x) for x in ("Rick", "Sven")], fenster=[dict(index=1, start_seconds=0, end_seconds=10.1), dict(index=2, start_seconds=10.1, end_seconds=20.2)])
        with patch.object(bewegung, "frage", side_effect=lambda c, s, d, f, l: {i: dict(actions=[en[x]], type="action", result="") for i, x in d["clauses"].items()}):
            p["beats"] = k.planen(Mock(), p)[0]
        self.assertEqual({"Wunderkerze": "burning handheld sparkler"}, p["requisit_namen"])
        self.assertIn("The small tabletop firework fountain sprays sparks on the counter", [b["en"] for b in p["beats"]])
        self.assertIn("Rick turns around", [b["en"] for b in p["beats"]])
        p["dialog_plan"] = {str(a): b for a, b in handlung.verteilen(p, handlung.struktur(p), p["fenster"]).items()}
        handlung.budget(p)
        x = planer.kurzfilm_nachbearbeiten({}, p, p["fenster"][0])["video_prompt"]
        self.assertIn("Rick takes the single burning handheld sparkler from the counter", x)
        self.assertIn("Sven holds the single burning handheld sparkler", x.split("Final state:")[1])
        self.assertEqual([], [h for h in kontinuitaet.bericht(p, 1, x)["hinweise"] if h["stufe"] == "rot"])

    def test_alte_liste_wird_nachgezogen(self):
        from prompt_sprache import projekt_begriffe
        p = dict(szenen="1. Rick hebt die Wunderkerze.", requisit_namen={"Wunderkerze": "wonder candle", "Becher": "cup"}, bilder=[],
                 beats=[dict(id="B1", szene=1, en="Rick lifts the wonder candle")])
        projekt_begriffe(p)
        projekt_begriffe(p)
        self.assertEqual("Rick lifts the handheld sparkler", p["beats"][0]["en"])
        self.assertEqual({"Wunderkerze": "handheld sparkler", "Becher": "cup"}, p["requisit_namen"])

    def test_dateiname(self):
        for pfad, soll in ((r"C:\B\Suse_Schrubber_ Singlevorlage_00_5.png", "Suse_Schrubber"), ("x/Erna_Nudelklotz.png", "Erna_Nudelklotz"),
                           ("Tom Meier.jpg", "Tom Meier"), ("ChatGPT Image 3.png", ""), ("IMG_2231.jpg", ""), ("", "")):
            self.assertEqual(soll, steckbrief.dateiname(pfad))

    def test_zwei_namen(self):
        p = dict(szenen="1. Suse_Schrubber zeigt auf den Busch.\nFigur_2: Zeig dich.",
                 bilder=[dict(label="Figur_2", rolle="character", pfad="Suse_Schrubber_00.png"), dict(label="Tom", rolle="character", pfad="Tom.png")])
        self.assertEqual([("Suse_Schrubber", "Figur_2")], steckbrief.doppelte_namen(p))
        p["bilder"][0]["label"] = "Suse_Schrubber"
        self.assertEqual([], steckbrief.doppelte_namen(p))
        p["bilder"][0]["label"] = "Suse"
        self.assertEqual([], steckbrief.doppelte_namen(p))

    def test_kulisse_im_prompt(self):
        b = [dict(label="Suse", rolle="character", pfad="")]
        p = dict(szenen="", briefing="", bilder=b)
        t = "Outdoors on the beach, fresh footprints in the sand, the pirate ship lies at anchor in the water, Suse opens the empty chest"
        self.assertEqual(["This clip takes place outdoors on the beach, fresh footprints in the sand",
                          "Also visible: the pirate ship lies at anchor in the water"], k.kulisse_satz(p, t))
        p.update(szenen="1. Das Schiff liegt im Hintergrund vor Anker. Suse winkt.")
        ki = Mock(json_chat=Mock(return_value=dict(english_translation="The ship lies at anchor in the background")))
        k.kulissen_uebersetzen(p, ki)
        self.assertEqual(["Also visible: the ship lies at anchor in the background"], k.kulisse_satz(p, p["szenen"][3:]))
        self.assertEqual([], k.kulisse_satz(p, "Suse winkt und lacht."))

    def test_zeigen_ist_blick(self):
        self.assertTrue(handlung.abgewandt([dict(id="B1", en="Suse points the pirate sword towards the bushes")], ["Suse", "Erna"]))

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



class OrtswechselOhneOrtsbild(unittest.TestCase):
    def clip(self, ort, ende):
        return {"video_prompt": f"[Shot 1] {ort} Medium shot. Tom sings. Final state: {ende}."}

    def test_fester_gegenstand_nur_wo_genannt(self):
        import steckbrief as s
        projekt = {"kulisse_fest": True, "gegenstaende": [{"name": "the alarm clock", "aussehen": "a single red alarm clock", "lage": "stands on the left side of the table"}],
                   "bilder": [{"label": "Tom", "rolle": "character", "steckbrief": "brown hair"}]}
        self.assertIn(s.MARKE_DINGE, s.alles_einfuegen("[Shot 1] Tom looks at the alarm clock.", projekt))
        self.assertNotIn(s.MARKE_DINGE, s.alles_einfuegen("[Shot 1] Tom runs across the hill.", projekt))

    def test_uebergabe_nur_am_selben_ort(self):
        import steckbrief as s
        projekt = {"bilder": [{"label": "Tom", "rolle": "character", "steckbrief": "brown hair"}]}
        kueche = "A small lived-in kitchen in cool grey morning light: a wooden table in the center, a tall window on the left."
        huegel = "A wide open green hilltop under bright warm sunlight, a blue sky and distant mountains."
        p = [self.clip(kueche, "Tom stands at the table"), self.clip(kueche, "Tom stands in the doorway"),
             self.clip(huegel, "Tom runs"), {"video_prompt": "[Shot 1] Tom jumps. Final state: Tom stands."}]
        s.uebergaben_alle(p, projekt)
        self.assertEqual([s.MARKE_START in x["video_prompt"] for x in p], [False, True, False, True])


class Musikstile(unittest.TestCase):
    def test_bausteine_neutral_und_regie_nur_im_plan(self):
        import re
        import stil
        self.assertEqual(len(stil.MUSIK), 11)
        for k, v in stil.MUSIK.items():
            self.assertEqual(stil.GENRES[k], v[:4])
            self.assertNotRegex(v[3], r"(?i)\b(neon|lasers?|strobe\w*|spotlights?|stage|microphone|guitar|lights?)\b")
            self.assertNotIn(". ", v[3])
        p = {"stil": {"genres": ["musical"], "look": ""}}
        self.assertNotIn("choreography", stil.satz(p))
        self.assertIn("synchronized group choreography", stil.anweisung(p))
        self.assertIn("Choreografie", stil.briefing_text(p))
        self.assertNotIn("DIRECTION", stil.anweisung({"stil": {"genres": ["krimi"]}}))

    def test_seite_kennt_dieselben_stile(self):
        import re
        from pathlib import Path
        import stil
        seite = (Path(__file__).resolve().parent.parent / "static" / "index.html").read_text(encoding="utf-8")
        block = seite.split("const STIL_MUSIK = [", 1)[1].split("];", 1)[0]
        self.assertEqual(re.findall(r"^\s*\['(\w+)'", block, re.M) or re.findall(r"\['(\w+)','", block), list(stil.MUSIK))


class WerSingt(unittest.TestCase):
    """Zeiten aus „Nothing Is Impossible“ (29.12.2026)."""
    def projekt(self, stil=("musical",), **rollen):
        z = lambda typ, a, e, sicher=True: {"typ": typ, "start": a, "ende": e, "sicher": sicher}
        return {"art": "musikvideo", "stil": {"genres": list(stil)},
                "bilder": [{"label": n, "rolle": "character", "steckbrief": "x", "beschreibung": b, "singt": rollen.get(n, "")}
                           for n, b in (("Tom", "Sänger"), ("Rick", "Freund"), ("Lena", "Gitarristin"))],
                "suno": {"abschnitte": [{"typ": "Verse", "zeilen": ["a"]}, {"typ": "Chorus", "zeilen": ["b"]}, {"typ": "Bridge", "zeilen": ["c"]},
                                        {"typ": "Instrumental", "zeilen": []}, {"typ": "Chorus", "zeilen": ["d"]}]},
                "ausrichtung": {"zeilen": [z("Verse", 31, 40), z("Chorus", 49, 61), z("Bridge", 152, 169.5), z("Chorus", 182.8, 187)]}}

    def f(self, a, e):
        return {"index": 1, "start_seconds": a, "end_seconds": e}

    def test_rollen(self):
        import singen
        self.assertEqual(singen.rollen(self.projekt()), {"Tom": "haupt", "Rick": "refrain", "Lena": "refrain"})
        self.assertEqual(singen.rollen(self.projekt(("ballade",))), {"Tom": "haupt", "Rick": "nein", "Lena": "nein"})
        self.assertEqual(singen.rollen(self.projekt(Lena="instrument"))["Lena"], "instrument")
        self.assertEqual(singen.rollen(self.projekt(())), {})                       # ohne Stil und Wahl wie bisher
        self.assertEqual(singen.rollen(self.projekt((), Rick="haupt")), {"Rick": "haupt", "Tom": "nein", "Lena": "nein"})
        self.assertEqual(singen.rollen({**self.projekt(), "art": "kurzfilm"}), {})
        self.assertEqual(singen.rollen({**self.projekt(), "videoart": "buehne"}), {})

    def test_lage(self):
        import singen
        p = self.projekt()
        self.assertEqual([singen.lage(p, self.f(*t))[0] for t in ((0, 10), (30, 40), (50, 60), (171.5, 181.7))],
                         ["unbekannt", "gesang", "refrain", "instrumental"])
        p["stimme_zeiten"] = [[12, 40], [49, 82]]                                   # gemessen: der Refrain läuft ohne erkannten Text weiter
        p["shot_infos"] = [{"nr": 1, "suno_abschnitt": "Chorus 1 (instrumental)"}]
        self.assertEqual(singen.lage(p, self.f(70, 80))[0], "refrain")
        self.assertEqual(singen.lage(p, self.f(0, 10))[0], "instrumental")
        p["shot_infos"] = []
        self.assertEqual(singen.lage(p, self.f(10, 20)), ("gesang", True))         # 2 s Pause am Anfang

    def test_saetze_und_wiederholbar(self):
        import steckbrief as s
        p = self.projekt()
        text = "[Shot 1] Medium shot. Tom, Rick and Lena dance. Final state: Tom, Rick and Lena stand. [Shot 2] At 00:05.000, Tom smiles. Final state: x."
        clips = [{"video_prompt": text} for _ in range(3)]
        fenster = [self.f(30, 40), self.f(50, 60), self.f(171.5, 181.7)]
        s.gesang_alle(clips, fenster, p)
        a, b, c = (x["video_prompt"] for x in clips)
        self.assertIn("Lip-sync: Tom sings the words", a)
        self.assertIn("Rick and Lena keep relaxed closed lips", a)
        self.assertIn("Lip-sync: Tom, Rick and Lena sing the words", b)
        self.assertIn("this part is instrumental, Tom, Rick and Lena keep relaxed closed lips", c)
        self.assertLess(a.index("Lip-sync:"), a.index("Final state:"))
        self.assertEqual(a.count("Motion:"), 1)
        s.gesang_alle(clips, fenster, p)
        self.assertEqual([x["video_prompt"] for x in clips], [a, b, c])
        self.assertEqual(s._alten_satz_weg(a), text)
        neu = s.alles_einfuegen(a, p)                                              # Testclip und Nachdreh
        self.assertEqual((neu.count("Lip-sync: Tom sings"), neu.count("Motion:")), (1, 1))
        self.assertEqual(s.alles_einfuegen(neu, p), neu)
        ruhig = [{"video_prompt": text}]
        s.gesang_alle(ruhig, fenster[:1], self.projekt(("ballade",)))
        self.assertNotIn("Motion:", ruhig[0]["video_prompt"])

    def test_hinweis_bei_widerspruch(self):
        import singen
        p = self.projekt(("ballade",))
        self.assertEqual(len(singen.hinweise(p, self.f(50, 60), "[Shot 1] Rick sings loudly. Tom sings.")), 1)
        self.assertEqual(len(singen.hinweise(p, self.f(171.5, 181.7), "[Shot 1] Tom sings.")), 1)
        self.assertEqual(singen.hinweise(p, self.f(50, 60), "[Shot 1] Rick smiles and Tom sings."), [])
        self.assertIn("VOCAL ROLES", __import__("planer").figuren_text(p))


class EigenerTisch(unittest.TestCase):
    def test_kein_zweiter_tisch(self):
        import steckbrief as s
        genau = "[Shot 1] A small kitchen: a small rectangular light oak table with exactly one chair behind it. Tom sits. Final state: x."
        p = [{"video_prompt": genau}]
        self.assertEqual(s.moebel_alle(p, {"bilder": []}), [])
        self.assertEqual(p[0]["video_prompt"], genau)
        p = [{"video_prompt": "[Shot 1] Tom sits on a chair at the table. Final state: x."}]
        self.assertTrue(s.moebel_alle(p, {"bilder": []}))


class Bildmodell(unittest.TestCase):
    def mcp(self):
        m = Mock()
        m.aufruf.side_effect = lambda name, *a, **k: {"context_id": "K", "model_type": "x"} if name == "get_creation_context" else {"prepared_id": "P"}
        return m

    def koerper(self, m):
        return next(c.args[1]["body"] for c in m.aufruf.call_args_list if c.args[0] == "get_creation_context")

    def test_auswahl_kommt_an(self):
        from unittest.mock import patch
        import werkstatt
        for wert, soll in (("", None), ("z_image", "z_image"), ("böse; id", None)):
            m = self.mcp()
            with patch.object(werkstatt, "_check", side_effect=lambda o, c, a: c.update(prompt_de="x")), patch.object(werkstatt, "_direkt", return_value=True):
                werkstatt.neues_bild(m, Mock(), {"medien_ordner": ".", "maestro_bild_erzeugen": wert, "maestro_bild_bearbeiten": "falsch"}, "A", "A red mug")
            self.assertEqual(self.koerper(m).get("model_type"), soll)

    def test_vorlagen_und_fehler(self):
        import planer
        import werkstatt
        self.assertEqual(planer.bildvorlagen(modell="flux2_klein_9b")["video_prompt_type"], "KI")
        self.assertEqual(planer.bildvorlagen(modell="ming_image_edit")["video_prompt_type"], "I")
        m = Mock()
        m.aufruf.side_effect = MaestroFehler("model is not downloaded")
        with self.assertRaisesRegex(MaestroFehler, "z_image.*Bildmodelle"):
            werkstatt._vorbereiten(m, "Bild", {"workflow": "image.generate", "model_type": "z_image"}, "x", "y", [])

    def test_gegenstandsbild(self):
        from pathlib import Path
        import bildgen
        m = Mock()
        m.aufruf.side_effect = MaestroFehler("nope")
        bildgen._lauf(m, "neu", "a mug", "", Path("x.png"), Path("."), print, "z_image")
        self.assertEqual(self.koerper(m)["model_type"], "z_image")
        self.assertIn("z_image", bildgen.ZUSTAND["fehler"])
        bildgen.ZUSTAND.update(fehler="", status="")


class PopRock(unittest.TestCase):
    """Test O, nach dem Stiltest „Keep On Walking“ vom 31.12.2026."""
    ORT = "A wide flat rooftop high above an old town in warm daylight: a light grey concrete floor, a low white parapet wall."

    def projekt(self, genres=("poprock",), namen=("Tom", "Rick", "Lena"), rollen=None):
        rollen = rollen or {}
        zeilen = [dict(typ=t, start=a, ende=e, sicher=True) for t, a, e in
                  (("Verse", 0, 19), ("Verse", 20, 29), ("Chorus", 30, 49), ("Verse", 60, 79), ("Chorus", 80, 99), ("Outro", 100, 109))]
        return {"art": "musikvideo", "format": "16:9", "stil": {"genres": list(genres)}, "ausrichtung": {"zeilen": zeilen}, "stimme_zeiten": [[0, 50], [60, 110]],
                "bilder": [dict(label=n, rolle="character", steckbrief="x", beschreibung=rollen.get(n, "Sänger" if n == "Tom" else ""), pronomen="her" if n == "Lena" else "his") for n in namen],
                "fenster": [dict(index=i + 1, id=f"s{i}", start_seconds=i * 10, end_seconds=i * 10 + 10) for i in range(11)]}

    def test_pop_und_rock_ergeben_poprock(self):
        import stil
        for g in (["pop", "rock"], ["rock", "pop"], ["poprock", "pop"]):
            self.assertEqual(stil.auswahl({"stil": {"genres": g}})[0], ["poprock"])
        self.assertEqual(stil.auswahl({"stil": {"genres": ["musical", "rock", "pop"]}})[0], ["musical", "poprock"])
        self.assertNotIn("gritty", stil.satz({"stil": {"genres": ["pop", "rock"]}}))
        self.assertIn("gritty", stil.satz({"stil": {"genres": ["rock"]}}))

    def test_band(self):
        import bausteine as b
        self.assertEqual(b.band(self.projekt()), {"Tom": "akustik", "Rick": "bass", "Lena": "drums"})
        p = self.projekt(rollen={"Tom": "Sänger, spielt Akustikgitarre", "Rick": "Schlagzeuger", "Lena": "Gitarristin"})
        self.assertEqual(b.band(p), {"Tom": "akustik", "Rick": "drums", "Lena": "egitarre"})
        self.assertIn("Rick sits at a single dark red drum kit", b.clip_text(p, p["fenster"][3]))
        self.assertNotIn("{band}", b.plan_text(p))

    def test_verteilung(self):
        import bausteine as b
        v = b.verteilung(self.projekt())
        self.assertEqual({n: v.get(n) for n in (1, 2, 4, 5, 6, 9, 11)},
                         {1: "strophe", 2: None, 4: "explosion", 5: None, 6: "groove", 9: "explosion", 11: "strophe"})
        self.assertNotIn("groove", b.verteilung(self.projekt(namen=("Tom",))).values())
        self.assertEqual(b.verteilung(self.projekt(("pop",))), {})

    def test_vorlagen_sauber(self):
        import bausteine as b, pruefung as pc, planer, singen, steckbrief as s
        for namen in (("Tom",), ("Tom", "Lena"), ("Tom", "Rick", "Lena"), ("Tom", "Rick", "Lena", "Mia")):
            for rollen in ({}, {"Tom": "Schlagzeug"}):
                p = self.projekt(namen=namen, rollen=rollen)
                p["bilder"][0]["singt"] = "haupt"
                for bs in b.POPROCK:
                    with self.subTest(bs=bs, n=len(namen), r=rollen):
                        alt = f"[Shot 1] {self.ORT} Wide shot. Tom walks. Final state: Tom stands. Tom appears exactly once; no other person joins in the foreground."
                        if bs == "groove" and rollen and len(namen) == 1:
                            with self.assertRaises(ValueError):
                                b.vorlage(p, bs, alt)
                            continue
                        self.assertFalse(b.enthalten(bs, alt, p))
                        neu = b.vorlage(p, bs, alt)
                        self.assertTrue(b.enthalten(bs, neu, p) or bs == "explosion" and rollen and len(namen) == 1)
                        self.assertEqual(s.kulisse_satz(neu), self.ORT)
                        self.assertEqual(neu.count("Final state:"), 1)
                        self.assertNotRegex(neu, r", [HM]is |\. (?:his|her) ")
                        if bs == "groove" and not rollen and len(namen) > 2:
                            self.assertIn("Rick appears exactly once", neu)
                        clip = [{"video_prompt": s.alles_einfuegen(neu, p)}]
                        singen.anwenden(clip, p["fenster"][3:4], p)
                        text = clip[0]["video_prompt"]
                        self.assertNotIn("never moves", text)
                        self.assertEqual(planer.prompt_zeiten_saeubern(text), text)
                        hin = pc.pruefen(text, 10, "16:9", list(namen), s.steckbriefe(p), **s.pruef_extras(p))
                        self.assertEqual([(w["regel"], w["fund"]) for w in b.ohne_fehlalarm(hin, text)], [])

    def test_explosion_wie_im_test(self):
        import bausteine as b
        t = b.vorlage(self.projekt(), "explosion", f"[Shot 1] {self.ORT} Tom walks.")
        for satz in ("Exactly three people: two standing with guitars and one sitting at the drums.", "On the right side of the frame Lena sits at a single dark red drum kit, fully visible, next to Tom",
                     "Lena stays seated and raises both drumsticks high and Tom and Rick bend their knees", "with the feet of Tom and Rick in view"):
            self.assertIn(satz, t)

    def test_neue_aufstellung_ohne_alten_anfang(self):
        import bausteine as b, steckbrief as s
        p = self.projekt()
        p["bausteine"] = {"3": "groove", "4": "explosion"}
        c = [{"video_prompt": f"[Shot 1] {self.ORT} Tom walks."}] * 2
        c = [dict(x) for x in c] + [{"video_prompt": b.vorlage(p, x, f"[Shot 1] {self.ORT} Tom walks.")} for x in ("groove", "explosion")] + [{"video_prompt": f"[Shot 1] {self.ORT} Tom, Rick and Lena wave."}]
        s.uebergaben_alle(c, p)
        self.assertEqual([s.MARKE_START in x["video_prompt"] for x in c], [False, False, False, False, True])

    def test_aufstellung_bleibt_in_folgenden_clips(self):
        import bausteine as b, pruefung as pc
        t = b.vorlage(self.projekt(), "explosion", f"[Shot 1] {self.ORT} Tom walks.")
        r = pc.korrigieren(t, ["person", "nebenfigur", "paar", "saetze"], None, ["Tom", "Rick", "Lena"], nebenfiguren={}, vorher=t, dauer=999)
        self.assertEqual(r["prompt"], t)
        frei = t.replace(b.TAKE + " ", "")
        self.assertNotIn("Exactly three people", pc.doppelte_weg(frei, frei)[0])

    def test_gitarre_nicht_fest(self):
        import steckbrief as s
        c = [{"video_prompt": "[Shot 1] A roof. Tom plays a single light natural-wood acoustic guitar on a brown leather strap. A single stone statue stands on the left side of the roof."}] * 2
        self.assertEqual([g["name"] for g in s.gegenstaende_vorschlagen(c)], ["the stone statue"])
        import bausteine as b
        band = [{"video_prompt": b.vorlage(self.projekt(), "explosion", f"[Shot 1] {self.ORT} Tom walks.")}] * 3
        self.assertEqual(s.gegenstaende_vorschlagen(band), [])   # Test P
        g = s.gegenstaende({"gegenstaende": [dict(name="the bass guitar", aussehen="a single sunburst bass guitar")]})
        self.assertNotIn("never moves", s.dinge_satz("Rick plays the bass guitar.", g))
        fest = s.gegenstaende({"gegenstaende": [dict(name="the old guitar", aussehen="a single old guitar", lage="hangs on the left wall")]})
        self.assertIn("never moves", s.dinge_satz("Tom sees the old guitar.", fest))


class RegieBausteine(unittest.TestCase):
    """Test M, nach dem Stiltest vom 31.12.2026."""
    PLATZ = "An open old-town square with cobblestones and pale facades in warm late afternoon sunlight."

    def projekt(self, stil=("musical",), namen=("Tom", "Rick", "Lena")):
        zeilen = [dict(typ=t, start=a, ende=e, sicher=True) for t, a, e in
                  (("Verse", 10, 39), ("Chorus", 40, 59), ("Verse", 60, 79), ("Chorus", 80, 99))]
        return {"art": "musikvideo", "format": "16:9", "stil": {"genres": list(stil)}, "ausrichtung": {"zeilen": zeilen},
                "bilder": [dict(label=n, rolle="character", steckbrief="x", beschreibung="Sänger" if n == "Tom" else "", pronomen="her" if n == "Lena" else "his") for n in namen],
                "fenster": [dict(index=i + 1, id=f"s{i}", start_seconds=i * 10, end_seconds=i * 10 + 10) for i in range(11)]}

    def test_verteilung(self):
        import bausteine as b
        p = self.projekt()
        v = b.verteilung(p)
        self.assertEqual({n: v.get(n) for n in (1, 4, 5, 8, 9, 11)}, {1: None, 4: "alltag", 5: "ensemble", 8: "licht", 9: "ensemble", 11: "pose"})
        self.assertIn("ansingen", v.values())
        p["bausteine"] = {"5": "", "6": "pose"}
        self.assertNotIn(5, b.verteilung(p))
        self.assertEqual(b.verteilung(p)[6], "pose")
        for andere in (self.projekt(("pop",)), {**p, "art": "kurzfilm"}, {**p, "videoart": "buehne"}):
            self.assertEqual((b.verteilung(andere), b.clip_text(andere, p["fenster"][4]), b.plan_text(andere)), ({}, "", ""))
        self.assertNotIn("ansingen", b.verteilung(self.projekt(namen=("Tom",))).values())
        ohne = {**self.projekt(), "ausrichtung": None}
        for f in ohne["fenster"]:
            f["energy"] = .9 if f["index"] == 6 else .3
        self.assertEqual(b.verteilung(ohne)[6], "ensemble")

    def test_kein_ansingen_allein(self):
        import bausteine as b
        p = self.projekt()
        self.assertEqual(b.verteilung(p)[2], "ansingen")
        text = "[Shot 1] A small kitchen. {} dances. {} appears exactly once; no other person joins in the foreground."
        p["prompts"] = [{"video_prompt": text.format("Tom", "Tom")}] * 2 + [{"video_prompt": text.format("Tom and Lena", "Tom")}] * 9
        v = b.verteilung(p)
        self.assertEqual((v.get(2), v[3]), (None, "ansingen"))
        p["bausteine"] = {"2": "ansingen"}                     # eigene Wahl bleibt
        self.assertEqual(b.verteilung(p)[2], "ansingen")

    def test_alltag_in_drei_teilen(self):
        import bausteine as b
        t = b.vorlage(self.projekt(), "alltag", f"[Shot 1] {self.PLATZ} Tom walks.")
        self.assertIn("In the first part only Tom snaps the fingers of one hand while walking, Rick and Lena walk normally beside him.", t)
        self.assertIn("Rick and Lena watch him and smile. Only in the last part Rick and Lena join in", t)
        self.assertIn("Lena watches him and smiles. Only in the last part Lena joins in", b.vorlage(self.projekt(namen=("Tom", "Lena")), "alltag", f"[Shot 1] {self.PLATZ}"))

    def test_vorlagen_sauber(self):
        import bausteine as b, pruefung as pc, planer, singen, steckbrief as s
        for namen in (("Tom",), ("Tom", "Lena"), ("Tom", "Rick", "Lena"), ("Tom", "Rick", "Lena", "Mia")):
            p = self.projekt(namen=namen)
            for bs in b.MUSICAL:
                if bs == "ansingen" and len(namen) == 1:
                    continue
                with self.subTest(bs=bs, n=len(namen)):
                    alt = f"[Shot 1] {self.PLATZ} Wide shot. Tom walks. Final state: Tom stands. Tom appears exactly once; no other person joins in the foreground."
                    self.assertFalse(b.enthalten(bs, alt, p))
                    neu = b.vorlage(p, bs, alt)
                    self.assertTrue(b.enthalten(bs, neu, p))
                    self.assertEqual(s.kulisse_satz(neu), self.PLATZ)
                    self.assertEqual(neu.count("Final state:"), 1)
                    self.assertEqual("the dancers stay" in neu, bs == "ensemble")
                    clip = [{"video_prompt": s.alles_einfuegen(neu, p)}]
                    singen.anwenden(clip, p["fenster"][4:5], p)
                    b.anwenden(clip, p["fenster"][4:5], p)
                    text = clip[0]["video_prompt"]
                    self.assertEqual("Motion:" in text, bs != "pose")
                    self.assertEqual(planer.prompt_zeiten_saeubern(text), text)
                    rot = [w for w in pc.pruefen(text, 10, "16:9", list(namen), s.steckbriefe(p), **s.pruef_extras(p)) if w["stufe"] == "rot"]
                    self.assertEqual(rot, [])
                    gelb = b.ohne_fehlalarm(pc.pruefen(text, 10, "16:9", list(namen), s.steckbriefe(p), **s.pruef_extras(p)), text)
                    self.assertEqual([w["regel"] for w in gelb], [])
                    self.assertEqual(pc.korrigieren(text, ["person", "nebenfigur", "paar", "saetze"], None, list(namen), nebenfiguren={}, vorher="", dauer=999)["prompt"], text)

    def test_schluss_satz(self):
        import bausteine as b
        p = self.projekt()
        t = "[Shot 1] Tom and Lena dance. Behind them, six dancers clap. Tom and Lena each appear exactly once; no other person joins them in the foreground. X."
        c = [{"video_prompt": t}]
        b.anwenden(c, [], p)
        self.assertIn("exactly once in front; the dancers stay in the two rows behind them. X.", c[0]["video_prompt"])
        eins = c[0]["video_prompt"]
        b.anwenden(c, [], p)
        self.assertEqual(c[0]["video_prompt"], eins)
        c[0]["video_prompt"] = eins.replace("Behind them, six dancers clap. ", "")
        b.anwenden(c, [], p)
        self.assertIn("exactly once; no other person joins them in the foreground. X.", c[0]["video_prompt"])

    def test_hinweis_und_ohne_ort(self):
        import bausteine as b
        p = self.projekt()
        self.assertEqual(len(b.hinweise(p, 5, "[Shot 1] Tom walks.")), 1)
        self.assertEqual(b.hinweise(p, 1, "[Shot 1] Tom walks."), [])
        with self.assertRaisesRegex(ValueError, "Ort"):
            b.vorlage(p, "pose", "[Shot 1] Medium shot. Tom walks.")
        self.assertIn("mandatory", b.clip_text(p, p["fenster"][4]))

    def test_ortswechsel_hinter_kamerasatz(self):
        import steckbrief as s
        hof = "A quiet city courtyard in soft early evening light, a wide stone staircase at the back."
        a = f"[Shot 1] {hof} Tom stands. Final state: Tom stands on the staircase."
        for vorne in ("One continuous take without any cut. ", "Wide shot. ", "Medium wide shot. One continuous take without any cut. "):
            self.assertTrue(s.anderer_ort(a, f"[Shot 1] {vorne}{self.PLATZ} Tom dances. Final state: x.", ["Tom"]), vorne)
        self.assertFalse(s.anderer_ort(a, f"[Shot 1] One continuous take without any cut. {hof} Tom sits.", ["Tom"]))

    def test_testclip_dauer_bis_videoende(self):
        import os, tempfile, time
        from pathlib import Path
        from unittest.mock import patch
        import render
        with tempfile.TemporaryDirectory() as d:
            start = time.time() - 700
            v = Path(d) / "a_seed5_x.mp4"
            v.write_bytes(b"x")
            os.utime(v, (start + 440, start + 440))
            gemerkt = Mock()
            with patch.dict(render.TEST, dict(status="rendert", job_id="J", start=start, frames=243, clip=1, variante={}), clear=True), \
                    patch.dict(render.AKTUELL, {}, clear=True), patch.object(render, "_pipeline_status", return_value=dict(status="completed")), \
                    patch.object(render.galerie, "ordner", return_value=Path(d)), patch.object(render.lernzeit, "job", gemerkt), \
                    patch.object(render.planer, "renderzeit_merken") as merken, patch.object(render.protokoll, "eintragen"):
                self.assertEqual(render.testlauf_status()["dauer_sek"], 440)
            self.assertEqual(merken.call_args.args[0], 440)
            self.assertAlmostEqual(gemerkt.call_args.args[2], 440, delta=1)


if __name__ == "__main__":
    unittest.main()
