import tempfile
import unittest
from itertools import product
from pathlib import Path
from app import app


class WebTest(unittest.TestCase):
    def setUp(self):
        temp = tempfile.TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        self.addCleanup(app.config.update, DATABASE=app.config['DATABASE'])
        app.config['DATABASE'] = Path(temp.name) / 'cases.sqlite'
        self.client = app.test_client()
        self.data = dict(token=app.jinja_env.globals['token'], revision='0', business='Sample',
                         assessor='Tester', scope='Mail', assessed_on='2026-12-16', selected='01',
                         intent='finish')
        row = dict(asset='Mail', answer='No', evidence='Example', evidence_type='simulated',
                   rationale='Matrix test', owner='IT', action='Review', review_on='2026-12-17',
                   status='rated', likelihood='4', impact='4', control='absent')
        self.data.update({'01'+key: value for key,value in row.items()})

    def test_all_pairs(self):
        for likelihood, impact in product(range(1,6), repeat=2):
            with self.subTest(likelihood=likelihood, impact=impact):
                self.data['01likelihood'] = str(likelihood)
                self.data['01impact'] = str(impact)
                page = self.client.post(f'/edit/case{likelihood}{impact}', data=self.data,
                                        follow_redirects=True)
                score = likelihood * impact
                tier = next(name for limit,name in [(6,'Low'),(12,'Medium'),(20,'High'),(26,'Critical')]
                            if score < limit)
                self.assertIn(f'{score}.0 · {tier}', page.get_data(as_text=True))

    def test_draft_conflict_and_recovery(self):
        self.data['intent'] = 'draft'
        self.assertEqual(self.client.post('/edit/a', data=self.data).status_code,302)
        self.assertEqual(self.client.post('/edit/a', data=self.data).status_code,409)
        self.data.update(intent='finish',revision='1')
        self.data['01impact'] = '9'
        self.assertEqual(self.client.post('/edit/a', data=self.data).status_code,400)
        self.assertEqual(self.client.get('/draft/a').status_code,200)
        self.data['01impact'] = '4'
        self.assertEqual(self.client.post('/edit/a', data=self.data).status_code,302)
        self.assertEqual(self.client.get('/draft/a').status_code,404)
        self.assertEqual(self.client.get('/register?key=a').status_code,200)
