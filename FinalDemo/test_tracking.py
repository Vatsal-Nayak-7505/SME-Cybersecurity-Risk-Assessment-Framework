import json
import tempfile
import unittest
from pathlib import Path
from contextlib import closing
from app import app
from risk import ROOT, open_database, save, register


class TreatmentTest(unittest.TestCase):
    def setUp(self):
        temp = tempfile.TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        self.addCleanup(app.config.update, DATABASE=app.config['DATABASE'])
        self.path = Path(temp.name) / 'demo.sqlite'
        app.config['DATABASE'] = self.path
        with closing(open_database(self.path)) as db:
            save(db, json.loads((ROOT / 'retail.json').read_text()))
        self.client = app.test_client()
        self.form = dict(key='DEMO-01', scenario='02', asset='Supplier payments',
                         revision='0', action='Check supplier', owner='Finance', due='2027-01-01',
                         state='Verified', proof='Mock approval', token=app.jinja_env.globals['token'])

    def test_history_and_conflicts(self):
        self.assertEqual(self.client.post('/treatment',data=self.form).status_code,302)
        self.assertEqual(self.client.post('/treatment',data=self.form).status_code,409)
        self.form.update(revision='1',state='In progress',proof='Repeat review')
        self.assertEqual(self.client.post('/treatment',data=self.form).status_code,302)
        page = app.test_client().get('/register?key=DEMO-01').get_data(as_text=True)
        self.assertIn('Mock approval',page)
        self.assertIn('Repeat review',page)
        with closing(open_database(self.path)) as db:
            self.assertEqual([r['residual'] for r in register(db,'DEMO-01')],[16,11.2,None])
        self.assertTrue(self.client.get('/report?key=DEMO-01').data.startswith(b'%PDF'))

    def test_verification_requires_proof(self):
        self.form['proof'] = ' '
        self.assertEqual(self.client.post('/treatment',data=self.form).status_code,400)
        self.assertIn(b'0 of 3 verified',self.client.get('/register?key=DEMO-01').data)
