/* My own text on the posters: type or paste, drag, resize, turn, colour.
   Every label is one small record, placed in % of the poster so it stays put at any zoom, on any screen.
   { id, p: '<surah>-<poster>', x, y: centre %, w: wrap width % (0 = automatic), s: text size (% of poster width), r: turn in degrees,
     txt, c: colour, bg: background ('' = none), f: font, b i u k: bold italic underline strike, a: align, h: outline, z: order, t: last change, del }
   Kept in localStorage. Inside the claude.ai Artifact they are also kept in the viewer's own private storage there. */
window.initLabels = ({ stage, main, onEnter }) => {
  const KEY = 'qms-labels', $ = s => document.querySelector(s), body = document.body, root = document.documentElement;
  const FONTS = { sans: ['Clean', 'Inter,system-ui,sans-serif'], serif: ['Book', 'Georgia,"Times New Roman",serif'], title: ['Title', 'Cinzel,Georgia,serif'],
    hand: ['Handwriting', '"Segoe Print","Bradley Hand","Chalkboard SE","Comic Sans MS",cursive'], mono: ['Typewriter', '"Courier New",Courier,monospace'],
    ar: ['Arabic', '"UthmanicHafs","Amiri Quran",serif'], ur: ['Urdu', '"Noto Nastaliq Urdu","Amiri Quran",serif'] };
  const COLS = ['#1b140a', '#ffffff', '#6b7280', '#b3261e', '#d9601a', '#e0a91b', '#2e7d32', '#0f766e', '#1d4ed8', '#6d28d9', '#be185d', '#7a4a21'];
  const BGS = ['', '#fff6dc', '#ffffff', '#1b140a', '#fde68a', '#bbf7d0', '#bfdbfe', '#fbcfe8', '#fecaca', '#ddd6fe', '#1e3a5f', '#7f1d1d'];
  const BASE = { w: 0, s: 2.6, r: 0, c: '#1b140a', bg: '#fff6dc', f: 'sans', b: 1, i: 0, u: 0, k: 0, a: 'center', h: 0 };
  const STYLE = Object.keys(BASE).filter(k => k !== 'w' && k !== 'r');

  // ---------- store ----------
  let labs = {}, last = { ...BASE }, page = null, on = false, sel = null, typing = false, bad = '', full = false;
  const read = () => { try { const j = JSON.parse(localStorage.getItem(KEY) || '{}'); return j && typeof j === 'object' && !Array.isArray(j) ? j : {}; } catch (e) { return {}; } };
  const okLab = l => l && typeof l === 'object' && typeof l.id === 'string' && typeof l.p === 'string' && +l.t > 0;
  const merge = from => { let ch = false; for (const l of Object.values(from)) if (okLab(l) && !(labs[l.id] && labs[l.id].t >= l.t)) { labs[l.id] = { ...l }; if (l.p === page) ch = true; } return ch; };
  const isEmpty = l => !String(l.txt || '').trim();
  const write = () => { merge(read());                      // another tab may have added labels meanwhile
    const o = {}; for (const l of Object.values(labs)) if (!isEmpty(l) || l.del) o[l.id] = l;
    try { localStorage.setItem(KEY, JSON.stringify(o)); full = false; } catch (e) { full = true; } status(); };
  let saveT = 0; const saveSoon = () => { clearTimeout(saveT); saveT = setTimeout(write, 250); };
  const flush = () => { clearTimeout(saveT); write(); };
  const touchL = l => { l.t = Math.max(Date.now(), (l.t || 0) + 1); saveSoon(); if (!isEmpty(l) || l.del) push(l.id); };
  const kill = l => { labs[l.id] = { id: l.id, p: l.p, t: l.t, del: 1 }; touchL(labs[l.id]); };
  const live = () => Object.values(labs).filter(l => l.p === page && !l.del).sort((a, b) => (a.z || 0) - (b.z || 0));
  merge(read());
  try { last = { ...last, ...JSON.parse(localStorage.getItem(KEY + '-style') || '{}') }; } catch (e) {}
  const keepStyle = l => { STYLE.forEach(k => { last[k] = l[k]; }); try { localStorage.setItem(KEY + '-style', JSON.stringify(last)); } catch (e) {} };
  addEventListener('storage', e => { if (e.key === KEY && merge(read())) refresh(); });
  addEventListener('pagehide', flush);

  // ---------- the viewer's private storage in the Artifact (null everywhere else) ----------
  let col = null, pumping = false; const dirty = new Set();
  function push(id){ dirty.add(id); clearTimeout(push.t); push.t = setTimeout(pump, 900); }
  async function pump(){
    if (!col || pumping) return; pumping = true; status();
    let tries = 0;
    while (dirty.size && col) {
      const id = dirty.values().next().value, l = labs[id]; dirty.delete(id);
      if (!l || (isEmpty(l) && !l.del)) continue;
      try { await col.doc(id).set({ ...l }); tries = 0; bad = ''; }
      catch (e) {
        const c = e && e.code;
        if ((c === 'unavailable' || c === 'resource_exhausted') && tries++ < 4) { dirty.add(id); await new Promise(r => setTimeout(r, 1500 * tries + Math.random() * 800)); continue; }
        bad = c === 'quota_exceeded' ? 'Your Claude storage is full: new text is only on this device' : 'Saved on this device only (could not reach your account)'; dirty.add(id); break;
      }
    }
    pumping = false; status();
  }
  (async () => {
    try {
      if (!window.claude || !window.claude.use) return;
      const [db, user] = await Promise.all([window.claude.use('db'), window.claude.use('user')]);
      const uid = user && await user.id(); if (!db || !uid) return;
      const c = db.collection('data/users/' + uid + '/lists/labels'); let first = true;
      c.onSnapshot(snap => {
        const far = {}; snap.docs.forEach(d => { const l = d.data(); if (okLab(l) && l.id === d.id) far[d.id] = l; });
        if (merge(far)) refresh();
        if (first && !snap.metadata.fromCache) { first = false; col = c; Object.values(labs).forEach(l => { if (!far[l.id] || far[l.id].t < l.t) dirty.add(l.id); }); pump(); }
        saveSoon();
      }, () => { col = null; bad = first ? '' : 'Saved on this device only (lost touch with your account)'; status(); });
    } catch (e) { col = null; }
  })();

  // ---------- drawing ----------
  const layer = document.createElement('div'); layer.id = 'lbl'; stage.appendChild(layer);
  const unit = () => stage.style.setProperty('--u', stage.clientWidth / 100 + 'px');
  if (window.ResizeObserver) new ResizeObserver(unit).observe(stage); else addEventListener('resize', unit);
  const num = (v, d, a, b) => { v = +v; return Number.isFinite(v) ? Math.min(b, Math.max(a, v)) : d; };
  const light = c => { const m = /^#(..)(..)(..)$/.exec(c || ''); return m ? (parseInt(m[1], 16) * .3 + parseInt(m[2], 16) * .59 + parseInt(m[3], 16) * .11) > 140 : false; };
  const elOf = l => l && layer.querySelector(`[data-id="${CSS.escape(l.id)}"]`);
  function paint(l, el){
    const t = el.firstChild, s = el.style;
    s.left = num(l.x, 50, 0, 100) + '%'; s.top = num(l.y, 50, 0, 100) + '%'; s.zIndex = '';
    s.setProperty('--s', num(l.s, 2.6, .6, 30)); s.setProperty('--r', num(l.r, 0, -360, 360) + 'deg');
    const w = num(l.w, 0, 0, 100); s.width = w ? w + '%' : ''; s.maxWidth = w ? 'none' : '';
    const ts = t.style; ts.color = l.c || BASE.c; ts.background = l.bg || 'transparent'; ts.fontFamily = (FONTS[l.f] || FONTS.sans)[1];
    ts.fontWeight = l.b ? 700 : 400; ts.fontStyle = l.i ? 'italic' : 'normal'; ts.textAlign = ['left', 'right'].includes(l.a) ? l.a : 'center';
    ts.textDecoration = [l.u && 'underline', l.k && 'line-through'].filter(Boolean).join(' ') || 'none';
    ts.lineHeight = l.f === 'ur' ? 2.1 : l.f === 'ar' ? 1.7 : 1.3;
    const o = light(l.c) ? '#000' : '#fff'; ts.textShadow = l.h ? [[1, 0], [-1, 0], [0, 1], [0, -1], [.7, .7], [-.7, .7], [.7, -.7], [-.7, -.7]].map(([x, y]) => `${x * .06}em ${y * .06}em .03em ${o}`).join(',') : 'none';
    el.classList.toggle('sel', on && l.id === sel); el.classList.toggle('mt', isEmpty(l)); el.classList.toggle('low', el.offsetHeight < 84);
  }
  function make(l){
    const el = document.createElement('div'); el.className = 'lb'; el.dataset.id = l.id;
    const t = document.createElement('div'); t.className = 'lbt'; t.textContent = l.txt || ''; el.appendChild(t);
    [['move', '✥', 'Move'], ['rot', '⟳', 'Turn'], ['wide', '↔', 'Width'], ['size', '⤡', 'Size']].forEach(([h, g, n]) => { const b = document.createElement('i'); b.className = 'lbh'; b.dataset.h = h; b.dataset.g = g; b.title = n; el.appendChild(b); });
    layer.appendChild(el); paint(l, el); return el;
  }
  function draw(){ layer.textContent = ''; unit(); live().forEach(make); ui(); }
  function refresh(){ if (typing || act) return; if (sel && (!labs[sel] || labs[sel].del)) sel = null; draw(); }

  // ---------- undo ----------
  let past = [], ahead = [], markKey = '', markAt = 0;
  const shot = () => JSON.stringify(live().filter(l => !isEmpty(l)).map(({ t, ...l }) => l));
  function mark(key){                                        // call before a change; one entry per continuous change
    const now = Date.now(); if (key && key === markKey && now - markAt < 1200) { markAt = now; return; }
    markKey = key || ''; markAt = now; const s = shot(); if (past[past.length - 1] !== s) past.push(s); if (past.length > 100) past.shift(); ahead = [];
  }
  function step(from, to){
    stopTyping(); const nowS = shot(); let s = from.pop(); if (s === nowS) s = from.pop(); if (s == null) return ui();
    to.push(nowS); const want = JSON.parse(s), ids = new Set(want.map(l => l.id));
    live().forEach(l => { if (!ids.has(l.id)) kill(l); });
    want.forEach(l => { const c = labs[l.id], { t, ...r } = c || {}; if (!c || JSON.stringify(r) !== JSON.stringify(l)) { labs[l.id] = { ...l, t: c ? c.t : 0 }; touchL(labs[l.id]); } });
    if (sel && !ids.has(sel)) sel = null; markKey = ''; draw();
  }
  const undo = () => step(past, ahead), redo = () => step(ahead, past);

  // ---------- select, type, add, remove ----------
  const cur = () => sel && labs[sel] && !labs[sel].del ? labs[sel] : null;
  function pick(id){ if (id === sel) return; stopTyping(); sel = id; layer.querySelectorAll('.lb').forEach(e => e.classList.toggle('sel', e.dataset.id === sel)); ui(); }
  function startTyping(l, all){
    if (sel !== l.id) pick(l.id); const el = elOf(l), t = el.firstChild; if (typing) return;
    typing = true; el.classList.add('typing'); t.setAttribute('contenteditable', 'plaintext-only'); if (t.contentEditable !== 'plaintext-only') t.setAttribute('contenteditable', 'true');
    t.setAttribute('role', 'textbox'); t.setAttribute('aria-multiline', 'true'); t.setAttribute('aria-label', 'Text on the poster'); t.focus({ preventScroll: true });
    const g = getSelection(), r = document.createRange(); r.selectNodeContents(t); if (!all) r.collapse(false); g.removeAllRanges(); g.addRange(r); ui(); lift();
  }
  const textOf = t => t.innerText.replace(/\r/g, '').replace(/\u00a0/g, ' ').replace(/\n$/, '').slice(0, 5000);
  function stopTyping(){
    if (!typing) return; typing = false; const l = labs[sel], el = elOf(l); lift();
    if (el) { const t = el.firstChild; el.classList.remove('typing'); t.removeAttribute('contenteditable'); t.removeAttribute('role'); t.blur(); getSelection().removeAllRanges(); }
    if (l && isEmpty(l)) { if (l.t) kill(l); else delete labs[l.id]; if (el) el.remove(); sel = null; } else if (l && el) { el.firstChild.textContent = l.txt; paint(l, el); }
    ui();
  }
  layer.addEventListener('input', e => { const l = cur(); if (!l || !typing) return; const v = textOf(e.target); if (v === l.txt) return; mark('type' + l.id); l.txt = v; touchL(l); const el = elOf(l); el.classList.toggle('mt', isEmpty(l)); el.classList.toggle('low', el.offsetHeight < 84); ui(); });
  function viewCentre(){ const a = main.getBoundingClientRect(), r = stage.getBoundingClientRect(); const x = (Math.max(a.left, r.left) + Math.min(a.right, r.right)) / 2, y = (Math.max(a.top, r.top) + Math.min(a.bottom, r.bottom)) / 2; return at(x, y); }
  const at = (cx, cy) => { const r = stage.getBoundingClientRect(); return [num((cx - r.left) / r.width * 100, 50, 0, 100), num((cy - r.top) / r.height * 100, 50, 0, 100)]; };
  function add(txt, xy, from){
    stopTyping(); mark();
    let [x, y] = xy || viewCentre(); while (live().some(l => Math.abs(l.x - x) < 1.5 && Math.abs(l.y - y) < 1.5) && y < 95) { x = Math.min(98, x + 2); y += 3; }
    const l = { ...BASE, ...(from ? {} : last), w: 0, r: 0, ...(from || {}), id: 'L' + Date.now().toString(36) + Math.random().toString(36).slice(2, 7), p: page, x, y, txt: String(txt || '').replace(/\r/g, '').slice(0, 5000), t: 0, z: Math.max(0, ...live().map(q => q.z || 0)) + 1 };
    // on a phone the poster is small: start with text that can be read
    if (!from) l.s = num(Math.max(l.s, 1300 / Math.max(320, stage.clientWidth)), 2.6, .6, 30);
    if (!from && l.txt.length > 40) l.w = 45;
    labs[l.id] = l; make(l); if (!isEmpty(l)) touchL(l); pick(l.id); if (isEmpty(l)) startTyping(l); return l;
  }
  function remove(){ const l = cur(); if (!l) return; if (typing) stopTyping(); if (!cur()) return; mark(); const el = elOf(l); kill(l); if (el) el.remove(); sel = null; ui(); }
  function set(k, v, key){ const l = cur(); if (!l) return; mark(key || ''); l[k] = v; touchL(l); keepStyle(l); paint(l, elOf(l)); ui(); }

  // ---------- drag, size, width, turn ----------
  let act = null;
  layer.addEventListener('pointerdown', e => {
    if (!on || e.button) return; const el = e.target.closest('.lb'); if (!el) return; e.stopPropagation();
    const h = e.target.closest('.lbh'), id = el.dataset.id;
    if (typing && id === sel && !h) return;                  // inside the text: place the caret
    if (h) e.preventDefault();
    const was = sel === id; if (!was) pick(id);
    const l = labs[id], r = stage.getBoundingClientRect(), cx = r.left + l.x / 100 * r.width, cy = r.top + l.y / 100 * r.height;
    act = { l, el, was, h: h ? h.dataset.h : 'move', handle: !!h, pid: e.pointerId, sx: e.clientX, sy: e.clientY, r, cx, cy, o: { ...l }, d0: Math.max(8, Math.hypot(e.clientX - cx, e.clientY - cy)), a0: Math.atan2(e.clientY - cy, e.clientX - cx), moved: false };
    try { el.setPointerCapture(e.pointerId); } catch (_) {}
  });
  layer.addEventListener('pointermove', e => {
    const m = act; if (!m || e.pointerId !== m.pid) return; const dx = e.clientX - m.sx, dy = e.clientY - m.sy;
    if (!m.moved) { if (Math.hypot(dx, dy) < 4) return; m.moved = true; mark(); }
    const { l, o, r } = m;
    if (m.h === 'move') { l.x = num(o.x + dx / r.width * 100, 50, 0, 100); l.y = num(o.y + dy / r.height * 100, 50, 0, 100); }
    else if (m.h === 'size') { const s = num(o.s * Math.hypot(e.clientX - m.cx, e.clientY - m.cy) / m.d0, o.s, .6, 30); if (o.w) l.w = num(o.w * s / o.s, o.w, 3, 100); l.s = s; }
    else if (m.h === 'wide') { const a = o.r * Math.PI / 180, p = (e.clientX - m.cx) * Math.cos(a) + (e.clientY - m.cy) * Math.sin(a); l.w = num(2 * (p - 8) / r.width * 100, 10, 3, 100); }
    else { let a = o.r + (Math.atan2(e.clientY - m.cy, e.clientX - m.cx) - m.a0) * 180 / Math.PI; a = ((a + 540) % 360) - 180; if (e.shiftKey) a = Math.round(a / 15) * 15; for (const q of [0, 90, -90, 180, -180]) if (Math.abs(a - q) < 4) a = q; l.r = Math.round(a * 10) / 10; }
    paint(l, m.el); if (m.h === 'size') ui();
  });
  const endAct = e => { const m = act; if (!m || e.pointerId !== m.pid) return; act = null;
    if (m.moved) { touchL(m.l); if (m.h === 'size') keepStyle(m.l); ui(); }
    else if (e.type === 'pointerup' && m.was && !m.handle) startTyping(m.l); };       // tap a chosen label again: type in it
  layer.addEventListener('pointerup', endAct); layer.addEventListener('pointercancel', endAct);
  layer.addEventListener('dblclick', e => { const el = on && e.target.closest('.lb'); if (el && !e.target.closest('.lbh') && !typing) startTyping(labs[el.dataset.id]); });
  layer.addEventListener('click', e => { e.stopPropagation();
    const el = !on && e.target.closest('.lb'); if (el) { const id = el.dataset.id; edit(true); if (on) pick(id); } });       // tap any label, any time: it is chosen and ready to change
  // empty part of the poster: one tap lets go, a double tap adds text there
  let tap = null;
  main.addEventListener('click', e => { if (!on || e.target.closest('.lb')) return; const had = !!sel; pick(null); closeCol();
    const now = performance.now(), dbl = tap && now - tap.t < 380 && Math.hypot(e.clientX - tap.x, e.clientY - tap.y) < 24; tap = dbl ? null : { t: now, x: e.clientX, y: e.clientY };
    if (dbl && !had && stage.contains(e.target)) add('', at(e.clientX, e.clientY)); });

  // ---------- toolbar ----------
  const bar = document.createElement('div'); bar.id = 'lbar2'; bar.setAttribute('role', 'toolbar'); bar.setAttribute('aria-label', 'Text on the poster');
  const B = (k, h, t, c = '') => `<button type="button" data-l="${k}" title="${t}" aria-label="${t}" class="${c}">${h}</button>`;
  bar.innerHTML = `<div id="lbCol"></div>
    <div class="lr">${B('add', '＋ Add text', 'Add text', 'go')}${B('undo', '↶', 'Undo (Ctrl+Z)')}${B('redo', '↷', 'Redo (Ctrl+Shift+Z)')}<span class="sp"></span><span id="lbSt" aria-live="polite"></span>${B('done', '✓ Done', 'Finish adding text')}</div>
    <div class="lr" id="lbFmt"><select id="lbFont" title="Font" aria-label="Font">${Object.entries(FONTS).map(([k, f]) => `<option value="${k}">${f[0]}</option>`).join('')}</select>
      ${B('s-', 'A−', 'Smaller')}<span class="val" id="lbSz"></span>${B('s+', 'A+', 'Larger')}<i class="sep"></i>
      ${B('b', '<b>B</b>', 'Bold (Ctrl+B)')}${B('i', '<i>I</i>', 'Italic (Ctrl+I)')}${B('u', '<u>U</u>', 'Underline (Ctrl+U)')}${B('k', '<s>S</s>', 'Strikethrough')}<i class="sep"></i>
      ${B('c', 'Text<span class="chipc"></span>', 'Text colour')}${B('bg', 'Fill<span class="chipc"></span>', 'Background colour')}${B('h', 'Outline', 'Outline around the letters')}<i class="sep"></i>
      ${B('left', '<span class="al" style="--p:0"></span>', 'Align left')}${B('center', '<span class="al" style="--p:50%"></span>', 'Align centre')}${B('right', '<span class="al" style="--p:100%"></span>', 'Align right')}<i class="sep"></i>
      ${B('dup', 'Copy', 'Make a copy')}${B('front', 'To front', 'Bring to front')}${B('back', 'To back', 'Send to back')}${B('del', 'Delete', 'Delete this text (Del)')}</div>
    <div class="tip" id="lbTip"></div>`;
  body.appendChild(bar);
  const colBox = $('#lbCol'); let colFor = '';
  const closeCol = () => { if (colFor) { colFor = ''; colBox.classList.remove('open'); size(); ui(); } };
  function openCol(k){ if (colFor === k) return closeCol(); colFor = k; const list = k === 'c' ? COLS : BGS;
    colBox.innerHTML = `<b>${k === 'c' ? 'Text colour' : 'Background'}</b>` + list.map(c => `<button type="button" data-col="${c}" title="${c || 'No background'}" aria-label="${c || 'No background'}" class="${c ? '' : 'none'}" style="background:${c || '#fff'}"></button>`).join('') + `<label>Any colour <input type="color" id="lbAny"></label>`;
    colBox.classList.add('open'); size(); ui(); }
  function status(){ const s = $('#lbSt'); if (!s) return; const msg = full && !col ? 'Not saved: this browser’s storage is full or blocked' : bad || (col ? (pumping || dirty.size ? 'Saving…' : 'Saved to your account') : 'Saved on this device'); s.textContent = msg; s.classList.toggle('bad', !!bad || (full && !col)); }
  function ui(){
    if (!on) return; const l = cur(), fmt = $('#lbFmt'); fmt.style.display = l ? '' : 'none'; $('#lbTip').style.display = l ? 'none' : '';
    $('#lbTip').textContent = live().length ? 'Tap your text to choose it, drag to move it, tap it again to type.' : 'Tap “Add text”, or double-tap anywhere on the picture. You can type or paste.';
    const q = k => bar.querySelector(`[data-l="${k}"]`), now = shot(); q('undo').disabled = !past.some(s => s !== now); q('redo').disabled = !ahead.length;
    if (l) { ['b', 'i', 'u', 'k', 'h'].forEach(k => { q(k).classList.toggle('on', !!l[k]); q(k).setAttribute('aria-pressed', !!l[k]); }); ['left', 'center', 'right'].forEach(k => { q(k).classList.toggle('on', l.a === k); q(k).setAttribute('aria-pressed', l.a === k); });
      ['c', 'bg'].forEach(k => { q(k).classList.toggle('on', colFor === k); const ch = q(k).querySelector('.chipc'); ch.style.background = l[k] || ''; ch.classList.toggle('none', !l[k]); });
      $('#lbFont').value = FONTS[l.f] ? l.f : 'sans'; $('#lbSz').textContent = Math.round(l.s * 10);
      if (colFor) { colBox.querySelectorAll('[data-col]').forEach(b => b.classList.toggle('on', b.dataset.col === (l[colFor] || ''))); const a = $('#lbAny'); if (document.activeElement !== a) a.value = /^#[0-9a-f]{6}$/i.test(l[colFor]) ? l[colFor] : '#ffffff'; } }
    else if (colFor) { colFor = ''; colBox.classList.remove('open'); }
    status();
  }
  let barH = 0; function size(){ if (!on) return; const h = bar.offsetHeight; if (h !== barH) { barH = h; root.style.setProperty('--tb', h + 'px'); } }
  if (window.ResizeObserver) new ResizeObserver(size).observe(bar);
  bar.addEventListener('pointerdown', e => { if (!e.target.closest('select, input, label')) e.preventDefault(); });      // keep the caret in the text
  bar.addEventListener('mousedown', e => { if (!e.target.closest('select, input, label')) e.preventDefault(); });
  bar.addEventListener('click', e => { e.stopPropagation(); const cb = e.target.closest('[data-col]'); if (cb) return set(colFor, cb.dataset.col); const b = e.target.closest('[data-l]'); if (b && !b.disabled) run(b.dataset.l); });
  bar.addEventListener('input', e => { if (e.target.id === 'lbAny' && colFor) set(colFor, e.target.value, 'any' + colFor); });
  bar.addEventListener('change', e => { if (e.target.id === 'lbFont') set('f', e.target.value); });
  function run(k){
    const l = cur();
    if (k === 'add') return add(''); if (k === 'undo') return undo(); if (k === 'redo') return redo(); if (k === 'done') return edit(false);
    if (!l) return;
    if (k === 's-' || k === 's+') return set('s', num(l.s * (k === 's+' ? 1.12 : 1 / 1.12), 2.6, .6, 30), 'size' + l.id);
    if ('biukh'.includes(k)) return set(k, l[k] ? 0 : 1);
    if (['left', 'center', 'right'].includes(k)) return set('a', k);
    if (k === 'c' || k === 'bg') return openCol(k);
    if (k === 'del') return remove();
    if (k === 'dup') { if (typing) stopTyping(); if (!cur()) return; const { id, p, t, x, y, txt, z, ...st } = l; return add(txt, [Math.min(97, x + 3), Math.min(97, y + 4)], st); }
    if (k === 'front' || k === 'back') { const z = live().map(q => q.z || 0); stopTyping(); if (!cur()) return; set('z', k === 'front' ? Math.max(...z) + 1 : Math.min(...z) - 1); draw(); }
  }

  // ---------- on / off ----------
  function edit(v){
    if (v === on || (v && !page)) return;
    if (!v) { stopTyping(); sel = null; colFor = ''; colBox.classList.remove('open'); }
    else if (onEnter) onEnter();
    on = v; body.classList.toggle('lbledit', v); $('#zText').setAttribute('aria-pressed', v);
    if (v) { stage.classList.remove('nolabels'); draw(); size(); } else { barH = 0; root.style.removeProperty('--tb'); bar.style.bottom = ''; main.style.transform = ''; flush(); layer.querySelectorAll('.sel').forEach(x => x.classList.remove('sel')); if (api.hidden) stage.classList.add('nolabels'); }
  }
  // phone keyboard: keep the toolbar and the text being typed above it
  const vv = window.visualViewport; let shift = 0;
  function lift(){
    if (!on) return; const kb = vv && vv.scale < 1.05 ? Math.max(0, innerHeight - vv.height - vv.offsetTop) : 0; bar.style.bottom = kb > 60 ? kb + 'px' : '';
    let s = 0; const el = typing && kb > 60 && elOf(labs[sel]);
    if (el) { const r = el.getBoundingClientRect(), low = r.bottom + shift, top = r.top + shift, floor = vv.offsetTop + vv.height - bar.offsetHeight - 14; s = Math.max(0, Math.min(low - floor, top - vv.offsetTop - 14)); }
    if (s !== shift) { shift = s; main.style.transform = s ? `translateY(${-s}px)` : ''; }
  }
  if (vv) { vv.addEventListener('resize', lift); vv.addEventListener('scroll', lift); }

  // ---------- keys, copy and paste ----------
  addEventListener('keydown', e => {
    if (!on) { if ((e.key === 'e' || e.key === 'E') && page && !e.ctrlKey && !e.metaKey && !e.altKey && !(e.target.closest && e.target.closest('input, select, textarea, [contenteditable]')) && !body.classList.contains('home')) { e.preventDefault(); e.stopPropagation(); edit(true); } return; }
    const inField = e.target.closest && e.target.closest('input, select, textarea'), mod = e.ctrlKey || e.metaKey, k = e.key.toLowerCase(), l = cur(), stop = () => e.preventDefault();
    if (!inField && !typing && !mod && ['+', '=', '-', '_', '0'].includes(e.key)) return;   // zoom keys keep working
    e.stopPropagation();                                      // the page's own shortcuts rest while text is being edited
    if (k === 'escape') { stop(); return typing ? stopTyping() : colFor ? closeCol() : sel ? pick(null) : edit(false); }
    if (inField) return;
    if (mod && l && ['b', 'i', 'u'].includes(k)) { stop(); return run(k); }
    if (typing) return;
    if (mod && (k === 'z' || k === 'y')) { stop(); return k === 'y' || e.shiftKey ? redo() : undo(); }
    if (!l || mod || (e.target.closest && e.target.closest('button'))) return;
    if (k === 'delete' || k === 'backspace') { stop(); return remove(); }
    if (k === 'enter') { stop(); return startTyping(l); }
    const d = { arrowleft: [-1, 0], arrowright: [1, 0], arrowup: [0, -1], arrowdown: [0, 1] }[k];
    if (d) { stop(); const n = e.shiftKey ? 2 : .3; mark('nudge' + l.id); l.x = num(l.x + d[0] * n, 50, 0, 100); l.y = num(l.y + d[1] * n, 50, 0, 100); touchL(l); paint(l, elOf(l)); ui(); }
  }, true);
  document.addEventListener('paste', e => {
    if (!on || (e.target.closest && e.target.closest('input, select, textarea'))) return; const t = e.clipboardData ? e.clipboardData.getData('text/plain') : ''; e.preventDefault(); if (!t.trim()) return;
    if (typing) document.execCommand('insertText', false, t.replace(/\r/g, '')); else add(t.trim());
  });
  document.addEventListener('copy', e => { const l = on && !typing && cur(); if (!l || !e.clipboardData || String(getSelection())) return; e.clipboardData.setData('text/plain', l.txt); e.preventDefault(); keepStyle(l); });

  $('#zText').addEventListener('click', e => { e.stopPropagation(); edit(!on); });
  const api = {
    hidden: false, get on(){ return on; }, edit,
    show(key){ stopTyping(); if (key !== page) { flush(); past = []; ahead = []; markKey = ''; } sel = null; page = key; draw(); },
    hide(h){ api.hidden = h; if (!on) stage.classList.toggle('nolabels', h); },
    leave(){ edit(false); page = null; },
  };
  return api;
};
