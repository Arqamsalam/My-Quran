#!/usr/bin/env python3
"""Big Picture notes: split the six "Quran Surah Analyses" volumes (Markdown) into sections per surah.

Each surah's analysis uses its own heading style (# headings, ALL-CAPS lines, **bold** lines, or an
ALL-CAPS lead-in at the start of a paragraph: "ESSENCE IN ONE LINE. The whole ...").  Every heading is
sorted into one fixed set of sections; the memory toolkit / mnemonics are left out.

usage: bigpic_parse.py <folder with the .md volumes> <out.json>
out: { "2": [ {"c": "essence", "h": "One-line essence", "p": ["paragraph", ...]}, ... ], ... }
"""
import glob, json, re, sys

CAT_NAME = {
    'essence': 'One-line essence', 'hook': 'The hook', 'name': 'The name', 'story': 'The memory story',
    'prog': 'Story progression', 'micro': 'Micro nazm', 'macro': 'Macro nazm', 'nazm': 'Nazm — micro and macro',
    'amud': 'The amūd — central pillar', 'place': 'Place in the Qur’an', 'close': 'To carry with you',
}
ORDER = ['essence', 'hook', 'name', 'story', 'prog', 'micro', 'macro', 'nazm', 'amud', 'place', 'close']

def classify(h):
    u = h.upper()
    if re.search(r'MNEMONIC|TOOLKIT|ANCHOR|CHANT|BODY|RECALL|FREEZE|STAMP|ONE-LINERS|ACRONYM|DRILL|GESTURE', u): return 'skip'
    mi, ma = 'MICRO' in u or 'INNER ORDER' in u, 'MACRO' in u or 'OUTER ORDER' in u
    if mi and ma: return 'nazm'
    if mi: return 'micro'
    if ma: return 'macro'
    if re.search(r'AM[UŪ]D|CENTRAL PILLAR|CENTRAL AXIS', u): return 'amud'
    if 'ESSENCE' in u and 'PLACE' not in u: return 'essence'
    if re.search(r'PLACE IN|PLACEMENT|ZOOM(ING|ED)?[ -](ALL THE WAY )?OUT|BIG(GER)? PICTURE|WHERE (IT|THIS SURAH|THE SURAH) SITS|SEVEN-GROUP', u): return 'place'
    if 'NAZM' in u: return 'nazm'
    if re.search(r'TOPIC|PROGRESS|HOW THE (SURAH|TOPICS)|START TO|^THE SHAPE', u): return 'prog'
    if 'STORY' in u: return 'story'
    if re.search(r'^(THE |WHAT THE |WHY THE )NAME\b|NAMED', u): return 'name'
    if re.search(r'HOOK|^OPENING$', u): return 'hook'
    if re.search(r'ONE LAST THING|ONE THING TO|TAKEAWAY|ONE-SENTENCE SEAL|SENTENCE TO KEEP', u): return 'close'
    return None

def caps(s):
    letters = re.sub(r'\([^)]*\)', '', s)
    letters = re.sub(r'[^A-Za-zĀŪĪṢḤāūīṣḥ]', '', letters)
    return len(letters) >= 6 and letters.upper() == letters

def heading_line(s):
    """a line that is only a heading"""
    m = re.match(r'^#{1,6}\s+(.*)$', s)
    if m: return m.group(1).strip().strip('*')
    m = re.match(r'^\*\*([^*]{3,140})\*\*:?$', s)
    if m: return m.group(1).strip()
    if len(s) < 110 and caps(s) and not s.endswith('.'): return s
    return None

LEAD = re.compile(r'^((?:THE |YOUR )?[A-ZĀŪĪṢḤ][A-Z0-9ĀŪĪṢḤ\'’"“”,&/ —–-]{4,90})((?:\([^)]{0,80}\)|,? [a-z(][^.:]{0,90}|, tied to the name[^.]{0,40}))?[.:]["”]?\s+(\S.*)$')
def lead_heading(s):
    """an ALL-CAPS lead-in at the start of a paragraph: 'ESSENCE IN ONE LINE. text...'"""
    s2 = re.sub(r'^\*\*([^*]+)\*\*', r'\1', s)
    m = LEAD.match(s2)
    if m and caps(m.group(1)) and classify(m.group(1) + (m.group(2) or '')): return (m.group(1) + (m.group(2) or '')).strip(), m.group(3).strip()
    return None

def clean(t):
    t = re.sub(r'\*\*([^*]+)\*\*', r'\1', t)
    t = re.sub(r'(?<![\w*])\*([^*\n]+)\*(?![\w*])', r'\1', t)
    t = re.sub(r'`([^`]+)`', r'\1', t)
    return t.strip()

def parse_surah(lines):
    secs, cur = [], None
    def new(c, h):
        nonlocal cur
        cur = {'c': c, 'h': h, 'p': []}; secs.append(cur)
    for raw in lines:
        s = raw.strip()
        if not s or re.fullmatch(r'-{3,}|\*{3,}|_{3,}', s): continue
        h = heading_line(s)
        if h:
            c = classify(h)
            if c: new(c, h); continue
            if cur is None or re.search(r'SURAH|COMPLETE', h.upper()):
                if re.search(r'SURAH|COMPLETE', h.upper()): continue      # the title line
            if cur is not None: cur['p'].append('### ' + clean(h)); continue
            continue
        lh = lead_heading(s)
        if lh:
            c = classify(lh[0]); new(c, lh[0]); cur['p'].append(clean(lh[1])); continue
        if cur is None: new('hook', 'THE HOOK')
        cur['p'].append(clean(re.sub(r'^\s*[-*]\s+', '• ', re.sub(r'^>\s*', '', s))))
    out = {}
    revised = None
    for x in secs:
        if x['c'] == 'skip': continue
        if 'REVISED' in x['h'].upper(): revised = x; x['rev'] = True
        x['p'] = [p for p in x['p'] if p]
        while x['p'] and x['p'][-1].startswith('### '): x['p'].pop()
        if not any(not p.startswith('### ') for p in x['p']): continue
        c = x['c']
        if c in out:
            if x.get('rev') and not out[c].get('rev'): out[c] = {'c': c, 'h': x['h'], 'p': x['p'], 'rev': True}
            else: out[c]['p'] += (['### ' + clean(x['h']).title()] if x['h'] else []) + x['p']
        else: out[c] = {'c': c, 'h': x['h'], 'p': x['p'], 'rev': x.get('rev', False)}
    return [{'c': c, 'h': CAT_NAME[c], 'src': out[c]['h'], 'p': out[c]['p']} for c in ORDER if c in out]

def main(folder, dst):
    res = {}
    for f in sorted(glob.glob(folder + '/Quran-Surah-Analyses-Vol-*.md')):
        sid, buf = None, []
        for l in open(f, encoding='utf-8'):
            m = re.match(r'^# Surah (\d+) — ', l)
            if m:
                if sid: res[sid] = parse_surah(buf)
                sid, buf = m.group(1), []
            elif sid: buf.append(l)
        if sid: res[sid] = parse_surah(buf)
    json.dump(res, open(dst, 'w'), ensure_ascii=False, indent=0)
    for sid, secs in res.items():
        print(sid, ' '.join(f"{x['c']}:{sum(len(p.split()) for p in x['p'])}" for x in secs))

if __name__ == '__main__':
    main(sys.argv[1], sys.argv[2])
