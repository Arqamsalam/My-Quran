# Cuts the narrator's recordings of Al-Hashr's tafsir into one file per verse (translation, then its notes; 0 = introduction) and
# writes the word times for the highlight. Words are found by matching the written letters to what a speech recogniser hears, so
# spoken extras ("note seven", "verses three to four", "volume two" for "vol. ii") and paragraphs left unread do no harm.
# Usage (repository root): W2V=DIR python3 tools/cut_tafsir59.py CACHE_DIR *.wav      names: …hashr_NN_(intro_period|history_partN|theme|verses_A_to_B|note_N|notes_A_to_B).wav
import sys, re, json, os, hashlib, subprocess, numpy as np
CACHE, FILES = sys.argv[1], sys.argv[2:]; SR = 24000
js = open('tafsir59.js').read(); head = js[:js.index('window.TAFSIR')]; d = json.loads(js[js.index('{ 59: ') + 6: js.rindex(' });')])
V = {int(k): v for k, v in d['v'].items()}; NOTE = {n: t for v in V.values() for n, t in v['n']}; OF = {n: k for k, v in V.items() for n, _ in v['n']}; I = d['intro']
# [words of the verse before it, note number]: where "note N" is spoken inside the translation
MARKS = {1: [[22, 1]], 2: [[18, 2], [23, 3], [49, 4], [59, 5], [87, 6], [97, 7]], 3: [[15, 8]], 4: [], 5: [[20, 9], [31, 10]], 6: [[15, 11], [45, 12]], 7: [[30, 13], [42, 14], [64, 15]], 8: [[18, 16]], 9: [[23, 17], [55, 18], [73, 19]], 10: [[10, 20], [47, 21]], 11: [[1, 22]], 12: [], 13: [[12, 23], [20, 24]], 14: [[45, 25]], 15: [[19, 26]], 16: [[30, 27]], 17: [], 18: [[2, 28], [19, 29]], 19: [[17, 30]], 20: [], 21: [[24, 31]], 22: [[1, 32], [9, 33], [19, 34], [26, 35]], 23: [[13, 36], [15, 37], [19, 38], [23, 39], [25, 40], [27, 41], [32, 42], [36, 43]], 24: [[9, 44], [14, 45], [19, 46], [30, 47], [38, 48]]}
HIST = {1: (2, 4), 2: (5, 7), 3: (8, 9), 4: (10, 12), 5: (13, 17), 6: (18, 19), 7: (20, 22)}      # paragraphs of the history in each part; 0 and 1 are not recorded
# notes recorded in several parts: the words each part begins with
NPART = {12: ['', 'The source of this explanation'], 20: ['', 'But as the conquests had not yet', 'But the people were not satisfied', 'Accordingly, the real position', 'Since these properties were declared as fai with'], 21: ['', 'This does not mean that if a Muslim']}
def npart(k, i):              # words of part i (from 1) of note k
    at = [NOTE[k].index(q) for q in NPART[k]] + [len(NOTE[k])]; return NOTE[k][at[i - 1]:at[i]].split()
UNREAD = {24: 3}             # words at the start of a verse that are not in the recording: "(He is Allah)"
VHEAD = {1: 'verses one to two', 3: 'verses three to four', 5: 'verse five', 6: 'verses six to ten', 11: 'verses eleven to seventeen', 18: 'verses eighteen to twenty', 21: 'verse twenty one', 22: 'verses twenty two to twenty four'}
U = 'zero one two three four five six seven eight nine ten eleven twelve thirteen fourteen fifteen sixteen seventeen eighteen nineteen'.split(); T = 'x x twenty thirty forty fifty sixty seventy eighty ninety'.split()
def num(n): return U[n] if n < 20 else (T[n // 10] + (' ' + U[n % 10] if n % 10 else '')) if n < 100 else num(n // 100) + ' ' + (num(n % 100) if n % 100 else 'hundred')
letters = lambda w: re.sub(r'[^A-Z]', '', re.sub(r'\d+', lambda m: num(int(m[0])), w).upper())
def pcm(f): return np.frombuffer(subprocess.run(['ffmpeg', '-v', 'error', '-i', f, '-ac', '1', '-ar', str(SR), '-f', 's16le', '-'], capture_output=True, check=True).stdout, '<i2')
def heard(f):                # letters heard and when
    import align as A
    c = f'{CACHE}/H{re.search(r"hashr_(\d\d)", f)[1]}.npy'
    if not os.path.exists(c): np.save(c, A.emit(A.load(f)))
    inv = {v: k for k, v in A.VOC.items()}; out, p = [], 0
    for t, i in enumerate(np.load(c).argmax(1)):
        if i and i != p and inv[i] in 'ABCDEFGHIJKLMNOPQRSTUVWXYZ': out.append((inv[i], t / 50))
        p = i
    return out
def match(words, h):         # [start, end, share of letters heard] for each word, or None
    a = [(c, i, j) for i, w in enumerate(words) for j, c in enumerate(letters(w))]; A_ = np.array([ord(c[0]) for c in a]); B_ = np.array([ord(c[0]) for c in h]); n, m = len(a), len(h)
    H = np.zeros((n + 1, m + 1), np.int32); J = np.arange(m + 1); H[0] = -J
    for i in range(1, n + 1):
        x = H[i - 1] - 1; x[1:] = np.maximum(x[1:], H[i - 1, :-1] + np.where(B_ == A_[i - 1], 2, -1)); H[i] = np.maximum.accumulate(x + J) - J
    out = [None] * len(words); i, j = n, m; hit = {}
    while i and j:
        s = 2 if A_[i - 1] == B_[j - 1] else -1
        if H[i, j] == H[i - 1, j - 1] + s:
            if s > 0: hit.setdefault(a[i - 1][1], []).append((a[i - 1][2], h[j - 1][1]))
            i -= 1; j -= 1
        elif H[i, j] == H[i - 1, j] - 1: i -= 1
        else: j -= 1
    for w, q in hit.items(): q.sort(); out[w] = [max(0, q[0][1] - .06 * q[0][0]), q[-1][1] + .02, len(q) / len(letters(words[w]))]
    return out
def parts_of(f):             # what is spoken in a recording, in order: (words, key); key None = spoken only
    n = os.path.basename(f).split('hashr_')[1][3:-4]; P = lambda h, i: (I[h][1][i].split(), ('i', h, i)); say = lambda s: (s.split(), None)
    if n == 'intro_period': return [say('fifty nine Surah Al Hashr The Banishment'), (['Name'], ('h', 0)), P(0, 0), ('Period of Revelation'.split(), ('h', 1)), P(1, 0), P(1, 1)]
    if n == 'theme': return [(I[3][0].split(), ('h', 3))] + [P(3, i) for i in range(len(I[3][1]))]
    if m := re.fullmatch(r'history_part(\d+)', n): a, b = HIST[int(m[1])]; return ([(I[2][0].split(), ('h', 2))] if m[1] == '1' else []) + [P(2, i) for i in range(a, b + 1)]
    if m := re.fullmatch(r'note_(\d+)_part(\d+)', n): k, i = int(m[1]), int(m[2]); return ([(('note ' + num(k)).split(), ('m', k))] if i == 1 else []) + [(npart(k, i), ('n', k, i))]
    if m := re.fullmatch(r'notes?_(\d+)(?:_to_(\d+))?', n): return [p for k in range(int(m[1]), int(m[2] or m[1]) + 1) for p in ((('note ' + num(k)).split(), ('m', k)), (NOTE[k].split(), ('n', k)))]
    m = re.fullmatch(r'verses_(\d+)_to_(\d+)', n); out = [('In the name of Allah the Compassionate the Merciful'.split(), ('b',))] if m[1] == '1' else []
    for v in range(int(m[1]), int(m[2]) + 1):
        if v in VHEAD: out.append(say(VHEAD[v]))
        w = V[v]['t'].split(); at = UNREAD.get(v, 0)
        for k, nn in MARKS[v]:
            if k > at: out.append((w[at:k], ('v', v, at))); at = k
            out.append(say('note ' + num(nn)))
        if at < len(w): out.append((w[at:], ('v', v, at)))
    return out
sys.path.insert(0, 'tools')
def quiet(x, a, b):          # the quietest 30 ms between two moments: where to cut
    i, j, w = int(a * SR), int(b * SR), int(.03 * SR)
    if j - i <= w: return (a + b) / 2
    e = [float(np.abs(x[k:k + w].astype(np.int32)).mean()) for k in range(i, j - w, w // 3)]
    return (i + int(np.argmin(e)) * (w // 3) + w // 2) / SR
clip = {}                    # key -> (samples, word starts inside them, None where a word is not spoken)
for f in FILES:
    ps = parts_of(f); words = [w for p, _ in ps for w in p]; r = match(words, heard(f)); x = pcm(f); i = 0; L = []
    for p, key in ps: q = r[i:i + len(p)]; i += len(p); ok = [z for z in q if z]; assert ok, (f, p); L.append((key, q, ok[0][0], ok[-1][1]))
    miss = [w for w, z in zip(words, r) if letters(w) and (not z or z[2] < .3)]
    print(os.path.basename(f)[9:], len(words), 'words; not clearly heard:', len(miss), miss[:14], flush=True)
    for k, (key, q, a, b) in enumerate(L):
        if key is None: continue
        s = 0.0 if k == 0 else quiet(x, max(L[k - 1][3], a - .8), a); e = len(x) / SR if k == len(L) - 1 else quiet(x, b, min(L[k + 1][2], b + .8))
        clip[key] = (x[int(s * SR):int(e * SR)], [z and max(0, z[0] - s) for z in q])
def enc(st):
    end = max((t for t in st if t is not None), default=0) + 20          # words left unread at the end are never lit
    for i in range(len(st) - 1, -1, -1):
        if st[i] is not None: break
        st[i] = end
    for i in range(len(st) - 2, -1, -1):
        if st[i] is None: st[i] = st[i + 1]
    last = 0
    for i, t in enumerate(st): last = st[i] = last if t is None else t
    at, o = 0, ''
    for t in st:
        g = min(1295, max(0, round(t * 50) - at)); at += g; o += np.base_repr(g, 36).lower().zfill(2)
    return o
gap = lambda t: np.zeros(int(SR * t), '<i2'); files, seg, times = [], {}, {}; os.makedirs('tafsir', exist_ok=True)
def write(v, pieces):        # pieces: (key or number of unread words, pause after) -> start of each piece
    out, st, here, at = [], [], 0.0, {}
    for key, pause in pieces:
        if isinstance(key, int): st += [None] * key; continue
        c, t = clip[key]; c = c.copy(); k = int(.012 * SR); z = np.linspace(0, 1, k); c[:k] = (c[:k] * z).astype('<i2'); c[-k:] = (c[-k:] * z[::-1]).astype('<i2')
        at[key] = round(here, 2)
        if key[0] in 'ivn': st += [q if q is None else q + here for q in t]
        c = np.concatenate([c, gap(pause)]); out.append(c); here += len(c) / SR
    n = f'tafsir/59-{v}.m4a'
    subprocess.run(['ffmpeg', '-v', 'error', '-y', '-f', 's16le', '-ar', str(SR), '-ac', '1', '-i', '-', '-c:a', 'aac', '-b:a', '48k', '-movflags', '+faststart', n], input=np.concatenate(out).astype('<i2').tobytes(), check=True)
    seg[v] = [len(files), 0, round(here, 2)]; files.append(n + '?v=' + hashlib.md5(open(n, 'rb').read()).hexdigest()[:6]);      # the fingerprint makes saved copies of an older cut give way
    times[f'59:{v}'] = enc(st); return at, len(st)
pieces = []
for h, (_, ps) in enumerate(I):
    pieces.append((('h', h), .1))
    for i, p in enumerate(ps): pieces.append((('i', h, i), .25) if ('i', h, i) in clip else (len(p.split()), 0))
at, n = write(0, pieces); assert n == sum(len(p.split()) for _, ps in I for p in ps)
first = [(h, 0) for h in range(len(I))] + [(2, a) for k, (a, _) in HIST.items() if k > 1]      # a ▶ at each heading and where each part of the history begins
d['sec'] = sorted([h, i, at[('h', h) if i == 0 else ('i', h, i)]] for h, i in first)
left, partly = [], []; d['nat'] = {}; d['npt'] = {}
for v, x in V.items():
    tr = sorted(k for k in clip if k[:2] == ('v', v)); pieces = ([(('b',), .5)] if v == 1 else [(UNREAD[v], 0)] if v in UNREAD else []) + [(k, .15) for k in tr[:-1]] + [(tr[-1], .6)]
    for k, t in x['n']:
        if ('n', k) in clip: pieces += [(('m', k), 0), (('n', k), .55)]
        elif ('n', k, 1) in clip:
            pieces.append((('m', k), 0))
            for i in range(1, len(NPART[k]) + 1): pieces.append((('n', k, i), .3) if ('n', k, i) in clip else (len(npart(k, i)), 0))
            pieces[-1] = pieces[-1][:1] + (pieces[-1][1] and .55,)
            if ('n', k, len(NPART[k])) not in clip: partly.append(k)
        else: left.append(k)
    at, n = write(v, pieces)
    for k, _ in x['n']:      # [paragraph, start] of the later parts that begin with a new paragraph: a ▶ there
        q = [[NOTE[k][:NOTE[k].index(w)].count('\n'), at['n', k, i]] for i, w in enumerate(NPART.get(k, []), 1) if i > 1 and ('n', k, i) in at and NOTE[k][NOTE[k].index(w) - 1] == '\n']
        if q: d['npt'][k] = q
    d.setdefault('nat', {}).update({k[1]: t for k, t in at.items() if k[0] == 'm'}); print('verse', v, 'notes read', [k for k, _ in x['n'] if k not in left], f'{seg[v][2]:.1f}s')
d.update(files=files, seg=seg, voice='your own recording'); d['left'] = left; d['partly'] = partly; d.pop('blob', None)
if not left: d.pop('left')
if not partly: d.pop('partly')
open('tafsir59.js', 'w').write(head + 'window.TAFSIR = Object.assign(window.TAFSIR || {}, { 59: ' + json.dumps(d, ensure_ascii=False, separators=(',', ':')) + ' });\n')
open('sync/tf59.js', 'w').write('// Tafsir word times for tafsir59.js.\n(window.SYNC = window.SYNC || {}).tf59 = ' + json.dumps(times) + ';\n')
print('sections', d['sec'], 'notes still to record', left, 'begun', partly, 'total', round(sum(s[2] for s in seg.values()) / 60, 1), 'min')
