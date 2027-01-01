// Read-along: the word being spoken is lit up in the text, in step with the audio.
// Word times (built by tools/build_sync.js) are loaded the first time that kind of audio plays:
//   sync/ar.js, en.js  { "surah:verse": times }      sync/bp.js  { "surah:section": times }      sync/tf.js (surah 9), tf<surah>.js  { "surah:verse": times }
// A times string has two base-36 digits per word: the gap to the previous word's start, in 1/50 s.
window.initFollow = ({ now, audio, saheeh }) => {
  const FILE = { play: 'ar', en: 'en', bp: 'bp', tf: 'tf' }, S = window.SYNC = window.SYNC || {}, asked = {}, memo = {};
  const load = k => { if (S[k] || asked[k]) return; asked[k] = 1; const s = document.createElement('script'); s.src = `sync/${k}.js`; s.onerror = () => { s.remove(); setTimeout(() => { asked[k] = 0; }, 5000); }; document.head.appendChild(s); };
  const times = (kind, id) => { const k = kind === 'tf' && !id.startsWith('9:') ? 'tf' + id.split(':')[0] : FILE[kind], key = k + id; if (memo[key]) return memo[key]; if (!S[k]) { load(k); return null; }
    const t = S[k][id]; if (!t) return null; const out = []; let at = 0; for (let i = 0; i < t.length; i += 2) out.push((at += parseInt(t.substr(i, 2), 36)) / 50); return memo[key] = out; };
  // the words of an element as spans (made once, left in place: they change nothing about how the text looks)
  function spans(el){
    if (!el) return [];
    if (!el.querySelector('.sw')) {
      const tw = document.createTreeWalker(el, NodeFilter.SHOW_TEXT, { acceptNode: n => n.parentElement.closest('sup, .vno') ? NodeFilter.FILTER_REJECT : NodeFilter.FILTER_ACCEPT }), ns = []; while (tw.nextNode()) ns.push(tw.currentNode);
      ns.forEach(n => { if (!/\S/.test(n.data)) return; const f = document.createDocumentFragment();
        n.data.split(/(\s+)/).forEach(p => { if (!p) return; if (/\s/.test(p[0])) f.append(p); else { const s = document.createElement('span'); s.className = 'sw'; s.textContent = p; f.append(s); } }); n.replaceWith(f); });
    }
    return [...el.querySelectorAll('.sw')];
  }
  const wordsIn = (card, kind) => {
    if (kind === 'play') { const w = [...card.querySelectorAll('.ar .w')]; return w.length ? w : spans(card.querySelector('.ar')); }
    if (kind === 'en') return spans(card.querySelector('.en'));
    if (kind === 'bp') return spans(card.querySelector('.bpt'));
    return [...card.querySelectorAll('.tft, .tfn')].flatMap(spans);
  };
  const at = (t, x) => { let a = 0, b = t.length - 1, r = -1; while (a <= b) { const m = (a + b) >> 1; if (t[m] <= x) { r = m; a = m + 1; } else b = m - 1; } return r; };

  let cur = null, lit = null, raf = 0, hands = 0, say = null;
  ['wheel', 'touchmove', 'pointerdown'].forEach(e => document.addEventListener(e, () => { hands = Date.now(); }, { passive: true, capture: true }));
  const clear = () => { if (lit) lit.classList.remove('nowsaid'); lit = null; };
  // keep the lit word on screen, unless the reader is scrolling by hand
  function keep(el){
    if (Date.now() - hands < 5000 || document.hidden) return;
    let box = el.parentElement; while (box && box !== document.body && !(/(auto|scroll)/.test(getComputedStyle(box).overflowY) && box.scrollHeight > box.clientHeight + 4)) box = box.parentElement;
    const page = !box || box === document.body, r = el.getBoundingClientRect(), b = page ? { top: 0, bottom: innerHeight } : box.getBoundingClientRect();
    const head = !page && box.querySelector('.ph'), top = b.top + (head ? head.offsetHeight : 0) + 6, np = document.getElementById('np');
    const bot = Math.min(b.bottom, np && !np.hidden ? np.getBoundingClientRect().top : innerHeight) - 8;
    if (r.top >= top && r.bottom <= bot) return;
    const by = r.top - (top + (bot - top) * .3); (page ? window : box).scrollBy({ top: by, behavior: 'smooth' });
  }
  function light(i){
    const w = cur && cur.w[i]; if (w === lit) return; clear(); if (!w) return;
    lit = w; w.classList.add('nowsaid'); if (w.offsetParent && i !== cur.i) keep(w); cur.i = i;
  }
  function tick(){
    raf = 0; const p = now(); if (!p) { clear(); cur = say = null; return; }
    raf = requestAnimationFrame(tick);
    const card = p.card; if (!card || !card.isConnected) return clear();
    if (!cur || cur.card !== card || cur.kind !== p.kind || (cur.w[0] ? !cur.w[0].isConnected : Date.now() - cur.made > 500)) { clear(); cur = { card, kind: p.kind, w: wordsIn(card, p.kind), i: -1, made: Date.now() }; }
    if (say && say.p === p) return light(say.word());
    const a = audio(); if (!a || (p.kind === 'en' && !saheeh())) return;
    const t = times(p.kind, p.kind === 'bp' ? `${p.bp.sid}:${p.bp.i}` : p.k); if (!t || a.readyState < 1) return;
    light(at(t, a.currentTime - (a.__start || 0) + .04));
  }
  const go = () => { if (!raf) raf = requestAnimationFrame(tick); };

  // The device's own voice has no recorded times. Browsers that report each word are followed exactly;
  // for the others the place is worked out from the voice's own pace, corrected after every sentence.
  let pace = 14.5;                                            // letters a second at 1×
  function speech(p, text, skip = 0){
    const starts = []; text.replace(/\S+/g, (m, i) => { starts.push(i); }); let from = 0, c = null, t0 = 0, exact = -1, told = false;
    say = { p, word(){ if (!c) return -1; const i = told ? exact : Math.min(c.len - 1, (performance.now() - t0) / 1000 * pace * c.rate); return i < 0 ? -1 : at(starts, c.at + c.map[Math.max(0, Math.floor(i))]) - skip; } };
    go();
    return (u, chunk, drop) => {                              // u reads chunk with the letters matching drop left out
      const pos = Math.max(from, text.indexOf(chunk, from)); from = pos + chunk.length;
      const map = []; for (let i = 0; i < chunk.length; i++) if (!chunk[i].match(drop)) map.push(i); if (!map.length) map.push(0);
      const me = { at: pos, map, len: map.length, rate: u.rate };
      u.addEventListener('start', () => { c = me; t0 = performance.now(); exact = 0; });
      u.addEventListener('boundary', e => { if (c === me && (!e.name || e.name === 'word')) { told = true; exact = Math.min(e.charIndex, me.len - 1); } });
      u.addEventListener('end', () => { const s = (performance.now() - t0) / 1000; if (c === me && me.len > 25 && s > .5) pace = Math.min(30, Math.max(6, pace * .4 + me.len / s / me.rate * .6)); });
    };
  }
  return { go, speech, warm: () => ['ar', 'en'].forEach(load) };
};
