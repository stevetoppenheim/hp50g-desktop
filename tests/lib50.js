// lib50.js: libraries, as a 50g user makes and installs them (HP 49g+/48gII Advanced User's Reference: CRLIB, $ROMID,
// $TITLE, $VISIBLE, $CONFIG, with the development library attached: 256 ATTACH; $ROMID from 769 to 1791; STO to a port; a warm start attaches it), on firmware 2.15 through the page's own worker:
// a library built with the 50g's CRLIB, stored in port 0 and in port 2 (flash), attached after ON+F3, its command run,
// its file saved (HPHP49) and loaded back from the SD card on a fresh calculator, where it installs and runs too.
//   node tests/lib50.js
'use strict';
const { startWorker } = require('./worker50host.js');
let pass = 0, fail = 0;
const check = (what, ok, got) => { console.log((ok ? 'PASS ' : 'FAIL ') + what + (ok ? '' : ' -> ' + JSON.stringify(got))); ok ? pass++ : fail++; };
const top = (w) => { const l = w.level1(); return l ? l.text : null; };
(async () => {
  let w = await startWorker({ clockMs: 1766000000000 });
  await w.settle();
  await w.keys(['MODE', '+/-', 'F6']);                                  // RPN
  // a directory holding the library's parts, as the AUR describes
  await w.type("'LIBSRC' CRDIR LIBSRC");
  w.send({ cmd: 'paste', kind: 'object', value: '\u00ab \u2192 r \u00ab r SQ \u03c0 * \u2192NUM \u00bb \u00bb' }); await w.settle(800);   // a program with a program inside, pasted
  await w.type("'CAREA' STO");
  await w.type("1234 '$ROMID' STO \"CIRCLE LIB\" '$TITLE' STO { CAREA } '$VISIBLE' STO 1 '$CONFIG' STO");
  await w.type('256 ATTACH');                                            // CRLIB is in the development library, 256 (AUR 6-6),
  await w.type('CRLIB');                                                 // on a line of its own (a line is compiled before it runs)
  const lib = w.level1();
  check('CRLIB builds a library from the directory', lib && lib.kind === 'Library', lib);
  // saved as an HP 49/50 file, for the second calculator
  w.send({ cmd: 'saveobj' }); const file = await w.wait((m) => m.type === 'object');
  check('the library saves as an HP 49/50 binary file', file && Buffer.from(file.bytes.slice(0, 8)).toString('latin1') === 'HPHP49-X', file && Buffer.from(file.bytes.slice(0, 8)).toString('latin1'));
  await w.type('0 STO UPDIR');                                           // into port 0
  await w.keys([['ON', 'F3']]); await w.settle(2000);                    // warm start: libraries are attached
  if (w.algebraic()) await w.keys(['MODE', '+/-', 'F6']);
  await w.type('2 CAREA');
  check('port 0, after a warm start (ON+F3): the library is attached and CAREA runs: 2 CAREA is 12.5663706144', top(w) === '12.5663706144', top(w));
  // from the SD card on a fresh calculator, into port 2 (flash), as a library from hpcalc.org would go
  w.stop();
  w = await startWorker({ clockMs: 1766000000000 });
  await w.settle();
  await w.keys(['MODE', '+/-', 'F6']);
  w.send({ cmd: 'load', name: 'CIRCLE.LIB', bytes: new Uint8Array(file.bytes), intoMemory: false }); await w.settle();
  await w.type(':3:"CIRCLE.LIB" RCL');
  check('a fresh 50g: the file from the SD card recalls as a library', w.level1() && w.level1().kind === 'Library', w.level1());
  await w.type('2 STO');
  await w.keys([['ON', 'F3']]); await w.settle(3000);
  if (w.algebraic()) await w.keys(['MODE', '+/-', 'F6']);
  await w.type('3 CAREA');
  check('port 2 (flash), after a warm start: attached, and 3 CAREA is 28.2743338823', top(w) === '28.2743338823', top(w));
  w.stop();
  console.log((fail ? 'FAIL ' : 'PASS ') + pass + ' passed, ' + fail + ' failed');
  process.exit(fail ? 1 : 0);
})().catch((e) => { console.log('FAIL', e.stack); process.exit(1); });
