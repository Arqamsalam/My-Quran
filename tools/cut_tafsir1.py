# Cuts a narrator's recording of Al-Fatihah's tafsir (3 files: introduction + the verses; notes 1-4; notes 5-10) into one
# file with a section per verse (translation, then its notes), and writes the word times for the highlight.
# Usage: W2V=DIR python3 tools/cut_tafsir1.py SEG1.wav SEG2.wav SEG3.wav       (from the repository root, after tafsir1.js)
import sys, re, json, subprocess, numpy as np
sys.path.insert(0, 'tools'); import align as A
js = open('tafsir1.js').read(); head = js[:js.index('window.TAFSIR')]
d = json.loads(js[js.index('{ 1: ') + 5: js.rindex(' });')])
V = d['v']; N = {n: t for x in V.values() for n, t in x['n']}
NUM = 'zero one two three four five six seven eight nine ten'.split()
def part(words, key=None): return (words.split(), key)
# what is spoken, in order; key says where the words are shown ((verse, index of first word)) or None
def intro():
    out = [part('one Surah Al Fatihah The Opening')]
    for h, ps in d['intro']: out += [part(h)] + [part(p, 'intro') for p in ps]
    return out
def note_of(v, first, count=None):       # a piece of a verse's translation
    w = V[v]['t'].split(); return (w[first:first + count if count else None], (v, first))
S1 = intro() + [part('verses one to three'), note_of('1', 0), part('note one'), note_of('2', 0, 5), part('note two'), note_of('2', 5), part('note three'),
      note_of('3', 0), part('note four'), note_of('4', 0), part('note five'), part('verses four to seven'), note_of('5', 0, 4), part('note six'), note_of('5', 4),
      part('note seven'), note_of('6', 0), part('note eight'), note_of('7', 0, 8), part('note nine'), note_of('7', 8), part('note ten')]
def notes(a, b): return [p for n in range(a, b + 1) for p in (([ 'note', NUM[n]], None), (N[n].split(), ('note', n)))]
SEGS = [S1, notes(1, 4), notes(5, 10)]
SR = 24000
def pcm(f): return np.frombuffer(subprocess.run(['ffmpeg', '-v', 'error', '-i', f, '-ac', '1', '-ar', str(SR), '-f', 's16le', '-'], capture_output=True, check=True).stdout, '<i2')
audio, timed = [], []
for f, parts in zip(sys.argv[1:4], SEGS):
    x = pcm(f); words = [w for p, _ in parts for w in p]; r = A.align(A.load(f), words)
    assert all(r), 'unaligned word'
    print(f[-8:], len(words), 'words, mean score', round(float(np.mean([q[2] for q in r])), 2), 'weak:', [words[i] for i, q in enumerate(r) if q[2] < -3], flush=True)
    i, out = 0, []
    for p, key in parts: out.append((key, r[i:i + len(p)], p)); i += len(p)
    audio.append(x); timed.append(out)
def quiet(x, a, b):          # the quietest 30 ms between two moments: where to cut
    i, j, w = int(a * SR), int(b * SR), int(.03 * SR)
    if j - i <= w: return (a + b) / 2
    e = [float(np.abs(x[k:k + w].astype(np.int32)).mean()) for k in range(i, j - w, w // 3)]
    return (i + int(np.argmin(e)) * (w // 3) + w // 2) / SR
def span(s, first, last):    # cut points around parts first..last of recording s
    x, p = audio[s], timed[s]
    t0, t1 = p[first][1][0][0], p[last][1][-1][1]
    a = 0.0 if first == 0 else quiet(x, max(p[first - 1][1][-1][1], t0 - .8), t0)
    b = len(x) / SR if last == len(p) - 1 else quiet(x, t1, min(p[last + 1][1][0][0], t1 + .8))
    return a, b
def find(s, key): return next(i for i, q in enumerate(timed[s]) if q[0] == key)
def find_marker(n): s = 1 if n <= 4 else 2; i = find(s, ('note', n)); return s, i - 1, i
out, seg, times, clock = [], {}, {}, 0.0
def gap(t): return np.zeros(int(SR * t), '<i2')
def enc(st):
    at, o = 0, ''
    for t in st:
        g = min(1295, max(0, round(t * 50) - at)); at += g; o += np.base_repr(g, 36).lower().zfill(2)
    return o
def section(v, pieces):      # pieces: (recording, first part, last part, pause after)
    global clock
    start, here, st = clock, 0.0, []
    for s, first, last, pause in pieces:
        a, b = span(s, first, last); c = audio[s][int(a * SR):int(b * SR)].copy()
        k = int(.012 * SR); ramp = np.linspace(0, 1, k); c[:k] = (c[:k] * ramp).astype('<i2'); c[-k:] = (c[-k:] * ramp[::-1]).astype('<i2')
        for key, r, _ in timed[s][first:last + 1]:
            if key is not None: st += [here + q[0] - a for q in r]
        out.extend([c, gap(pause)]); here += len(c) / SR + len(gap(pause)) / SR
    clock += here; seg[v] = [0, round(start, 3), round(clock, 3)]; times[f'1:{v}'] = enc(st); return len(st)
vi = [i for i, q in enumerate(timed[0]) if q[2] == 'verses one to three'.split()][0]
got = section(0, [(0, 0, vi - 1, .6)])
assert got == sum(len(p.split()) for _, ps in d['intro'] for p in ps)
for v, x in V.items():
    pieces = [(0, i, i, .15) for i, q in enumerate(timed[0]) if isinstance(q[0], tuple) and q[0][0] == v]
    pieces[-1] = pieces[-1][:3] + (.6,)
    for n, _ in x['n']: s, a, b = find_marker(n); pieces.append((s, a, b, .55))
    got = section(int(v), pieces)
    assert got == len(x['t'].split()) + sum(len(t.split()) for _, t in x['n']), (v, got)
    print('verse', v, 'notes', [n for n, _ in x['n']], f'{seg[int(v)][2] - seg[int(v)][1]:.1f}s')
import os; os.makedirs('tafsir', exist_ok=True)
subprocess.run(['ffmpeg', '-v', 'error', '-y', '-f', 's16le', '-ar', str(SR), '-ac', '1', '-i', '-', '-c:a', 'aac', '-b:a', '56k', '-movflags', '+faststart', 'tafsir/1-1.m4a'], input=np.concatenate(out).astype('<i2').tobytes(), check=True)
d.update(files=['tafsir/1-1.m4a'], seg=seg, voice='your own recording')
open('tafsir1.js', 'w').write(head + 'window.TAFSIR = Object.assign(window.TAFSIR || {}, { 1: ' + json.dumps(d, ensure_ascii=False, separators=(',', ':')) + ' });\n')
open('sync/tf1.js', 'w').write('// Tafsir word times for tafsir1.js.\n(window.SYNC = window.SYNC || {}).tf1 = ' + json.dumps(times) + ';\n')
print('total', round(clock / 60, 1), 'minutes')
