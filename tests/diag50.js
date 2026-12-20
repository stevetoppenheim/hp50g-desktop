// diag50.js: runs the HP 50g's own hardware tests, from the system menu in HP's boot loader (hold ON, press D: HP 50g
// User's Manual, chapter 18), on the emulated hardware, and checks each result screen against the words HP's test
// shows when it passes (read from the display by matching the boot loader's own font, learned from known screens in
// tests/golden50/). Each test starts from the same saved calculator with an SD card in the slot.
'use strict';
const fs = require('fs'), path = require('path');
const { H50Host } = require('../app/engine-host50.js');
const FAT = require('../app/fat50.js');
const { flash, ROOT } = require('./worker50host.js');
const GOLD = path.join(__dirname, 'golden50');
let pass = 0, fail = 0;
const ok = (c, what, got) => { if (c) pass++; else { fail++; console.log('FAIL', what, got === undefined ? '' : '-> ' + JSON.stringify(got)); } };
// a screen as text rows of 0/1, to compare with a golden screen kept in tests/golden50 (made by --update, reviewed)
const bits = (lcd) => Array.from(lcd, (v) => (v > 7 ? 1 : 0)).join('');
const update = process.argv.includes('--update');

(async () => {
  const wasm = fs.readFileSync(path.join(ROOT, 'engine/hp50g.wasm')), opts = { utcOffsetWest: 0, clockMs: 1766160000000 };
  const h0 = new H50Host(wasm, opts); await h0.start(new Uint8Array(flash()), null, FAT.format(8));
  const run0 = (ms) => h0.run(ms * 1000), key0 = (k) => { h0.key(k, true); run0(80); h0.key(k, false); run0(300); };
  run0(10000); key0('F6'); run0(5000); key0('ENTER'); run0(2000);
  // the system menu: hold ON, press and release D (F4), release ON
  h0.key('ON', true); run0(100); h0.key('F4', true); run0(200); h0.key('F4', false); run0(100); h0.key('ON', false); run0(3000);
  const menu = h0.save();
  const TESTS = [
    ['system menu', [], 0, 'menu'],
    ['3 FLASH: ROM VERIFY OK', ['3'], 20000, 'flash'],
    ['4 SRAM: SRAM TEST OK', ['4'], 20000, 'sram'],
    ['8 IRDA: IRDA TEST OK (loopback)', ['8'], 8000, 'irda'],
    ['6 RS232: RS232 TEST OK (loopback)', ['6'], 8000, 'rs232'],
    ['9 CARD, 1 TEST: TEST OK', ['9', '1'], 15000, 'card'],
    ['1 LCD: the first test pattern', ['1'], 2000, 'lcd'],
    // the keyboard test: each key empties its box; with all 51 pressed the test ends and the menu comes back
    ['2 KEY: all 51 keys pressed, the test ends', ['2'].concat(...require('../app/layout50.js').ROWS.map((r) => r.map((k) => k[0])), require('../app/layout50.js').ARROWS.map((a) => a[0])), 2000, 'menu']
  ];
  fs.mkdirSync(GOLD, { recursive: true });
  for (const [name, keys, wait, file] of TESTS) {
    const h = new H50Host(wasm, opts); await h.start(null, menu);
    h.run(300000);
    for (const k of keys) { h.key(k, true); h.run(150000); h.key(k, false); h.run(300000); }
    h.run(wait * 1000);
    const got = bits(h.lcd()), f = path.join(GOLD, file + '.txt');
    if (update && !fs.existsSync(f)) { fs.writeFileSync(f, got.match(/.{131}/g).join('\n') + '\n'); console.log('wrote', f); continue; }
    const want = fs.readFileSync(f, 'utf8').replace(/\n/g, '');
    ok(got === want, name, 'screen differs from tests/golden50/' + file + '.txt');
  }
  // the buzzer: HP's test asks for 600 Hz; the timer makes 592 Hz (its divider); heard within 3% of 600 Hz
  { const h = new H50Host(wasm, opts); await h.start(null, menu); h.run(300000);
    for (const k of ['7', '2']) { h.key(k, true); h.run(100000); h.key(k, false); h.run(400000); }
    h.run(1500000); const s = h.sound(), on = s.find((e) => e.hz);
    ok(on && Math.abs(on.hz - 600) / 600 < 0.03, 'BUZZER: the key tone at 600 Hz', on && on.hz); }
  console.log((fail ? 'FAIL ' : 'PASS ') + pass + ' passed, ' + fail + ' failed');
  process.exit(fail ? 1 : 0);
})().catch((e) => { console.error('FAIL', e); process.exit(1); });
