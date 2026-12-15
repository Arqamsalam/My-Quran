import pymupdf, sys, json, re, collections
doc = pymupdf.open(sys.argv[1])
sizes = collections.Counter()
out = []   # (page, text, size, superscript flag)
for pno, page in enumerate(doc):
    for b in page.get_text('dict')['blocks']:
        for l in b.get('lines', []):
            for s in l['spans']:
                t = s['text']
                if not t.strip(): 
                    out.append((pno, t, s['size'], 0)); continue
                sizes[round(s['size'], 1)] += len(t)
                out.append((pno, t, round(s['size'], 1), s['flags'] & 1))
            out.append((pno, '\n', 0, 0))
print(sizes.most_common(8))
json.dump(out, open(sys.argv[2], 'w'))
