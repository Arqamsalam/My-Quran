# Word times of a recording from its text: CTC forced alignment with wav2vec2-base-960h (ONNX export).
# import: align(samples_16k, ["word", …]) -> [[start, end, score] | None, …] in seconds.   Set W2V to the folder with w2v.onnx and vocab.json.
import os, re, json, subprocess, numpy as np, onnxruntime as ort
D = os.environ['W2V']; VOC = json.load(open(D + '/vocab.json')); SESS = ort.InferenceSession(D + '/w2v.onnx')
def load(f): return np.frombuffer(subprocess.run(['ffmpeg', '-v', 'error', '-i', f, '-ac', '1', '-ar', '16000', '-f', 'f32le', '-'], capture_output=True, check=True).stdout, np.float32)
ONES = 'zero one two three four five six seven eight nine ten eleven twelve'.split()
def emit(x):
    # windows of 20 s with 2 s of context either side; 50 frames a second
    out, W, C = [], 320000, 32000
    for a in range(0, len(x), W):
        l = max(0, a - C); w = x[l:a + W + C]; w = (w - w.mean()) / (w.std() + 1e-7)
        if len(w) < 400: break
        e = SESS.run(None, {SESS.get_inputs()[0].name: w[None].astype(np.float32)})[0][0]; k = (a - l) // 320
        out.append(e[k:k + W // 320] if a + W < len(x) else e[k:])
    e = np.concatenate(out); return e - np.logaddexp.reduce(e, axis=1, keepdims=True)
def align(x, words):
    tok, own = [VOC['|']], [-1]
    for i, w in enumerate(words):
        w = re.sub(r'\d+', lambda m: ONES[int(m.group())] if int(m.group()) < 13 else '', w.replace('’', "'"))
        ch = [VOC[c] for c in re.sub(r"[^A-Z']", '', w.upper()).strip("'")]
        if not ch: continue
        tok += ch + [VOC['|']]; own += [i] * len(ch) + [-1]
    E = emit(x); T, N = len(E), len(tok); S = 2 * N + 1; lab = np.zeros(S, int); lab[1::2] = tok
    skip = np.zeros(S, bool); skip[3::2] = lab[3::2] != lab[1:-2:2]      # a blank may be skipped between two different letters
    d = np.full(S, -1e18); d[0], d[1] = E[0, 0], E[0, lab[1]]; bp = np.zeros((T, S), np.int8)
    for t in range(1, T):
        c = np.stack([d, np.r_[-1e18, d[:-1]], np.where(skip, np.r_[-1e18, -1e18, d[:-2]], -1e18)]); bp[t] = c.argmax(0); d = c.max(0) + E[t, lab]
    s = S - 1 if d[-1] > d[-2] else S - 2; path = np.zeros(T, int)
    for t in range(T - 1, -1, -1): path[t] = s; s -= int(bp[t, s])
    out = [None] * len(words)
    for t, s in enumerate(path):
        if s % 2 and own[s // 2] >= 0:
            i = own[s // 2]; p = float(E[t, lab[s]]); r = out[i]
            if r: r[1] = (t + 1) / 50; r[2] += p; r[3] += 1
            else: out[i] = [t / 50, (t + 1) / 50, p, 1]
    return [r and [r[0], r[1], round(r[2] / r[3], 2)] for r in out]
