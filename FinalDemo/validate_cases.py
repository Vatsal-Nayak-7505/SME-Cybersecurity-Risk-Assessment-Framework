"""Check a temporary copy of the packaged demo database against hand calculations."""
from contextlib import closing
from decimal import Decimal
from pathlib import Path
import sqlite3
from tempfile import TemporaryDirectory
from app import app
from risk import ROOT, open_database
from tracking import snapshot

# Expected order, score and tier were set from the scenario descriptions.
EXPECTED = {
    'DEMO-01': [('02',16,'High'),('01',11.2,'Medium'),('07',None,None)],
    'DEMO-02': [('05',16,'High'),('04',12,'High'),('01',8.4,'Medium'),('07',6.4,'Medium')],
    'DEMO-03': [('03',20,'Critical'),('06',12,'High'),('08',8.4,'Medium'),('04',4,'Low')]
}
FACTORS = dict(absent='1',partial='0.7',documented='0.4',mature='0.2')


def check(path):
    app.config['DATABASE'] = path
    client = app.test_client()
    for key, expected in EXPECTED.items():
        with closing(open_database(path)) as db:
            assert db.execute('PRAGMA integrity_check').fetchone()[0] == 'ok'
            assert not db.execute('PRAGMA foreign_key_check').fetchall()
            case, rows = snapshot(db,key)
        assert [(r['scenario'],r['residual'],r['tier']) for r in rows] == expected
        page = client.get('/register',query_string={'key':key})
        assert page.status_code == 200
        html = page.get_data(as_text=True)
        last = -1
        for rank, row in enumerate(rows,1):
            pos = html.index(row['asset'])
            assert pos > last
            last = pos
            plan = row['plan']
            assert all(plan[k].strip() for k in ('owner','action','due'))
            assert row['evidence'] and row['check'] and row['evidence_type']=='simulated'
            assert plan['state']!='Verified' or plan['proof']
            assert row['owner_review']==(row['impact']==5)
            if row['status']=='pending':
                assert row['priority'] is None and row['residual'] is None
                continue
            score = Decimal(FACTORS[row['control']])*row['likelihood']*row['impact']
            assert score == Decimal(str(row['residual'])) and row['priority']==rank
            assert f"{score:.1f} · {row['tier']}" in html
        pdf = client.get('/report', query_string={'key':key})
        assert pdf.status_code==200 and pdf.data.startswith(b'%PDF')
        print(key, 'passed', len(rows), 'findings')


if __name__ == '__main__':
    if not __debug__:
        raise SystemExit('Run without -O to enable validation checks.')
    with TemporaryDirectory() as tmp:
        path = Path(tmp)/'cases.sqlite'
        with closing(sqlite3.connect(ROOT/'case_baseline.sqlite')) as src, closing(sqlite3.connect(path)) as dest:
            src.backup(dest)
        check(path)
