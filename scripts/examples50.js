// examples50.js STEPS: runs the user guide's worked examples on the calculator (firmware 2.15 through the page's own
// worker, in RPN, as the guide keys them) and prints each answer as the page copies it (the 50g's own writing for
// algebraics, programs and lists). STEPS is a JSON list, one list of steps per example; a step is a key name, a chord
// (an array of key names held together), or "type:TEXT" (typed as on the keyboard, without ENTER).
//   node scripts/examples50.js '[["type:6","ENTER","type:7","*"]]'
'use strict';
const path = require('path');
const { startWorker } = require(path.join(__dirname, '..', 'tests', 'worker50host.js'));
(async () => {
  const examples = JSON.parse(process.argv[2]);
  const w = await startWorker({ clockMs: 1766000000000 });
  await w.settle();
  await w.keys(['MODE', '+/-', 'F6']);                                   // RPN, as the guide's examples are keyed
  const out = [];
  for (const steps of examples) {
    await w.keys(['RSHIFT', 'BKSP']);                                    // CLEAR: each example on an empty stack
    for (const s of steps) {
      if (typeof s === 'string' && s.startsWith('type:')) await w.type(s.slice(5), false);
      else await w.keys([s]);
    }
    w.send({ cmd: 'copy1' }); const m = await w.wait((x) => x.type === 'copied'); await w.settle();
    const l = w.level1();
    let t = m.text !== null && m.text !== undefined ? m.text : (l ? l.text : '');
    out.push(String(t).replace(/^'(.*)'$/s, '$1').replace(/\s*\n\s*/g, ' ').trim());
  }
  w.stop();
  process.stdout.write(JSON.stringify(out));
  process.exit(0);
})().catch((e) => { console.error(e.stack); process.exit(1); });
