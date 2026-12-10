"""Title/abstract screening against the review protocol. Writes screened.json."""
import json, re, collections, sys

d = json.load(open(sys.argv[1]))

def has(pat, s):
    return re.search(pat, s, re.I) is not None

FL = r'federat'
IDS = r'intrusion|anomal|attack|malware|botnet|threat|ddos|cyber[- ]?security|detection'
IOT = r'IoT|IIoT|IoHT|internet of (things|vehicles|medical)|\bIoV\b|\bIoMT\b|\bedge\b|sensor|smart (home|grid|city|cities)|cyber[- ]physical|industrial|vehicular|\bUAV|drone|\bMQTT|5G|6G'
REVIEW_T = r'\bsurvey\b|\breview\b|systematic (literature|mapping)|state[- ]of[- ]the[- ]art|taxonomy|overview|\bSoK\b'
PREPRINT_V = r'arxiv|biorxiv|ssrn|research square|preprint|techrxiv|medrxiv|engrxiv'
EXPER = r'dataset|data set|accuracy|f1|precision|recall|experiment|evaluat|simulat|benchmark|outperform|achiev|result'

for r in d:
    t, a, v = r['title'], r['abstract'], r['venue'] or ''
    ta = t + ' ' + a
    reason = ''
    if r['year'] is None or not (2022 <= r['year'] <= 2026):
        reason = 'E1 outside 2022-2026'
    elif has(REVIEW_T, t):
        reason = 'E2 review/survey'
    elif has(PREPRINT_V, v):
        reason = 'E3 preprint'
    elif not has(FL, ta):
        reason = 'E4 not federated learning'
    elif not has(IDS, ta):
        reason = 'E5 not intrusion/attack detection'
    elif not (has(IOT, ta) or re.search(r'IoT|IoHT', ta)):
        reason = 'E6 not IoT/IIoT/edge'
    elif not has(EXPER, a):
        reason = 'E7 no experimental evaluation'
    r['screen'] = 'exclude' if reason else 'include'
    r['reason'] = reason
    # flags for manual check
    flags = []
    if v.strip().lower() in ('', 'unknown journal'):
        flags.append('venue unknown')
    if r['screen'] == 'include' and has(r'\breview\b|survey', a[:300]):
        flags.append('abstract mentions review')
    if r['screen'] == 'include' and not has(r'intrusion|attack|malware|botnet|ddos', ta):
        flags.append('anomaly only')
    r['flags'] = '; '.join(flags)

c = collections.Counter(r['reason'] or 'INCLUDED' for r in d)
for k, n in sorted(c.items()):
    print(f'{n:4d}  {k}')
print('flags among included:', collections.Counter(f for r in d if r['screen'] == 'include' for f in r['flags'].split('; ') if f))
json.dump(d, open(sys.argv[2], 'w'), ensure_ascii=False, indent=1)
