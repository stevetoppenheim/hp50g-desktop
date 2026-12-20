// stack50.js: the stack panel's reading of the 50g's stack in both modes (app/objects50.js, stack()).
// Algebraic mode keeps each line typed as an untitled tag around the compiled entry, above its result; the panel shows
// the results numbered as ANS(1), ANS(2)..., each under what was typed. RPN keeps no entries.   node tests/stack50.js
'use strict';
const { startWorker } = require('./worker50host.js');
let fails = 0;
const check = (what, ok, got) => { console.log((ok ? 'PASS ' : 'FAIL ') + what + (ok ? '' : ' -> ' + JSON.stringify(got))); if (!ok) fails++; };
(async () => {
  const w = await startWorker({ clockMs: 1766000000000 });
  await w.settle();
  check('a new 50g is in Algebraic mode (flag -95), as HP ships it', w.algebraic(), w.algebraic());
  for (const t of ['42', '2+3', '"AB"', '{1,2}']) await w.type(t);     // Algebraic mode: list items take commas (HP)
  let s = w.stack(16);
  check('the reader says Algebraic mode', s.alg === true, s.alg);
  const res = s.levels.filter(l => !l.entry), ent = s.levels.filter(l => l.entry);
  check('four lines typed: four entries and four results', res.length === 4 && ent.length === 4, s.levels.map(l => l.text));
  check('results, ANS(1) first: { 1 2 }, "AB", 5, 42', JSON.stringify(res.map(l => l.text)) === JSON.stringify(['{ 1 2 }', '"AB"', '5', '42']), res.map(l => l.text));
  check('each entry is just above its result', s.levels.every((l, i) => (i % 2 === 1) === !!l.entry), s.levels.map(l => !!l.entry));
  check('values typed are written out: "{ 1 2 }", "\\"AB\\"", (2+3 not), "42"',
    JSON.stringify(ent.map(l => l.typed === undefined ? null : l.typed)) === JSON.stringify(['{ 1 2 }', '"AB"', null, '42']), ent.map(l => l.typed));
  // objects pasted in Algebraic mode (RPN syntax, as the 50g lists them) are entered in RPN and the mode put back
  for (const [v, kind, text] of [['\u00ab 1 2 + \u00bb', 'Program', null], ['\u00ab 1+2 \u00bb', 'Program', null], ['{ 1 2 }', 'List', '{ 1 2 }'], ['"A B"', 'String', '"A B"'], ['[[1 2][3 4]]', 'Matrix', null], ['\u00ab 1 2 3 4 5 6 7 8 9 10 11 12 + + + + + + + + + + + \u00bb', 'Program', null]]) {
    w.send({ cmd: 'paste', kind: 'object', value: v }); await w.settle(800);
    const l = w.level1();
    check('Algebraic mode: ' + v.slice(0, 20) + (v.length > 30 ? '... (by the SD card)' : '') + ' (' + (/[0-9]\+[0-9]/.test(v) ? 'Algebraic' : 'RPN') + ' syntax) pastes as a ' + kind.toLowerCase() + ', and the mode stays Algebraic',
      l && l.kind === kind && (text === null || l.text === text) && w.algebraic(), [l, w.algebraic()]);
  }
  await w.type('EVAL(ANS(1))');
  check('and the long program runs: 78', w.level1() && w.level1().text === '78', w.level1());
  // a round trip, as from Word or Excel and back: a program copied out (the 50g writes it, Algebraic syntax) and pasted in
  await w.type('\u00ab\u2192 a b \u00ab a*b+1 \u00bb\u00bb');
  w.send({ cmd: 'copy1' }); const out = (await w.wait((m) => m.type === 'copied')).text; await w.settle();
  w.send({ cmd: 'paste', kind: 'object', value: out }); await w.settle(800);
  w.send({ cmd: 'copy1' }); const again = (await w.wait((m) => m.type === 'copied')).text; await w.settle();
  check('Algebraic mode: a program copied out and pasted back is the same program (' + JSON.stringify(out) + ')', out && out === again && w.level1().kind === 'Program', [out, again]);
  w.send({ cmd: 'type', text: 'ANS(1)', enter: false }); await w.settle(); await w.keys(['STO']); await w.type('F');   // ANS(1) STO> F
  await w.type('F(6,7)');
  check('and it runs: 6, 7 give 43', w.level1() && w.level1().text === '43', w.level1());
  await w.keys(['MODE', '+/-', 'F6']);
  await w.type('7');
  // RPN: short programs with a program inside paste whole (through the card) and copy back the same
  for (const v of ['\u00ab \u00ab 1 \u00bb \u00bb', '\u00ab \u2192 r \u00ab r SQ \u00bb \u00bb']) {
    w.send({ cmd: 'paste', kind: 'object', value: v }); await w.settle(800);
    w.send({ cmd: 'copy1' }); const c = (await w.wait((m) => m.type === 'copied')).text; await w.settle();
    check('RPN: ' + v + ' pastes as one program and copies back as the 50g lists it', w.level1().kind === 'Program' && c.replace(/\s+/g, ' ') === v, c);
    await w.keys(['BKSP']);
  }
  s = w.stack(16);
  check('RPN: the reader says so, and 7 is level 1', s.alg === false && s.levels[0].text === '7', [s.alg, s.levels[0]]);
  w.stop();
  console.log('RESULT', fails ? 'FAIL' : 'PASS', fails, 'failures');
  process.exit(fails ? 1 : 0);
})().catch((e) => { console.log('FAIL', e.message); process.exit(1); });
