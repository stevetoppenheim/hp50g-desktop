// worker50host.js: runs the page's worker (app/engine-worker50.js and the scripts the extension's worker.js imports,
// in the same order) in Node, with the browser's messaging replaced by a queue, so the tests drive exactly the code the
// page runs: keys, paste, copy, files, the printer, the beeper, backups. The engine and firmware come from engine/ and
// rom/ (the flash image as scripts/build.py makes it).
'use strict';
const fs = require('fs'), path = require('path'), vm = require('vm'), { execFileSync } = require('child_process');
const ROOT = path.join(__dirname, '..');
const WORKER = ['engine-host50.js', 'objects50.js', 'fat50.js', 'keymap50.js', 'layout50.js', 'engine-worker50.js'];

function flash() {
  return execFileSync('python3', ['-c', 'import sys; sys.path.insert(0, "scripts"); import build; sys.stdout.buffer.write(build.flash_image())'], { cwd: ROOT, maxBuffer: 4 << 20 });
}

// opts.state: a saved state (as the page keeps it), opts.speed, opts.clockMs
async function startWorker(opts = {}) {
  const msgs = [], waiters = [];
  const files = { 'hp50g.wasm': fs.readFileSync(path.join(ROOT, 'engine/hp50g.wasm')), 'flash-50g.bin': opts.flash || flash() };
  const ctx = {
    console, performance, setTimeout, clearTimeout, atob, btoa, Response, Blob, DecompressionStream, TextEncoder, TextDecoder,
    WebAssembly, Uint8Array, Promise, Date: opts.clockMs ? class extends Date { constructor(...a) { if (a.length) super(...a); else super(opts.clockMs); } static now() { return opts.clockMs; } } : Date,
    fetch: async (u) => ({ arrayBuffer: async () => files[u].buffer.slice(files[u].byteOffset, files[u].byteOffset + files[u].byteLength) }),
    postMessage: (m) => { msgs.push(m); for (const w of waiters.slice()) if (w.test(m)) { waiters.splice(waiters.indexOf(w), 1); w.res(m); } }
  };
  ctx.self = ctx;
  vm.createContext(ctx);
  for (const f of WORKER) vm.runInContext(fs.readFileSync(path.join(ROOT, 'app', f), 'utf8'), ctx, { filename: f });
  const send = (m) => ctx.onmessage({ data: m });
  const wait = (test, ms = 60000) => new Promise((res, rej) => {
    const found = msgs.find(test); if (found) { msgs.splice(msgs.indexOf(found), 1); res(found); return; }
    const w = { test: (m) => { if (test(m)) { msgs.splice(msgs.indexOf(m), 1); return true; } return false; }, res };
    waiters.push(w); setTimeout(() => { const i = waiters.indexOf(w); if (i >= 0) { waiters.splice(i, 1); rej(new Error('timed out waiting')); } }, ms);
  });
  send({ cmd: 'init', wasmUrl: 'hp50g.wasm', flashUrl: 'flash-50g.bin', speed: opts.speed === undefined ? 0 : opts.speed, state: opts.state || null, localized: { dot: '.', sep: ',' } });
  await wait((m) => m.type === 'ready' || m.type === 'fatal', 120000).then((m) => { if (m.type === 'fatal') throw new Error(m.text); });
  const w = {
    ctx, msgs, send, wait,
    sleep: (ms) => new Promise((r) => setTimeout(r, ms)),
    // waits until typing has finished and the calculator has been asleep (waiting for a key) for a moment
    async settle(ms = 400) {
      for (let i = 0; i < 600; i++) {
        await w.sleep(50);
        const host = vm.runInContext('host', ctx), q = vm.runInContext('keyEvents.length + (keyWait ? 1 : 0)', ctx);
        if (!q && host.sleeping()) { await w.sleep(ms); if (vm.runInContext('keyEvents.length', ctx) === 0 && host.sleeping()) return; }
      }
      throw new Error('the calculator did not settle');
    },
    keys: async (list) => { w.send({ cmd: 'keys', keys: list }); await w.settle(); },
    type: async (text, enter = true) => { w.send({ cmd: 'type', text, enter }); await w.settle(); },
    stack(n = 8) { const R = vm.runInContext('reader', ctx); return R.stack(vm.runInContext('fmt', ctx), n); },
    level1() { const s = w.stack(1); return s.depth > 0 ? s.levels[0] : null; },
    algebraic() { return vm.runInContext('reader', ctx).algebraic(); },
    host: () => vm.runInContext('host', ctx),
    stop() { vm.runInContext('clearTimeout(timer); host = null;', ctx); }
  };
  return w;
}
module.exports = { startWorker, flash, ROOT };
