"""Parse Consensus search result files into records; merge and dedupe."""
import json, re, sys, csv

HEAD = re.compile(r'^\[(\d+)\] \[(.+)\]\((https://consensus\.app/[^)]+)\) \((.*)\)\s*$')

def parse(path, query):
    text = json.load(open(path))[0]['text']
    recs, cur = [], None
    for line in text.splitlines():
        m = HEAD.match(line)
        if m:
            if cur: recs.append(cur)
            meta = m.group(4)
            # meta: "Authors, Year, N citations, Venue"
            ym = re.search(r'(?:^|, )(\d{4}), (\d+) citations?(?:, (.*))?$', meta)
            authors = meta[:ym.start()] if ym else meta
            cur = dict(title=m.group(2).strip(), url=m.group(3), authors=authors,
                       year=int(ym.group(1)) if ym else None,
                       citations=int(ym.group(2)) if ym else None,
                       venue=(ym.group(3) or '').strip() if ym else '',
                       id='', abstract='', query=query)
            continue
        if cur is None: continue
        s = line.strip()
        if s.startswith('id: ') and not cur['id']:
            cur['id'] = s[4:]
        elif s.startswith('IMPORTANT INSTRUCTIONS') or s.startswith('Upgrade to Consensus'):
            recs.append(cur); cur = None
        elif s:
            cur['abstract'] += (' ' if cur['abstract'] else '') + s
    if cur: recs.append(cur)
    return recs

def norm(t):
    return re.sub(r'[^a-z0-9]', '', t.lower())

if __name__ == '__main__':
    out = sys.argv[1]
    pairs = sys.argv[2:]
    allrecs = []
    for i in range(0, len(pairs), 2):
        r = parse(pairs[i], pairs[i + 1])
        print(pairs[i], len(r))
        allrecs += r
    seen, merged = {}, []
    for r in allrecs:
        k = norm(r['title'])
        if k in seen:
            if r['query'] not in seen[k]['query']:
                seen[k]['query'] += ' | ' + r['query']
            continue
        seen[k] = r
        merged.append(r)
    print('total', len(allrecs), 'unique', len(merged))
    json.dump(merged, open(out, 'w'), ensure_ascii=False, indent=1)
