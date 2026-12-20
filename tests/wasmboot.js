// wasmboot.js FLASH WASM NATIVE.pgm: boots HP's firmware 2.15 in the WebAssembly engine from blank memory, answers
// "Try To Recover Memory?" with NO (F6), dismisses "Memory Clear" with OK (ENTER), types 1 2 3 ENTER, and checks the
// display pixel for pixel against the native build's picture of the same script (tests/sim50.c, 4x scale, same fixed
// start time). Also reports the speed.
const fs = require('fs');
const { H50Host } = require('../app/engine-host50.js');
const [flashF, wasmF, pgmF] = process.argv.slice(2);
(async () => {
  const h = new H50Host(fs.readFileSync(wasmF), { utcOffsetWest: 0, clockMs: 1766160000000 });
  await h.start(new Uint8Array(fs.readFileSync(flashF)));
  const t0 = Date.now();
  const run = (ms) => h.run(ms * 1000);
  const key = (k) => { h.key(k, true); run(80); h.key(k, false); run(300); };
  const inkOf = (l) => { let n = 0; for (let i = 0; i < 131 * 80; i++) n += l[i] > 7; return n; };
  run(10000); key('F6'); run(5000); key('ENTER'); run(2000); const blank = inkOf(h.lcd());
  key('1'); key('2'); key('3'); key('ENTER'); run(2000);
  const secs = (Date.now() - t0) / 1000;
  const lcd = h.lcd();
  const p = fs.readFileSync(pgmF); const hdr = p.indexOf('255\n') + 4; let diff = 0;
  for (let y = 0; y < 80; y++) for (let x = 0; x < 131; x++) {
    const native = (255 - p[hdr + (y * 4) * 524 + x * 4]) / 17;
    if (native !== lcd[y * 131 + x]) diff++;
  }
  if (inkOf(lcd) <= blank) { console.log('FAIL the stack shows nothing typed'); process.exit(1); }
  const ins = h.instructions();
  console.log(`emulated 20.9 s in ${secs.toFixed(1)} s; ${(ins / 1e6).toFixed(0)} M instructions, ${(ins / secs / 1e6).toFixed(0)} M/s; memory ${(h.memBytes() / 1048576).toFixed(0)} MB`);
  if (process.env.DUMP) fs.writeFileSync(process.env.DUMP, Buffer.from(lcd));
  console.log(diff === 0 ? 'PASS display identical to the native build' : `FAIL ${diff} pixels differ`);
  process.exit(diff ? 1 : 0);
})().catch((e) => { console.error('FAIL', e); process.exit(1); });
