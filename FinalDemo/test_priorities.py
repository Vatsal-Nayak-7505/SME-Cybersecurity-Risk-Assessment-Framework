import sqlite3
import tempfile
import unittest
from pathlib import Path
from contextlib import closing
from app import app
from risk import ROOT
from priorities import compare


class PriorityTest(unittest.TestCase):
    def setUp(self):
        temp = tempfile.TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        path = Path(temp.name)/'demo.sqlite'
        with closing(sqlite3.connect(ROOT/'case_baseline.sqlite')) as src, closing(sqlite3.connect(path)) as dest:
            src.backup(dest)
        self.addCleanup(app.config.update, DATABASE=app.config['DATABASE'])
        app.config['DATABASE'] = path
        self.client = app.test_client()
        self.form = dict(token=app.jinja_env.globals['token'],role='Test',source='Simulation',
                         reviewed_on='2026-12-16',choice=['07','02','01'])

    def test_examples(self):
        for key,choices,first,shared in [('01',['07','02','01'],'No',2),
                                         ('02',['05','07','04'],'Yes',2),
                                         ('03',['06','03','08'],'No',3)]:
            page = self.client.get('/priorities?key=DEMO-'+key)
            self.assertNotIn(b'High',page.data)
            self.form['choice'] = choices
            reply = self.client.post('/priorities?key=DEMO-'+key,data=self.form,follow_redirects=True)
            text = reply.get_data(as_text=True)
            self.assertIn(f'First choice matches? {first}. Shared concerns: {shared}',text)
            self.assertIn('Independent owner ranking pending',text)

    def test_reject_invalid(self):
        for choices in [['01','01'],['','02'],['99'],[]]:
            self.form['choice'] = choices
            self.assertEqual(self.client.post('/priorities?key=DEMO-01',data=self.form).status_code,400)

    def test_missing(self):
        self.assertIn('pending',compare([],['01']))
