"""2.2.0 – zwei Clips ohne Ortsbild, API und Planer simuliert."""
import unittest
from unittest.mock import patch
import dialogplan, planung, planer, lernzeit, drehbuch
from test_dialogplan import projekt,antwort,formular

TEXT="""1. Mara lächelt Paul an.
mara (frech): Hallo!
Paul: Hallo!
2. Paul nickt.
Mara: Gehen wir?
paul: Ja!"""


class ProjektTest(unittest.TestCase):
    def projekt(self):
        p=projekt(TEXT)
        p['bilder'][0]['label']='Mara'
        p['fenster'].append(dict(index=2,start_seconds=10,end_seconds=20))
        ds=[d for sz in drehbuch.zerlegen(TEXT,planer.namen(p)) for d in sz['dialoge']]
        p['dialog_plan']={'1':ds[:2],'2':ds[2:]}
        return p

    def test_ohne_ort(self):
        p=self.projekt()
        self.assertEqual(dialogplan.figuren(p),['Mara','Paul'])
        dialogplan.entwurf(p,antwort(p))
        self.assertEqual(len(p['positionsliste']),8)
        self.assertFalse(p['ortsvorschlaege'])
        with patch.object(planung,'AKTUELL',p), patch.object(planer,'projekt_speichern'), patch.object(planung,'_vorbereiten_sicher') as prepare:
            planung.prompts_schreiben(formular(p))
            prepare.assert_called_once()
        self.assertEqual(len(p['prompts']),2)
        for i,c in enumerate(p['prompts'],1):
            t=c['video_prompt']
            self.assertIn('in the foreground',t)
            self.assertIn('in the background',t)
            self.assertNotIn('counter',t)
            self.assertFalse(drehbuch.dialog_check(p,i,t))

    def test_kontext(self):
        p=self.projekt()
        p['briefing']='Am Bahnhof vor einem Brunnen.'
        z=antwort(p)
        z['orte']=[dict(quelle='Bahnhof',en='station'),dict(quelle='Park',en='park')]
        dialogplan.entwurf(p,z)
        self.assertEqual(p['ortsvorschlaege'],[dict(de='Bahnhof',en='station')])
        self.assertIn('fountain',[x['en'] for x in p['positionsliste'][0]['auswahl']])
        p['bilder'].append(dict(label='paul',rolle='character'))
        with self.assertRaises(ValueError):
            dialogplan.figuren(p)

    def test_zeit(self):
        a=dict(art='briefing_vorschlag',modell='A',geraet='GPU',text=1,szenen=1)
        with patch.object(lernzeit,'laden',return_value=[dict(profil=a,sek=10)]):
            self.assertEqual(lernzeit.prognose(a),dict(n=1,sek=10))
            self.assertTrue(lernzeit.prognose(dict(a,text=2,szenen=2))['grob'])
            self.assertFalse(lernzeit.prognose(dict(a,geraet='CPU'))['n'])
        v=dict(art='video',modell='H3',frames=240,clips=1,refs=2)
        with patch.object(lernzeit,'laden',return_value=[dict(profil=v,sek=400)]):
            self.assertEqual(lernzeit.prognose(dict(v,frames=228))['sek'],380)

    def test_bildebene_aus_regie(self):
        p=self.projekt()
        p["antworten"]="Mara im Hintergrund"
        dialogplan.entwurf(p,antwort(p))
        self.assertEqual(formular(p)["positionen"],["in the background","in the foreground"]*4)
        dialogplan.pruefen(p,formular(p))

    def test_lernen_nach_neustart(self):
        import tempfile
        from pathlib import Path
        with tempfile.TemporaryDirectory() as tmp, patch.object(planer,'STATS_DATEI',Path(tmp)/'stats.json'), patch.object(lernzeit,'geraet',return_value='GPU'):
            a=lernzeit.profil("briefing_vorschlag",dict(name="A",szenen="1. Lisa winkt."))
            lernzeit.merken(a,12)
            b=lernzeit.profil("briefing_vorschlag",dict(name="B",szenen="1. Tom winkt.\n2. Tom geht.",briefing="X"*512))
            self.assertTrue(lernzeit.prognose(b)["grob"])
            self.assertNotIn("Lisa",lernzeit.datei().read_text())
