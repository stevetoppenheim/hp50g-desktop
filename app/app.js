/* HP 50g Desktop Calculator: the page. The calculator itself (HP's firmware 2.15 on an ARM920T interpreter with
   x49gp's S3C2410 peripherals, compiled to WebAssembly) runs in a worker; this file draws the faceplate and the display,
   passes keys, and handles the stack panel, the printer, the SD card, copy and paste. Made from the 48GX's app.js. */
(function () {
  'use strict';
  let pipWin = null;     // the floating (always on top) window, when the calculator is pinned
  const $ = (s) => document.querySelector(s) || (pipWin ? pipWin.document.querySelector(s) : null);
  // every match, in the page and in the floating window (the calculator moves there with Pin)
  // the clipboard of the window the person is working in: with Pin on, that is the floating window, and a frame
  // (the Try page) is not allowed to use its own clipboard while the floating window has the focus
  const clipWin = () => (pipWin && !pipWin.closed && pipWin.document.hasFocus()) ? pipWin : window;
  const clip = () => clipWin().navigator.clipboard;
  const $$ = (s) => [...document.querySelectorAll(s), ...(pipWin ? pipWin.document.querySelectorAll(s) : [])];
  const L = window.HP50LAYOUT;
  const LS = {
    get(k, d) { try { const v = localStorage.getItem(k); return v === null ? d : JSON.parse(v); } catch (e) { return d; } },
    set(k, v) { try { localStorage.setItem(k, JSON.stringify(v)); } catch (e) {} }
  };
  const K_SET = 'hp50g.settings';
  const settings = Object.assign({ speed: 1, click: true, beep: true, theme: '', stack: false, printer: false, localized: true }, LS.get(K_SET, {}));
  const saveSettings = () => LS.set(K_SET, settings);

  // the calculator's memory (flash, RAM, the SD card) is megabytes, so it is kept in IndexedDB, not localStorage
  const DB = {
    db: null,
    open() {
      if (this.db) return Promise.resolve(this.db);
      return new Promise((res) => {
        try {
          const r = indexedDB.open('cryptsecure-hp50g', 1);
          r.onupgradeneeded = () => r.result.createObjectStore('kv');
          r.onsuccess = () => { this.db = r.result; res(this.db); };
          r.onerror = () => res(null);
        } catch (e) { res(null); }
      });
    },
    async get(k) { const db = await this.open(); if (!db) return null; return new Promise((res) => { try { const q = db.transaction('kv').objectStore('kv').get(k); q.onsuccess = () => res(q.result || null); q.onerror = () => res(null); } catch (e) { res(null); } }); },
    async set(k, v) { const db = await this.open(); if (!db) return; try { db.transaction('kv', 'readwrite').objectStore('kv').put(v, k); } catch (e) {} }
  };

  // ---------------- faceplate ----------------
  const keyEls = new Map();
  const plain = (h) => { const d = document.createElement('div'); d.innerHTML = h; return d.textContent.trim(); };
  // menu keys under the plot legends: in RPN, left shift and then a menu key recalls a variable, so HP has the plot
  // functions (Y=, WIN...) pressed with the left shift held (HP 50g Quick Start Guide, step 48): a chord
  const MENU = new Set(['F1', 'F2', 'F3', 'F4', 'F5', 'F6']);
  function buildKeys() {
    const box = $('#keys');
    L.ROWS.forEach((row, r) => row.forEach(([k, face, left, right, letter, kind]) => {
      const kc = document.createElement('div');
      kc.className = 'kc r' + r + (kind ? ' ' + kind : '');
      const sh = document.createElement('div'); sh.className = 'sh';
      // a shift legend is a button of its own: the shift and the key below, in one click or tap
      const legend = (cls, html, shift) => {
        const sp = document.createElement('span'); sp.className = cls; sp.innerHTML = html; markLegend(sp, html);
        sp.dataset.k = k; sp.dataset.shift = shift; sp.setAttribute('role', 'button');
        sp.setAttribute('aria-label', (shift === 'l' ? 'left shift ' : 'right shift ') + plain(html));
        // a click handler makes it clickable to a phone's touch adjustment, so a tap on it is not moved to the key below
        sp.addEventListener('click', () => {});
        sh.appendChild(sp);
      };
      if (left) legend('l', left, 'l');
      if (right) legend('r', right, 'r');
      if (!left && !right) sh.innerHTML = '&nbsp;';
      const b = document.createElement('button'); b.className = 'key'; b.dataset.k = k; b.type = 'button';
      b.setAttribute('aria-label', kind === 'ls' ? 'left shift' : kind === 'rs' ? 'right shift' : kind === 'm' ? 'menu key ' + k : plain(face) || k);
      const f = document.createElement('span'); f.className = 'face';
      // the label in one piece, so y<sup>x</sup>, &radic;x and 1/x are not spread apart by the gap before the letter
      f.innerHTML = '<span class="lab">' + (kind === 'm' ? k : face) + '</span>';
      if (letter) { const l = document.createElement('span'); l.className = 'let'; l.textContent = letter; l.setAttribute('aria-hidden', 'true'); f.appendChild(l); }
      b.appendChild(f);
      kc.append(sh, b);
      if (kind === 'on') { const u = document.createElement('div'); u.className = 'under'; u.textContent = 'CANCEL'; u.setAttribute('aria-hidden', 'true'); kc.appendChild(u); }
      box.appendChild(kc); keyEls.set(k, b);
    }));
    // the round cursor pad, to the right of the APPS and VAR rows
    const pad = document.createElement('div'); pad.className = 'pad';
    for (const [k, face] of L.ARROWS) {
      const b = document.createElement('button'); b.className = 'key arrow a-' + k.toLowerCase(); b.dataset.k = k; b.type = 'button';
      b.setAttribute('aria-label', { UP: 'up', DOWN: 'down', LEFT: 'left', RIGHT: 'right' }[k] + ' arrow');
      b.innerHTML = '<span class="face">' + face + '</span>'; pad.appendChild(b); keyEls.set(k, b);
    }
    box.appendChild(pad);
  }

// The faceplate's small arrows, drawn as arrows (CryptSecure HP calculator collection, owner's visual audit of
  // 20 December 2026: "the little arrows ... look like lines and not arrows"). Each arrow character in the key legends
  // and key labels is replaced by a drawing with a solid head, a third wider than the font's own glyph, in the colour
  // of its legend; the character stays in the page for screen readers and copying (aria-label).
  (function () {
    const H = '<polygon points="10,1 16,5 10,9" fill="currentColor"/>';
    const SHAPES = {
      '\u2192': { w: 17, h: 10, d: '<path d="M1 5H11" stroke="currentColor" stroke-width="2.2"/>' + H },               // →
      '\u2190': { w: 17, h: 10, d: '<path d="M6 5H16" stroke="currentColor" stroke-width="2.2"/><polygon points="7,1 1,5 7,9" fill="currentColor"/>' },  // ←
      '\u2191': { w: 10, h: 14, d: '<path d="M5 13V5" stroke="currentColor" stroke-width="2.2"/><polygon points="1,6 5,0 9,6" fill="currentColor"/>' },   // ↑
      '\u2193': { w: 10, h: 14, d: '<path d="M5 1V9" stroke="currentColor" stroke-width="2.2"/><polygon points="1,8 5,14 9,8" fill="currentColor"/>' },   // ↓
      '\u2194': { w: 18, h: 10, d: '<path d="M6 5H12" stroke="currentColor" stroke-width="2.2"/><polygon points="7,1 1,5 7,9" fill="currentColor"/><polygon points="11,1 17,5 11,9" fill="currentColor"/>' },  // ↔
      '\u21b5': { w: 16, h: 12, d: '<path d="M14 1V7H6" stroke="currentColor" stroke-width="2.2" fill="none"/><polygon points="7,3 1,7 7,11" fill="currentColor"/>' },   // ↵
      '\u21c4': { w: 17, h: 14, d: '<path d="M1 4H11M6 10H16" stroke="currentColor" stroke-width="2"/><polygon points="10,0 16,4 10,8" fill="currentColor"/><polygon points="7,6 1,10 7,14" fill="currentColor"/>' }  // ⇄
    };
    function svg(c) {
      const s = SHAPES[c];
      return '<svg class="arr" viewBox="0 0 ' + s.w + ' ' + s.h + '" width="' + (s.w / 10).toFixed(2) + 'em" height="' + (s.h / 10).toFixed(2) +
        'em" aria-hidden="true" focusable="false">' + s.d + '</svg><span class="arr-t">' + c + '</span>';
    }
    window.drawArrows = function (root) {
      if (!root) return 0;
      const walk = document.createTreeWalker(root, NodeFilter.SHOW_TEXT), texts = [];
      while (walk.nextNode()) if (/[\u2190\u2192\u2191\u2193\u2194\u21b5\u21c4]/.test(walk.currentNode.data)) texts.push(walk.currentNode);
      for (const t of texts) {
        const span = document.createElement('span');
        span.innerHTML = t.data.replace(/&/g, '&amp;').replace(/</g, '&lt;').replace(/[\u2190\u2192\u2191\u2193\u2194\u21b5\u21c4]/g, svg);
        t.replaceWith(...span.childNodes);
      }
      return texts.length;
    };
  })();

  // a shift-legend pair wider than its key is narrowed to fit, keeping its full height (HP's own lettering is narrow
  // where it is crowded); measured once the faceplate's font is in (the visual audit)
  function fitLegends() {
    for (const sh of document.querySelectorAll('#keys .sh')) {
      const spans = [...sh.querySelectorAll(':scope > span')];
      if (!spans.length) continue;
      for (const sp of spans) if (!sp.firstElementChild || !sp.firstElementChild.classList.contains('fitw')) { const w = document.createElement('span'); w.className = 'fitw'; while (sp.firstChild) w.appendChild(sp.firstChild); sp.appendChild(w); }
      for (const sp of spans) { const w = sp.firstElementChild; w.style.transform = ''; sp.style.width = ''; }
      // a pair keeps a clear space between its halves and inside its key; a single legend may run over its key's edge
      const room = sh.clientWidth + (spans.length === 1 ? 8 : -4), gap = spans.length > 1 ? 5 : 0;
      const need = spans.reduce((n, sp) => n + sp.firstElementChild.offsetWidth, 0) + gap;
      if (need <= room) continue;
      const r = Math.max(0.6, room / need);
      for (const sp of spans) { const w = sp.firstElementChild; sp.style.width = (w.offsetWidth * r).toFixed(1) + 'px'; w.style.transform = 'scaleX(' + r.toFixed(3) + ')'; }
    }
  }
  // a legend that is only a symbol or two is drawn larger, and arrows a third larger, as HP prints them
  function markLegend(el, html) {
    if (/^[^A-Za-z0-9]{1,3}$/.test(plain(html).replace(/\s/g, ''))) el.classList.add('sym');
  }


  // ---------------- display ----------------
  const cv = $('#dots'), cx = cv.getContext('2d');
  let lcd = new Uint8Array(131 * 80), ann = [0, 0, 0, 0, 0, 0], displayOn = true;
  const img = cx.createImageData(131, 80);       // one picture buffer, reused for every redraw
  function paint() {
    const d = img.data;
    for (let i = 0; i < lcd.length; i++) {
      const o = i * 4;
      // 16 grey levels, as the 50g's display has them
      if (lcd[i] && displayOn) { d[o] = 0x1b; d[o + 1] = 0x20; d[o + 2] = 0x18; d[o + 3] = Math.round(lcd[i] * 238 / 15); } else d[o + 3] = 0;
    }
    cx.putImageData(img, 0, 0);
  }
  // the six annunciators (x49gp's order): 0 transmitting, 1 left shift, 2 right shift, 3 ALPHA, 4 low battery, 5 busy
  function setAnn(a) { ann = a; $$('#ann span').forEach(s => s.classList.toggle('on', a[+s.dataset.a] > 7)); }
  const alphaOn = () => ann[3] > 7;

  // ---------------- engine ----------------
  let worker = null, ready = false, workerUrl = null, typing = false;
  const send = (m) => { if (worker) worker.postMessage(m); };
  function numberFormat() {
    if (!settings.localized) return { dot: '.', sep: ',' };
    const dot = (1.5).toLocaleString().replace(/[0-9]/g, '') || '.';
    return { dot, sep: dot === ',' ? ';' : ',' };
  }
  async function startEngine() {
    const ext = window.HP50_EXT;
    if (ext) worker = new Worker(ext.worker);
    else {
      const code = ['engine-host', 'engine-worker'].map(id => $('#' + id).textContent).join('\n');
      const url = URL.createObjectURL(new Blob([code], { type: 'text/javascript' }));
      worker = new Worker(url); workerUrl = url;
    }
    worker.onmessage = (e) => onMsg(e.data);
    worker.onerror = (e) => fatal(e.message || 'The calculator engine did not start.');
    const state = await DB.get('state');
    worker.postMessage(Object.assign({ cmd: 'init', state: state && state.files, speed: settings.speed, localized: numberFormat() },
    ext ? { wasmUrl: ext.wasm, flashUrl: ext.flash } : { wasm: $('#engine-wasm').textContent.trim(), flash: $('#engine-flash').textContent.trim() }));
  }
  function fatal(t) { $('#lcd').setAttribute('aria-label', 'Error: ' + t); toast('The calculator could not start: ' + t, 12000); }
  function onMsg(m) {
    switch (m.type) {
      case 'ready': if (workerUrl) { URL.revokeObjectURL(workerUrl); workerUrl = null; } ready = true; $('#calc').classList.remove('off'); break;
      case 'fatal': fatal(m.text); break;
      case 'lcd': lcd = m.lcd; displayOn = !!m.on; $('#calc').classList.toggle('off', !m.on); if (!st) paint(); break;
      case 'ann': if (st) st.ann = m.a; else setAnn(m.a); break;
      case 'sound': if (settings.beep) beeper(m.events, m.speed); break;
      case 'card': showCard(m); break;
      case 'cardfile': download(m.name, m.bytes, 'application/octet-stream'); break;
      case 'print': printLine(m); break;
      case 'stack': showStack(m.stack); break;
      case 'state': DB.set('state', { files: m.state, saved: Date.now() }); break;
      case 'toast': toast(m.text); break;
      case 'typing': typing = true; break;
      case 'typed': typing = false; break;
      case 'transfer':
        $('#xferbar').hidden = !m.busy; $('#xfermsg').textContent = m.text; fit();
        if (!m.busy) { if (!m.quiet) toast(m.text, 4000); if (!m.ok) $('#fileErr').textContent = m.text; loadNext(); }
        break;
      case 'copied': if (m.text === null) toast('The calculator is busy; try again'); else copyPlain(m.text, m.what || 'level 1'); break;
      case 'object': download('Level 1 (' + m.kind.toLowerCase() + ').hp', m.bytes, 'application/octet-stream'); break;
      case 'backup': download('HP 50g backup ' + localDate() + '.h50', JSON.stringify({ format: 'CryptSecure HP 50g backup', version: 1, firmware: '2.15', saved: new Date().toISOString(), files: m.files }), 'application/json'); break;
      case 'selftest': stResult(m.results); break;
      case 'mem': window.__HP50mem = m.bytes; break;
    }
  }
  function download(name, data, type) {
    const a = document.createElement('a'); a.href = URL.createObjectURL(new Blob([data], { type })); a.download = name;
    document.body.appendChild(a); a.click(); setTimeout(() => { URL.revokeObjectURL(a.href); a.remove(); }, 1000);
  }

  // ---------------- keys ----------------
  function click() { if (settings.click) tone(2200, 6, 0.04); }
  let actx = null;
  // the page's own tones (the key click, the self-test's wrong-key buzz); the calculator's beeper is beeper() above
  let toneEnd = 0;
  function tone(freq, ms, vol, queue) {
    try {
      actx = actx || new (window.AudioContext || window.webkitAudioContext)();
      const now = actx.currentTime, t0 = queue ? Math.max(now, toneEnd) : now;
      if (queue) toneEnd = t0 + ms / 1000;
      const o = actx.createOscillator(), g = actx.createGain(); o.type = 'square'; o.frequency.value = Math.max(20, Math.min(freq, 12000));
      g.gain.value = vol || 0.05; o.connect(g); g.connect(actx.destination); o.start(t0); o.stop(t0 + ms / 1000);
      o.onended = () => { o.disconnect(); g.disconnect(); };
    } catch (e) {}
  }
  // the beeper: the engine reports each change of the 50g's beeper (timer 2 on its pin) with its time on the
  // calculator's clock; they are played in order, the first one now, the rest at the same distances (at Real speed)
  let sndBase = null, sndOsc = null, sndGain = null;
  function beeper(events, spd) {
    try {
      actx = actx || new (window.AudioContext || window.webkitAudioContext)();
      const now = actx.currentTime, f = spd > 0 ? spd : 1;
      for (const ev of events) {
        const t = ev.t / 1e6 / f;
        if (sndBase === null || sndBase + t < now - 0.05) sndBase = now - t + 0.02;
        const at = sndBase + t;
        if (ev.hz > 0) {
          if (!sndOsc) { sndOsc = actx.createOscillator(); sndGain = actx.createGain(); sndOsc.type = 'square'; sndGain.gain.value = 0; sndOsc.connect(sndGain); sndGain.connect(actx.destination); sndOsc.start(); }
          sndOsc.frequency.setValueAtTime(Math.max(20, Math.min(ev.hz, 12000)), at); sndGain.gain.setValueAtTime(0.05, at);
        } else if (sndGain) sndGain.gain.setValueAtTime(0, at);
      }
    } catch (e) {}
  }
  function flash(k) { const b = keyEls.get(k); if (!b) return; b.classList.add('down'); setTimeout(() => b.classList.remove('down'), 130); }
  function press(k) { if (st) { stKey(k); return; } send({ cmd: 'down', key: k }); }
  function release(k) { if (st) return; send({ cmd: 'up', key: k }); send({ cmd: 'savesoon' }); }
  function tapKeys(seq) { if (st) { stKey(seq[seq.length - 1]); return; } seq.forEach(flash); send({ cmd: 'keys', keys: seq }); send({ cmd: 'savesoon' }); }

  function bindPointer() {
    const root = $('#keys');
    let held = null;
    root.addEventListener('pointerdown', (e) => {
      const lg = e.target.closest('.sh [data-k]');
      if (lg) {
        e.preventDefault(); click();
        const sh = lg.dataset.shift === 'l' ? L.LSHIFT : L.RSHIFT, k = lg.dataset.k;
        // the plot functions over F1 to F6: the shift held with the key (HP's Quick Start Guide, step 48)
        tapKeys(MENU.has(k) ? [[sh, k]] : [sh, k]); return;
      }
      const b = e.target.closest('.key'); if (!b) return;
      e.preventDefault(); click();
      held = b.dataset.k; b.classList.add('down');
      try { b.setPointerCapture(e.pointerId); } catch (x) {}
      press(held);
    });
    const up = () => { if (held === null) return; const b = keyEls.get(held); if (b) b.classList.remove('down'); const k = held; held = null; release(k); };
    root.addEventListener('pointerup', up); root.addEventListener('pointercancel', up); root.addEventListener('lostpointercapture', up);
  }
  // this computer's keyboard: keys held as long as they are held, so ON+key combinations and auto-repeat work
  const down = new Map();
  function onKeyDown(e) {
    if (e.target.closest && e.target.closest('input,textarea,select,.sheet.open')) return;
    if ((e.key === 'Enter' || e.key === ' ') && e.target.closest && e.target.closest('button,a,summary') && !e.target.closest('#keys')) return;
    if ((e.ctrlKey || e.metaKey) && e.key.toLowerCase() === 'c') { copyLevel(0); e.preventDefault(); return; }
    if ((e.ctrlKey || e.metaKey) && e.key.toLowerCase() === 'v') { paste(); e.preventDefault(); return; }
    if (e.ctrlKey || e.metaKey || e.altKey) return;
    if (e.key === 'Delete') { e.preventDefault(); click(); tapKeys(['LSHIFT', 'BKSP']); return; }   // DEL: the white legend over the back arrow
    let k = e.key === 'Tab' && e.shiftKey ? L.RSHIFT : L.PCKEYS[e.key];
    if (k === undefined && e.key.length === 1) {
      const c = e.key;
      // a letter presses the key with that letter; in ALPHA mode the 50g types it
      if (/^[a-z]$/i.test(c)) k = L.LETTERS[c.toUpperCase()];
      else if (PAIRKEYS[c]) { e.preventDefault(); click(); tapKeys(PAIRKEYS[c]); return; }
      else if (')]}»'.includes(c)) { if (!alphaOn()) { e.preventDefault(); click(); tapKeys(c === '\u00bb' ? ['RIGHT', 'RIGHT'] : ['RIGHT']); } return; }   // past the closing delimiter the 50g put in (\u00bb is on a line of its own: two steps)
      else if (alphaOn()) { e.preventDefault(); click(); send({ cmd: 'type', text: c }); return; }
    }
    if (k === undefined) return;
    e.preventDefault();
    if (down.has(e.code)) return;            // the computer's own auto-repeat: the 50g repeats held keys itself
    down.set(e.code, k); click(); keyEls.get(k) && keyEls.get(k).classList.add('down'); press(k);
  }
  function onKeyUp(e) {
    if (!down.has(e.code)) return;
    const k = down.get(e.code); down.delete(e.code);
    keyEls.get(k) && keyEls.get(k).classList.remove('down'); release(k);
  }
  // characters the 50g types with a shifted key, the same in and out of ALPHA mode; the opening ones type the pair
  // (layout50.js, checked against the firmware by tests/legends50.js)
  const PAIRKEYS = { '(': ['LSHIFT', '-'], '[': ['LSHIFT', '*'], '{': ['LSHIFT', '+'], '\u00ab': ['RSHIFT', '+'], '"': ['RSHIFT', '*'], '#': ['LSHIFT', '3'], '_': ['RSHIFT', '-'], '=': ['RSHIFT', '+/-'], ':': ['LSHIFT', '.'], ',': ['RSHIFT', 'SPC'] };

  // ---------------- the stack panel, copy and paste ----------------
  const COPYSVG = '<svg viewBox="0 0 24 24"><rect x="8" y="8" width="12" height="12" rx="2"/><path d="M16 8V5a1 1 0 0 0-1-1H5a1 1 0 0 0-1 1v10a1 1 0 0 0 1 1h3"/></svg>';
  let levels = [], view = [];
  function showStack(s) {
    levels = s.levels; const box = $('#levels');
    // Algebraic mode: the results, numbered as the 50g's ANS(1), ANS(2)..., each under what was typed (the 50g keeps
    // the line typed on its stack, above its result); RPN: the stack levels
    view = s.alg ? levels.map((l, i) => ({ l, i, typed: levels[i + 1] && levels[i + 1].entry ? levels[i + 1].typed || '' : null })).filter(v => !v.l.entry)
                 : levels.map((l, i) => ({ l, i, typed: null }));
    const name = (n) => s.alg ? 'ANS(' + n + ')' : 'level ' + n;
    $('#lcd').setAttribute('aria-label', view.length ? (s.alg ? 'Results: ' : 'Stack: ') + view.slice(0, 4).map((v, n) => (n + 1) + ': ' + v.l.text).join(', ') : 'The stack is empty');
    const more = s.depth > levels.length ? '+' : '';
    $('#depth').textContent = s.alg ? view.length + more + (view.length === 1 && !more ? ' result' : ' results') : (s.depth === 1 ? '1 level' : s.depth + ' levels');
    while (box.children.length > view.length) box.lastElementChild.remove();
    while (box.children.length < view.length) {
      const n = box.children.length;
      const d = document.createElement('div'); d.className = 'lv' + (n === 0 ? ' one' : '');
      const b = document.createElement('b');
      const sp = document.createElement('span');
      const c = document.createElement('button'); c.className = 'cp'; c.innerHTML = COPYSVG;
      c.onclick = () => copyLevel(view[n] ? view[n].i : n, n);
      d.append(b, sp, c); box.appendChild(d);
    }
    view.forEach((v, n) => {
      const row = box.children[n], [b, sp, c] = row.children, l = v.l;
      b.textContent = (n + 1) + ':';
      c.title = 'Copy ' + name(n + 1) + (n === 0 ? ' (Ctrl+C)' : '') + ', full precision, ready for Excel'; c.setAttribute('aria-label', 'Copy ' + name(n + 1));
      const key = l.kind + '\u0000' + l.text + '\u0000' + v.typed;
      if (sp.dataset.v === key) return;
      sp.dataset.v = key; sp.textContent = '';
      if (v.typed !== null) { const t = document.createElement('i'); t.className = 'typed'; t.textContent = v.typed ? ':' + v.typed : ':\u2026'; t.title = v.typed ? 'Typed: ' + v.typed : 'Typed on the calculator (shown on its screen)'; sp.appendChild(t); }
      sp.appendChild(document.createTextNode(l.text)); sp.title = l.kind + ': ' + l.text;
      if (!/^(Integer|Real number|Complex number|Binary integer)$/.test(l.kind)) { const k = document.createElement('small'); k.textContent = l.kind; sp.appendChild(k); }
    });
  }
  // what the panel shows in full is copied at once; a program, an algebraic or a list of commands, the 50g itself
  // writes out (its decompiler, ->STR) for level 1
  // (the 50g's exact integers too)
  const WRITTEN = /^(Integer|Real number|Complex number|Binary integer|String|Matrix|Vector|Tagged real number|Tagged complex number|Tagged integer|Unit|Name|Character)$/;
  function copyLevel(i, n = i) {
    const l = levels[i];
    if (!l) { toast('The stack is empty'); return; }
    if (!WRITTEN.test(l.kind) && !(l.kind === 'List' && !/\u2026/.test(l.text))) {
      if (i === 0) { send({ cmd: 'copy1' }); return; }
      toast('Copy writes out a ' + l.kind.toLowerCase() + ' from level 1: bring it down first (ROLL or the interactive stack)'); return;
    }
    // a matrix or vector as rows of cells (tabs and new lines), which Excel and Word take as a table
    const text = l.cells ? l.cells.map(r => r.join('\t')).join('\r\n') : l.text;
    copyPlain(text, i === n ? 'level ' + (i + 1) : 'ANS(' + (n + 1) + ')');
  }
  // today's date on this computer, as a file name gives it (toISOString would give the date in London)
  const localDate = () => { const d = new Date(); return d.getFullYear() + '-' + String(d.getMonth() + 1).padStart(2, '0') + '-' + String(d.getDate()).padStart(2, '0'); };
  async function copyPlain(t, what) {
    try { await clip().writeText(t); toast('Copied ' + what + ': ' + (t.length > 40 ? t.slice(0, 40) + '...' : t)); }
    catch (e) {
      const ta = document.createElement('textarea'); ta.value = t; ta.style.position = 'fixed'; ta.style.opacity = '0';
      document.body.appendChild(ta); ta.select(); let ok = false; try { ok = document.execCommand('copy'); } catch (x) {}
      ta.remove(); toast(ok ? 'Copied ' + what : 'The browser did not allow copying.');
    }
  }
  // a number as this computer writes it (1.234,5 or 1,234.5), or as the 50g does, to the 50g's form: 1234.5, -2E-3
  function normNumber(s) {
    s = s.trim().replace(/[\u00a0\u202f' ]/g, '').replace(/[$\u20ac\u00a3\u00a5]|USD|EUR|GBP/g, '').replace(/\u2212/g, '-');
    if (/^\(.*\)$/.test(s)) s = '-' + s.slice(1, -1);          // (12.5): a negative amount, as accounts write it
    const { dot } = numberFormat(), other = dot === ',' ? '.' : ',';
    if (settings.localized && s.includes(dot)) s = s.split(other).join('').replace(dot, '.');
    else if (settings.localized && dot === '.' && /,\d{3}(\D|$)/.test(s)) s = s.split(',').join('');
    if (!settings.localized && s.includes(',') && !s.includes('.')) s = s.replace(',', '.');
    s = s.replace(/[eE]/, 'E');
    return /^[-+]?(\d+\.?\d*|\.\d+)(E[-+]?\d+)?$/.test(s) ? s.replace(/^\+/, '') : null;
  }
  async function paste() {
    let t;
    try { t = await clip().readText(); } catch (e) { toast('The browser did not allow reading the clipboard.'); return; }
    t = t.replace(/\r\n?/g, '\n').replace(/\n+$/, '');
    if (!t) { toast('The clipboard is empty'); return; }
    const rows = t.split('\n').map(r => r.split('\t'));
    const cells = rows.map(r => r.map(normNumber));
    if (cells.every(r => r.every(v => v !== null))) {
      if (rows.length === 1 && rows[0].length === 1) send({ cmd: 'paste', kind: 'number', value: cells[0][0] });
      else send({ cmd: 'paste', kind: 'matrix', value: cells });
      toast(rows.length * rows[0].length === 1 ? 'Pasted ' + cells[0][0] : 'Pasted a ' + rows.length + ' \u00d7 ' + rows[0].length + ' matrix');
      return;
    }
    // text: an object written as the 50g writes it ({ }, [ ], « », 'X', "text") goes in as that object; other text as a string
    send({ cmd: 'paste', kind: /^\s*(\{|\[|\u00ab|<<|'|"|#|\()/.test(t) ? 'object' : 'text', value: t });
  }

  // ---------------- files ----------------
  const loadQueue = [];
  function loadFiles(list) {
    for (const f of list) loadQueue.push(f);
    if (!$('#xferbar').hidden || loadQueue.length !== list.length) return;
    loadNext();
  }
  async function loadNext() {
    const f = loadQueue.shift(); if (!f) return;
    if (f.size > 4 * 1024 * 1024) { toast(f.name + ' is too large for the SD card here'); loadNext(); return; }
    send({ cmd: 'load', name: f.name, bytes: new Uint8Array(await f.arrayBuffer()), intoMemory: !!settings.intoMemory });
  }
  // the SD card's files, in the Files sheet
  function showCard(m) {
    const box = $('#cardList'); if (!box) return;
    box.textContent = '';
    if (!m.files.length) { box.innerHTML = '<p class="fine">The card is empty.</p>'; }
    for (const f of m.files) {
      const r = document.createElement('div'); r.className = 'row';
      const n = document.createElement('span'); n.textContent = f.name + ' (' + (f.size < 1024 ? f.size + ' bytes' : Math.round(f.size / 1024) + ' KB') + ')';
      const b = document.createElement('span');
      const g = document.createElement('button'); g.className = 'btn'; g.textContent = 'Save'; g.title = 'Save this file to this computer'; g.onclick = () => send({ cmd: 'cardget', name: f.name });
      const d = document.createElement('button'); d.className = 'btn'; d.textContent = 'Delete'; d.onclick = () => send({ cmd: 'carddel', name: f.name });
      b.append(g, ' ', d); r.append(n, b); box.appendChild(r);
    }
    $('#cardFree').textContent = Math.round(m.free / 1024) + ' KB free';
  }
  async function restore(f) {
    try {
      const j = JSON.parse(await f.text());
      if (j.format !== 'CryptSecure HP 50g backup' || !j.files) throw 0;
      send({ cmd: 'restore', files: j.files }); closeSheets();
    } catch (x) { $('#fileErr').textContent = f.name + ' is not an HP 50g backup from this calculator.'; toast(f.name + ' is not an HP 50g backup'); }
  }

  // ---------------- pin on top: Document Picture-in-Picture (Chrome and Edge) ----------------
  function pipHost() {
    try { if (window.top !== window && window.top.documentPictureInPicture && window.top.location.href) return window.top; } catch (e) {}
    return 'documentPictureInPicture' in window ? window : null;
  }
  async function togglePin() {
    if (pipWin) { pipWin.close(); return; }
    const host = pipHost();
    if (!host) { toast('This browser cannot float a window on top.'); return; }
    const stage = $('#stage'), r = $('#fit').getBoundingClientRect();
    try { pipWin = await host.documentPictureInPicture.requestWindow({ width: Math.round(Math.max(280, Math.min(r.width, 440))), height: Math.round(Math.max(520, Math.min(r.height, 900))) }); }
    catch (e) { pipWin = null; toast('Could not open a floating window here.'); return; }
    for (const el of document.querySelectorAll('style,link[rel=stylesheet]')) pipWin.document.head.appendChild(el.cloneNode(true));
    pipWin.document.documentElement.dataset.theme = document.documentElement.dataset.theme || '';
    pipWin.document.title = document.title;
    pipWin.document.body.className = 'pip';
    pipWin.document.body.appendChild(stage);
    $('#pinned').hidden = false; $('#bPin').setAttribute('aria-pressed', 'true');
    pipWin.document.addEventListener('keydown', onKeyDown); pipWin.document.addEventListener('keyup', onKeyUp);
    pipWin.addEventListener('resize', fit);
    pipWin.addEventListener('pagehide', () => {
      $('#pinned').hidden = true; $('#pinned').after(stage);
      $('#bPin').setAttribute('aria-pressed', 'false'); pipWin = null; setTimeout(fit, 0);
    });
    setTimeout(fit, 30);
  }

  // ---------------- one live calculator across windows and tabs ----------------
  const bc = ('BroadcastChannel' in window) ? new BroadcastChannel('cryptsecure-hp50g') : null;
  const myId = Math.random().toString(36).slice(2);
  let away = false;
  async function claim() { if (!bc) return; bc.postMessage({ t: 'takeover', id: myId }); await new Promise(r => setTimeout(r, 400)); }
  if (bc) bc.onmessage = (e) => {
    const m = e.data;
    if (m && m.t === 'takeover' && m.id !== myId && worker && !away) {
      away = true; send({ cmd: 'save' });
      setTimeout(() => { if (worker) { worker.terminate(); worker = null; ready = false; } }, 300);
      if (pipWin) pipWin.close();
      closeSheets(); $('#away').classList.add('open');
    }
  };

  // ---------------- the printer strip ----------------
  const PAPER_MAX = 2000;     // lines kept on the strip: a roll of paper, not endless
  function printLine(m) {
    $('#prHint').hidden = true;
    const paper = $('#paper');
    let el;
    if (m.gfx) {
      el = document.createElement('canvas'); el.width = 166; el.height = 8;
      const g = el.getContext('2d'), im = g.createImageData(166, 8);
      m.gfx.forEach((b, x) => { for (let y = 0; y < 8; y++) if (b & (1 << y)) im.data[(y * 166 + x) * 4 + 3] = 255; });
      g.putImageData(im, 0, 0); el.dataset.gfx = JSON.stringify(m.gfx);
      el.dataset.text = '';
      if (m.text) { const t = document.createElement('div'); t.className = 'pl'; t.textContent = m.text; paper.appendChild(t); }
    } else { el = document.createElement('div'); el.className = 'pl'; el.textContent = m.text || '\u00a0'; el.dataset.text = m.text; }
    paper.appendChild(el);
    while (paper.childElementCount > PAPER_MAX) paper.firstElementChild.remove();
    paper.scrollTop = paper.scrollHeight;
  }
  const paperLines = () => [...$('#paper').children];
  const paperText = () => paperLines().map(c => (c.dataset.text !== undefined ? c.dataset.text : c.textContent).replace(/\s+$/, '')).join('\n').replace(/\n+$/, '');
  // the strip as a picture at the printer's resolution times k: 166 dots wide, 8 dots a line of text or graphics
  function paperPicture(k) {
    const lines = paperLines(); if (!lines.length) return null;
    k = k || 2;
    const out = document.createElement('canvas'); out.width = (166 + 8) * k; out.height = (lines.length * 9 + 8) * k;
    const g = out.getContext('2d'); g.imageSmoothingEnabled = false;
    g.fillStyle = '#fff'; g.fillRect(0, 0, out.width, out.height); g.fillStyle = '#000';
    g.font = (7.4 * k) + 'px ui-monospace,Consolas,Menlo,monospace'; g.textBaseline = 'top';
    let y = 4 * k;
    for (const c of lines) {
      if (c.tagName === 'CANVAS') g.drawImage(c, 4 * k, y, 166 * k, 8 * k);
      else for (let i = 0; i < (c.dataset.text || c.textContent).length; i++) g.fillText((c.dataset.text || c.textContent)[i], (4 + i * 166 / 24) * k, y);
      y += 9 * k;
    }
    return out;
  }
  // the printout goes to this computer's printer at thermal-paper width, graphics included: any printer, or a PDF
  function printPaper() {
    const pic = paperPicture(4); if (!pic) { toast('Nothing printed yet'); return; }
    const f = document.createElement('iframe'); f.setAttribute('aria-hidden', 'true'); f.title = 'Printout';
    f.style.cssText = 'position:fixed;right:0;bottom:0;width:0;height:0;border:0;visibility:hidden';
    document.body.appendChild(f);
    const d = f.contentDocument;
    d.open(); d.write('<!DOCTYPE html><html><head><title>HP 50g printout</title><style>@page{margin:12mm}body{margin:0}img{width:58mm;image-rendering:pixelated;display:block}</style></head><body></body></html>'); d.close();
    const im = d.createElement('img'); im.alt = paperText();
    im.onload = () => { setTimeout(() => { try { f.contentWindow.focus(); f.contentWindow.print(); } finally { setTimeout(() => f.remove(), 60000); } }, 50); };
    im.src = pic.toDataURL('image/png'); d.body.appendChild(im);
  }

  // ---------------- self-test (Settings > Self-test) ----------------
  let st = null;
  const PATTERNS = [
    ['every dot and indicator on', () => 1, 63],
    ['checkerboard', (x, y) => (x + y) & 1, 21],
    ['the other checkerboard', (x, y) => 1 - ((x + y) & 1), 42],
    ['every dot and indicator off', () => 0, 0]
  ];
  const ORDER = [].concat(...L.ROWS.slice(0, 3).map(r => r.map(k => k[0])), L.ARROWS.map(a => a[0]), ...L.ROWS.slice(3).map(r => r.map(k => k[0])));
  const keyName = (k) => (keyEls.get(k) && keyEls.get(k).getAttribute('aria-label')) || ('key ' + k);
  function stShow(msg, skip) { $('#stmsg').textContent = msg; $('#stSkip').hidden = !skip; if ($('#stbar').hidden) { $('#stbar').hidden = false; fit(); } }
  function stPattern(i) {
    const [name, f, annOn] = PATTERNS[i];
    const pic = new Uint8Array(131 * 80);
    for (let y = 0; y < 80; y++) for (let x = 0; x < 131; x++) pic[y * 131 + x] = f(x, y) * 15;
    const keep = lcd, keepOn = displayOn; lcd = pic; displayOn = true; paint(); lcd = keep; displayOn = keepOn;
    $$('#ann span').forEach(s => s.classList.toggle('on', !!annOn));
    stShow('Display test ' + (i + 1) + ' of ' + PATTERNS.length + ': ' + name + '. Press any key.', true);
  }
  function stTarget() {
    $$('#keys button.target').forEach(b => b.classList.remove('target'));
    const k = ORDER[st.i]; const b = keyEls.get(k); if (b) b.classList.add('target');
    stShow('Keyboard test: press ' + keyName(k) + ' (key ' + (st.i + 1) + ' of ' + ORDER.length + ').', true);
  }
  function selfTest() { closeSheets(); st = { phase: 'disp', i: 0, ann: ann }; stPattern(0); }
  function stKey(k) {
    if (!st) return;
    if (st.phase === 'disp') { if (++st.i < PATTERNS.length) stPattern(st.i); else { st.dispOk = true; stKeyboard(); } }
    else if (st.phase === 'kbd') {
      if (k === ORDER[st.i]) { if (++st.i >= ORDER.length) { st.keysOk = true; stMaths(); } else stTarget(); }
      else { tone(1865, 125, 0.05); stShow('That was ' + keyName(k) + '. Press ' + keyName(ORDER[st.i]) + ' (key ' + (st.i + 1) + ' of ' + ORDER.length + ').', true); }
    } else if (st.phase === 'done') stEnd();
  }
  function stKeyboard() {
    const keep = lcd; lcd = new Uint8Array(131 * 80); paint(); lcd = keep;
    $$('#ann span').forEach(s => s.classList.remove('on'));
    st.phase = 'kbd'; st.i = 0; stTarget();
  }
  function stSkip() { if (!st) return; if (st.phase === 'disp') stKeyboard(); else if (st.phase === 'kbd') stMaths(); }
  function stMaths() {
    $$('#keys button.target').forEach(b => b.classList.remove('target'));
    st.phase = 'maths'; stShow('Checking the maths against known answers, on a separate calculator (your memory is not touched)...', false);
    send({ cmd: 'selftest' });
  }
  function stResult(results) {
    if (!st) return;
    const bad = results.filter(r => !r.ok);
    st.phase = 'done';
    const disp = st.dispOk ? 'all 4 display patterns shown' : 'display test skipped';
    const keys = st.keysOk ? 'all ' + ORDER.length + ' keys right' : 'keyboard test skipped';
    stShow(bad.length
      ? 'Self-test FAILED: ' + bad.length + ' of ' + results.length + ' known answers wrong (' + bad.map(r => r.name + ' gave ' + r.got).join('; ') + '); ' + disp + ', ' + keys + '.'
      : (st.dispOk && st.keysOk ? 'Self-test passed: ' : 'Self-test finished, not complete: ') + disp + ', ' + keys + ', ' + results.length + ' of ' + results.length + ' known answers right. Press any key.', false);
    $('#stStop').textContent = 'Done';
  }
  function stEnd() {
    if (!st) return;
    $$('#keys button.target').forEach(b => b.classList.remove('target'));
    setAnn(st.ann); st = null; paint();
    $('#stbar').hidden = true; $('#stStop').textContent = 'Stop'; fit();
  }

  // ---------------- sheets, settings, layout ----------------
  let toastT = 0;
  function toast(t, ms) { const el = $('#toast'); el.textContent = t; el.classList.add('show'); clearTimeout(toastT); toastT = setTimeout(() => el.classList.remove('show'), ms || 2600); }
  function openSheet(id) { document.querySelectorAll('.sheet').forEach(s => s.classList.toggle('open', '#' + s.id === id)); }
  function closeSheets() { document.querySelectorAll('.sheet.open').forEach(s => s.classList.remove('open')); }
  function applyTheme() { if (settings.theme) document.documentElement.dataset.theme = settings.theme; else delete document.documentElement.dataset.theme; }
  function seg(id, key, after) {
    const el = $(id);
    const mark = () => el.querySelectorAll('button').forEach(b => b.setAttribute('aria-pressed', String(String(settings[key]) === b.dataset.v)));
    el.addEventListener('click', (e) => { const b = e.target.closest('button'); if (!b) return; settings[key] = key === 'theme' ? b.dataset.v : +b.dataset.v; saveSettings(); mark(); if (after) after(); });
    mark(); el.mark = mark;
  }
  function sw(id, key, after) {
    const el = $(id); el.setAttribute('aria-checked', String(!!settings[key]));
    el.addEventListener('click', () => { settings[key] = !settings[key]; el.setAttribute('aria-checked', String(settings[key])); saveSettings(); if (after) after(); });
  }
  function fit() {
    const stg = $('#stage'), f = $('#fit');
    const panels = !!settings.stack || !!settings.printer;
    f.classList.toggle('with-stack', !!settings.stack); f.classList.toggle('with-printer', !!settings.printer);
    f.style.transform = 'none'; f.classList.remove('stacked'); stg.classList.remove('scroll');
    let w = f.offsetWidth, h = f.offsetHeight;
    // the smallest phones (under 360 px wide) keep a 4 px margin, not 12, so the calculator stays above 0.6 of its size
    const m = stg.clientWidth < 360 ? 4 : 12;
    let s = Math.max(0.2, Math.min((stg.clientWidth - m) / w, (stg.clientHeight - m) / h));
    // a narrow, tall window (a phone) with a panel open: the panels go below the calculator, which keeps its full
    // width, and the page scrolls down to them
    if (panels && s < 0.75 * Math.min((stg.clientWidth - m) / 420, (stg.clientHeight - m) / 872)) {
      f.classList.add('stacked'); stg.classList.add('scroll');
      w = f.offsetWidth; h = f.offsetHeight;
      s = Math.max(0.2, Math.min((stg.clientWidth - m) / w, (stg.clientHeight - m) / 872));
      f.style.transform = 'translate(-50%,0) scale(' + s + ')'; f.style.transformOrigin = '50% 0';
      $('#fitspace').style.height = Math.ceil(h * s + m) + 'px';
      return;
    }
    $('#fitspace').style.height = '0';
    f.style.transform = 'translate(-50%,-50%) scale(' + s + ')'; f.style.transformOrigin = '50% 50%';
  }
  function buildHelp() {
    const k = (t) => '<kbd>' + t + '</kbd>';
    const rows = [['Digits, ' + k('.') + ' ' + k('+') + ' ' + k('-') + ' ' + k('*') + ' ' + k('/') + ', ' + k('Space'), 'The same keys'],
      [k('Enter') + ' ' + k('Backspace') + ' ' + k('Delete'), 'ENTER, the back arrow (DROP when nothing is being typed), DEL'],
      [k('Esc'), 'ON (CANCEL)'], [k('&larr;') + ' ' + k('&uarr;') + ' ' + k('&darr;') + ' ' + k('&rarr;'), 'The arrow keys'],
      [k('Tab') + ', ' + k('Shift') + '+' + k('Tab'), 'Left shift (white), right shift (orange)'],
      [k('F1') + ' to ' + k('F6'), 'The six menu keys (top row)'],
      [k('A') + ' to ' + k('Z'), 'The key with that yellow letter: SIN is S, COS is T... In ALPHA mode they type the letter'],
      [k("'"), "The ' key (quote, for names and algebraics)"],
      ['( ) [ ] { } " # _ = : , &laquo; &raquo;', 'Typed into the command line, as the 50g types them'],
      [k('Ctrl') + '+' + k('C'), 'Copy level 1 at full precision (a matrix as rows and columns, for Excel)'],
      [k('Ctrl') + '+' + k('V'), 'Paste onto the stack: a number from Excel or anywhere, a block of cells as a matrix, an object written as the 50g writes it, or text as a string'],
      ['Hold ' + k('Esc') + ' and press another key', 'ON with that key, as on the 50g: ON+F3 resets it, keeping your data; ON with F1 and F6 clears all memory; ON+F4 opens HP\u2019s system menu and hardware tests (HP 50g Quick Start Guide and User\u2019s Manual)'],
      ['Click a white or orange label', 'That shift and the key below; over F1 to F6, the shift held with the key, as HP says for Y=, WIN, GRAPH, 2D/3D, TBLSET and TABLE']];
    $('#helpTable').innerHTML = rows.map(r => '<tr><td>' + r[0] + '</td><td>' + r[1] + '</td></tr>').join('');
  }

  function init() {
    buildKeys(); buildHelp(); bindPointer(); applyTheme();
    document.addEventListener('keydown', onKeyDown); document.addEventListener('keyup', onKeyUp);
    window.addEventListener('blur', () => { for (const [code] of down) onKeyUp({ code }); });
    $('#bStack').setAttribute('aria-pressed', String(!!settings.stack));
    $('#bPrinter').setAttribute('aria-pressed', String(!!settings.printer));
    $('#bStack').onclick = () => { settings.stack = !settings.stack; saveSettings(); $('#bStack').setAttribute('aria-pressed', String(settings.stack)); growWindow(settings.stack, 300); fit(); if (settings.stack) send({ cmd: 'stack' }); };
    $('#bPrinter').onclick = () => { settings.printer = !settings.printer; saveSettings(); $('#bPrinter').setAttribute('aria-pressed', String(settings.printer)); growWindow(settings.printer, 270); fit(); };
    $('#bPin').onclick = togglePin; $('#bUnpin').onclick = () => { if (pipWin) pipWin.close(); };
    if (pipHost()) $('#bPin').hidden = false;
    $('#bUseHere').onclick = async () => { $('#away').classList.remove('open'); showStack({ depth: 0, levels: [] }); await claim(); away = false; startEngine(); };   // the other window's memory comes back with the calculator: nothing stale shown or copied meanwhile
    $('#bMenu').onclick = () => openSheet('#menu'); $('#bFiles').onclick = () => { $('#fileErr').textContent = ''; openSheet('#files'); }; $('#bHelp').onclick = () => openSheet('#help');
    document.querySelectorAll('[data-close]').forEach(b => b.onclick = closeSheets);
    document.querySelectorAll('.sheet').forEach(s => s.addEventListener('click', (e) => { if (e.target === s) closeSheets(); }));
    document.addEventListener('keydown', (e) => { if (e.key === 'Escape' && document.querySelector('.sheet.open')) { closeSheets(); e.stopPropagation(); } }, true);
    seg('#speed', 'speed', () => send({ cmd: 'speed', speed: settings.speed })); seg('#theme', 'theme', applyTheme);
    sw('#swClick', 'click'); sw('#swBeep', 'beep'); sw('#swInto', 'intoMemory'); sw('#swLocal', 'localized', () => { const f = numberFormat(); send({ cmd: 'format', dot: f.dot, sep: f.sep }); });
    $('#bReset').onclick = () => { $('#confirmReset').hidden = false; };
    $('#bResetNo').onclick = () => { $('#confirmReset').hidden = true; };
    $('#bResetYes').onclick = () => { $('#confirmReset').hidden = true; send({ cmd: 'reset' }); closeSheets(); toast('Memory cleared'); };
    $('#bSelfTest').onclick = selfTest; $('#stSkip').onclick = stSkip; $('#stStop').onclick = stEnd;
    $('#bPaste').onclick = paste;
    $('#bSaveObj').onclick = $('#bSaveObj2').onclick = () => send({ cmd: 'saveobj' });
    $('#bLoad').onclick = () => $('#ofile').click();
    $('#ofile').onchange = (e) => { const fl = [...e.target.files]; e.target.value = ''; closeSheets(); loadFiles(fl); };
    $('#xferCancel').onclick = () => { loadQueue.length = 0; send({ cmd: 'cancel' }); };
    $('#bBackup').onclick = () => send({ cmd: 'backup' });
    $('#bRestore').onclick = () => $('#bfile').click();
    $('#bfile').onchange = (e) => { const f = e.target.files[0]; e.target.value = ''; if (f) restore(f); };
    $('#bPrClear').onclick = () => { $('#paper').textContent = ''; };
    $('#bPrSave').onclick = () => { if (!paperText()) { toast('Nothing printed yet'); return; } download('HP 50g printout.txt', paperText().replace(/\n/g, '\r\n') + '\r\n', 'text/plain;charset=utf-8'); };
    $('#bPrPng').onclick = () => { const c = paperPicture(); if (!c) { toast('Nothing printed yet'); return; } c.toBlob(b => download('HP 50g printout.png', b, 'image/png')); };
    $('#bPrCopy').onclick = () => { const t = paperText(); if (!t) { toast('Nothing printed yet'); return; } copyPlain(t, 'the printout'); };
    $('#bPrCopyPic').onclick = () => {
      const c = paperPicture(); if (!c) { toast('Nothing printed yet'); return; }
      c.toBlob(async (b) => {
        try { await clip().write([new (clipWin().ClipboardItem)({ 'image/png': b })]); toast('Printout copied as a picture'); }
        catch (e) { toast('The browser did not allow copying a picture; use Save as picture.'); }
      });
    };
    $('#bPrPrint').onclick = printPaper;
    // drop calculator files or a .h50 backup on the calculator
    let dragN = 0;
    window.addEventListener('dragenter', (e) => { if (e.dataTransfer && [...e.dataTransfer.types].includes('Files')) { dragN++; $('#drop').classList.add('open'); e.preventDefault(); } });
    window.addEventListener('dragover', (e) => e.preventDefault());
    window.addEventListener('dragleave', () => { if (--dragN <= 0) { dragN = 0; $('#drop').classList.remove('open'); } });
    window.addEventListener('drop', (e) => {
      e.preventDefault(); dragN = 0; $('#drop').classList.remove('open');
      const fl = [...e.dataTransfer.files], bk = fl.find(f => /\.h50$/i.test(f.name));
      if (bk) restore(bk); else loadFiles(fl);
    });
    window.addEventListener('pagehide', () => send({ cmd: 'save' }));
    document.addEventListener('visibilitychange', () => { if (document.hidden) send({ cmd: 'save' }); });
    window.addEventListener('resize', fit); drawArrows($('#keys')); fitLegends(); if (document.fonts) document.fonts.ready.then(fitLegends); fit(); paint();
    window.__HP50 = { send, keys: () => [...keyEls.keys()], lcd: () => lcd, ann: () => ann, levels: () => levels, view: () => view.map(v => ({ text: v.l.text, kind: v.l.kind, typed: v.typed })), busy: () => typing || !$('#xferbar').hidden };
    claim().then(startEngine);     // another open copy saves its memory and steps aside first
  }
  // in the extension's own window, widen or narrow the window as a side panel opens or closes
  function growWindow(on, px) {
    try {
      if (window.chrome && chrome.windows && chrome.windows.getCurrent && !pipWin) chrome.windows.getCurrent(w => {
        if (!w || w.type !== 'popup' || w.state !== 'normal') return;
        chrome.windows.update(w.id, { width: Math.max(320, w.width + (on ? px : -px)) });
      });
    } catch (e) {}
  }
  if (document.readyState === 'loading') document.addEventListener('DOMContentLoaded', init); else init();
})();
