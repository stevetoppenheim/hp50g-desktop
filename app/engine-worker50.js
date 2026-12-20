/* HP 50g Desktop Calculator: the worker. Runs the 50g engine (an ARM920T interpreter with x49gp's S3C2410 peripherals)
   with HP's firmware 2.15 in time slices, and passes the display, the beeper, the HP 82240B printer, the stack and the
   SD card to the page. The engine and firmware arrive gzip-compressed and base64-encoded (or as files, in the
   extension). Made from the 48GX's engine-worker48.js. */
'use strict';
let host = null, wasmBytes = null, wasmModule = null, flashBytes = null, pending = [];
let timer = 0, last = 0, speed = 1;
let lastLcd = null, lastAnn = '', lastOn = -1, stackDirty = true, idleFrames = 0, saveDue = 0;
let reader = null, card = null, cardDirtyAt = 0;
const printer = { line: [], gfx: [], esc: 0, gfxLeft: 0 };

async function unpack(b64) {
  const bin = Uint8Array.from(atob(b64), c => c.charCodeAt(0));
  const out = await new Response(new Blob([bin]).stream().pipeThrough(new DecompressionStream('gzip'))).arrayBuffer();
  return new Uint8Array(out);
}
const b64 = (bytes) => { let s = ''; for (let i = 0; i < bytes.length; i += 0x8000) s += String.fromCharCode.apply(null, bytes.subarray(i, i + 0x8000)); return btoa(s); };
const unb64 = (s) => Uint8Array.from(atob(s), c => c.charCodeAt(0));

// ---------------- the printer: the HP 82240B's byte stream, a line at a time ----------------
// text in the calculator's character set; ESC n and n bytes is a line of graphics (each byte a column of 8 dots, top
// bit 0); ESC 248 to 255 set print modes; 4 or 10 ends a line. The engine decodes the 50g's infrared into these bytes.
function printerByte(b) {
  const p = printer;
  if (p.esc === 1) { p.esc = 0; if (b > 0 && b <= 166) p.gfxLeft = b; return; }
  if (p.gfxLeft > 0) { p.gfx.push(b); p.gfxLeft--; return; }
  if (b === 27) { p.esc = 1; return; }
  if (b === 4 || b === 10) { flushLine(); return; }
  if (b >= 32) p.line.push(b);
}
function flushLine() {
  const p = printer;
  postMessage({ type: 'print', text: p.line.map(HP50Objects.fromChar).join(''), gfx: p.gfx.length ? p.gfx : null });
  p.line = []; p.gfx = [];
}

// ---------------- the frame loop ----------------
// Each frame advances the calculator's clock by the time that passed (times the speed setting). The calculator sleeps
// while it waits for a key, so a frame of waiting costs almost nothing. Max: as much as about 12 ms of work allows.
function frame() {
  const now = performance.now();
  let dt = now - last; last = now;
  if (dt > 1000) dt = 1000;                   // a long pause (the tab was hidden): no catching up all at once
  const t0 = performance.now();
  // Max: at least the time that passed (so a key is held as long for the calculator as for the person, and waiting
  // keeps real time), then more while the calculator is busy, up to about 12 ms of work
  // While a key is down the calculator's time runs no faster than the person's, at every speed: a press lasts as long
  // for the 50g as for the person, and a key held for a tap does not reach the 50g's autorepeat (at Max a busy 50g
  // ran several times real time, so a 90 ms tap could repeat: a cursor key stepped twice).
  const held = downAt.size > 0;
  if (speed === 0) { host.run(dt * 1000); while (!held && performance.now() - t0 < 12 && !host.sleeping()) host.run(2000); }
  else host.run(dt * 1000 * (held ? 1 : speed));
  frames++;
  idleRun = host.sleeping() && !(host.ann()[5] > 7) ? idleRun + 1 : 0;   // frames the 50g has been waiting for a key
  publish();
  // Max while busy: the next frame at once (the browser still gets its turn between frames); otherwise about 60 a second
  timer = setTimeout(frame, speed === 0 && !host.sleeping() ? 0 : 16);
}
let soundBase = null;                         // the page's clock at the calculator's time 0, for the beeper
function publish() {
  const lcd = host.lcd(), on = host.on() ? 1 : 0;
  let same = !!lastLcd && on === lastOn;
  if (same) for (let i = 0; i < lcd.length; i++) if (lcd[i] !== lastLcd[i]) { same = false; break; }
  if (!same) { lastLcd = lcd; lastOn = on; postMessage({ type: 'lcd', lcd, on }); stackDirty = true; }
  const a = host.ann().join(''); if (a !== lastAnn) { lastAnn = a; postMessage({ type: 'ann', a: host.ann() }); }
  // the beeper: each change with its time on the calculator's clock; the page plays them in order
  const s = host.sound();
  if (s.length) postMessage({ type: 'sound', events: s, speed });
  const pb = host.printer(); for (const b of pb) printerByte(b);
  const asleep = host.sleeping();
  // the stack as it is at rest: not while the busy annunciator is lit (a program waiting in PICTURE, GRAPH or an input,
  // when the 50g keeps its own markers on the stack and shows the picture, not the stack); it updates on the way out
  if (asleep && !(host.ann()[5] > 7)) { if (++idleFrames === 3 && stackDirty) { stackDirty = false; sendStack(); } }
  else idleFrames = 0;
  if (saveDue && --saveDue === 0) saveState();
  if (cardDirtyAt && asleep && frames - cardDirtyAt > 30) { cardDirtyAt = 0; sendCard(); }
}
let fmt = HP50Objects.formatter('.', ',');
function sendStack() {
  try {
    const s = reader.stack(fmt, 24);
    if (s.depth < 0) { stackDirty = true; return; }
    postMessage({ type: 'stack', stack: s });
  } catch (e) {}
}
function saveState() { const s = host.save(); const out = {}; for (const k in s) out[k] = b64(s[k]); postMessage({ type: 'state', state: out }); }
function sendCard() { const c = host.card(); if (c) postMessage({ type: 'card', files: FAT50.list(c).map(f => ({ name: f.name, size: f.size })), free: FAT50.free(c) }); }

async function start(saved, sd) {
  if (host) clearTimeout(timer);
  if (!wasmModule) wasmModule = await WebAssembly.compile(wasmBytes);
  host = new HP50Engine.H50Host(wasmModule, {});
  card = sd || (saved && saved.sdcard) || FAT50.format(8);
  await host.start(flashBytes, saved, card);
  reader = HP50Objects.Reader((a, n) => host.peekBlock(a, n));
  // a new calculator: the firmware starts on blank memory, asks "Try To Recover Memory?" and then says "Memory Clear";
  // answered here (NO, then OK) so the page opens on HP's factory settings, as a new 50g does after its first reset
  if (!saved) {
    const run = (ms) => host.run(ms * 1000), key = (k) => { host.key(k, true); run(80); host.key(k, false); run(300); };
    run(10000); key('F6'); run(5000); key('ENTER'); run(1500);
  }
  lastLcd = null; lastOn = -1; lastAnn = ''; stackDirty = true; last = performance.now();
  sendCard();
  frame();
}

// ---------------- keys: one ordered queue ----------------
// Every key event, from the faceplate, the computer's keyboard, typing or paste, goes through this queue in order.
// A press is held at least HOLD ms, however quick the click or tap; the next press waits until GAP ms after the last
// release. A key held down for real (an arrow held to repeat, a shift held with a menu key) has no release waiting.
let HOLD = 90, GAP = 60, SAME_GAP = 120, TYPE_HOLD = 90, TYPE_GAP = 70, MIN_FRAMES = 2, CHORD = 100;
const keyEvents = [], downAt = new Map();
let keyWait = 0, nextDown = 0, frames = 0, downFrame = new Map(), upFrame = -1e9, busySince = 0, idleRun = 0;
const BUSY_MAX = 3000;
function keyEvent(down, k) { keyEvents.push({ down, k }); pumpKeys(); }
function queueKeys(list) {
  if (list.length) postMessage({ type: 'typing' });
  for (const k of list) {
    // a chord: keys held together (left shift with a menu key, for Y= and the other plot keys)
    if (Array.isArray(k)) { for (const x of k) keyEvents.push({ down: true, k: x, typed: true, chord: true }); for (const x of k.slice().reverse()) keyEvents.push({ down: false, k: x, typed: true, chord: true }); }
    else keyEvents.push({ down: true, k, typed: true }, { down: false, k, typed: true });
  }
  pumpKeys();
}
function pumpKeys() {
  if (keyWait || !host) return;
  while (keyEvents.length) {
    const a = keyEvents[0], now = performance.now();
    // the second key of a chord goes down while the first is held, CHORD ms after it (the 50g must see the shift held
    // when the menu key arrives, as when a person holds them)
    const chordWait = () => Math.max(...[...downAt.values()].map((t) => t + CHORD - now));
    let wait = a.down ? (a.chord && downAt.size ? chordWait() : nextDown - now) : (downAt.get(a.k) || 0) + (a.typed ? TYPE_HOLD : HOLD) - now;
    const ran = frames - (a.down ? upFrame : (downFrame.has(a.k) ? downFrame.get(a.k) : -1e9));
    if (wait <= 0 && ran < MIN_FRAMES) wait = 16;
    // typed keys (typing, paste) go down only when the 50g has taken the last one and waits for the next (asleep, the
    // busy indicator off, for two frames in a row), as a person
    // types at a real 50g: its firmware runs at a real 50g's speed (engine/arm.c, the cycle model) and a key pressed
    // while it is busy may be lost. A long job does not hold the keys back for more than BUSY_MAX ms.
    if (wait <= 0 && a.typed && a.down && !a.chord && idleRun < 2) {
      if (!busySince) busySince = now;
      if (now - busySince < BUSY_MAX) wait = 16;
    }
    if (wait > 0) { keyWait = setTimeout(() => { keyWait = 0; pumpKeys(); }, wait); return; }
    busySince = 0;
    keyEvents.shift();
    if (!keyEvents.length && a.typed && !ops) postMessage({ type: 'typed' });
    if (a.down) { downAt.set(a.k, now); downFrame.set(a.k, frames); host.key(a.k, true); idleRun = 0; }
    else {
      downAt.delete(a.k); downFrame.delete(a.k); upFrame = frames; host.key(a.k, false);
      const next = keyEvents[0], same = next && next.down && next.k === a.k;
      nextDown = now + (same ? SAME_GAP : a.typed ? TYPE_GAP : GAP);
    }
  }
}

// text to keys: digits, the point and spaces with their own keys, everything else in ALPHA mode with the shifts the
// 50g's ALPHA keyboard uses (keymap50.js, measured from the firmware). Delimiters come in pairs from one key, the
// cursor between them; the closing one steps the cursor past (the right arrow).
const DIRECT = { '0': '0', '1': '1', '2': '2', '3': '3', '4': '4', '5': '5', '6': '6', '7': '7', '8': '8', '9': '9', '.': '.', ' ': 'SPC' };
function textKeys(text) {
  const C = HP50Keymap.CHARS, out = [], missing = new Set(), open = [];
  let alpha = false;
  const lock = (on) => { if (on === alpha) return; out.push('ALPHA'); if (on) out.push('ALPHA'); alpha = on; };
  // a tag (:3:NAME) too: the :: key outside ALPHA types both colons, the cursor between (typed one by one in ALPHA mode,
  // the colons end ALPHA mode)
  // and a name or algebraic in quotes ('SUMN'): the ' key types both, the cursor between
  const PAIR = { '\u00ab': ['\u00bb', ['RSHIFT', '+']], '{': ['}', ['LSHIFT', '+']], '[': [']', ['LSHIFT', '*']], '(': [')', ['LSHIFT', '-']], ':': [':', ['LSHIFT', '.']], "'": ["'", ["'"]] };
  let inString = false;
  for (const ch of text.replace(/\r\n?/g, '\n').replace(/<</g, '\u00ab').replace(/>>/g, '\u00bb')) {
    if (ch === '"') { lock(false); if (inString) out.push('RIGHT'); else out.push('RSHIFT', '*'); inString = !inString; continue; }
    // the closing delimiter first: a tag's two colons are the same character
    // the « » key puts » on a line of its own, so two steps past it (tests/stress50.js); one for the others
    if (!inString && open.length && ch === open[open.length - 1]) { lock(false); out.push(...(ch === '\u00bb' ? ['RIGHT', 'RIGHT'] : ['RIGHT'])); open.pop(); continue; }
    if (!inString && PAIR[ch]) { lock(false); out.push(...PAIR[ch][1]); open.push(PAIR[ch][0]); continue; }
    if (DIRECT[ch] !== undefined) { out.push(DIRECT[ch]); continue; }
    const seq = C[ch];
    if (!seq) { missing.add(ch === '\t' ? 'Tab' : ch); continue; }
    lock(true); out.push(...seq);
  }
  lock(false);
  return { keys: out, missing: [...missing] };
}
function numberKeys(v) {
  const m = /^(-?)(\d*\.?\d*)(?:E([-+]?)(\d+))?$/.exec(v); if (!m) return [];
  const out = [];
  // the mantissa's sign before EEX: after EEX, +/- changes the exponent's sign (the same in RPN and Algebraic mode,
  // tests/features50.js)
  for (const c of m[2]) out.push(DIRECT[c]);
  if (m[1]) out.push('+/-');
  if (m[4] !== undefined) { out.push('EEX'); for (const c of m[4]) out.push(DIRECT[c]); if (m[3] === '-') out.push('+/-'); }
  return out;
}

// ---------------- the SD card: files to and from the calculator, and long pastes ----------------
// Files go onto the virtual SD card in port 3, as on a real 50g; "into memory" recalls a file from the card and stores
// it in the current directory under its name (:3:NAME RCL 'NAME' STO). A long paste goes in as a text file and comes
// back as a string, then is compiled when it is an object (STR→), much faster than typing it.
function cardWrite(name, bytes) {
  const c = host.card();
  FAT50.write(c, name, bytes);
  cardDirtyAt = frames || 1;
}
// a name the calculator takes as a variable (letters and digits, a letter first)
const varName = (n) => n.replace(/\.[^.]*$/, '').replace(/[^A-Za-z0-9]/g, '').replace(/^[0-9]+/, '').slice(0, 20) || 'FILE';
function loadFile(name, bytes, intoMemory) {
  try {
    cardWrite(name, bytes);
    const short = FAT50.list(host.card()).find(f => f.name === name);
    if (intoMemory && short) {
      // RPN: :3:SHORT RCL 'NAME' STO; Algebraic: RCL(:3:SHORT) STO▶ NAME
      const v = varName(name);
      // a file on the card is named by a string after the tag: :3:"NAME.EXT" (a dot is not allowed in a calculator name)
      if (reader.algebraic()) queueKeys(textKeys('RCL(:3:"' + short.short + '")').keys.concat(['STO'], textKeys(v).keys, ['ENTER']));
      else queueKeys(textKeys(':3:"' + short.short + '"').keys.concat(['ENTER'], textKeys("RCL '" + v + "' STO").keys, ['ENTER']));
      postMessage({ type: 'transfer', ok: true, text: name + ' copied to the SD card and stored as ' + varName(name) + ' in the current directory' });
    } else postMessage({ type: 'transfer', ok: true, text: name + ' copied to the SD card (port 3: FILES, then 3:SD)' });
  } catch (e) { postMessage({ type: 'transfer', ok: false, text: String(e.message || e) }); }
}
const PASTE_FILE = 'PASTE50.TXT';
function pasteByCard(text, compile) {
  cardWrite(PASTE_FILE, Uint8Array.from(hpText(text), c => c.charCodeAt(0) & 0xff));
  const short = FAT50.list(host.card()).find(f => f.name === PASTE_FILE).short;
  const tag = ':3:"' + short + '"';
  if (reader.algebraic()) queueKeys(textKeys('RCL(' + tag + ')').keys.concat(['ENTER']));
  else queueKeys(textKeys(tag).keys.concat(['ENTER'], textKeys(compile ? 'RCL STR\u2192' : 'RCL').keys, ['ENTER']));
}
// An object pasted in Algebraic mode. The 50g writes objects in the syntax of the mode it is in (« 1 2 + » in RPN,
// « 1+2 » in Algebraic, for the same program), and reads them so: in Algebraic mode its command line takes « 1 2 + »
// as Invalid Syntax and { 1 2 } as { 2 }, STR-> reads RPN syntax only and in Algebraic mode runs what it reads
// (« 1 2 + » gives 3), all measured on firmware 2.15 (tests/stack50.js). So the 50g decides, as a user would:
// first in RPN (MODE, +/- to change the operating mode, OK), the text through the SD card and STR->, which takes
// listings of any length; if it answers Invalid Syntax (the text left on the stack), the string is dropped, the mode
// put back, and the text typed on the Algebraic command line. Either way the object lands on the stack as ANS(1).
const TO_MODE = ['MODE', '+/-', 'F6'];
function pasteObjectAlg(v) {
  const text = v.replace(/\r\n?/g, '\n');
  cardWrite(PASTE_FILE, Uint8Array.from(hpText(text), c => c.charCodeAt(0) & 0xff));
  const tag = ':3:"' + FAT50.list(host.card()).find(f => f.name === PASTE_FILE).short + '"';
  queueKeys(TO_MODE.concat(textKeys(tag).keys, ['ENTER'], textKeys('RCL STR\u2192').keys, ['ENTER']));
  let tries = 0;
  const wait = () => {
    if (keyEvents.length || keyWait || !host.sleeping()) { if (++tries < 2400) setTimeout(wait, 50); else opEnd(); return; }
    const s = reader.stack(fmt, 1), l = s.depth > 0 ? s.levels[0] : null;
    const back = hpText(text).split('').map(c => HP50Objects.fromChar(c.charCodeAt(0))).join('');   // as the 50g holds it
    if (l && l.kind === 'String' && l.string === back) {
      const r = textKeys(v);
      queueKeys(['BKSP'].concat(TO_MODE, r.keys, ['ENTER']));
      if (r.missing.length) postMessage({ type: 'toast', text: 'Not on the 50g keyboard, left out: ' + r.missing.join(' ') });
    } else queueKeys(TO_MODE);
    opEnd();
  };
  setTimeout(wait, 100);
}
function hpText(t) {
  let out = '';
  for (const ch of t.replace(/\r\n?/g, '\n')) { const c = HP50Objects.toChar.get(ch); out += c !== undefined ? String.fromCharCode(c) : '?'; }
  return out;
}
// RPL listings as forums, websites and HP's PC tools print them, in ASCII: << >> -> and HP's backslash codes (\\<< \\>>
// \\-> \\<= \\>= \\=/ \\v/ \\pi), made the 50g's own characters, outside strings only (a string is kept as written)
const TRI = [['\\<<', '\u00ab'], ['\\>>', '\u00bb'], ['\\->', '\u2192'], ['\\<=', '\u2264'], ['\\>=', '\u2265'], ['\\=/', '\u2260'], ['\\v/', '\u221a'], ['\\pi', '\u03c0'],
             ['<<', '\u00ab'], ['>>', '\u00bb'], ['->', '\u2192']];
function fromAscii(v) {
  return v.split('"').map((part, i) => i % 2 ? part : TRI.reduce((t, [a, b]) => t.split(a).join(b), part)).join('"');
}
// until the 50g waits for a key with nothing queued (asleep, not busy, two frames running): what a paste, a copy or a
// load reads of the 50g (its mode, the stack) is then settled, and its keys go in after everything before them
// a paste, a copy or a load in progress: the page is told the calculator is busy from when it arrives until its last
// keys have gone in (a two-step paste empties the key queue between its steps)
let ops = 0;
function opStart() { if (!ops++) postMessage({ type: 'typing' }); }
function opEnd() { if (ops > 0 && !--ops && !keyEvents.length && !keyWait) postMessage({ type: 'typed' }); }
function settled(maxMs = 5000) {
  const t0 = performance.now();
  return new Promise((resolve) => {
    const check = () => (idleRun >= 2 && !keyEvents.length && !keyWait) || performance.now() - t0 > maxMs ? resolve() : setTimeout(check, 16);
    check();
  });
}
function pasteKeys(kind, v) {
  if (kind === 'object') v = fromAscii(v);
  if (kind === 'object' && reader.algebraic()) { pasteObjectAlg(v); return; }
  // long text, or text with a character the 50g has but no key types (\u00b0, \u2264, \u222b... found on the 50g in CHARS):
  // through the SD card, which carries the 50g's own characters
  const offKeys = (kind === 'object' || kind === 'text') && textKeys(v).missing.some((ch) => HP50Objects.toChar.has(ch));
  // a program inside a program: the 50g's editor sets out an inner \u00ab \u00bb on lines of its own, so the keys that step past
  // a closing \u00bb (two RIGHTs) do not hold there (tests/lib50.js); the 50g's own parser reads it from the card
  const nested = kind === 'object' && (v.match(/\u00ab|<</g) || []).length > 1;
  if ((kind === 'object' || kind === 'text') && (v.length > 30 || offKeys || nested)) { pasteByCard(v, kind === 'object'); return; }
  let keys = [], missing = [];
  if (kind === 'number') keys = numberKeys(v);
  else if (kind === 'matrix') {
    // [[1 2][3 4]] in RPN; in Algebraic mode the 50g separates elements and rows with commas: [[1,2],[3,4]]
    const rows = v.length === 1 ? null : v, sep = reader.algebraic() ? ['RSHIFT', 'SPC'] : ['SPC'];
    keys.push('LSHIFT', '*');                                  // [ ]
    (rows || [v[0]]).forEach((r, j) => {
      if (rows) { if (j && sep.length > 1) keys.push(...sep); keys.push('LSHIFT', '*'); }
      r.forEach((x, i) => { if (i) keys.push(...sep); keys.push(...numberKeys(x)); });
      if (rows) keys.push('RIGHT');
    });
  } else {
    const r = textKeys(v); missing = r.missing;
    keys = kind === 'text' ? ['RSHIFT', '*'].concat(r.keys) : r.keys;
  }
  queueKeys(keys.concat(['ENTER']));
  if (missing.length) postMessage({ type: 'toast', text: 'Not on the 50g keyboard, left out: ' + missing.join(' ') });
}

// level 1 as an HP 49/50 binary file (HPHP49-X and the object's nibbles), as the 50g writes to its SD card
function objectFile() {
  const s = reader.stack(fmt, 1);
  if (!(s.depth > 0)) return null;
  const addr = reader.n5(reader.n5(HP50Objects.DSKTOP));
  const nibs = HP50Objects.objectNibbles((a, n) => host.peekBlock(a, n), addr);
  if (!nibs) return null;
  const out = new Uint8Array(8 + Math.ceil(nibs.length / 2));
  out.set([72, 80, 72, 80, 52, 57, 45, 88]);           // "HPHP49-X"
  for (let i = 0; i < nibs.length; i++) out[8 + (i >> 1)] |= nibs[i] << ((i & 1) * 4);
  return { bytes: out, kind: s.levels[0].kind };
}

// copy: what the stack panel cannot write out, the 50g's own decompiler does. RPN: DUP →STR, read it, DROP.
// Algebraic: →STR(ANS(1)), read it, then UNDO (right-shift HIST) puts the history back as it was.
function decompile1() {
  return new Promise((resolve) => {
    const before = reader.stack(fmt, 1);
    if (!(before.depth > 0)) { resolve(null); return; }
    const alg = reader.algebraic();
    queueKeys(alg ? textKeys('\u2192STR(ANS(1))').keys.concat(['ENTER']) : ['ENTER'].concat(textKeys('\u2192STR').keys, ['ENTER']));
    let tries = 0;
    const wait = () => {
      if (keyEvents.length || keyWait || !host.sleeping()) { if (++tries < 400) { setTimeout(wait, 50); return; } resolve(null); return; }
      const s = reader.stack(fmt, 2), l = s.levels[0];
      const text = l && l.string !== undefined ? l.string : null;
      if (text !== null) queueKeys(alg ? ['RSHIFT', 'HIST'] : ['BKSP']);
      resolve(text);
    };
    setTimeout(wait, 300);
  });
}

// ---------------- self-test: known answers, on a separate calculator (the user's memory is not touched) ----------------
const CASES = [
  ['square root of 2', '2. SQRT', '1.41421356237'],
  ['e', '1. LSHIFT Y^X', '2.71828182846'],
  ['sine of 30 degrees', '30. SIN', '0.5'],
  ['355 / 113', '355. ENTER 113. /', '3.14159292035'],
  ['one third', '3. 1/X', '0.333333333333'],
  ['common log of 1000', '1000. RSHIFT EEX', '3'],
  ['natural log of 10', '10. RSHIFT Y^X', '2.30258509299'],
  ['10 squared', '10. LSHIFT SQRT', '100'],
  ['exact integer 2^100', '2 ENTER 100 Y^X', '1267650600228229401496703205376']
];
async function selfTest() {
  const t = new HP50Engine.H50Host(wasmModule, { clockMs: Date.now() });
  await t.start(flashBytes, null, null);
  const R = HP50Objects.Reader((a, n) => t.peekBlock(a, n)), f = HP50Objects.formatter('.', ',');
  const run = (ms) => t.run(ms * 1000);
  const key = (k) => { t.key(k, true); run(80); t.key(k, false); run(250); };
  run(10000); key('F6'); run(5000); key('ENTER'); run(2000);                 // NO, then OK: blank memory
  for (const k of ['MODE', '+/-', 'F6']) key(k); run(800);                     // RPN
  for (const k of ['ALPHA', 'ALPHA', 'F4', 'F5', 'APPS', 'ALPHA', 'ENTER']) key(k); run(500);   // DEG
  const results = [];
  for (const [name, seq, want] of CASES) {
    for (const w of seq.split(' ')) { if (/^[0-9.]+$/.test(w)) for (const c of w) key(c); else key(w); }
    run(1500);
    const s = R.stack(f, 1), got = s.depth > 0 ? s.levels[0].text : '(empty)';
    results.push({ name, ok: got === want, got, want });
    key('BKSP'); run(300);
  }
  return results;
}

onmessage = async (e) => {
  const m = e.data;
  if (m.cmd === 'init') {
    try {
      wasmBytes = m.wasmUrl ? new Uint8Array(await (await fetch(m.wasmUrl)).arrayBuffer()) : await unpack(m.wasm);
      flashBytes = m.flashUrl ? new Uint8Array(await (await fetch(m.flashUrl)).arrayBuffer()) : await unpack(m.flash);
      speed = m.speed === undefined ? 1 : m.speed;
      if (m.localized) fmt = HP50Objects.formatter(m.localized.dot, m.localized.sep);
      const saved = m.state ? Object.fromEntries(Object.entries(m.state).map(([k, v]) => [k, unb64(v)])) : null;
      await start(saved);
      postMessage({ type: 'ready' });
      for (const p of pending) onmessage({ data: p });
      pending = [];
    } catch (err) { postMessage({ type: 'fatal', text: String(err && err.message || err) }); }
    return;
  }
  if (!host) { pending.push(m); return; }
  switch (m.cmd) {
    case 'down': keyEvent(true, m.key); break;
    case 'up': keyEvent(false, m.key); break;
    case 'keys': queueKeys(m.keys); break;
    case 'type': { const r = textKeys(m.text); queueKeys(r.keys.concat(m.enter ? ['ENTER'] : [])); if (r.missing.length) postMessage({ type: 'toast', text: 'Not on the 50g keyboard, left out: ' + r.missing.join(' ') }); break; }
    case 'paste': opStart(); await settled(); if (!(m.kind === 'object' && reader.algebraic())) { pasteKeys(m.kind, m.value); opEnd(); } else pasteKeys(m.kind, m.value); break;   // the algebraic two-step paste ends itself
    case 'selftest': postMessage({ type: 'selftest', results: await selfTest() }); break;
    case 'speed': speed = m.speed; break;
    case 'format': fmt = HP50Objects.formatter(m.dot, m.sep); stackDirty = true; sendStack(); break;
    case 'stack': sendStack(); break;
    case 'copy1': { opStart(); await settled(); const t = await decompile1(); opEnd(); postMessage({ type: 'copied', text: t, what: 'level 1' }); stackDirty = true; break; }
    case 'load': opStart(); await settled(); loadFile(m.name, new Uint8Array(m.bytes), m.intoMemory); opEnd(); break;
    case 'cardget': { const d = FAT50.read(host.card(), m.name); if (d) postMessage({ type: 'cardfile', name: m.name, bytes: d }); break; }
    case 'carddel': FAT50.remove(host.card(), m.name); sendCard(); break;
    case 'card': sendCard(); break;
    case 'saveobj': { await settled(); const f = objectFile(); postMessage(f ? { type: 'object', bytes: f.bytes, kind: f.kind } : { type: 'toast', text: 'The stack is empty' }); break; }
    case 'backup': { const s = host.save(); postMessage({ type: 'backup', files: Object.fromEntries(Object.entries(s).map(([k, v]) => [k, b64(v)])) }); break; }
    case 'restore': await start(Object.fromEntries(Object.entries(m.files).map(([k, v]) => [k, unb64(v)]))); saveState(); postMessage({ type: 'toast', text: 'Backup restored' }); break;
    case 'reset': await start(null, host.card()); saveState(); break;
    case 'save': saveState(); break;
    case 'savesoon': saveDue = 30; break;
    case 'mem': postMessage({ type: 'mem', bytes: host.memBytes() }); break;
  }
};
