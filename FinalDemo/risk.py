"""Local SME risk register. Run python risk.py for the retail demonstration."""
import argparse
import json
import sqlite3
from contextlib import closing
from datetime import date
from pathlib import Path

ROOT = Path(__file__).resolve().parent
HEADER = 'id business assessed_on assessor scope previous_id'.split()
FIELDS = ('scenario asset question answer evidence evidence_type rationale owner action '
          'review_on status likelihood impact control').split()


def open_database(path):
    if sqlite3.sqlite_version_info < (3, 31, 0):
        raise RuntimeError('Use a Python installation with SQLite 3.31 or newer.')
    db = sqlite3.connect(path)
    db.row_factory = sqlite3.Row
    db.execute('PRAGMA foreign_keys = ON')
    db.executescript((ROOT / 'schema.sql').read_text(encoding='utf-8'))
    return db


def require_text(record, keys):
    if not isinstance(record, dict):
        raise ValueError('Expected a JSON object.')
    for key in keys:
        if not isinstance(record.get(key), str) or not record[key].strip():
            raise ValueError(f'Provide a nonempty text value for {key}.')


def save(db, case):
    require_text(case, HEADER[:-1])
    day = date.fromisoformat(case['assessed_on'])
    if not isinstance(case.get('findings'), list) or not case['findings']:
        raise ValueError('Provide at least one finding.')
    with db:
        previous = case.get('previous_id')
        if previous is not None:
            require_text(case, ['previous_id'])
            old = db.execute('SELECT * FROM assessments WHERE id=?', (previous,)).fetchone()
            if not old or old['business'] != case['business'] or day <= date.fromisoformat(old['assessed_on']):
                raise ValueError('A reassessment needs an earlier record for the same business.')
        db.execute('INSERT INTO assessments (id,business,assessed_on,assessor,scope,previous_id) '
                   'VALUES (?,?,?,?,?,?)', [case.get(key) for key in HEADER])
        for row in case['findings']:
            require_text(row, FIELDS[:-3])
            if date.fromisoformat(row['review_on']) < day:
                raise ValueError('Review date precedes the assessment.')
            if row['status'] == 'rated':
                for key in ('likelihood', 'impact'):
                    if type(row.get(key)) is not int or not 1 <= row[key] <= 5:
                        raise ValueError(f'{key} must be an integer from 1 to 5.')
                require_text(row, ['control'])
            columns = ','.join(FIELDS)
            placeholders = ','.join('?' for key in FIELDS)
            db.execute(f'INSERT INTO findings (assessment_id,{columns}) VALUES (?,{placeholders})',
                       [case['id']] + [row.get(key) for key in FIELDS])


def register(db, case_id):
    return db.execute('SELECT * FROM risk_register WHERE assessment_id=? '
                      'ORDER BY priority IS NULL, priority, status, scenario, asset', (case_id,)).fetchall()


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--db', type=Path, default=ROOT / 'risk.sqlite')
    group = parser.add_mutually_exclusive_group()
    group.add_argument('--load', type=Path, help='Import a new assessment JSON file')
    group.add_argument('--show', help='Display a saved assessment ID')
    args = parser.parse_args()
    with closing(open_database(args.db)) as db:
        case_id = args.show or 'DEMO-01'
        if args.load or (args.show is None and not register(db, case_id)):
            path = args.load or ROOT / 'retail.json'
            case = json.loads(path.read_text(encoding='utf-8-sig'))
            save(db, case)
            case_id = case['id']
        header = db.execute('SELECT * FROM assessments WHERE id=?', (case_id,)).fetchone()
        if not header:
            raise ValueError('Unknown assessment ID.')
        print(case_id, header['business'], header['assessed_on'], header['model'])
        for row in register(db, case_id):
            result = row['status']
            if row['priority']:
                result = f"#{row['priority']}  {row['residual']:.1f}  {row['tier']}"
            if row['owner_review']:
                result += '  [owner review]'
            print(f"{row['scenario']}  {row['asset']}  |  {result}")
            print(f"    {row['owner']} by {row['review_on']}  |  {row['action']}")


if __name__ == '__main__':
    try:
        main()
    except (ValueError, OSError, sqlite3.Error, RuntimeError) as error:
        raise SystemExit(f'Assessment error: {error}')
