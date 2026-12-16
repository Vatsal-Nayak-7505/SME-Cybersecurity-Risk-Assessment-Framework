"""Compare distinct scenario IDs. Pending concerns can appear in the interview."""
import json
from datetime import date

SOURCES = ('Independent interview', 'After seeing results', 'Simulation')


def compare(rows, choices):
    ranked = []
    for row in rows:
        if row['priority'] and row['scenario'] not in ranked:
            ranked.append(row['scenario'])
    top = ranked[:3]
    shared = [code for code in choices if code in top]
    if not top or not choices:
        return 'Comparison pending. Both lists need at least one ranked concern.'
    first = 'Yes' if top[0] == choices[0] else 'No'
    return (f"First choice matches? {first}. Shared concerns: {len(shared)} "
            f"(reviewer list {len(choices)}, model list {len(top)}). "
            f"Reviewer order: {', '.join(choices)}. Model order: {', '.join(top)}.")


def record(db, key, allowed, data):
    source = data.get('source')
    role = data.get('role','').strip()
    choices = data.getlist('choice')
    while choices and not choices[-1]:
        choices.pop()
    if source not in SOURCES or not role:
        raise ValueError('Select the source and enter the reviewer role.')
    if not 1 <= len(choices) <= 3 or len(set(choices)) != len(choices) or not set(choices) <= set(allowed):
        raise ValueError('Choose one to three distinct concerns in order without gaps.')
    day = date.fromisoformat(data.get('reviewed_on',''))
    with db:
        db.execute('''INSERT INTO priority_reviews
            (assessment_id, source, role, reviewed_on, choices, notes) VALUES (?,?,?,?,?,?)''',
            (key, source, role, day.isoformat(), json.dumps(choices), data.get('notes','').strip()))


def comparisons(db, key, rows):
    reviews = db.execute('SELECT * FROM priority_reviews WHERE assessment_id=? ORDER BY review_id DESC', (key,))
    return [dict(r, summary=compare(rows,json.loads(r['choices']))) for r in reviews]
