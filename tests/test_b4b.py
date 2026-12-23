import unittest
from unittest.mock import Mock
import bewegung,handlung,kontinuitaet
from test_b4a import montage
from test_handlung import aktion,fall
from test_b3 import FILM,modell,projekt
from test_dynamik import bauen

class TestB4b(unittest.TestCase):
    def test_stumm(self):
        rows=[aktion(i,"Mira "+verb) for i,verb in enumerate(("waves","jumps","spins","bows"),1)]
        p=montage("1. Mira winkt, springt, dreht sich und verbeugt sich.",rows,2)
        self.assertEqual([x["clip"] for x in p["beat_plan"]],[1,1,2,2])
        for i,a in enumerate(rows):
            self.assertIn(a["en"],p["prompts"][i//2]["video_prompt"])
            self.assertNotIn(a["en"],p["prompts"][1-i//2]["video_prompt"])
        kontinuitaet.pruefe_freigabe(p)

    def test_blick(self):
        p=fall()
        p["beats"][0]["blick"]="Mira looks at her hands"
        t=bauen(p,[dict(nr=1),dict(nr=2)])
        self.assertEqual(t.count("face each other"),2)
        self.assertNotIn("face each other",t.split("</d>")[0])

    def test_filter(self):
        for s in ["A camera drops from her bag","Batman asks for silence with a raised hand"]:
            self.assertFalse(bewegung.unbrauchbar(s,[],[]))
        for s in ["The camera pans left","Batman asks for silence with a raised hand: Hello","Mira asks Kai"]:
            self.assertTrue(bewegung.unbrauchbar(s,[],[]))

    def test_stand(self):
        updates=[]
        handlung.vorschlag(Mock(json_chat=modell),projekt(FILM),lambda i,n:updates.append((i,n)))
        self.assertEqual(updates,[(i,11) for i in range(1,12)])

    def test_blick_zum_partner(self):
        p=fall()
        p["beats"][0]["blick"]="Mira looks at Kai"
        t=bauen(p,[dict(nr=1),dict(nr=2)])
        self.assertIn("face each other",t.split("</d>")[0])

    def test_uebergabe_aus_feldern(self):
        from test_dialogplan import BECHER
        p=projekt(BECHER)
        p["briefing"]="Regieentscheidungen\nDino steht vor der Theke."
        rows=[dict(aktion(1,"Bernd lifts the mug"),vorgang="lift",objekt="Glühweinbecher",von="Bernd"),
              aktion(2,"Dino points at himself",0,2),
              dict(aktion(3,"Bernd offers the mug",0,3),vorgang="pass",objekt="Glühweinbecher",von="Bernd",zu="Dino")]
        p.update(beats=rows,beat_script=BECHER)
        handlung.budget(p)
        t=bauen(p,[dict(nr=i) for i in [1,2,3]])
        self.assertIn("In silence, Bernd hands the single red mug to Dino, who takes it",t)
        self.assertIn("Dino holds the single red mug",t.split("Final state:")[-1])
        self.assertNotIn("offers",t)
        p["prompts"]=[dict(video_prompt=t)]
        kontinuitaet.pruefe_freigabe(p)

    def test_regie_in_rede_warnung(self):
        import drehbuch
        from unittest.mock import patch
        antwort=dict(szenen=[dict(beschreibung="Sie sagt: „Los geht’s!“ und winkt.",dialoge=[
            dict(name="Kai",text="Er empört: Was ist das?"),dict(name="Mira",text="Los geht’s!")])])
        with patch("sprache.englisch",return_value=False):
            r=drehbuch.umschreiben(Mock(json_chat=Mock(return_value=antwort)),
                                   "Er empört: Was ist das? Sie sagt: „Los geht’s!“",["Kai","Mira"],15)
        self.assertIn("Doppelpunkt",r["warnungen"][0])
        self.assertIn("Doppelung",r["warnungen"][1])
        self.assertIn("Kai: Er empört: Was ist das?",r["text"])

    def test_wiederholte_ergaenzung(self):
        row=dict(text="Mira hebt die Arme",typ="action")
        note=dict(text="Kai winkt",typ="action")
        client=Mock()
        client.json_chat.side_effect=[dict(actions=[row,row]),dict(changes=[dict(after=2,replace=False,parts=[row,note])])]
        self.assertEqual(bewegung.entwurf(client,"Test"),([row,row,note],True))
        self.assertEqual(list(bewegung.sichtbare_aktionen([row,dict(text='Mira fragt: „Was ist das?“')],["was ist das"])),[row])

    def test_eigener_tausch(self):
        a=dict(text="Mira tauscht ihre Hand aus",typ="Austausch")
        client=Mock()
        client.json_chat.side_effect=[dict(en="Mira swaps her hand with Kai",blick="Mira looks at Kai"),dict(en="Mira replaces her own hand")]
        werte,offen=bewegung.uebersetzen(client,a,["Kai","Mira"],[])
        self.assertEqual((werte["en"],werte["blick"],offen),("Mira replaces her own hand","",[]))
        p=fall()
        p["beats"][0].update(a,en="Mira swaps her hand with Kai")
        with self.assertRaisesRegex(ValueError,"B1"):
            handlung.pruefen(p)
