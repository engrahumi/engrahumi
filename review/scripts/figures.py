"""Step 5 figures for the systematic review (static, print-ready).

Usage: python3 figures.py extracted_final.json OUT_DIR
Every number is computed from the extraction file; nothing is typed in by hand
except the PRISMA counts from earlier stages, which are passed in PRISMA below.
"""
import json, sys, os, math, collections
import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
from matplotlib.patches import FancyBboxPatch

SRC, OUT = sys.argv[1], sys.argv[2]
os.makedirs(OUT, exist_ok=True)
x = [r for r in json.load(open(SRC)) if r['Sufficient information'] == 'Yes']
N = len(x)

BLUE, ORANGE = '#257de0', '#f47230'
INK, INK2, GRID = '#191919', '#666666', '#e6e6e6'
plt.rcParams.update({
    'font.family': 'Liberation Sans', 'font.size': 9, 'axes.edgecolor': INK2,
    'axes.labelcolor': INK, 'xtick.color': INK2, 'ytick.color': INK,
    'axes.spines.top': False, 'axes.spines.right': False, 'svg.fonttype': 'none',
    'pdf.fonttype': 42,
})

def save(fig, name):
    for ext in ('png', 'pdf'):
        fig.savefig(os.path.join(OUT, f'{name}.{ext}'), dpi=300, bbox_inches='tight')
    plt.close(fig)

def wilson(k, n, z=1.96):
    if n == 0:
        return 0, 0
    p = k / n
    d = 1 + z * z / n
    c = (p + z * z / (2 * n)) / d
    h = z * math.sqrt(p * (1 - p) / n + z * z / (4 * n * n)) / d
    return max(0, c - h), min(1, c + h)

def count(pred, S=None):
    return sum(1 for r in (S or x) if pred(r))

def hbar(ax, labels, values, total, color=BLUE, colors=None, xlabel='Studies'):
    y = list(range(len(labels)))[::-1]
    cols = colors or [color] * len(labels)
    ax.barh(y, values, height=0.62, color=cols, edgecolor='white', linewidth=1)
    ax.set_yticks(y, labels)
    vmax = max(values)
    for yi, v in zip(y, values):
        pc = 100 * v / total
        ax.text(v + vmax * 0.015, yi, f'{v} (<1%)' if 0 < pc < 1 else f'{v} ({pc:.0f}%)', va='center', fontsize=8, color=INK)
    ax.set_xlim(0, vmax * 1.22)
    ax.xaxis.grid(True, color=GRID, linewidth=0.6)
    ax.set_axisbelow(True)
    ax.tick_params(axis='y', length=0)
    ax.set_xlabel(xlabel, color=INK2)

# ---------- Figure 1: PRISMA flow ----------
PRISMA = dict(retrieved=1199, dup=320, screened=879, ex_ta=326, passed=553,
              ex_year=553 - 333, assessed=333, ex_info=333 - N, included=N)
fig, ax = plt.subplots(figsize=(6.6, 6.2))
ax.set_xlim(0, 100); ax.set_ylim(0, 100); ax.axis('off')
def box(xc, yc, w, h, text, bold=False):
    ax.add_patch(FancyBboxPatch((xc - w / 2, yc - h / 2), w, h, boxstyle='round,pad=0.4,rounding_size=1.2',
                                fc='white', ec=INK2, lw=0.9))
    ax.text(xc, yc, text, ha='center', va='center', fontsize=8.2, color=INK, fontweight='bold' if bold else 'normal', linespacing=1.35)
def arrow(x0, y0, x1, y1):
    ax.annotate('', xy=(x1, y1), xytext=(x0, y0), arrowprops=dict(arrowstyle='-|>', color=INK2, lw=0.9, shrinkA=0, shrinkB=0))
L, R = 32, 78
rows = [91, 72, 53, 34, 12]
box(L, rows[0], 44, 12, f"Records identified\n4 searches via Consensus\n(Semantic Scholar / OpenAlex index)\nn = {PRISMA['retrieved']}")
box(R, rows[0], 30, 8, f"Duplicates removed\nn = {PRISMA['dup']}")
box(L, rows[1], 44, 8, f"Records screened (title and abstract)\nn = {PRISMA['screened']}")
box(R, rows[1], 30, 13, f"Excluded n = {PRISMA['ex_ta']}\nnot FL 158 · review 69\nnot IoT 48 · preprint 19\nother 32")
box(L, rows[2], 44, 8, f"Passed screening, 2022–2026\nn = {PRISMA['passed']}")
box(R, rows[2], 30, 8, f"Published before 2025\nn = {PRISMA['ex_year']}")
box(L, rows[3], 44, 8, f"Assessed for sufficient information\nn = {PRISMA['assessed']}")
box(R, rows[3], 30, 8, f"No dataset named in abstract\nn = {PRISMA['ex_info']}")
box(L, rows[4], 44, 10, f"Studies included in the synthesis\nn = {PRISMA['included']}", bold=True)
for a, b in zip(rows, rows[1:]):
    arrow(L, a - (6 if a == rows[0] else 4), L, b + (5 if b == rows[-1] else 4))
for yy in rows[:4]:
    arrow(L + 22, yy, R - 15, yy)
for yy, lab in [(rows[0], 'Identification'), (rows[1], 'Screening'), (rows[3], 'Eligibility'), (rows[4], 'Included')]:
    ax.text(2, yy, lab, rotation=90, ha='center', va='center', fontsize=8, color=INK2)
save(fig, 'Fig1_PRISMA')

# ---------- Figure 2: reporting of deployment evidence (with 95% CI) ----------
ind = [
    ('Addresses non-IID data', lambda r: r['Non-IID addressed'] == 'Yes', 'design'),
    ('Lightweight technique or claim', lambda r: r['Lightweight techniques'] != 'None reported', 'design'),
    ('Communication cost quantified', lambda r: r['Communication quantified (number in abstract)'] == 'Yes', 'evidence'),
    ('Energy reported', lambda r: r['Energy reported'] == 'Yes', 'evidence'),
    ('Latency quantified', lambda r: r['Latency quantified (number in abstract)'] == 'Yes', 'evidence'),
    ('Model size reported', lambda r: r['Model size reported'] == 'Yes', 'evidence'),
    ('Unseen / zero-day attacks tested', lambda r: r['Unseen / zero-day attacks'] == 'Yes', 'evidence'),
    ('Physical device used', lambda r: r['Real hardware'].startswith('Yes'), 'evidence'),
    ('Cross-dataset test', lambda r: r['Cross-dataset test'] == 'Yes', 'evidence'),
    ('Code available', lambda r: r['Code available'] == 'Yes', 'evidence'),
]
fig, ax = plt.subplots(figsize=(6.6, 3.9))
labels = [a for a, _, _ in ind]
ks = [count(p) for _, p, _ in ind]
ps = [100 * k / N for k in ks]
y = list(range(len(ind)))[::-1]
cols = [BLUE if g == 'design' else ORANGE for _, _, g in ind]
ax.barh(y, ps, height=0.62, color=cols, edgecolor='white', linewidth=1)
for yi, k, p in zip(y, ks, ps):
    lo, hi = wilson(k, N)
    ax.plot([100 * lo, 100 * hi], [yi, yi], color=INK, lw=0.8)
    ax.text(100 * hi + 1.5, yi, f'{p:.1f}% ({k})', va='center', fontsize=8, color=INK)
ax.set_yticks(y, labels); ax.tick_params(axis='y', length=0)
ax.set_xlim(0, 80); ax.set_xlabel(f'Share of included studies, % (N = {N}); whiskers: 95% Wilson CI', color=INK2)
ax.xaxis.grid(True, color=GRID, linewidth=0.6); ax.set_axisbelow(True)
from matplotlib.patches import Patch
ax.legend(handles=[Patch(color=BLUE, label='Design choice'), Patch(color=ORANGE, label='Deployment evidence')],
          frameon=False, loc='lower right', fontsize=8)
ax.set_title('What FL-IDS studies for IoT report in their abstracts, 2025–2026', loc='left', fontsize=10, color=INK, pad=8)
save(fig, 'Fig2_Reporting')

# ---------- Figure 3: claim vs evidence among lightweight studies ----------
Lt = [r for r in x if r['Lightweight techniques'] != 'None reported']
steps = [
    ('Claim a lightweight design\nor use a compression technique', len(Lt)),
    ('Report model size\nor quantified latency', count(lambda r: r['Model size reported'] == 'Yes' or r['Latency quantified (number in abstract)'] == 'Yes', Lt)),
    ('Run on a physical device', count(lambda r: r['Real hardware'].startswith('Yes'), Lt)),
]
fig, ax = plt.subplots(figsize=(6.6, 2.2))
hbar(ax, [s for s, _ in steps], [v for _, v in steps], len(Lt), colors=[BLUE, ORANGE, ORANGE], xlabel=f'Studies (percent of the {len(Lt)} lightweight studies)')
ax.set_title('Lightweight claims and the evidence behind them', loc='left', fontsize=10, color=INK, pad=8)
save(fig, 'Fig3_Claim_vs_Evidence')

# ---------- Figure 4: datasets ----------
dc = collections.Counter(d for r in x for d in r['Datasets'].split(', '))
top = dc.most_common(12)
fig, ax = plt.subplots(figsize=(6.6, 3.6))
hbar(ax, [k for k, _ in top], [v for _, v in top], N)
single = count(lambda r: len(r['Datasets'].split(', ')) == 1)
ax.set_title(f'Most used datasets ({single} of {N} studies, {100 * single / N:.0f}%, use a single dataset)', loc='left', fontsize=10, color=INK, pad=8)
save(fig, 'Fig4_Datasets')

# ---------- Figure 5: models and aggregation (two panels) ----------
fig, (a1, a2) = plt.subplots(1, 2, figsize=(7.2, 3.4), gridspec_kw=dict(wspace=0.95))
mc = [(k, v) for k, v in collections.Counter(d for r in x for d in r['Models'].split(', ')).most_common() if k != 'Not named'][:9]
hbar(a1, [k for k, _ in mc], [v for _, v in mc], N)
a1.set_title(f'Model families\n({count(lambda r: r["Models"] == "Not named")} studies name none)', loc='left', fontsize=9.5, color=INK)
ac = [(k, v) for k, v in collections.Counter(d for r in x for d in r['Aggregation / FL variant'].split(', ')).most_common() if k != 'Not reported'][:9]
hbar(a2, [k.replace(' (Krum/median/trimmed/FLTrust)', '\n(Krum, median, ...)').replace(' (FedAdam/Yogi/AvgM)', '\n(FedAdam, ...)') for k, _ in ac], [v for _, v in ac], N)
a2.set_title(f'Aggregation / FL variant\n({count(lambda r: r["Aggregation / FL variant"] == "Not reported")} studies name none)', loc='left', fontsize=9.5, color=INK)
save(fig, 'Fig5_Models_Aggregation')

# ---------- Figure 6: lightweight techniques ----------
lc = [(k, v) for k, v in collections.Counter(d for r in x for d in r['Lightweight techniques'].split(', ')).most_common() if k != 'None reported']
fig, ax = plt.subplots(figsize=(6.6, 2.8))
hbar(ax, [k for k, _ in lc], [v for _, v in lc], N)
ax.set_title('Lightweight techniques named in abstracts', loc='left', fontsize=10, color=INK, pad=8)
save(fig, 'Fig6_Lightweight')

# ---------- Table: 2025 vs 2026 ----------
rows = []
for y_ in (2025, 2026):
    S = [r for r in x if r['Year'] == y_]
    rows.append({'Year': y_, 'Studies': len(S), **{lab: f'{count(p, S)} ({100 * count(p, S) / len(S):.1f}%)' for lab, p, _ in ind}})
json.dump({'N': N, 'by_year': rows, 'indicators': {lab: k for (lab, _, _), k in zip(ind, ks)}}, open(os.path.join(OUT, 'step5_numbers.json'), 'w'), indent=1)
print('done', N, 'figures in', OUT)
