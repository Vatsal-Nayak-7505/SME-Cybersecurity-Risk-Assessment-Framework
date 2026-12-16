"""Generate a report from the same assessment snapshot as the register."""
from io import BytesIO
from xml.sax.saxutils import escape

from reportlab.lib.colors import HexColor
from reportlab.lib.pagesizes import A4
from reportlab.lib.styles import ParagraphStyle
from reportlab.platypus import SimpleDocTemplate, Paragraph, Spacer, Table, TableStyle


def page_footer(canvas, doc):
    canvas.setFont('Helvetica', 9)
    canvas.setFillColor(HexColor('#496070'))
    canvas.drawString(40, 28, 'SME risk assessment   /   Vatsal Nayak')
    canvas.drawRightString(554, 28, str(doc.page))


def build_report(case, rows, reviews=()):
    stream = BytesIO()
    doc = SimpleDocTemplate(stream, pagesize=A4, title='SME risk assessment',
                            leftMargin=40, rightMargin=40, topMargin=36, bottomMargin=50)
    story = []

    def line(text, size=10, heading=False):
        style = ParagraphStyle('line', fontName='Helvetica-Bold' if heading else 'Helvetica',
                               fontSize=size, leading=size*1.3, spaceAfter=4,
                               keepWithNext=heading,
                               textColor=HexColor('#056659' if heading else '#193448'))
        story.append(Paragraph(escape(str(text)), style))

    line('CYBERSECURITY   /   RISK AND MITIGATION REPORT', 10, True)
    line(case['business'], 21, True)
    line(f"{case['assessed_on']}   /   {case['assessor']}   /   {case['model']}")
    line(case['scope'])
    plans = [r['plan'] for r in rows if 'plan' in r]
    verified = sum(p['state']=='Verified' for p in plans)
    pending = sum(r['status']=='pending' for r in rows)
    line(f'{len(plans)-pending} ranked   |   {pending} pending   |   {len(rows)-len(plans)} excluded'
         f'   |   {verified} of {len(plans)} actions verified')
    if any(r['evidence_type']=='simulated' for r in rows):
        line('Includes simulated evidence for training.', 10, True)
    story.append(Spacer(1,6))
    table = [['Rank','Scenario','Raw','Residual','Rating','Action status']]
    for r in rows:
        result = r['tier'] or r['status'].capitalize()
        score = '-' if not r['priority'] else f"{r['residual']:.1f}"
        table.append([r['priority'] or '-',str(r['scenario'])[:8],r['raw_score'] or '-',score,
                      result,r.get('plan',{}).get('state','-')])
    grid = Table(table,colWidths=[50,77,54,75,116,142],repeatRows=1)
    grid.setStyle(TableStyle([('BACKGROUND',(0,0),(-1,0),HexColor('#17394b')),
                              ('TEXTCOLOR',(0,0),(-1,0),HexColor('#ffffff')),
                              ('ROWBACKGROUNDS',(0,1),(-1,-1),[HexColor('#e9f5f2'),HexColor('#f5f8fa')]),
                              ('FONTSIZE',(0,0),(-1,-1),9)]))
    story.extend([grid, Spacer(1,10)])
    for row in rows:
        line(f"{row['scenario']}   /   {row['asset']}",13,True)
        if row['priority']:
            factor = row['residual']/row['raw_score']
            line(f"Likelihood {row['likelihood']} × impact {row['impact']} × {factor:.1f} "
                 f"({row['control']}) = {row['residual']:.1f}   /   {row['tier']}"
                 + ('   /   Owner review required' if row['owner_review'] else ''))
        line(f"{row['question']}  {row['answer']}")
        line(f"Evidence ({row['evidence_type']}) · {row['evidence']}")
        line(row['rationale'])
        if 'plan' in row:
            plan = row['plan']
            line(f"{plan['state']}   /   {plan['owner']}   /   Due {plan['due']}"
                 + ('   /   Overdue' if row['late'] else ''),10,True)
            line(plan['action'])
            line('Check · '+row['check'])
            if plan['proof']:
                line('Progress or verification · '+plan['proof'])
        story.append(Spacer(1,6))
    line('Priority comparison',13,True)
    if not any(review['source']=='Independent interview' for review in reviews):
        line('Independent owner ranking pending.')
    for review in reviews:
        line(f"{review['source']} / {review['role']} / {review['reviewed_on']}",10,True)
        line(review['summary'])
        if review['notes']:
            line(review['notes'])
    line('Scores reflect the assessment date. Record a new assessment to measure the effect of a change.',9)
    doc.build(story,onFirstPage=page_footer,onLaterPages=page_footer)
    stream.seek(0)
    return stream
