// keymap50.js FLASH WASM [OUT]: measures the character every HP 50g key types in ALPHA mode, plain, left-shifted and
// right-shifted, from firmware 2.15 itself: in a string ("" from right-shift ×), ALPHA locked, the key, ALPHA off,
// ENTER, then level 1 read from memory. Writes app/keymap50.js when OUT is given; otherwise compares with it.
const fs = require('fs'), path = require('path');
const { H50Host } = require('../app/engine-host50.js'); const O = require('../app/objects50.js'); const L = require('../app/layout50.js');
const [flashF, wasmF, outF] = process.argv.slice(2);
(async () => {
  const wasm = fs.readFileSync(wasmF), opts = { utcOffsetWest: 0, clockMs: 1766160000000 };
  const h = new H50Host(wasm, opts); await h.start(new Uint8Array(fs.readFileSync(flashF)));
  const run = (ms) => h.run(ms * 1000), key = (k) => { h.key(k, true); run(80); h.key(k, false); run(250); };
  run(10000); key('F6'); run(5000); key('ENTER'); run(2000);
  for (const k of ['MODE', '+/-', 'F6']) key(k); run(800);
  const home = h.save();
  const skip = new Set(['ALPHA', 'LSHIFT', 'RSHIFT', 'ON', 'ENTER', 'BKSP', 'UP', 'DOWN', 'LEFT', 'RIGHT']);
  const keys = [].concat(...L.ROWS).map(k => k[0]).filter(k => !skip.has(k));
  const chars = {}, seen = [];
  for (const prefix of [[], ['LSHIFT'], ['RSHIFT']]) for (const k of keys) {
    const t = new H50Host(wasm, opts); await t.start(null, home);
    const r = (ms) => t.run(ms * 1000), kk = (x) => { t.key(x, true); r(80); t.key(x, false); r(250); };
    r(300); for (const x of ['RSHIFT', '*', 'ALPHA', 'ALPHA', ...prefix, k, 'ALPHA', 'ENTER']) kk(x); r(800);
    const s = O.Reader((a, n) => t.peekBlock(a, n)).stack(O.formatter(), 1);
    const l = s.levels[0], str = l && l.string;
    seen.push([prefix.concat(k).join(' '), str === undefined ? '(' + (l ? l.kind : 'nothing') + ')' : JSON.stringify(str)]);
    // one character typed, and the first way found to type it is kept (plain before shifted)
    if (str !== undefined && [...str].length === 1 && !chars[str]) chars[str] = prefix.concat(k);
  }
  const body = '// keymap50.js: the character each HP 50g key types in ALPHA mode, plain, left-shifted (LSHIFT) and right-shifted\n' +
    '// (RSHIFT). Measured from firmware 2.15 itself by tests/keymap50.js (which also checks this file), not copied from a manual.\n' +
    "(function (root) {\n  'use strict';\n  const CHARS = " + JSON.stringify(chars) + ";\n" +
    "  const API = { CHARS };\n  if (typeof module !== 'undefined' && module.exports) module.exports = API; else root.HP50Keymap = API;\n})(typeof self !== 'undefined' ? self : this);\n";
  if (outF) { fs.writeFileSync(outF, body); console.log(Object.keys(chars).length + ' characters written to ' + outF); }
  else {
    const was = require('../app/keymap50.js').CHARS; let bad = 0;
    for (const c of new Set([...Object.keys(was), ...Object.keys(chars)])) if (JSON.stringify(was[c]) !== JSON.stringify(chars[c])) { bad++; console.log('DIFF', JSON.stringify(c), was[c], chars[c]); }
    console.log(bad ? 'FAIL ' + bad + ' characters differ from app/keymap50.js' : 'PASS ' + Object.keys(chars).length + ' characters as in app/keymap50.js');
    process.exit(bad ? 1 : 0);
  }
  fs.writeFileSync('/tmp/keymap50-seen.txt', seen.map(x => x.join('\t')).join('\n'));
})();
