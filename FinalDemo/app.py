"""Single-user local assessment workspace."""
import json
import secrets
import sqlite3
from datetime import date
from uuid import uuid4

from flask import Flask, abort, g, redirect, render_template, request, url_for
from risk import ROOT, FIELDS, open_database, save
from flask import send_file
from tracking import snapshot, update, STATES
from report import build_report
from priorities import SOURCES, comparisons, record

app = Flask(__name__)
app.config.update(DATABASE=ROOT / 'risk.sqlite', MAX_CONTENT_LENGTH=1024*1024,
                  TRUSTED_HOSTS=['localhost', '127.0.0.1'])
app.jinja_env.globals['token'] = secrets.token_hex(32)
catalogue = {
    '01': ('Owner email', 'Is multifactor authentication enforced on the owner’s mailbox?'),
    '02': ('Supplier payments', 'How are supplier bank changes verified?'),
    '03': ('Production schedule', 'When did staff last restore a schedule from isolated backups?'),
    '04': ('Employee access', 'How do you verify that departing staff lose access?'),
    '05': ('Client files', 'Who can open shared client folders?'),
    '06': ('Billing software', 'Does the installed version receive security updates?'),
    '07': ('Accounting ledger', 'Can the latest ledger be restored?'),
    '08': ('Online orders', 'How would you fulfil orders during a provider outage?')
}


@app.before_request
def connect():
    if request.method == 'POST' and request.form.get('token') != app.jinja_env.globals['token']:
        abort(403, 'Reload the page after restarting the application.')
    g.db = open_database(app.config['DATABASE'])
    g.db.execute('''CREATE TABLE IF NOT EXISTS drafts (
        id TEXT PRIMARY KEY, revision INTEGER NOT NULL, body TEXT NOT NULL)''')


@app.teardown_request
def close(error):
    if 'db' in g:
        g.db.close()


@app.get('/')
def home():
    drafts = [json.loads(row['body']) for row in g.db.execute('SELECT body FROM drafts ORDER BY rowid DESC')]
    cases = g.db.execute('SELECT * FROM assessments ORDER BY rowid DESC').fetchall()
    return render_template('home.html', drafts=drafts, cases=cases)


@app.get('/new')
def new():
    case = dict(id=uuid4().hex, assessed_on=date.today().isoformat(), revision=0, findings=[])
    return edit_page(case)


def edit_page(case, message=None):
    rows = {row['scenario']: row for row in case['findings']}
    return render_template('edit.html', case=case, rows=rows, catalogue=catalogue, message=message)


@app.get('/draft/<key>')
def resume(key):
    row = g.db.execute('SELECT body FROM drafts WHERE id=?', (key,)).fetchone()
    if not row:
        abort(404)
    return edit_page(json.loads(row['body']))


def read_form(key):
    data = request.form
    case = {field: data.get(field, '').strip() for field in ('business','assessor','scope','assessed_on')}
    case.update(id=key, revision=int(data['revision']), findings=[], previous_id=data.get('previous_id') or None)
    for code in data.getlist('selected'):
        if code not in catalogue:
            abort(400)
        row = {field: data.get(code + field, '').strip() for field in FIELDS}
        row.update(scenario=code, question=catalogue[code][1])
        rated = row['status'] == 'rated'
        for field in ('likelihood','impact'):
            row[field] = int(row[field]) if rated and row[field] else None
        row['control'] = row['control'] if rated else None
        case['findings'].append(row)
    return case


@app.post('/edit/<key>')
def submit(key):
    try:
        case = read_form(key)
    except ValueError:
        abort(400, 'Use whole numbers for ratings.')
    db = g.db
    try:
        db.execute('BEGIN IMMEDIATE')
        draft = db.execute('SELECT revision FROM drafts WHERE id=?', (key,)).fetchone()
        finished = db.execute('SELECT 1 FROM assessments WHERE id=?', (key,)).fetchone()
        if finished:
            db.rollback()
            return redirect(url_for('results', key=key))
        if case['revision'] != (draft['revision'] if draft else 0):
            db.rollback()
            return edit_page(case, 'A newer draft exists. Reopen it from Assessments.'), 409
        if request.form.get('intent') == 'draft':
            case['revision'] += 1
            db.execute('INSERT OR REPLACE INTO drafts VALUES (?,?,?)',
                       (key, case['revision'], json.dumps(case)))
            db.commit()
            return redirect(url_for('home'))
        db.execute('DELETE FROM drafts WHERE id=?', (key,))
        save(db, case)  # Commits the draft removal and all Step 4 rows together.
        return redirect(url_for('results', key=key))
    except (ValueError, sqlite3.IntegrityError) as error:
        db.rollback()
        return edit_page(case, f'Check the assessment fields. {error}'), 400


@app.get('/register')
def results():
    key = request.args.get('key')
    case, rows = snapshot(g.db, key)
    related = g.db.execute('SELECT id, assessed_on FROM assessments WHERE previous_id=?', (key,)).fetchall()
    return render_template('register.html', case=case, rows=rows, states=STATES, related=related,
                           reviews=comparisons(g.db, key, rows))


@app.route('/priorities', methods=['GET','POST'])
def priorities():
    key = request.args.get('key')
    case, rows = snapshot(g.db, key)
    options = {}
    for row in sorted(rows, key=lambda r: r['scenario']):
        if row['status'] != 'excluded':
            options.setdefault(row['scenario'], []).append(row['asset'])
    error = None
    if request.method == 'POST':
        try:
            record(g.db, key, options, request.form)
            return redirect(url_for('results', key=key, _anchor='priorities'))
        except ValueError as exc:
            error = str(exc)
    return render_template('priorities.html', case=case, options=options, sources=SOURCES,
                           today=date.today().isoformat(), error=error), 400 if error else 200


@app.post('/treatment')
def treatment():
    key = update(g.db, request.form)
    return redirect(url_for('results', key=key, focus=request.form['asset'], _anchor='register'))


@app.get('/report')
def report():
    case, rows = snapshot(g.db, request.args.get('key'))
    return send_file(build_report(case, rows, comparisons(g.db, case['id'], rows)), mimetype='application/pdf',
                     as_attachment=True, download_name='SME_Assessment.pdf', max_age=0)


@app.get('/reassess')
def reassess():
    old, rows = snapshot(g.db, request.args.get('key'))
    case = dict(old)
    case.update(previous_id=old['id'], id=uuid4().hex, revision=0, findings=[], assessed_on='')
    # Require fresh answers for the follow-up, including a fresh control rating.
    for row in rows:
        if row['scenario'] in catalogue and row['status'] != 'excluded':
            case['findings'].append(dict(scenario=row['scenario'], asset=row['asset'],
                                         owner=row['plan']['owner'], action=row['plan']['action']))
    return edit_page(case)


if __name__ == '__main__':
    app.run(host='127.0.0.1', port=5050)
