import json, re, sys
D = sys.argv[1]
spans = json.load(open(D + '/spans.json'))
buf = []
for p, t, size, sup in spans:
    if t == '\n': buf.append('\n'); continue
    if size and size <= 7.5 and re.fullmatch(r'\s*\d+\s*', t): buf.append('⟦%s⟧' % t.strip()); continue
    buf.append(t)
txt = ''.join(buf)
lines = [l for l in txt.split('\n') if not re.search(r'islamicstudies\.info/tafheem|^\s*Page \d+ of 59|^\s*\d+/\d+/\d+, \d', l)]
txt = '\n'.join(lines)
a = txt.index('[9:1]'); c = txt.index('Commentary', a)
trans, notes = txt[a:c], txt[c + len('Commentary'):]
trans = re.sub(r'[؀-ۿݐ-ݿﭐ-﷿ﹰ-﻿‌-‏‪-‮]+', '', trans)
trans = re.sub(r'\s*\n\s*', ' ', trans)
# split verses
parts = re.split(r'\[9:(\d+)\]', trans)
verses = {}
for i in range(1, len(parts), 2):
    verses[int(parts[i])] = parts[i + 1].strip()
# notes: numbered paragraphs, numbers must increase by one
notes = re.sub(r'[‪-‮‎‏]', '', notes)
nl = notes.split('\n'); cur = None; N = {}; want = 1
for l in nl:
    m = re.match(r'\s*(\d+)\.\s+(.*)', l)
    if m and int(m.group(1)) == want:
        cur = want; N[cur] = m.group(2); want += 1; continue
    if cur is not None and l.strip() and l.strip() != ':': N[cur] += ('\n' if False else ' ') + l.strip()
for k in N: N[k] = re.sub(r'\s+', ' ', N[k]).replace('⟦', '').replace('⟧', '').strip()
# which notes belong to which verse
own = {}
for v, t in verses.items():
    own[v] = [int(x) for x in re.findall(r'⟦(\d+)⟧', t)]
print('verses', len(verses), 'notes', len(N), 'max note', max(N))
allref = sorted(n for v in own for n in own[v])
print('notes referenced', len(allref), 'missing from text', sorted(set(N) - set(allref))[:20], 'dupes', [n for n in set(allref) if allref.count(n) > 1][:10])
print('verses with no note', [v for v in sorted(verses) if not own[v]][:60])
json.dump({'verses': {v: re.sub(r'⟦\d+⟧', '', t).strip() for v, t in verses.items()}, 'own': own, 'notes': N}, open(D + '/parsed.json', 'w'), ensure_ascii=False)
print(verses[1][:200]); print(N[1][:200]); print(N[127][-150:])
