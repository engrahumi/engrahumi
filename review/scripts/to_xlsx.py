"""Write the screening log workbook: PRISMA counts, search log, included, excluded."""
import json, sys, collections
from openpyxl import Workbook
from openpyxl.styles import Font, PatternFill, Alignment
from openpyxl.utils import get_column_letter

d = json.load(open(sys.argv[1]))
out = sys.argv[2]
raw_total = int(sys.argv[3])

HDR = PatternFill('solid', fgColor='1F4E78')
WHITE = Font(bold=True, color='FFFFFF')

def sheet(ws, headers, rows, widths):
    ws.append(headers)
    for c in ws[1]:
        c.fill, c.font = HDR, WHITE
        c.alignment = Alignment(vertical='center', wrap_text=True)
    for r in rows:
        ws.append(r)
    for i, w in enumerate(widths, 1):
        ws.column_dimensions[get_column_letter(i)].width = w
    ws.freeze_panes = 'A2'
    ws.auto_filter.ref = ws.dimensions

wb = Workbook()

# PRISMA
ws = wb.active
ws.title = 'PRISMA'
inc = [r for r in d if r['screen'] == 'include']
exc = [r for r in d if r['screen'] == 'exclude']
reasons = collections.Counter(r['reason'] for r in exc)
rows = [
    ['Identification', 'Records retrieved (4 searches)', raw_total],
    ['Identification', 'Duplicates removed', raw_total - len(d)],
    ['Screening', 'Records screened (title and abstract)', len(d)],
    ['Screening', 'Records excluded', len(exc)],
]
for k, n in sorted(reasons.items()):
    rows.append(['Screening', '   ' + k, n])
rows += [
    ['Screening', 'Records passing title/abstract screening', len(inc)],
    ['Screening', '   of which journal articles', sum(r['venue_type'] == 'journal' for r in inc)],
    ['Screening', '   of which conference papers', sum(r['venue_type'] == 'conference' for r in inc)],
    ['Eligibility', 'Full-text assessment', 'pending (step 4)'],
]
sheet(ws, ['PRISMA stage', 'Item', 'Count'], rows, [16, 70, 18])

# Search log
ws = wb.create_sheet('Search log')
sheet(ws, ['Search', 'Source', 'Query', 'Years', 'Date run', 'Records'], [
    ['Q1', 'Consensus (Semantic Scholar + OpenAlex index)', 'federated learning intrusion detection Internet of Things', '2022-2026', '2026-12-10', 300],
    ['Q2', 'Consensus (Semantic Scholar + OpenAlex index)', 'federated learning anomaly and attack detection for IoT and IIoT edge networks', '2022-2026', '2026-12-10', 299],
    ['Q3', 'Consensus (Semantic Scholar + OpenAlex index)', 'lightweight federated intrusion detection resource-constrained IoT devices deployment', '2022-2026', '2026-12-10', 300],
    ['Q4', 'Consensus (Semantic Scholar + OpenAlex index)', 'federated learning intrusion detection Internet of Things', '2022-2023', '2026-12-10', 300],
], [8, 42, 80, 12, 12, 10])

cols = ['ID', 'Title', 'Authors', 'Year', 'Venue', 'Venue type', 'Citations', 'Found by', 'Flags', 'Link', 'Abstract']
def row(i, r):
    return [f'R{i:03d}', r['title'], r['authors'], r['year'], r['venue'], r['venue_type'],
            r['citations'], r['query'], r['flags'], r['url'], r['abstract']]
W = [7, 60, 25, 6, 35, 11, 9, 10, 18, 20, 90]

ws = wb.create_sheet('Included')
sheet(ws, cols + ['Your check (OK / exclude + reason)'],
      [row(i, r) + [''] for i, r in enumerate(d) if r['screen'] == 'include'], W + [26])
ws = wb.create_sheet('Excluded')
sheet(ws, ['ID', 'Title', 'Year', 'Venue', 'Exclusion reason', 'Manual decision', 'Link', 'Abstract'],
      [[f'R{i:03d}', r['title'], r['year'], r['venue'], r['reason'], r.get('manual', ''), r['url'], r['abstract']]
       for i, r in enumerate(d) if r['screen'] == 'exclude'], [7, 60, 6, 35, 45, 10, 20, 90])
wb.save(out)
print('saved', out, len(inc), len(exc))
