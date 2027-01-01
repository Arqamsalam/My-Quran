# Reads a surah's tafsir aloud with Gemini text-to-speech, one request per verse, and builds tafsir<N>.js, tafsir/<N>-1.m4a and sync/tf<N>.js.
# The key is added by the environment's network secret (header x-goog-api-key for generativelanguage.googleapis.com); none is read here.
# Finished verses are kept in WORK_DIR, so a run stopped by the daily limit carries on next time.
# Usage: W2V=DIR python3 tools/tafsir_gemini.py TAFSIR_JSON SURAH WORK_DIR [VOICE] [MODEL]      (from the repository root)
import sys, os, re, json, time, base64, subprocess, urllib.request, urllib.error, numpy as np
J, SID, W = sys.argv[1:4]; VOICE = (sys.argv[4:5] or ['Charon'])[0]; MODEL = (sys.argv[5:6] or ['gemini-2.5-flash-preview-tts'])[0]
SR = 24000; d = json.load(open(J)); os.makedirs(W, exist_ok=True); os.makedirs('tafsir', exist_ok=True); sys.path.insert(0, 'tools')
STYLE = "Read the following aloud exactly as written, as a calm, warm, unhurried teacher explaining the Qur'an. Pause briefly between paragraphs:\n\n"
def say(v):
    x = d['v'][v]; return f"Verse {v}.\n\n{x['t'].rstrip(',')}.".replace('..', '.') + '\n\nCommentary.\n\n' + '\n\n'.join(re.sub(r'\bIt means, We ask', 'It means, we ask', t.replace('`', "'")) for _, t in x['n'])
def speak(text):
    body = json.dumps({'contents': [{'parts': [{'text': STYLE + text}]}], 'generationConfig': {'responseModalities': ['AUDIO'], 'speechConfig': {'voiceConfig': {'prebuiltVoiceConfig': {'voiceName': VOICE}}}}}).encode()
    for k in range(4):
        try:
            r = json.load(urllib.request.urlopen(urllib.request.Request(f'https://generativelanguage.googleapis.com/v1beta/models/{MODEL}:generateContent', body, {'content-type': 'application/json'}), timeout=280))
            p = next((p['inlineData'] for p in r['candidates'][0].get('content', {}).get('parts', []) if 'inlineData' in p), None)
            if p:
                raw = base64.b64decode(p['data'])
                if raw[:4] == b'RIFF': raw = subprocess.run(['ffmpeg', '-v', 'error', '-i', '-', '-ac', '1', '-ar', str(SR), '-f', 's16le', '-'], input=raw, capture_output=True, check=True).stdout
                return np.frombuffer(raw[:len(raw) // 2 * 2], '<i2')
            print('no audio:', json.dumps(r)[:300])
        except urllib.error.HTTPError as e:
            t = e.read().decode(); print(e.code, re.sub(r'\s+', ' ', t)[:400], flush=True)
            if e.code not in (429, 500, 503) or 'PerDay' in t: sys.exit('stopped; run again later to carry on')
        time.sleep(35)
    sys.exit('no audio after 4 tries')
pcm, seg, t, times = [], {}, 0.0, {}
import align as A
for v in d['v']:
    f = f'{W}/{v}.npy'
    if not os.path.exists(f): np.save(f, speak(say(v))); print('verse', v, 'recorded', flush=True); time.sleep(20)
    x = np.load(f); x = np.concatenate([x, np.zeros(int(SR * .6), '<i2')]); n = len(x) / SR
    lead = ['Verse', v]; tx = d['v'][v]; shown = tx['t'].split(); notes = [w for _, q in tx['n'] for w in q.split()]
    y = subprocess.run(['ffmpeg', '-v', 'error', '-f', 's16le', '-ar', str(SR), '-ac', '1', '-i', '-', '-ar', '16000', '-f', 'f32le', '-'], input=x.astype('<i2').tobytes(), capture_output=True, check=True).stdout
    r = A.align(np.frombuffer(y, np.float32), lead + shown + ['Commentary'] + notes); r = r[2:2 + len(shown)] + r[3 + len(shown):]
    print('verse', v, f'{n:.1f}s', 'words', len(r), 'mean score', round(np.mean([q[2] for q in r if q]), 2), 'weak', sum(1 for q in r if q and q[2] < -3))
    st, last = [], 0.0
    for q in r: last = max(last, q[0] if q else last + .15); st.append(last)
    o, at = '', 0
    for s in st:
        g = min(1295, max(0, round(s * 50) - at)); at += g; o += np.base_repr(g, 36).lower().zfill(2)
    times[f'{SID}:{v}'] = o; pcm.append(x); seg[v] = [0, round(t, 3), round(t + n, 3)]; t += n
out = f'tafsir/{SID}-1.m4a'
subprocess.run(['ffmpeg', '-v', 'error', '-y', '-f', 's16le', '-ar', str(SR), '-ac', '1', '-i', '-', '-c:a', 'aac', '-b:a', '64k', '-movflags', '+faststart', out], input=np.concatenate(pcm).astype('<i2').tobytes(), check=True)
d.update(files=[os.environ.get('URL', out)], seg=seg, voice=f'Gemini ({VOICE})')
open(f'tafsir{SID}.js', 'w').write(f"// Tafhim al-Qur'an, Sayyid Abul A'la Maududi, from englishtafsir.com. Copyrighted: kept out of the public repository (.gitignore).\nwindow.TAFSIR = Object.assign(window.TAFSIR || {{}}, {{ {SID}: " + json.dumps(d, ensure_ascii=False, separators=(',', ':')) + ' });\n')
open(f'sync/tf{SID}.js', 'w').write(f'// Tafsir word times (private, like tafsir{SID}.js).\n(window.SYNC = window.SYNC || {{}}).tf{SID} = ' + json.dumps(times) + ';\n')
print('done', round(t / 60, 1), 'minutes')
