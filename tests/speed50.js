// speed50.js: how fast the calculator runs, against a real HP 50g. The benchmark: the HP Museum's N-Queens program in
// User RPL, as posted in the Museum's forum ("User RPL speed", hpmuseum.org/cgi-bin/archv017.cgi?read=115787), which
// leaves 876 (a correct run) and its own time from TICKS; on a real HP 50g it takes 90.3 s (the post: "after 10
// runnings"; Claudio L. measured 90 s on a 50g at 75 MHz, hpmuseum.org/forum/thread-2368.html). The engine's cycle
// model (engine/arm.c) was fitted to this run, so this test guards the fit:
//   * Real: the calculator's own clock (TICKS) says 90.3 s, within 3%;
//   * Real, by the wall clock: the page runs it in that time too, within 5% (measured over the first 20 s);
//   * Max: how much faster than a real 50g this computer runs it, written to dist/speed50.txt for the pages.
//   node tests/speed50.js
'use strict';
const fs = require('fs'), path = require('path');
const { startWorker, ROOT } = require('./worker50host.js');
const PROG = `<< 8. 0. 0. 0. { } -> R S X Y A
  << CLEAR TICKS
     1. R START 0. NEXT R ->LIST 'A' STO
     DO
       'A' 'X' INCR R PUT
       DO
         'S' INCR DROP
         X 'Y' STO
         WHILE Y 1. > REPEAT
           A X GET A 'Y' DECR GET -
           IF DUP 0. == SWAP ABS X Y - == OR THEN
             0. 'Y' STO
             'A' X A X GET 1. - PUT
             WHILE A X GET 0. == REPEAT
               'A' 'X' DECR A X GET 1. - PUT
             END
           END
         END
       UNTIL Y 1. == END
     UNTIL X R == END
     TICKS SWAP - B->R 8192. /
     S
  >>
>>`;
const REAL50G = 90.3;
let pass = 0, fail = 0;
const check = (what, ok, got) => { console.log((ok ? 'PASS ' : 'FAIL ') + what + ' -> ' + JSON.stringify(got)); ok ? pass++ : fail++; };
async function prepared(speed) {
  const w = await startWorker({ clockMs: 1766000000000, speed });
  await w.settle(); await w.keys(['MODE', '+/-', 'F6']);
  w.send({ cmd: 'paste', kind: 'object', value: PROG }); await w.settle(800);   // ASCII << >> -> as the Museum prints it
  return w;
}
(async () => {
  // Max: to the end
  let w = await prepared(0);
  check('the listing, as the Museum prints it (ASCII << >> ->), pastes as a program', w.level1() && w.level1().kind === 'Program', w.level1() && w.level1().kind);
  const t0 = Date.now();
  w.send({ cmd: 'keys', keys: ['EVAL'] }); await w.sleep(2000);
  for (let i = 0; i < 1200 && !(w.host().sleeping() && w.stack(2).depth === 2); i++) await w.sleep(250);
  const host = (Date.now() - t0) / 1000, lv = w.stack(2).levels.map((l) => l.text);
  w.stop();
  check('a correct run: 876', lv[0] === '876', lv);
  const ticks = parseFloat(lv[1]);
  check('the calculator\'s own clock (TICKS): ' + REAL50G + ' s, as on a real HP 50g, within 3%', Math.abs(ticks - REAL50G) / REAL50G < 0.03, ticks);
  const times = REAL50G / host;
  check('Max: faster than a real 50g on this computer', times > 1, +times.toFixed(2));
  // Real: by the wall clock, the work done in 20 s is 20 s of a real 50g's work (the calculator's clock keeps pace)
  w = await prepared(1);
  const c0 = w.host().instructions(), r0 = Date.now();
  w.send({ cmd: 'keys', keys: ['EVAL'] }); await w.sleep(20000);
  const wall = (Date.now() - r0) / 1000, done = w.host().instructions() - c0;
  w.stop();
  const perSecReal = 1819892910 / REAL50G;                   // instructions a real 50g runs a second on this benchmark (measured run)
  const ratio = done / wall / perSecReal;
  check('Real: the page runs it at a real 50g\'s pace, within 5% (' + (done / 1e6).toFixed(0) + ' M instructions in ' + wall.toFixed(1) + ' s)', Math.abs(ratio - 1) < 0.05, +ratio.toFixed(3));
  const text = 'At Real speed it runs as fast as an HP 50g: the HP Museum&rsquo;s N-Queens benchmark takes ' + Math.round(ticks) +
    ' seconds, as on a real 50g, and the 50g&rsquo;s own clock agrees. 2&times;, 10&times; and Max run faster, as far as your computer allows: Max ran ' +
    times.toFixed(1) + ' times as fast as a real 50g on the computer it was tested on.';
  fs.writeFileSync(path.join(ROOT, 'dist', 'speed50.txt'), text + '\n');
  console.log('wrote dist/speed50.txt');
  console.log((fail ? 'FAIL ' : 'PASS ') + pass + ' passed, ' + fail + ' failed');
  process.exit(fail ? 1 : 0);
})().catch((e) => { console.log('FAIL', e.stack); process.exit(1); });
