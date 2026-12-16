import json
import sqlite3
import tempfile
import unittest
from decimal import Decimal
from itertools import product
from pathlib import Path
from risk import ROOT, open_database, register, save


class ModelTest(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.addCleanup(self.temp.cleanup)
        self.path = Path(self.temp.name) / 'test.sqlite'
        self.db = open_database(self.path)
        self.addCleanup(self.db.close)
        self.case = json.loads((ROOT / 'retail.json').read_text(encoding='utf-8'))

    def test_matrix(self):
        controls = dict(absent='1.0', partial='0.7', documented='0.4', mature='0.2')
        template = self.case['findings'][0]
        self.case['findings'] = []
        for lhood, impact, control in product(range(1, 6), range(1, 6), controls):
            self.case['findings'].append(dict(template, asset=f'{lhood}-{impact}-{control}',
                                              likelihood=lhood, impact=impact, control=control))
        save(self.db, self.case)
        rows = register(self.db, 'DEMO-01')
        self.assertEqual(len(rows), 100)
        for row in rows:
            raw = row['likelihood'] * row['impact']
            expected = Decimal(controls[row['control']]) * raw
            band = next(name for limit, name in [(6,'Low'), (12,'Medium'), (20,'High'), (26,'Critical')]
                        if expected < limit)
            self.assertEqual(row['raw_score'], raw)
            self.assertEqual(Decimal(str(row['residual'])), expected)
            self.assertEqual(row['tier'], band)
            self.assertEqual(row['owner_review'], row['impact'] == 5)
        keys = [(r['residual'], r['impact']) for r in rows]
        self.assertEqual(keys, sorted(keys, reverse=True))

    def test_reopen_and_history(self):
        save(self.db, self.case)
        self.db.close()
        db = open_database(self.path)
        self.addCleanup(db.close)
        self.case.update(id='FOLLOW', previous_id='DEMO-01', assessed_on='2026-12-17')
        self.case['findings'][1]['control'] = 'documented'
        save(db, self.case)
        self.assertEqual(register(db,'FOLLOW')[1]['residual'], 6.4)
        actual = [(r['scenario'],r['residual'],r['tier'],r['priority']) for r in register(db,'DEMO-01')]
        self.assertEqual(actual,[('02',16,'High',1),('01',11.2,'Medium',2),('07',None,None,None)])
        with self.assertRaises(sqlite3.IntegrityError):
            save(db, self.case)

    def test_rollback(self):
        for change in [dict(impact=6),dict(likelihood=True),dict(likelihood=0),
                       dict(control='unknown'),dict(status='pending'),dict(evidence='')]:
            original = self.case['findings'][1]
            self.case['findings'][1] = dict(original, **change)
            with self.assertRaises((ValueError,sqlite3.IntegrityError)):
                save(self.db,self.case)
            self.assertFalse(register(self.db,'DEMO-01'))
            self.assertEqual(self.db.execute('SELECT count(*) FROM assessments').fetchone()[0],0)
            self.case['findings'][1] = original


if __name__ == '__main__':
    unittest.main()
