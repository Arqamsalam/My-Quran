// Builds sync/{ar,en,bp,tf}.js, the word times behind the read-along highlight (follow.js).
// usage: node tools/build_sync.js DIR      DIR holds
//   Alafasy_128kbps.json   Arabic word times: github.com/cpfair/quran-align, Collin Fair, CC BY 4.0
//   out_en_*.jsonl, out_tx_*.jsonl   lines [key, seconds, [[start, end, score] | null per word]], from forced alignment (wav2vec2 CTC) of each recording with its text
const fs = require('fs'), D = process.argv[2] + '/', R = __dirname + '/../'; global.window = global;
for (const f of ['verses-all', 'words', 'bigpic', 'tafsir9']) if (fs.existsSync(R + f + '.js')) (0, eval)(fs.readFileSync(R + f + '.js', 'utf8').replace(/^const /gm, 'var '));
const V = { 2: VERSES, 3: VERSES_3, ...VERSES_BY_SURAH };
const enc = st => { let at = 0, o = ''; for (const t of st) { const d = Math.min(1295, Math.max(0, Math.round(t * 50) - at)); at += d; o += d.toString(36).padStart(2, '0'); } return o; };
// words without a time get one between their neighbours; times never run backwards
function fill(st, end){
  const n = st.length, k = st.map((t, i) => t == null ? -1 : i).filter(i => i >= 0); if (!k.length) return null; const o = st.slice();
  for (let i = 0; i < n; i++) if (o[i] == null) { const b = k.find(j => j > i), a = i ? i - 1 : -1, ta = a < 0 ? 0 : o[a], tb = b === undefined ? end : st[b]; o[i] = b === undefined ? ta + Math.min(.3, Math.max(0, (tb - ta) / (n - a))) : ta + (tb - ta) / (b - a); }
  for (let i = 1; i < n; i++) if (o[i] < o[i - 1]) o[i] = o[i - 1]; return o;
}
const write = (name, o, note) => { fs.writeFileSync(`${R}sync/${name}.js`, `// ${note}\n(window.SYNC = window.SYNC || {}).${name} = ${JSON.stringify(o)};\n`); console.log(name, Object.keys(o).length, Math.round(fs.statSync(`${R}sync/${name}.js`).size / 1024) + ' KB'); };
fs.mkdirSync(R + 'sync', { recursive: true });
// Arabic: the app's words against the recording's words
const isW = t => /[\u0621-\u064a\u0671]/.test(t), ar = {}, odd = [];
for (const r of JSON.parse(fs.readFileSync(D + 'Alafasy_128kbps.json'))) {
  const v = V[r.surah] && V[r.surah][r.ayah], key = `${r.surah}:${r.ayah}`; if (!v || !r.segments.length) continue;
  let t = v.ar.split(' '); const j = (window.WORD_JOIN || {})[key]; if (j) t.splice(j[0] - 1, j[1] - j[0] + 1, t.slice(j[0] - 1, j[1]).join(' '));
  const src = []; r.segments.forEach(([a, b, s, e]) => { for (let i = a; i < b; i++) if (src[i] == null) src[i] = (s + (e - s) * (i - a) / (b - a)) / 1000; });
  const real = t.flatMap(x => x.split(' ').filter(isW)), same = real.length === src.length, end = Math.max(...r.segments.map(s => s[3])) / 1000; if (!same) odd.push(key);
  let q = 0; const len = real.map(x => x.length), sum = len.reduce((a, b) => a + b, 0); let run = 0;
  const all = fill(Array.from(src, x => x == null ? null : x), end);
  const st = t.map(x => { if (!isW(x)) return null; const k = x.split(' ').filter(isW).length; let s; if (same) s = all[q]; else { const f = run / sum * end; s = all.reduce((a, b) => Math.abs(b - f) < Math.abs(a - f) ? b : a); if (q === 0) s = all[0]; }
    for (let i = 0; i < k; i++) run += len[q++]; return s; });
  ar[key] = enc(fill(st, end));
}
write('ar', ar, 'Arabic word times (Mishary Alafasy, 128 kbps). From quran-align by Collin Fair, github.com/cpfair/quran-align, CC BY 4.0, fitted to the words of this app.');
if (odd.length) console.log('  different word count, fitted by length:', odd.join(' '));
// readings aligned here
const lines = re => { const o = {}; for (const f of fs.readdirSync(D)) if (re.test(f)) for (const l of fs.readFileSync(D + f, 'utf8').split('\n')) if (l) { const [k, dur, w] = JSON.parse(l); if (w) o[k] = [dur, w]; } return o; };
// a first word that also swallowed something spoken before it (a heading, "verse 5") starts near its own end
const starts = ([dur, w]) => fill(w.map(x => x && (x[1] - x[0] > 1.6 ? x[1] - .5 : x[0])), dur);
const pick = (o, pre) => { const r = {}; for (const k in o) if (k.startsWith(pre)) { const s = starts(o[k]); if (s) r[k.slice(pre.length)] = enc(s); } return r; };
write('en', pick(lines(/^out_en_\d+\.jsonl$/), ''), 'English word times (Saheeh International, read by Ibrahim Walk), aligned to the recording.');
const tx = lines(/^out_tx_\d+\.jsonl$/);
write('bp', pick(tx, 'bp'), 'Big Picture word times: seconds from the start of each section.');
const tf = pick(tx, 'tf'), t9 = {}; for (const k in tf) t9['9:' + k] = tf[k];
if (Object.keys(t9).length) write('tf', t9, 'Tafsir word times (private, like tafsir9.js).');
