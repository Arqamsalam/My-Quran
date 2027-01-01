# Builds tafsir<N>.js for a surah from its englishtafsir.com page (Tafhim al-Qur'an, "The Meaning of the Qur'an").
# englishtafsir.com (FAQ on its home page) lets anyone copy this transcription into a website, asking for a link back.
# Usage: python3 -I tools/build_tafsir1.py PAGE_HTML SURAH NOTES_MAP_JSON OUT_JSON      NOTES_MAP: {"verse": [text, [note numbers]]}
import sys, re, html, json
P, SID, MAP, OUT = sys.argv[1:5]
h = open(P, 'rb').read().decode('cp1252', 'replace')
cl = lambda s: re.sub(r'\s+', ' ', html.unescape(re.sub(r'<[^>]+>', '', re.sub(r'(?i)<(br|/p)\b[^>]*>', ' ', s)))).strip()
notes = {}
for m in re.finditer(r'(?is)<div id="?sdfootnote(\d+)"?[^>]*>(.*?)</div>', h):
    notes[int(m.group(1))] = re.sub(r'^' + m.group(1) + r'\s*', '', cl(m.group(2)))
# slips of the scanned text
FIX = [('AI-Fatihah', 'Al-Fatihah'), ('and .is', 'and is'), ('in short. none', 'in short, none'), ('Thirdly,he', 'Thirdly, he'), ('(a)worship', '(a) worship'),
       ('end." , This', 'end." This'), ('seeker- after', 'seeker-after'), ('every thing', 'everything')]
def fix(t):
    for a, b in FIX: t = t.replace(a, b)
    return t
M = json.load(open(MAP)); body = h[:h.lower().find('sdfootnote1"') if 'sdfootnote1"' in h.lower() else len(h)]
used = [n for v in M['v'].values() for n in v[1]]
assert sorted(used) == sorted(notes), (sorted(used), sorted(notes))
plain = re.sub(r'\s+', ' ', re.sub(r'\[\^?\d+\]', '', cl(re.sub(r'(?is)<sup>.*?</sup>', '', h))))
for v, (t, _) in M['v'].items(): assert t in plain, (v, t)
for _, ps in M['intro']:
    for p in ps: assert p in fix(plain), p[:80]
out = {'url': f'http://www.englishtafsir.com/Quran/{SID}/index.html', 'src': "The Meaning of the Qur'an, from englishtafsir.com", 'intro': M['intro'], 'v': {int(v): {'t': t, 'n': [[n, fix(notes[n])] for n in ns]} for v, (t, ns) in M['v'].items()}}
json.dump(out, open(OUT, 'w'), ensure_ascii=False); print('notes', len(notes), 'words', sum(len(x.split()) for x in notes.values()))
