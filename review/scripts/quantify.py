"""Add stricter 'quantified' columns: a number with a unit must appear."""
import json, re, sys
x = json.load(open(sys.argv[1]))
NUM = r'\d+(?:[.,]\d+)?'
for r in x:
    a = r['Abstract']
    r['Latency quantified (number in abstract)'] = 'Yes' if re.search(NUM + r'\s?(ms|milliseconds?|µs|μs|microseconds?|seconds?|s/sample)\b', a) else 'No'
    comm = re.search(r'communication|uplink|bandwidth|transmission|upload', a, re.I)
    r['Communication quantified (number in abstract)'] = 'Yes' if comm and re.search(
        r'(communication|uplink|bandwidth|transmission|upload)[^.]{0,80}?' + NUM + r'\s?(%|MB|KB|kB|GB|bytes|×|x\b|times|fold)|' +
        NUM + r'\s?(%|MB|KB|kB|×|times|fold)[^.]{0,60}?(communication|uplink|bandwidth|transmission)', a, re.I) else 'No'
json.dump(x, open(sys.argv[2], 'w'), ensure_ascii=False, indent=1)
y = [r for r in x if r['Sufficient information'] == 'Yes']
for f in ['Latency quantified (number in abstract)', 'Communication quantified (number in abstract)']:
    print(f, sum(r[f] == 'Yes' for r in y), 'of', len(y))
