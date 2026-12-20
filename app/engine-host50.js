// engine-host50.js: runs the HP 50g engine (engine/hp50g.wasm: an ARM920T interpreter with x49gp's S3C2410
// peripherals) with HP's firmware 2.15, in a Worker or in Node. The page calls run() once per display frame with the
// time that passed; the calculator's clock advances by that much, sleeping when the calculator sleeps.
(function (root) {
  'use strict';
  function makeWasi(files, getMem, opts) {
    const fds = new Map([[3, { dir: true }]]);
    let nextFd = 4;
    const EBADF = 8, ENOENT = 44, OK = 0;
    const dv = () => new DataView(getMem().buffer);
    const u8 = () => new Uint8Array(getMem().buffer);
    const str = (p, n) => new TextDecoder().decode(u8().subarray(p, p + n));
    const norm = (p) => p.replace(/^\/+/, '').replace(/^\.\//, '');
    return {
      fd_prestat_get(fd, out) { if (fd !== 3) return EBADF; const v = dv(); v.setUint8(out, 0); v.setUint32(out + 4, 1, true); return OK; },
      fd_prestat_dir_name(fd, p, n) { if (fd !== 3) return EBADF; u8()[p] = 47; return OK; },
      fd_fdstat_get(fd, out) {
        const v = dv(); const f = fds.get(fd);
        v.setUint8(out, fd < 3 ? 2 : f && f.dir ? 3 : 4); v.setUint16(out + 2, 0, true);
        v.setBigUint64(out + 8, 0xffffffffffffffffn, true); v.setBigUint64(out + 16, 0xffffffffffffffffn, true);
        return fd < 3 || f ? OK : EBADF;
      },
      fd_fdstat_set_flags() { return OK; },
      path_open(dirfd, dirflags, p, n, oflags, rb, ri, fdflags, out) {
        const name = norm(str(p, n));
        if (!files.has(name)) { if (oflags & 1) files.set(name, new Uint8Array(0)); else return ENOENT; }
        if (oflags & 8) files.set(name, new Uint8Array(0));
        const fd = nextFd++; fds.set(fd, { name, pos: (fdflags & 1) ? files.get(name).length : 0 });
        dv().setUint32(out, fd, true); return OK;
      },
      fd_read(fd, iovs, n, out) {
        const f = fds.get(fd); if (!f || f.dir) return EBADF;
        const data = files.get(f.name) || new Uint8Array(0), v = dv(), m = u8(); let total = 0;
        for (let i = 0; i < n; i++) {
          const ptr = v.getUint32(iovs + i * 8, true), len = v.getUint32(iovs + i * 8 + 4, true);
          const chunk = data.subarray(f.pos, Math.min(data.length, f.pos + len));
          m.set(chunk, ptr); f.pos += chunk.length; total += chunk.length; if (chunk.length < len) break;
        }
        v.setUint32(out, total, true); return OK;
      },
      fd_write(fd, iovs, n, out) {
        const v = dv(), m = u8(); let total = 0;
        for (let i = 0; i < n; i++) {
          const ptr = v.getUint32(iovs + i * 8, true), len = v.getUint32(iovs + i * 8 + 4, true);
          if (fd >= 4) {
            const f = fds.get(fd); if (!f) return EBADF;
            let data = files.get(f.name);
            if (f.pos + len > data.length) { const g = new Uint8Array(Math.max(f.pos + len, data.length * 2)); g.set(data); data = g.subarray(0, f.pos + len); files.set(f.name, data); }
            data.set(m.subarray(ptr, ptr + len), f.pos); f.pos += len;
          }
          total += len;
        }
        v.setUint32(out, total, true); return OK;
      },
      // the machine's memories are flushed on save (flash.c, sram.c): already in memory here
      fd_sync(fd) { return fds.get(fd) ? OK : EBADF; },
      fd_datasync(fd) { return fds.get(fd) ? OK : EBADF; },
      // positioned reads and writes, for the machine's memories (shim.c)
      fd_pread(fd, iovs, n, off, out) {
        const f = fds.get(fd); if (!f || f.dir) return EBADF;
        const data = files.get(f.name) || new Uint8Array(0), v = dv(), m = u8(); let pos = Number(off), total = 0;
        for (let i = 0; i < n; i++) {
          const ptr = v.getUint32(iovs + i * 8, true), len = v.getUint32(iovs + i * 8 + 4, true);
          const chunk = data.subarray(Math.min(pos, data.length), Math.min(data.length, pos + len));
          m.set(chunk, ptr); pos += chunk.length; total += chunk.length; if (chunk.length < len) break;
        }
        v.setUint32(out, total, true); return OK;
      },
      fd_pwrite(fd, iovs, n, off, out) {
        const f = fds.get(fd); if (!f || f.dir) return EBADF;
        const v = dv(), m = u8(); let pos = Number(off), total = 0;
        for (let i = 0; i < n; i++) {
          const ptr = v.getUint32(iovs + i * 8, true), len = v.getUint32(iovs + i * 8 + 4, true);
          let data = files.get(f.name);
          if (pos + len > data.length) { const g = new Uint8Array(pos + len); g.set(data); data = g; files.set(f.name, data); }
          data.set(m.subarray(ptr, ptr + len), pos); pos += len; total += len;
        }
        v.setUint32(out, total, true); return OK;
      },
      fd_seek(fd, off, whence, out) {
        const f = fds.get(fd); if (!f || f.dir) return EBADF;
        const len = (files.get(f.name) || []).length, o = Number(off);
        f.pos = whence === 0 ? o : whence === 1 ? f.pos + o : len + o;
        dv().setBigUint64(out, BigInt(f.pos), true); return OK;
      },
      fd_close(fd) { fds.delete(fd); return OK; },
      path_unlink_file(dirfd, p, n) { files.delete(norm(str(p, n))); return OK; },
      path_rename(fd1, p1, n1, fd2, p2, n2) { const a = norm(str(p1, n1)), b = norm(str(p2, n2)); if (!files.has(a)) return ENOENT; files.set(b, files.get(a)); files.delete(a); return OK; },
      path_remove_directory() { return OK; },
      // file sizes and folders, for x48ng's ROM loader and memory files
      path_filestat_get(dirfd, flags, p, n, out) {
        const name = norm(str(p, n)); const v = dv();
        for (let i = 0; i < 64; i += 8) v.setBigUint64(out + i, 0n, true);
        if (name === '' || name === '.') { v.setUint8(out + 16, 3); return OK; }
        if (!files.has(name)) return ENOENT;
        v.setUint8(out + 16, 4); v.setBigUint64(out + 32, BigInt(files.get(name).length), true); return OK;
      },
      fd_filestat_get(fd, out) {
        const f = fds.get(fd); const v = dv(); if (!f) return EBADF;
        for (let i = 0; i < 64; i += 8) v.setBigUint64(out + i, 0n, true);
        v.setUint8(out + 16, f.dir ? 3 : 4); if (!f.dir) v.setBigUint64(out + 32, BigInt((files.get(f.name) || []).length), true); return OK;
      },
      path_create_directory() { return OK; },
      clock_time_get(id, prec, out) { dv().setBigUint64(out, BigInt(Math.round((opts.fixedClock ? opts.fixedClock : Date.now() * 1e6))), true); return OK; },
      clock_res_get(id, out) { dv().setBigUint64(out, 1000n, true); return OK; },
      random_get(p, n) { const m = u8(); for (let i = 0; i < n; i++) m[p + i] = (Math.random() * 256) | 0; return OK; },
      args_sizes_get(a, b) { dv().setUint32(a, 0, true); dv().setUint32(b, 0, true); return OK; },
      args_get() { return OK; },
      environ_sizes_get(a, b) { dv().setUint32(a, 0, true); dv().setUint32(b, 0, true); return OK; },
      environ_get() { return OK; },
      proc_exit(code) { throw new Error('the engine stopped (exit ' + code + ')'); }
    };
  }
  function H50Host(wasm, opts) {
    opts = opts || {};
    const files = new Map();      // config, flash, sram, s3c2410-sram: the machine's memories, held in memory
    let X, mem;
    const wasi = makeWasi(files, () => mem, opts);
    const env = { js_utc_offset_west: () => (opts.utcOffsetWest !== undefined ? opts.utcOffsetWest : new Date().getTimezoneOffset() * 60) };
    const W = { wasi_snapshot_preview1: new Proxy(wasi, { get: (t, k) => t[k] || (() => { throw new Error('WASI call not provided: ' + String(k)); }) }), env };
    const CONFIG = '[x49gp]\nbasename=\n[flash]\nfilename=flash\n[sram]\nfilename=sram\n[s3c2410-sram]\nfilename=s3c2410-sram\n[s3c2410-sdi]\nfilename=sdcard\n';
    // flash: the 2-megabyte flash image (boot loader and firmware); saved: an earlier save() to resume from; card: an SD card
    // image (fat50.js) in the slot, or none
    this.start = async function (flash, saved, card) {
      const r = await WebAssembly.instantiate(wasm, W); const inst = r.instance || r;
      X = inst.exports; mem = X.memory;
      if (X._initialize) X._initialize();
      if (saved) for (const [k, v] of Object.entries(saved)) files.set(k, v.slice());
      else {
        files.set('config', new TextEncoder().encode(CONFIG));
        files.set('flash', flash.slice());
        files.set('sram', new Uint8Array(524288));
        files.set('s3c2410-sram', new Uint8Array(4096));
      }
      if (card) files.set('sdcard', card); else if (!saved) files.delete('sdcard');
      if (opts.clockMs !== undefined) X.h50_set_clock(opts.clockMs);
      const e = X.h50_init(); if (e) throw new Error('the 50g engine did not start (' + e + ')');
    };
    this.run = (usec) => X.h50_run(usec === undefined ? 16667 : usec);
    const keyIndex = new Map();
    this.keyIndex = (name) => {
      if (keyIndex.has(name)) return keyIndex.get(name);
      const b = new Uint8Array(mem.buffer, X.h50_name_buf(), 64); b.fill(0); b.set(new TextEncoder().encode(name).subarray(0, 63));
      const i = X.h50_key_find(); keyIndex.set(name, i); return i;
    };
    this.key = (name, down) => { const i = this.keyIndex(name); if (i < 0) throw new Error('no 50g key ' + name); X.h50_key(i, down ? 1 : 0); };
    this.lcd = () => new Uint8Array(mem.buffer, X.h50_lcd(), 131 * 80).slice();
    this.ann = () => Array.from(new Uint8Array(mem.buffer, X.h50_ann(), 6));
    this.on = () => !!X.h50_display_on();
    this.sleeping = () => !!X.h50_sleeping();
    this.instructions = () => X.h50_instructions();
    this.counter = (i) => X.h50_counter(i);              // taken branches (0) and data accesses (1), for the cycle model
    this.pc = () => X.h50_pc() >>> 0;
    this.reg = (i) => X.h50_reg(i) >>> 0;
    this.cpsr = () => X.h50_cpsr() >>> 0;
    this.step = () => X.h50_step();
    this.peek = (a) => X.h50_peek(a) >>> 0;
    // the beeper's changes since the last call: [{ t (microseconds since power on), hz (0: silent) }]
    this.sound = () => { const out = []; while (X.h50_sound_next()) out.push({ t: X.h50_sound_t(), hz: X.h50_sound_hz() }); return out; };
    // bytes for the HP 82240 printer since the last call
    this.printer = () => { const out = []; let b; while ((b = X.h50_printer_read()) >= 0) out.push(b); return out; };
    this.printerErrors = () => X.h50_printer_errors();
    // n nibbles of the RPL system's memory from Saturn address a (objects50.js reads the stack with it)
    this.peekBlock = (a, n) => { X.h50_nibbles(a, n); return new Uint8Array(mem.buffer, X.h50_nib_buf(), n).slice(); };
    this.save = () => { X.h50_save(); const out = {}; for (const k of ['config', 'flash', 'sram', 's3c2410-sram', 'sdcard']) if (files.has(k)) out[k] = files.get(k).slice(); return out; };
    this.card = () => files.get('sdcard');           // the card image as the calculator left it
    this.memBytes = () => mem.buffer.byteLength;
  }
  const API = { H50Host };
  if (typeof module !== 'undefined' && module.exports) module.exports = API; else root.HP50Engine = API;
})(typeof self !== 'undefined' ? self : this);
