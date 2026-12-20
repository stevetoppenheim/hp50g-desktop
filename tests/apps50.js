// apps50.js: the HP 50g's applications, opened as a person opens them (APPS and its list, and the keyboard's own
// application keys), from the same saved calculator each time, and each screen checked against a golden screen
// (tests/golden50/app-*.txt, made once with --update and reviewed on a contact sheet). Then some are used: the
// Numeric Solver solves, Finance computes a payment, a function is plotted, the Equation Library and the Periodic
// Table are opened to their data.
'use strict';
const fs = require('fs'), path = require('path');
const { H50Host } = require('../app/engine-host50.js');
const FAT = require('../app/fat50.js');
const { flash, ROOT } = require('./worker50host.js');
const GOLD = path.join(__dirname, 'golden50');
let pass = 0, fail = 0;
const ok = (c, what, got) => { if (c) pass++; else { fail++; console.log('FAIL', what, got === undefined ? '' : '-> ' + JSON.stringify(got)); } };
const bits = (lcd) => Array.from(lcd, (v) => (v > 7 ? 1 : 0)).join('');
const update = process.argv.includes('--update');
const sheet = [];

(async () => {
  const wasm = fs.readFileSync(path.join(ROOT, 'engine/hp50g.wasm')), opts = { utcOffsetWest: 0, clockMs: 1766160000000 };
  const h0 = new H50Host(wasm, opts); await h0.start(new Uint8Array(flash()), null, FAT.format(8));
  const r0 = (ms) => h0.run(ms * 1000), k0 = (k) => { h0.key(k, true); r0(80); h0.key(k, false); r0(300); };
  r0(10000); k0('F6'); r0(5000); k0('ENTER'); r0(2000);
  for (const k of ['MODE', '+/-', 'F6']) k0(k); r0(800);          // RPN, for the worked examples below
  const home = h0.save();
  // [name, keys (an array inside means held together), wait ms]
  const up = (n) => Array(n).fill('UP');
  const CASES = [];
  for (let n = 1; n <= 14; n++) CASES.push(['APPS ' + n, ['APPS', ...up(15 - n), 'F6'], 3000]);
  CASES.push(
    ['Numeric Solver (right-shift 7)', ['RSHIFT', '7', 'F6'], 2000],
    ['Finance: time value of money (left-shift 9)', ['LSHIFT', '9'], 2000],
    ['Matrix Writer (left-shift \')', ['LSHIFT', "'"], 1500],
    ['Equation Writer (right-shift \')', ['RSHIFT', "'"], 1500],
    ['Stat: single-variable (right-shift 5)', ['RSHIFT', '5', 'F6'], 2000],
    ['Units menu (right-shift 6)', ['RSHIFT', '6'], 1500],
    ['Time: set time, date (right-shift 9, 3)', ['RSHIFT', '9', 'DOWN', 'DOWN', 'F6'], 2000],
    ['Plot setup (left-shift held with F4: 2D/3D)', [['LSHIFT', 'F4']], 3000],
    // worked: a payment: 360 months, 6.5 % a year, 200000 present value, solve for PMT
    // each number goes into its field with ENTER, which moves to the next field; SOLVE (F6) on PMT computes it
    ['Finance: payment on 200000 at 6.5 % over 360 months', ['LSHIFT', '9', '3', '6', '0', 'ENTER', '6', '.', '5', 'ENTER', '2', '0', '0', '0', '0', '0', 'ENTER', 'F6'], 4000],
    // worked: a function plotted: Y= (left shift held with F1), ADD 'X^2', then GRAPH (left shift held with F3)
    ['Plot of X^2', [['LSHIFT', 'F1'], 'F2', 'X', 'Y^X', '2', 'ENTER', ['LSHIFT', 'F3']], 15000],
    ['Equation Library: the equations by subject', ['APPS', ...up(3), 'F6', 'F6'], 3000],
    ['Periodic Table: PERTBL', ['APPS', ...up(2), 'F6', 'F6'], 4000]
  );
  fs.mkdirSync(GOLD, { recursive: true });
  for (const [name, keys, wait] of CASES) {
    const h = new H50Host(wasm, opts); await h.start(null, home);
    h.run(300000);
    for (const k of keys) {
      if (Array.isArray(k)) { h.key(k[0], true); h.run(100000); h.key(k[1], true); h.run(150000); h.key(k[1], false); h.run(80000); h.key(k[0], false); h.run(400000); }
      else { h.key(k, true); h.run(80000); h.key(k, false); h.run(350000); }
    }
    h.run(wait * 1000);
    const f = path.join(GOLD, 'app-' + name.replace(/[^A-Za-z0-9]+/g, '-').replace(/-+$/, '').toLowerCase() + '.txt');
    // a blinking cursor is on or off depending on the moment: look again over a second before calling it different
    let got = bits(h.lcd());
    const want = fs.existsSync(f) ? fs.readFileSync(f, 'utf8').replace(/\n/g, '') : null;
    for (let i = 0; want && got !== want && i < 8; i++) { h.run(125000); got = bits(h.lcd()); }
    sheet.push({ name, lcd: Array.from(h.lcd()) });
    if (update && !fs.existsSync(f)) { fs.writeFileSync(f, got.match(/.{131}/g).join('\n') + '\n'); continue; }
    ok(want !== null && got === want, name, 'screen differs from ' + path.basename(f));
  }
  if (process.env.SHEET) fs.writeFileSync(process.env.SHEET, JSON.stringify(sheet));
  console.log((fail ? 'FAIL ' : 'PASS ') + pass + ' passed, ' + fail + ' failed' + (update ? ' (golden screens written where missing)' : ''));
  process.exit(fail ? 1 : 0);
})().catch((e) => { console.error('FAIL', e); process.exit(1); });
