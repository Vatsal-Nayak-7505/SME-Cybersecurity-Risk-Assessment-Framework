from datetime import date
from flask import abort
from risk import register

STATES = ('Open', 'In progress', 'Implemented', 'Verified')
GUIDANCE = {
    '01': ('Enforce MFA on the mailbox and review exceptions.', 'Dated policy check covering this mailbox'),
    '02': ('Call a known supplier number before approving changes.', 'Redacted callback and approval record'),
    '03': ('Restore an isolated backup and compare downtime with tolerance.', 'Timed restore exercise'),
    '04': ('Revoke access on departure and check shared services.', 'Departure and access removal dates'),
    '05': ('Limit shared folders to authorized recipients.', 'Access review and sharing test'),
    '06': ('Move billing to a supported version and test the fallback.', 'Version record and fallback exercise'),
    '07': ('Test recovery of the latest ledger in a separate location.', 'Dated restore result and recent entry check'),
    '08': ('Rehearse offline dispatch with a current order export.', 'Dispatch drill and reconciliation record')
}


def snapshot(db, key):
    db.execute('BEGIN')
    case = db.execute('SELECT * FROM assessments WHERE id=?', (key,)).fetchone()
    if not case:
        abort(404)
    history = {}
    for change in db.execute('SELECT * FROM treatments WHERE assessment_id=? ORDER BY revision DESC', (key,)):
        history.setdefault((change['scenario'], change['asset']), []).append(dict(change))
    rows = []
    for finding in register(db, key):
        row = dict(finding)
        code = row['scenario']
        row['history'] = history.get((code, row['asset']), [])
        row['suggestion'], row['check'] = GUIDANCE.get(code, ('Review the finding with its owner.', 'Owner review record'))
        if row['status'] == 'pending':
            row['suggestion'] = 'Collect missing evidence before rating this risk.'
        if row['status'] != 'excluded':
            row['plan'] = row['history'][0] if row['history'] else dict(
                state='Open', owner=row['owner'], action=row['action'], due=row['review_on'],
                proof='', revision=0)
            plan = row['plan']
            row['late'] = plan['state'] != 'Verified' and date.fromisoformat(plan['due']) < date.today()
        rows.append(row)
    db.commit()
    return case, rows


def update(db, form):
    key, code, asset = (form[k] for k in ('key','scenario','asset'))
    state, action, owner, due, proof = (form[k].strip() for k in ('state','action','owner','due','proof'))
    try:
        deadline = date.fromisoformat(due)
        revision = int(form['revision'])
    except ValueError:
        abort(400, 'Invalid date or revision.')
    if state not in STATES or not owner or not action or (state == 'Verified' and not proof):
        abort(400, 'Enter the action, owner and verification evidence for verified work.')
    with db:
        db.execute('BEGIN IMMEDIATE')
        reference = (key, code, asset)
        finding = db.execute('''SELECT assessed_on FROM assessments JOIN findings ON id=assessment_id
                     WHERE id=? AND scenario=? AND asset=? AND status!='excluded' ''', reference).fetchone()
        if not finding or deadline < date.fromisoformat(finding[0]):
            abort(400, 'Check the finding and due date.')
        current = db.execute('''SELECT COALESCE(MAX(revision),0) FROM treatments
                          WHERE assessment_id=? AND scenario=? AND asset=?''', reference).fetchone()[0]
        if current != revision:
            abort(409, 'A newer update exists. Reopen the register before editing.')
        db.execute('''INSERT INTO treatments
            (assessment_id,scenario,asset,revision,state,action,owner,due,proof)
            VALUES (?,?,?,?,?,?,?,?,?)''', (*reference, revision+1, state, action, owner,
                                             deadline.isoformat(), proof))
    return key
