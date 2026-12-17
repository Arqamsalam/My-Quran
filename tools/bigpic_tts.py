#!/usr/bin/env python3
"""Big Picture narration with Kokoro: one WAV per surah section (resumable; a changed text is re-read).

usage: bigpic_tts.py KOKORO_DIR bp.json WAV_DIR VOICE [surah ids...]
"""
import hashlib, json, os, re, sys, time, unicodedata
import numpy as np, soundfile as sf
from kokoro_onnx import Kokoro

def ascii_translit(t):
    t = re.sub(r'[\u0600-\u06FF\u0750-\u077F\uFB50-\uFDFF\uFE70-\uFEFF]+', '', t)   # Arabic script: not read
    t = t.replace('ʿ', '').replace('ʾ', '').replace('’', "'").replace('‘', "'")
    t = ''.join(c for c in unicodedata.normalize('NFKD', t) if not unicodedata.combining(c))
    return t

def speakable(t):
    t = ascii_translit(t)
    t = re.sub(r'^###\s*', '', t)
    t = re.sub(r'^•\s*', '', t)
    t = re.sub(r'\(\s*\)', '', t)
    t = re.sub(r'\bvv?\.\s?(\d+)\s*[-–]\s*(\d+)', r'verses \1 to \2', t)
    t = re.sub(r'\bvv?\.\s?(\d+)', r'verse \1', t)
    t = re.sub(r'\b(\d+)\s*:\s*(\d+)\s*[-–]\s*(\d+)\b', r'chapter \1, verses \2 to \3', t)
    t = re.sub(r'\b(\d+)\s*:\s*(\d+)\b', r'chapter \1, verse \2', t)
    t = re.sub(r'\b(\d+)\s*[-–]\s*(\d+)\b', r'\1 to \2', t)
    for a, b in [('e.g.', 'for example'), ('i.e.', 'that is'), ('cf.', 'compare'), ('etc.', 'and so on'), ('&', 'and'),
                 ('Quran', "Qur'an"), ('Qur’an', "Qur'an"), ('→', ', then '), ('—', ', '), ('–', ', '), ('/', ' or ')]:
        t = t.replace(a, b)
    # ALL-CAPS words are emphasis in these notes; read them as words, not letters
    t = re.sub(r"\b([A-Z][A-Z']{2,})\b", lambda m: m.group(1).lower() if m.group(1) not in ('II', 'III', 'IV', 'VI', 'VII') else m.group(1), t)
    t = re.sub(r'\b(I{1,3}|IV|V|VI{1,3})\b(?=[\s,).])', lambda m: {'I': '1', 'II': '2', 'III': '3', 'IV': '4', 'V': '5', 'VI': '6', 'VII': '7'}[m.group(1)] if len(m.group(1)) > 1 else m.group(1), t)
    t = t.replace('"', '').replace('“', '').replace('”', '').replace('*', '').replace('_', ' ')
    t = re.sub(r'\s+,', ',', t)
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

def script(sec):
    """(text, pause after) pieces for one section"""
    parts = [(sec['h'].replace('amūd', 'amood').replace(' — ', ', ') + '.', .6)]
    for p in sec['p']:
        if p.startswith('### '):
            h = speakable(p[4:]).rstrip(':.')
            parts.append((h[:1].upper() + h[1:].lower() + '.', .45))
        else:
            parts.append((speakable(p), .55))
    return parts

def key(sec): return hashlib.sha1(json.dumps(script(sec)).encode()).hexdigest()[:10]

if __name__ == '__main__':
    K, P, OUT, VOICE = sys.argv[1:5]
    rev = sys.argv[5:6] == ['rev']                 # a second worker can read from the last surah backwards
    only = set(sys.argv[6 if rev else 5:])
    bp = json.load(open(P))
    kk = Kokoro(K + '/kokoro-v1.0.onnx', K + '/voices-v1.0.bin')
    lang = 'en-us' if VOICE[0] == 'a' else 'en-gb'
    SR = 24000; t0 = time.time()
    for sid in sorted(bp, key=int, reverse=rev):
        if only and sid not in only: continue
        os.makedirs(f'{OUT}/{sid}', exist_ok=True)
        for sec in bp[sid]:
            f = f"{OUT}/{sid}/{sec['c']}-{key(sec)}.wav"
            if os.path.exists(f): continue
            audio = []
            for text, gap in script(sec):
                for c in chunks(text):
                    a, _ = kk.create(c, voice=VOICE, speed=1.0, lang=lang); audio.append(a.astype(np.float32))
                audio.append(np.zeros(int(SR * gap), dtype=np.float32))
            sf.write(f + '.tmp.wav', np.concatenate(audio), SR); os.replace(f + '.tmp.wav', f)
            print(f"{sid} {sec['c']} done · {time.time() - t0:.0f}s", flush=True)
    print('ALL DONE', flush=True)
