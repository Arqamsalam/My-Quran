# Per-verse tafsir audio with Kokoro. Usage: gen.py KOKORO_DIR PARSED_JSON OUT_DIR VOICE
import sys, os, re, json, time
import numpy as np, soundfile as sf
from kokoro_onnx import Kokoro
K, P, OUT, VOICE = sys.argv[1:5]
os.makedirs(OUT, exist_ok=True)
d = json.load(open(P))
V, OWN, N = d['verses'], d['own'], d['notes']
def speakable(t):
    t = re.sub(r'A\.\s?H\.\s?(\d+)', r'the year \1 after the Hijrah', t)
    t = re.sub(r'\b(\d+)\s*:\s*(\d+)\s*[-–]\s*(\d+)\b', r'chapter \1, verses \2 to \3', t)
    t = re.sub(r'\b(\d+)\s*:\s*(\d+)\b', r'chapter \1, verse \2', t)
    t = re.sub(r'\b(\d+)\s*[-–]\s*(\d+)\b', r'\1 to \2', t)
    for a, b in [('e.g.', 'for example'), ('i.e.', 'that is'), ('cf.', 'compare'), ('viz.', 'namely'), ('etc.', 'and so on'), ('Ayats', 'verses'), ('Ayat', 'verse'), ('(pbuh)', '')]:
        t = t.replace(a, b)
    t = t.replace('"', '').replace('“', '').replace('”', '').replace('*', '')
    return re.sub(r'\s+', ' ', t).strip()
def chunks(t, n=320):
    out, cur = [], ''
    for s in re.split(r'(?<=[.!?;:])\s+', t):
        while len(s) > n:
            k = s.rfind(', ', 0, n); k = k if k > 80 else s.rfind(' ', 0, n)
            if cur: out.append(cur); cur = ''
            out.append(s[:k + 1]); s = s[k + 1:].strip()
        if len(cur) + len(s) + 1 > n and cur: out.append(cur); cur = s
        else: cur = (cur + ' ' + s).strip()
    if cur: out.append(cur)
    return out
kk = Kokoro(K + '/kokoro-v1.0.onnx', K + '/voices-v1.0.bin')
lang = 'en-us' if VOICE[0] == 'a' else 'en-gb'
SR = 24000; pause = lambda s: np.zeros(int(SR * s), dtype=np.float32)
t0 = time.time(); done = 0
for n in range(1, 130):
    f = f'{OUT}/{n}.wav'
    if os.path.exists(f): continue
    v = str(n); parts = [(f'Verse {n}.', .45), (speakable(V[v]), .7)]
    if OWN[v]:
        parts.append(('Commentary.', .4))
        for m in OWN[v]: parts.append((speakable(N[str(m)]), .55))
    else:
        parts.append(('There is no separate note on this verse.', .2))
    audio = []
    for text, gap in parts:
        for c in chunks(text):
            a, sr = kk.create(c, voice=VOICE, speed=1.0, lang=lang); audio.append(a.astype(np.float32))
        audio.append(pause(gap))
    sf.write(f, np.concatenate(audio), SR); done += 1
    print(f'verse {n} done · {time.time() - t0:.0f}s elapsed', flush=True)
print('ALL DONE', flush=True)
