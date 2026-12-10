"""Manual corrections after checking evidence snippets in abstracts."""
import json, sys
x = json.load(open(sys.argv[1]))
FIX = {
 ('R184', 'Real hardware'): ('Not reported', 'profiling on A100 GPU, not edge hardware'),
 ('R218', 'Real hardware'): ('Not reported', 'only claims potential for deployment'),
 ('R346', 'Real hardware'): ('Not reported', 'deployment named as future work'),
 ('R484', 'Real hardware'): ('Not reported', 'testbed named as future work'),
 ('R568', 'Real hardware'): ('Not reported', 'simulated clients, no device'),
 ('R091', 'Real hardware'): ('Emulated only: ARM Cortex-M4', 'emulated platform, not physical'),
 ('R456', 'Real hardware'): ('Unclear (claims suitability for RPi4B/Arduino)', 'deployment not stated explicitly'),
 ('R013', 'Model size reported'): ('Not reported', 'MB figures are communication overhead'),
 ('R428', 'Model size reported'): ('Not reported', 'MB figure is total communication'),
 ('R562', 'Model size reported'): ('Not reported', 'MB/round is communication'),
 ('R583', 'Model size reported'): ('Not reported', 'communication footprint, not model size'),
 ('R315', 'Model size reported'): ('Not reported', 'KB figure is communication overhead'),
 ('R038', 'Cross-dataset test'): ('Not reported', 'phrase "across domains" refers to application areas'),
 ('R276', 'Cross-dataset test'): ('Not reported', 'multi-domain training, no unseen-dataset test'),
 ('R482', 'Cross-dataset test'): ('Not reported', 'cross-domain data sharing, not a test'),
 ('R590', 'Cross-dataset test'): ('Not reported', 'multi-domain network, not a dataset test'),
}
by = {r['ID']: r for r in x}
for r in x:
    r.setdefault('Manual corrections', '')
n = 0
for (i, f), (v, why) in FIX.items():
    if i in by:
        by[i][f] = v
        by[i]['Manual corrections'] += f'{f}: {why}. '
        n += 1
json.dump(x, open(sys.argv[2], 'w'), ensure_ascii=False, indent=1)
print('applied', n)
