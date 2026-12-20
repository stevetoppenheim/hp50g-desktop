// units50.js: units as the stack panel shows them and Ctrl+C copies them (app/objects50.js), checked against the 50g's
// own writing of each (->STR), in RPN and Algebraic mode: prefixes, products, quotients, powers, and units with a
// degree sign. The page writes units itself (no ->STR), so the two must agree.   node tests/units50.js
'use strict';
const { startWorker } = require('./worker50host.js');
let pass = 0, fail = 0;
const check = (what, ok, got) => { console.log((ok ? 'PASS ' : 'FAIL ') + what + (ok ? '' : ' -> ' + JSON.stringify(got))); ok ? pass++ : fail++; };
const UNITS = ['3.5_km', '2_m/s', '1_m^2', '5_N*m', '9.81_m/s^2', '1_kg*m^2/s^2', '1_mph', '1.5_kW*h', '60_rpm', '1_m^3', '-2.5_cm'];
(async () => {
  const w = await startWorker({ clockMs: 1766000000000 });
  await w.settle();
  for (const mode of ['RPN', 'Algebraic']) {
    if (mode === 'RPN') await w.keys(['MODE', '+/-', 'F6']);
    else await w.keys(['MODE', '+/-', 'F6']);
    for (const u of UNITS) {
      await w.type(u);
      const l = w.level1();
      w.send({ cmd: 'copy1' }); let hp = (await w.wait((m) => m.type === 'copied')).text; await w.settle();
      hp = hp === null ? null : hp.replace(/^'|'$/g, '');
      check(mode + ': ' + u + ' shown and copied as the 50g writes it (' + hp + ')', l && l.kind === 'Unit' && l.text === hp, [l && l.kind, l && l.text, hp]);
    }
  }
  // a degree sign is not on the keyboard (CHARS on the 50g): pasted, it goes through the SD card and arrives
  for (const mode of ['RPN', 'Algebraic']) {
    await w.keys(['MODE', '+/-', 'F6']);
    w.send({ cmd: 'paste', kind: 'object', value: '25_\u00b0C' }); await w.settle(800);
    w.send({ cmd: 'copy1' }); const hp = (await w.wait((m) => m.type === 'copied')).text; await w.settle();
    check(mode + ': 25_\u00b0C pasted arrives with its degree sign (' + hp + ')', w.level1().kind === 'Unit' && w.level1().text === '25_\u00b0C' && String(hp).replace(/'/g, '') === '25_\u00b0C', [w.level1(), hp]);
  }
  // the euro: character 160 on the 49/50 (the 48 had a no-break space there); a price in euros pastes and copies back
  await w.keys(['MODE', '+/-', 'F6']);
  if (w.algebraic()) await w.keys(['MODE', '+/-', 'F6']);
  w.send({ cmd: 'paste', kind: 'text', value: 'Total \u20ac 12' }); await w.settle(800);
  check('a string with the euro sign pastes and reads back as the euro (character 160)', w.level1().kind === 'String' && w.level1().string === 'Total \u20ac 12', w.level1());
  await w.type('DUP 7 7 SUB NUM');
  check('and the 50g holds it as character 160', w.level1().text === '160', w.level1());
  w.stop();
  console.log((fail ? 'FAIL ' : 'PASS ') + pass + ' passed, ' + fail + ' failed');
  process.exit(fail ? 1 : 0);
})().catch((e) => { console.log('FAIL', e.stack); process.exit(1); });
