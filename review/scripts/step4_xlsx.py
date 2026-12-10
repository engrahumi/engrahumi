"""Step 4 workbook: PRISMA update, summary, codebook, extraction table."""
import json, sys, collections
from openpyxl import Workbook
from openpyxl.styles import Font, PatternFill, Alignment
from openpyxl.utils import get_column_letter

x = json.load(open(sys.argv[1]))
out = sys.argv[2]
ok = [r for r in x if r['Sufficient information'] == 'Yes']
no = [r for r in x if r['Sufficient information'] == 'No']
N = len(ok)
HDR, WHITE = PatternFill('solid', fgColor='1F4E78'), Font(bold=True, color='FFFFFF')

def sheet(ws, headers, rows, widths):
    ws.append(headers)
    for c in ws[1]:
        c.fill, c.font = HDR, WHITE
        c.alignment = Alignment(wrap_text=True, vertical='center')
    for r in rows:
        ws.append(r)
    for i, w in enumerate(widths, 1):
        ws.column_dimensions[get_column_letter(i)].width = w
    ws.freeze_panes = 'A2'
    ws.auto_filter.ref = ws.dimensions

wb = Workbook()
ws = wb.active
ws.title = 'PRISMA'
sheet(ws, ['PRISMA stage', 'Item', 'Count'], [
    ['Identification', 'Records retrieved (4 searches)', 1199],
    ['Identification', 'Duplicates removed', 320],
    ['Screening', 'Records screened (title and abstract)', 879],
    ['Screening', 'Excluded at title/abstract (see Step 3 file)', 326],
    ['Screening', 'Passed title/abstract screening', 553],
    ['Eligibility', 'Excluded: published before 2025 (scope set to 2025-2026)', 553 - len(x)],
    ['Eligibility', 'Assessed for sufficient information', len(x)],
    ['Eligibility', 'Excluded: abstract names no dataset (insufficient information)', len(no)],
    ['Included', 'Studies included in the synthesis', N],
    ['Included', '   journal articles', sum(r['Venue type'] == 'journal' for r in ok)],
    ['Included', '   conference papers', sum(r['Venue type'] == 'conference' for r in ok)],
    ['Included', '   2025', sum(r['Year'] == 2025 for r in ok)],
    ['Included', '   2026', sum(r['Year'] == 2026 for r in ok)],
], [16, 70, 10])

ws = wb.create_sheet('Summary')
rows = []
def yes(f, val='Yes'):
    n = sum(r[f] == val for r in ok)
    return n
for label, n in [
    ('Addresses non-IID data', yes('Non-IID addressed')),
    ('Uses at least one lightweight technique or states a lightweight design', sum(r['Lightweight techniques'] != 'None reported' for r in ok)),
    ('Mentions communication cost', yes('Communication cost reported')),
    ('Quantifies communication cost (number given)', yes('Communication quantified (number in abstract)')),
    ('Mentions latency / real-time operation', yes('Latency reported')),
    ('Quantifies latency (number given)', yes('Latency quantified (number in abstract)')),
    ('Reports energy', yes('Energy reported')),
    ('Reports model size', yes('Model size reported')),
    ('Tests on unseen / zero-day attacks', yes('Unseen / zero-day attacks')),
    ('Runs on a physical device (Raspberry Pi, ESP32, testbed, ...)', sum(r['Real hardware'].startswith('Yes') for r in ok)),
    ('Tests on a dataset not used for training (cross-dataset)', yes('Cross-dataset test')),
    ('States code is available', yes('Code available')),
]:
    rows.append([label, n, round(100 * n / N, 1)])
rows.append(['', '', ''])
for title, field in [('Top datasets', 'Datasets'), ('Models', 'Models'), ('Aggregation / FL variant', 'Aggregation / FL variant'),
                     ('Lightweight techniques', 'Lightweight techniques'), ('Privacy / security add-ons', 'Privacy / security add-ons')]:
    rows.append([title.upper(), 'Studies', '% of included'])
    c = collections.Counter(v for r in ok for v in r[field].split(', '))
    for k, n in c.most_common(12):
        rows.append(['   ' + k, n, round(100 * n / N, 1)])
    rows.append(['', '', ''])
sheet(ws, [f'Indicator (N = {N} included studies, 2025-2026, from abstracts)', 'Studies', '% of included'], rows, [72, 10, 14])

ws = wb.create_sheet('Codebook')
sheet(ws, ['Field', 'Rule used'], [
    ['Source of data', 'Title and abstract of each study. "Not reported" means the abstract does not mention it, not that the study did not do it.'],
    ['Sufficient information', 'Yes if the abstract names at least one dataset.'],
    ['Datasets', 'Named benchmark datasets matched by name; other names captured when written before the word "dataset" and marked "(other)".'],
    ['Models', 'Model families named in the abstract. "Not named" is common when the contribution is the FL algorithm.'],
    ['Lightweight techniques', 'Pruning, quantization, distillation, TinyML, feature selection or reduction, sparsification or compression, or an explicit lightweight design claim.'],
    ['Aggregation / FL variant', 'Named aggregation rules and FL variants (personalized, clustered, hierarchical, asynchronous, custom weighting).'],
    ['Non-IID addressed', 'Abstract mentions non-IID, heterogeneous or skewed data, or Dirichlet partitioning.'],
    ['Model size reported', 'Model size, parameter count, or memory footprint of the model. Communication volume does not count.'],
    ['Latency reported / quantified', 'Reported: any mention of latency, inference time or real-time operation. Quantified: a number with a time unit.'],
    ['Communication cost reported / quantified', 'Reported: any mention. Quantified: a number (MB, KB, %, x-fold) tied to communication.'],
    ['Real hardware', 'A physical device or testbed was used. Future work, emulation, or claims of suitability do not count.'],
    ['Cross-dataset test', 'The model is tested on a dataset or domain it was not trained on.'],
    ['Manual corrections', 'Automatic matches were checked by hand for real hardware, model size and cross-dataset; corrections are listed per study.'],
], [32, 120])

cols = ['ID', 'Title', 'Authors', 'Year', 'Venue', 'Venue type', 'Datasets', 'Models', 'Lightweight techniques',
        'Aggregation / FL variant', 'Privacy / security add-ons', 'Non-IID addressed', 'Clients (as stated)',
        'Model size reported', 'Latency reported', 'Latency quantified (number in abstract)',
        'Communication cost reported', 'Communication quantified (number in abstract)', 'Energy reported',
        'Real hardware', 'Cross-dataset test', 'Unseen / zero-day attacks', 'Code available',
        'Accuracy values in abstract (%)', 'Manual corrections', 'Link', 'Abstract']
W = [7, 55, 22, 6, 30, 10, 30, 28, 30, 30, 24, 10, 12, 10, 10, 12, 12, 12, 10, 26, 10, 10, 9, 16, 40, 18, 90]
ws = wb.create_sheet('Extraction (included)')
sheet(ws, cols + ['Your check'], [[r.get(c, '') for c in cols] + [''] for r in ok], W + [20])
ws = wb.create_sheet('Insufficient info (excluded)')
sheet(ws, ['ID', 'Title', 'Year', 'Venue', 'Models', 'Link', 'Abstract'],
      [[r['ID'], r['Title'], r['Year'], r['Venue'], r['Models'], r['Link'], r['Abstract']] for r in no], [7, 60, 6, 30, 25, 18, 90])
wb.save(out)
print('saved', out, N, len(no))
