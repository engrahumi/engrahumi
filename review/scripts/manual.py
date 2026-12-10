"""Apply manual screening decisions, mark venue type."""
import json, re, sys, collections
d = json.load(open(sys.argv[1]))
MAN = {
 **{i: 'E2 review/survey' for i in [128, 412, 702]},
 **{i: 'E8 non-security anomaly detection (faults, maintenance, process monitoring)' for i in
    [358, 425, 465, 333, 350, 368, 392, 417, 861, 481, 487, 431, 719]},
 **{i: 'E9 robustness of FL itself, not network intrusion detection' for i in [819, 419]},
}
for i, why in MAN.items():
    d[i]['screen'], d[i]['reason'], d[i]['manual'] = 'exclude', why, 'yes'
CONF = r'conference|symposium|proceedings|workshop|congress|\bconf\b|summit|forum|\bICC\b|GLOBECOM|INFOCOM|lecture notes'
for r in d:
    r['venue_type'] = 'conference' if re.search(CONF, r['venue'] or '', re.I) else ('unknown' if (r['venue'] or '').strip().lower() in ('', 'unknown journal') else 'journal')
json.dump(d, open(sys.argv[2], 'w'), ensure_ascii=False, indent=1)
inc = [r for r in d if r['screen'] == 'include']
print('included', len(inc), collections.Counter(r['venue_type'] for r in inc))
print('included journal by year', sorted(collections.Counter(r['year'] for r in inc if r['venue_type']=='journal').items()))
print(collections.Counter(r['reason'] or 'INCLUDED' for r in d))
