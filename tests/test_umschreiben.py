import json
import unittest
from unittest.mock import Mock
import drehbuch
import dynamik
from ollama_client import Ollama, OllamaFehler
from test_dynamik import FILM, REGIE
from test_dialogplan import projekt


IDEE = ('In der Gasse versucht Mira vergeblich eine Geste. Kai: „Was wird das?“ '
        'Mira: „Ein Trick!“ Er aufgebracht: Hast du deine Hände angeschaut? '
        'Sie sucht eine Ersatzhand, die sie austauscht und sagt: Jetzt! Dann Konfetti.')
REDE = [('Kai', 'Was wird das?'), ('Mira', 'Ein Trick!'),
        ('Kai', 'Hast du deine Hände angeschaut?'), ('Mira', 'Jetzt!')]


def entwurf(reden=REDE, tausch="Mira tauscht ihre eigene Hand aus"):
    return dict(szenen=[dict(beschreibung=b, dialoge=[dict(name=n, text=t) for n, t in r])
                        for b, r in [('Mira scheitert in der Gasse', reden[:2]),
                                     ('Kai zeigt auf ihre Hände', reden[2:3]),
                                     (tausch, reden[3:]), ('Konfetti', [])]])


class Umschreiben(unittest.TestCase):
    def test_korrektur(self):
        for falsch in [dict(szenen=[]), {}, dict(szenen=['Text']), dict(szenen=[dict(beschreibung=' ')]),
                       entwurf(REDE[::-1]), entwurf(REDE[:2]+REDE[3:]),
                       entwurf(tausch='Sie gibt ihm die Ersatzhand')]:
            with self.subTest(falsch=falsch):
                c = Mock()
                c.json_chat.side_effect = [falsch, entwurf()]
                r = drehbuch.umschreiben(c, IDEE, [], 10)
                self.assertIn('4. Konfetti', r['text'])
                self.assertIn('eigene Hand', r['text'])
                self.assertEqual(c.json_chat.call_count, 2)
                self.assertIn(IDEE, c.json_chat.call_args.args[1])
                self.assertEqual(c.json_chat.call_args.args[2]['properties']['szenen']['minItems'], 1)

    def test_abbruch(self):
        c = Mock()
        c.json_chat.return_value = dict(szenen=[])
        with self.assertRaisesRegex(ValueError, 'Original'):
            drehbuch.umschreiben(c, IDEE, [], 10)
        self.assertEqual(c.json_chat.call_count, 2)
        c.json_chat.side_effect = OllamaFehler("offline")
        with self.assertRaisesRegex(OllamaFehler, 'offline'):
            drehbuch.umschreiben(c, IDEE, [], 10)
        self.assertEqual(c.json_chat.call_count, 3)

    def test_abgeschnitten(self):
        c = Ollama('http://localhost', 'qwen3:8b')
        c._post = Mock(side_effect=[dict(done_reason='length', message=dict(content='{"szenen":')),
                                    dict(message=dict(content=json.dumps(entwurf())))])
        self.assertIn('Konfetti', drehbuch.umschreiben(c, IDEE, [], 10)['text'])
        self.assertGreater(c._post.call_args.args[1]['options']['num_predict'], 2000)

    def test_gruppe(self):
        c = Mock(modell='qwen3:8b')
        c.json_chat.side_effect = [dict(bogen='Test'), dict(regie=[REGIE[0], dict(nr=0)]),
                                   dict(regie=[REGIE[1]]), dict(regie=REGIE[2:])]
        rows = dynamik.planen(projekt(FILM), c, dict(vram_gb=8), Mock())['regie']
        self.assertEqual([x['vor'] for x in rows], [x['vor'] for x in REGIE])
        self.assertEqual([x['nr'] for x in json.loads(c.json_chat.call_args_list[2].args[1])['rows']], [2])
