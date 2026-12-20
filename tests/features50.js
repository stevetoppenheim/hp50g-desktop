// features50.js: the page's features, checked through the worker the page runs (tests/worker50host.js), as a person
// uses them, in Algebraic mode (HP's factory setting) and in RPN: typing, paste from Excel (numbers, cells as a
// matrix), long text and programs (through the SD card), copy (the stack panel and the 50g's own decompiler), files
// onto the SD card and into memory, saving level 1 as an HP file, the infrared printer, the beeper, the self-test,
// backup and restore, and clearing memory.
'use strict';
const { startWorker } = require('./worker50host.js');
const FAT = require('../app/fat50.js');
let pass = 0, fail = 0, W = null;
const fs = require('fs'), shotDir = process.env.SHOTS || '';
function shot(f) {
  const l = W.host().lcd(), w = 393, h = 240, b = Buffer.alloc(w * h);
  for (let y = 0; y < h; y++) for (let x = 0; x < w; x++) b[y * w + x] = 255 - l[((y / 3) | 0) * 131 + ((x / 3) | 0)] * 17;
  fs.writeFileSync(f, Buffer.concat([Buffer.from('P5\n' + w + ' ' + h + '\n255\n'), b]));
}
// a failed check prints what was found, and with SHOTS=dir saves the display as it was
const ok = (c, what, got) => {
  if (c) { pass++; return; }
  fail++; console.log('FAIL', what, got === undefined ? '' : '-> ' + JSON.stringify(got));
  if (shotDir && W) { fs.mkdirSync(shotDir, { recursive: true }); shot(shotDir + '/fail' + fail + '.pgm'); }
};

async function both(w, label, fn) { for (const mode of ['Algebraic', 'RPN']) { await w.keys(['ON']); if ((mode === 'RPN') === w.algebraic()) await w.keys(['MODE', '+/-', 'F6']); ok(w.algebraic() === (mode === 'Algebraic'), label + ': mode is ' + mode); await fn(mode); } }

(async () => {
  const w = await startWorker({ speed: 0 }); W = w;
  ok(w.algebraic(), 'a new calculator starts in Algebraic mode, as HP sets it');
  ok(w.stack().depth === 0, 'a new calculator has an empty stack', w.stack().depth);

  await both(w, 'typing', async (m) => {
    await w.keys(['1', '2', '3', 'ENTER']); ok(w.level1().text === '123', m + ': 123 ENTER', w.level1());
    await w.type(m === 'RPN' ? '2 3 +' : '2+3', true); ok(w.level1().text === '5', m + (m === 'RPN' ? ': typed 2 3 +' : ': typed 2+3 ENTER'), w.level1());
  });

  await both(w, 'paste', async (m) => {
    w.send({ cmd: 'paste', kind: 'number', value: '-1.25E-3' }); await w.settle(); ok(w.level1().text === '-0.00125', m + ': paste -1.25E-3', w.level1().text);
    w.send({ cmd: 'paste', kind: 'matrix', value: [['1.5', '2'], ['3', '-4']] }); await w.settle();
    ok(w.level1().kind === 'Matrix' && JSON.stringify(w.level1().cells) === JSON.stringify([['1.5', '2.'], ['3.', '-4.']]) || JSON.stringify(w.level1().cells) === JSON.stringify([['1.5', '2'], ['3', '-4']]), m + ': paste Excel cells as a matrix', w.level1());
    const long = 'Text longer than thirty characters goes in through the SD card, any length: ' + 'x'.repeat(300);
    w.send({ cmd: 'paste', kind: 'text', value: long }); await w.settle(); ok(w.level1().kind === 'String' && w.level1().string === long, m + ': paste a long text as a string', w.level1().kind);
    // a program as the 50g takes it in each mode: RPN « 1 2 + », Algebraic « 1+2 » (HP's firmware rejects « 1 2 + »
    // in Algebraic mode with Invalid Syntax, as a real 50g does)
    const prog = m === 'RPN' ? '\u00ab 1 2 + \u00bb' : '\u00ab 1+2 \u00bb';
    const longProg = m === 'RPN' ? '\u00ab 1 2 3 4 5 6 7 8 9 10 11 12 + + + + + + + + + + + \u00bb' : '\u00ab 1+2+3+4+5+6+7+8+9+10+11+12 \u00bb';
    w.send({ cmd: 'paste', kind: 'object', value: prog }); await w.settle(); ok(w.level1().kind === 'Program', m + ': paste a short program', w.level1().kind);
    w.send({ cmd: 'paste', kind: 'object', value: longProg }); await w.settle(); ok(w.level1().kind === 'Program', m + ': paste a long program (through the card)', w.level1().kind);
    await w.type(m === 'RPN' ? 'EVAL' : 'EVAL(ANS(1))', true); ok(w.level1().text === (m === 'RPN' ? '78' : '78'), m + ': the pasted program runs: 1 to 12 summed is 78', w.level1().text);
  });

  await both(w, 'copy', async (m) => {
    w.send({ cmd: 'paste', kind: 'object', value: m === 'RPN' ? '\u00ab 1 2 + \u00bb' : '\u00ab 1+2 \u00bb' }); await w.settle();
    const before = w.stack(20).depth;
    w.send({ cmd: 'copy1' }); const c = await w.wait((x) => x.type === 'copied'); await w.settle();
    ok(c.text && (m === 'RPN' ? /1 2 \+/ : /1\+2/).test(c.text), m + ': copy writes out a program with the 50g\u2019s decompiler', c.text);
    ok(w.stack(20).depth === before, m + ': the stack is as it was after the copy', [before, w.stack(20).depth]);
  });

  // files onto the card, into memory, and back
  await both(w, 'files', async (m) => {
    const name = m === 'RPN' ? 'NOTE R.TXT' : 'NOTE A.TXT', body = '"Loaded from a file in ' + m + '"';
    w.send({ cmd: 'load', name, bytes: new TextEncoder().encode(body), intoMemory: true });
    const t = await w.wait((x) => x.type === 'transfer'); await w.settle();
    ok(t.ok, m + ': load a file onto the card', t.text);
    const card = w.host().card();
    ok(FAT.list(card).some((f) => f.name === name), m + ': the file is on the card', FAT.list(card).map((f) => f.name));
    // into memory: the variable has the file's text (a string)
    await w.type(m === 'RPN' ? "'NOTE" + m[0] + "' RCL" : 'RCL(NOTE' + m[0] + ')', true);
    ok(w.level1().kind === 'String', m + ': stored in the current directory as NOTE' + m[0], w.level1());
  });
  // the calculator writes to the card; the page reads it
  await w.keys(['ON']); if (w.algebraic()) await w.keys(['MODE', '+/-', 'F6']);      // RPN
  ok(!w.algebraic(), 'RPN for the card writes');
  await w.type('42 :3:"FROMCALC" STO', true);
  const files = FAT.list(w.host().card());
  const fc = files.find((f) => f.short === 'FROMCALC');
  ok(!!fc, 'the calculator stored 42 on the card as FROMCALC', files.map((f) => f.short));
  if (fc) { const d = FAT.read(w.host().card(), 'FROMCALC'); ok(String.fromCharCode(...d.subarray(0, 8)) === 'HPHP49-X', 'it is an HP 49/50 binary file (HPHP49-X)', String.fromCharCode(...d.subarray(0, 8))); }

  // level 1 as an HP file
  await w.type('2 100 ^', true);
  w.send({ cmd: 'saveobj' }); const o = await w.wait((x) => x.type === 'object');
  ok(String.fromCharCode(...o.bytes.subarray(0, 8)) === 'HPHP49-X' && o.kind === 'Integer', 'save level 1 as an HP file', [o.kind, o.bytes.length]);

  // the printer: flag -34 clear, PRLCD
  await w.type('-34 CF PRLCD', true);
  const lines = []; for (let i = 0; i < 400 && lines.length < 10; i++) { await w.sleep(100); let p; while ((p = w.msgs.find((x) => x.type === 'print'))) { w.msgs.splice(w.msgs.indexOf(p), 1); lines.push(p); } }
  ok(lines.length === 10 && lines.every((l) => l.gfx && l.gfx.length === 131), 'PRLCD prints the display: 10 lines of 131 columns', lines.map((l) => l.gfx && l.gfx.length));
  ok(w.host().printerErrors() === 0, 'no infrared frame failed its check bits', w.host().printerErrors());

  // the beeper: BEEP (440 Hz, 0.3 s) is heard at the timer's pitch, about 0.3 s
  w.msgs.splice(0, w.msgs.length);
  await w.type('440 .3 BEEP', true); await w.sleep(800);
  const ev = [].concat(...w.msgs.filter((x) => x.type === 'sound').map((x) => x.events));
  const on = ev.find((e) => e.hz > 0), off = on && ev.find((e) => e.hz === 0 && e.t > on.t);
  ok(on && Math.abs(on.hz - 440) / 440 < 0.03, 'BEEP 440 Hz plays within 3% of 440 Hz', on && on.hz);
  ok(on && off && Math.abs((off.t - on.t) / 1e6 - 0.3) < 0.03, 'BEEP for 0.3 s lasts 0.3 s', on && off && (off.t - on.t) / 1e6);

  // backup and restore: the stack comes back
  await w.type('"KEEP ME"', true);
  w.send({ cmd: 'backup' }); const bk = await w.wait((x) => x.type === 'backup');
  await w.keys(['BKSP']);
  w.send({ cmd: 'restore', files: bk.files }); await w.wait((x) => x.type === 'toast' && /restored/.test(x.text)); await w.settle();
  ok(w.level1() && w.level1().string === 'KEEP ME', 'a restored backup has the stack it was saved with', w.level1());

  // the self-test: known answers on a separate calculator
  w.send({ cmd: 'selftest' }); const st = await w.wait((x) => x.type === 'selftest', 180000);
  ok(st.results.every((r) => r.ok), 'the self-test\u2019s known answers are all right', st.results.filter((r) => !r.ok));

  // clearing memory: the stack is empty, the card keeps its files
  const nFiles = FAT.list(w.host().card()).length;
  w.send({ cmd: 'reset' }); await w.wait((x) => x.type === 'state'); await w.settle();
  ok(w.stack().depth === 0, 'Clear memory empties the stack', w.stack().depth);
  ok(FAT.list(w.host().card()).length === nFiles, 'and the SD card keeps its files, as a card does', [nFiles, FAT.list(w.host().card()).length]);

  w.stop();
  console.log((fail ? 'FAIL ' : 'PASS ') + pass + ' passed, ' + fail + ' failed');
  process.exit(fail ? 1 : 0);
})().catch((e) => { console.error('FAIL', e); process.exit(1); });
