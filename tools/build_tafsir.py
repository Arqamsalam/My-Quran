# Builds tafsir9.js (text + audio timings) and tafsir/9-<poster>.mp3 from the parsed tafsir and per-verse WAV files.
# The tafsir (Towards Understanding the Quran, Islamic Foundation UK) is copyrighted: tafsir9.js and tafsir/ stay out of git.
# Usage: python3 -I tools/build_tafsir.py PARSED_JSON WAV_DIR VOICE_LABEL     (run from the repository root)
import sys, os, json, re, subprocess, soundfile as sf, numpy as np
P, W, VOICE = sys.argv[1:4]
d = json.load(open(P)); V, OWN, N = d['verses'], d['own'], d['notes']
posters = json.loads(subprocess.check_output(['node', '-e', "global.window={};require('./parts9.js');process.stdout.write(JSON.stringify(window.PARTS_BY_SURAH[9].parts.filter(p=>p.id<27).map(p=>[p.id,p.range])))"]))
withNotes = [int(v) for v in V if OWN[v]]
def near(n):
    before = [m for m in withNotes if m < n]; after = [m for m in withNotes if m > n]
    return before[-1] if before else (after[0] if after else None)
out = {'src': "Towards Understanding the Quran, tr. Zafar Ishaq Ansari (Islamic Foundation UK)", 'voice': VOICE, 'v': {}, 'files': [], 'seg': {}}
for v in V:
    n = int(v); out['v'][n] = {'t': V[v], 'n': [[m, N[str(m)]] for m in OWN[v]]}
    if not OWN[v] and near(n): out['v'][n]['near'] = near(n)
os.makedirs('tafsir', exist_ok=True)
total = 0
for pid, (a, b) in posters:
    have = [n for n in range(a, b + 1) if os.path.exists(f'{W}/{n}.wav')]
    if len(have) != b - a + 1: continue                      # build a poster's file only when all its verses are ready
    pcm, t = [], 0.0
    for n in have:
        x, sr = sf.read(f'{W}/{n}.wav', dtype='float32'); pcm.append(x)
        out['seg'][n] = [len(out['files']), round(t, 3), round(t + len(x) / sr, 3)]; t += len(x) / sr
    f = f'tafsir/9-{pid}.mp3'
    proc = subprocess.run(['ffmpeg', '-loglevel', 'error', '-y', '-f', 'f32le', '-ar', str(sr), '-ac', '1', '-i', '-', '-c:a', 'libmp3lame', '-b:a', '40k', '-ar', '24000', f],
                          input=np.concatenate(pcm).tobytes())
    assert proc.returncode == 0
    out['files'].append(f); total += t
open('tafsir9.js', 'w', encoding='utf-8').write(
    "// Tafhim al-Qur'an (Towards Understanding the Quran), Sayyid Abul A'la Maududi, tr. Zafar Ishaq Ansari, Islamic Foundation UK.\n"
    "// Copyrighted text: personal study copy, kept out of the public repository (.gitignore). Built by tools/build_tafsir.py.\n"
    "window.TAFSIR = Object.assign(window.TAFSIR || {}, { 9: " + json.dumps(out, ensure_ascii=False, separators=(',', ':')) + " });\n")
print('verses', len(out['v']), 'audio files', len(out['files']), 'verses with audio', len(out['seg']), 'minutes', round(total / 60, 1))
