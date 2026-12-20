// manual50.js: the worked examples of HP's 50g Quick Start Guide (F2229-90201, edition 1, "Getting Started" steps 8 to
// 69), keyed as the guide says, on firmware 2.15 through the page's own worker, each checked against the answer the
// guide prints. Where the guide's font shows a key by its glyph, the key is named here (# is SPC, R the square root,
// @ the right shift, ! the left shift). Writes nothing.   node tests/manual50.js
'use strict';
const { startWorker } = require('./worker50host.js');
let pass = 0, fail = 0;
const check = (what, ok, got) => { console.log((ok ? 'PASS ' : 'FAIL ') + what + (ok ? '' : ' -> ' + JSON.stringify(got))); ok ? pass++ : fail++; };
const near = (t, v, rel = 1e-10) => { const x = parseFloat(String(t).replace(/^\./, '0.').replace(/^-\./, '-0.')); return isFinite(x) && Math.abs(x - v) <= Math.abs(v) * rel; };
(async () => {
  const w = await startWorker({ clockMs: 1766000000000 });
  await w.settle();
  const flag = (n) => require('vm').runInContext('reader.sysflag(' + n + ')', w.ctx);
  const copy = async () => { w.send({ cmd: 'copy1' }); const t = (await w.wait((m) => m.type === 'copied')).text; await w.settle(); return t; };
  const texts = (n) => w.stack(n).levels.filter((l) => !l.entry).map((l) => l.text);

  // step 8: 1+1 ENTER gives 2 (Algebraic mode, as the 50g starts)
  await w.type('1+1');
  check('step 8: 1+1 ENTER returns 2', texts(1)[0] === '2', texts(1));
  // step 10: (1+1)/5 in exact mode returns 2/5
  await w.type('(1+1)/5');
  check('step 10: (1+1)/5 returns 2/5 in exact mode (R=)', /'?2\/5'?/.test(await copy()), await copy());
  // step 11: right shift held with ENTER toggles exact and approximate (flag -105)
  const before = flag(105); await w.keys([['RSHIFT', 'ENTER']]);
  check('step 11: right shift held with ENTER switches to approximate (R~, flag -105 set)', !before && flag(105) === 1, [before, flag(105)]);
  // step 12: the same entry again gives .4
  await w.type('(1+1)/5');
  check('step 12: in approximate mode, (1+1)/5 returns .4', near(texts(1)[0], 0.4), texts(1));
  // steps 14-15: MODE, the operating mode toggled with +/-, ENTER: RPN
  await w.keys(['RSHIFT', 'BKSP']);
  await w.keys(['MODE', '+/-', 'ENTER']);
  check('step 15: MODE, +/- , ENTER selects RPN (flag -95 clear)', !w.algebraic(), w.algebraic());
  // steps 16-18: 2 # 3 # 4 ENTER, ENTER, *, RIGHT /, RIGHT x²
  await w.keys(['RSHIFT', 'BKSP']);
  await w.keys(['2', 'SPC', '3', 'SPC', '4', 'ENTER', 'ENTER', '*']);
  check('step 17: 2. 3. 16. on the stack', JSON.stringify(texts(3).map(Number)) === '[16,3,2]', texts(3));
  await w.keys(['RIGHT', '/']);
  check('step 18: RIGHT (swap) and / give 5.33 (repeating)', near(texts(1)[0], 16 / 3, 1e-11), texts(1));
  // the guide prints 28.44 (5.33 squared), but its keys swap first, which brings the 2 down: the firmware squares 2,
  // as a real 50g does with those keys. Both checked: the keys as printed give 4; x\u00b2 of 5.33 gives 28.44
  await w.keys(['RIGHT', 'LSHIFT', 'SQRT']);
  check('step 18: the guide\'s keys as printed (RIGHT, x\u00b2) square the 2: 4, with 5.33 above (the guide says 28.44)', texts(2)[0] === '4' && near(texts(2)[1], 16 / 3, 1e-11), texts(2));
  await w.keys(['BKSP', 'LSHIFT', 'SQRT']);
  check('step 18: x\u00b2 of 5.33 gives the guide\'s 28.44 (repeating)', near(texts(1)[0], 256 / 9, 1e-10), texts(1));
  // step 19: right shift, backspace (CLEAR)
  await w.keys(['RSHIFT', 'BKSP']);
  check('step 19: CLEAR empties the stack', w.stack(1).depth === 0, w.stack(2));
  // steps 21-22: the problem in RPN, keyed as the guide gives it
  const k = (s) => s.split(' ').map((x) => x === '#' ? 'SPC' : x === '.' ? '.' : x).flatMap((x) => /^[0-9.]+$/.test(x) && x.length > 1 ? x.split('') : [x]);
  await w.keys(k('8.33 ENTER 4 # 5.2 - *'));
  check('step 21: 8.33 and -1.2 multiplied: -9.996', near(texts(1)[0], -9.996), texts(1));
  await w.keys(k('8.33 # 7.46 - .32 *'));
  check('step 21: -9.996 and .2784 on the stack', near(texts(1)[0], 0.2784) && near(texts(2)[1], -9.996), texts(2));
  await w.keys(['/']);
  check('step 21: the upper part, -35.905...', near(texts(1)[0], -9.996 / 0.2784), texts(1));
  await w.keys(k('4.3 ENTER 3.15 # 2.75 - *'));
  check('step 22: 1.72 appears', near(texts(1)[0], 1.72), texts(1));
  await w.keys(k('1.71 ENTER 2.01 *'));
  check('step 22: 1.71 times 2.01 returns 3.4371', near(texts(1)[0], 3.4371), texts(1));
  await w.keys(['-', '/', 'SQRT']);
  const x = Math.sqrt((-9.996 / 0.2784) / (1.72 - 3.4371));
  check('step 22: the final result, 4.5727...', /^4\.5727/.test(texts(1)[0]) && near(texts(1)[0], x, 1e-11), [texts(1), x]);
  // step 61: back to exact mode with the same chord
  await w.keys(['RSHIFT', 'BKSP']); await w.keys([['RSHIFT', 'ENTER']]);
  check('step 61: right shift held with ENTER returns to exact mode (R=)', flag(105) === 0, flag(105));
  // step 62: 100 ENTER and ! from the catalog: all 158 digits of 100!
  await w.type('100 !');
  const f100 = texts(1)[0];
  check('step 62: 100 ! is exact: 158 digits, 93326215443944...', f100 && f100.length === 158 && f100.startsWith('93326215443944'), f100 && [f100.length, f100.slice(0, 20)]);
  // step 63: 100. ! returns 9.3326215..E157
  await w.type('100. !');
  check('step 63: 100. ! returns 9.3326215...E157', /^9\.33262154439E157$/.test(texts(1)[0]), texts(1));
  await w.keys(['RSHIFT', 'BKSP']);
  // steps 64-66: X^2-9, factored
  await w.type("'X^2-9' DUP FACTOR");
  const fac = await copy();
  check('step 66: FACTOR gives (X+3)*(X-3)', /\(X\+3\)\*\(X-3\)|\(X-3\)\*\(X\+3\)/.test(fac), fac);
  await w.type('EXPAND');
  check('step 66: EXPAND gives X^2-9 back', /X\^2-9/.test(await copy()), await copy());
  // step 67: X^2+9 does not factor over the reals; in complex mode (left shift held with TOOL) it does
  await w.type("DROP 'X^2+9' FACTOR");
  check('step 67: X^2+9 does not factor without complex numbers', /X\^2\+9/.test(await copy()), await copy());
  await w.keys([['LSHIFT', 'TOOL']]);
  check('step 67: left shift held with TOOL switches to complex (C=, flag -103 set)', flag(103) === 1, flag(103));
  await w.type('FACTOR');
  const cf = await copy();
  check('step 67: in complex mode, (x+3i)(x-3i)', /3\*i/.test(cf) && /X\+3\*i/.test(cf) && /X-3\*i/.test(cf), cf);
  // step 68: CASCFG resets the CAS: back to real (R=)
  await w.type('DROP CASCFG');
  check('step 68: CASCFG returns the CAS to its defaults: real (flag -103 clear)', flag(103) === 0, flag(103));
  // step 69: 'X' SOLVE gives { X=-3 X=3 }
  await w.type("'X' SOLVE");
  const sol = await copy();
  check("step 69: 'X' SOLVE returns { X=-3 X=3 } (written by the 50g's ->STR with quotes)", /\{\s*'?X=-3'?\s+'?X=3'?\s*\}/.test(sol), sol);
  w.stop();
  console.log((fail ? 'FAIL ' : 'PASS ') + pass + ' passed, ' + fail + ' failed');
  process.exit(fail ? 1 : 0);
})().catch((e) => { console.log('FAIL', e.stack); process.exit(1); });
