// stress50.js: the HP 50g under load, through the page's worker (tests/worker50host.js), in RPN: large exact numbers,
// a long-running program, memory filled until the calculator says so and then freed, a burst of typed keys, and an
// hour of the calculator's time with its memory use watched (no leak), the keys still answered after it.
'use strict';
const { startWorker } = require('./worker50host.js');
let pass = 0, fail = 0;
const ok = (c, what, got) => { if (c) pass++; else { fail++; console.log('FAIL', what, got === undefined ? '' : '-> ' + JSON.stringify(got)); } };

(async () => {
  const w = await startWorker({ speed: 0 });
  await w.keys(['MODE', '+/-', 'F6']); ok(!w.algebraic(), 'RPN');

  // large exact integers: 2^9999 has 3010 digits; 200! has 375 and ends in 49 zeros
  let t0 = Date.now(); await w.type('2 9999 ^', true);
  let l = w.level1(); ok(l.kind === 'Integer' && l.text.length === 3010 && l.text.startsWith('99753') && l.text.endsWith('688'), '2^9999: 3010 digits, 99753...688', l.text.length);
  console.log('  2^9999 in', Date.now() - t0, 'ms');
  t0 = Date.now(); await w.type('200 !', true);
  l = w.level1(); ok(l.kind === 'Integer' && l.text.length === 375 && /[1-9]0{49}$/.test(l.text), '200!: 375 digits, 49 zeros at the end', [l.kind, l.text.length]);
  console.log('  200! in', Date.now() - t0, 'ms');
  await w.type('CLEAR', true);

  // a program: the sum of 1 to 10000, by a FOR loop, stored, recalled and run
  await w.type("\u00ab 0 1 10000 FOR I I + NEXT \u00bb 'SUMN' STO", true);
  t0 = Date.now(); await w.type('SUMN', true);
  ok(w.level1() && w.level1().text === '50005000', 'a stored program, run: 1 to 10000 summed is 50005000', w.level1());
  console.log('  10000-step loop in', Date.now() - t0, 'ms of this computer\u2019s time (Max speed)');
  await w.type("'SUMN' PURGE CLEAR", true);

  // memory: a string doubled until memory runs out; the calculator stops with its own error (ERRM says which), and
  // after CLEAR it calculates again
  await w.type("\u00ab \"0123456789\" WHILE 1 REPEAT DUP + END \u00bb EVAL", true);
  await w.sleep(500); await w.settle();
  await w.keys(['ON']); await w.type('ERRM', true);
  ok(w.level1() && /memory/i.test(w.level1().string || ''), 'memory filled: the calculator stops with its own error', w.level1() && w.level1().text);
  await w.type('CLEAR', true);
  await w.type('6 7 *', true); ok(w.level1() && w.level1().text === '42', 'after memory ran out: CLEAR, then 6 7 * is 42', w.level1());

  // a burst of keys: a long command line typed as fast as the page types, nothing lost
  const nums = Array.from({ length: 40 }, (_, i) => String(i + 1)).join(' ');
  await w.type(nums, true);
  ok(w.stack(64).depth === 41 && w.level1().text === '40', '40 numbers typed in one burst: all on the stack', w.stack(64).depth);
  await w.type('CLEAR', true);

  // an hour of the calculator's time, idle and in use; the engine's memory does not grow; the keys still work
  const mem0 = w.host().memBytes();
  for (let m = 0; m < 60; m++) { w.host().run(60e6); if (m % 10 === 0) { await w.keys(['ON']); await w.type(m + ' 1 +', true); } }
  const mem1 = w.host().memBytes();
  ok(mem1 === mem0, 'an hour of the calculator\u2019s time: the engine\u2019s memory did not grow', [mem0, mem1]);
  // a 50g switches itself off after some minutes without a key, as a real one does: ON turns it back on
  await w.keys(['ON']); await w.type('CLEAR 2 3 +', true);
  ok(w.level1() && w.level1().text === '5', 'after the hour (and ON, if it had switched itself off): 2 3 + is 5', w.level1());

  w.stop();
  console.log((fail ? 'FAIL ' : 'PASS ') + pass + ' passed, ' + fail + ' failed');
  process.exit(fail ? 1 : 0);
})().catch((e) => { console.error('FAIL', e); process.exit(1); });
