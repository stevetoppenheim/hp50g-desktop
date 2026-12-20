// fat50.js: the 50g's virtual SD card, a FAT16 volume held in memory (the HP 50g reads FAT16 and FAT32 cards; HP's
// Quick Start Guide calls the SD card the quickest way to move files). Files in the root folder, with long names.
// CryptSecure (Opey's IT), GPL-2.0-or-later. Works in the page, a Worker and Node.
(function (root) {
  'use strict';
  const SEC = 512;

  // a blank card: size in MB (8 by default), FAT16 without a partition table, one sector a cluster
  function format(mb, label) {
    const total = (mb || 8) * 2048;
    if (total > 65535) throw new Error('card too large for this format');
    const img = new Uint8Array(total * SEC), v = new DataView(img.buffer);
    const rootEntries = 512, rootSecs = rootEntries * 32 / SEC, spc = 1;
    let fatSecs = 1;
    for (;;) { const clusters = Math.floor((total - 1 - 2 * fatSecs - rootSecs) / spc); const need = Math.ceil((clusters + 2) * 2 / SEC); if (need <= fatSecs) break; fatSecs = need; }
    img.set([0xEB, 0x3C, 0x90], 0); img.set(enc('MSWIN4.1', 8), 3);
    v.setUint16(11, SEC, true); img[13] = spc; v.setUint16(14, 1, true); img[16] = 2;
    v.setUint16(17, rootEntries, true); v.setUint16(19, total, true); img[21] = 0xF8;
    v.setUint16(22, fatSecs, true); v.setUint16(24, 32, true); v.setUint16(26, 2, true);
    img[36] = 0x80; img[38] = 0x29; v.setUint32(39, 0x50C0FFEE, true);
    img.set(enc((label || 'HP50G').toUpperCase(), 11), 43); img.set(enc('FAT16', 8), 54);
    img[510] = 0x55; img[511] = 0xAA;
    for (let f = 0; f < 2; f++) { const o = (1 + f * fatSecs) * SEC; v.setUint16(o, 0xFFF8, true); v.setUint16(o + 2, 0xFFFF, true); }
    return img;
  }
  function enc(s, n) { const b = new Uint8Array(n).fill(0x20); for (let i = 0; i < Math.min(n, s.length); i++) b[i] = s.charCodeAt(i) & 0x7f; return b; }

  function geo(img) {
    const v = new DataView(img.buffer, img.byteOffset, img.byteLength);
    if (v.getUint16(11, true) !== SEC || img[510] !== 0x55 || img[511] !== 0xAA) throw new Error('not a FAT card');
    const spc = img[13], res = v.getUint16(14, true), nf = img[16], re = v.getUint16(17, true);
    const total = v.getUint16(19, true) || v.getUint32(32, true), fs = v.getUint16(22, true);
    if (!fs) throw new Error('FAT32 cards are not supported here: format the card in the calculator as FAT16 or use a new card');
    const rootOff = (res + nf * fs) * SEC, dataOff = rootOff + re * 32;
    const clusters = Math.floor((total * SEC - dataOff) / (spc * SEC));
    return { v, spc, res, nf, fs, re, rootOff, dataOff, clusters, csize: spc * SEC };
  }
  const fatGet = (g, c) => g.v.getUint16(g.res * SEC + c * 2, true);
  const fatSet = (g, c, x) => { for (let f = 0; f < g.nf; f++) g.v.setUint16((g.res + f * g.fs) * SEC + c * 2, x, true); };
  const clusterOff = (g, c) => g.dataOff + (c - 2) * g.csize;

  // the files in the root folder: [{ name, size, short, entry }]
  function list(img) {
    const g = geo(img), out = []; let lfn = [];
    for (let i = 0; i < g.re; i++) {
      const o = g.rootOff + i * 32, first = img[o];
      if (first === 0) break;
      if (first === 0xE5) { lfn = []; continue; }
      const attr = img[o + 11];
      if (attr === 0x0F) { lfn.unshift(lfnPart(img, o)); continue; }
      if (attr & 0x18) { lfn = []; continue; }               // volume label, folder
      const base = txt(img, o, 8), ext = txt(img, o + 8, 3), short = ext ? base + '.' + ext : base;
      out.push({ name: lfn.length ? lfn.join('') : short, short, size: g.v.getUint32(o + 28, true), entry: i });
      lfn = [];
    }
    return out;
  }
  function txt(img, o, n) { let s = ''; for (let i = 0; i < n; i++) s += String.fromCharCode(img[o + i]); return s.replace(/ +$/, ''); }
  function lfnPart(img, o) {
    let s = ''; const at = [1, 3, 5, 7, 9, 14, 16, 18, 20, 22, 24, 28, 30];
    for (const p of at) { const c = img[o + p] | (img[o + p + 1] << 8); if (c === 0 || c === 0xFFFF) break; s += String.fromCharCode(c); }
    return s;
  }
  function find(img, name) { const u = name.toUpperCase(); return list(img).find((f) => f.name.toUpperCase() === u || f.short === u); }

  function read(img, name) {
    const f = find(img, name); if (!f) return null;
    const g = geo(img), o = g.rootOff + f.entry * 32, out = new Uint8Array(f.size);
    let c = g.v.getUint16(o + 26, true), n = 0;
    while (n < f.size && c >= 2 && c < 0xFFF8) {
      const k = Math.min(g.csize, f.size - n); out.set(img.subarray(clusterOff(g, c), clusterOff(g, c) + k), n); n += k; c = fatGet(g, c);
    }
    return out;
  }

  function remove(img, name) {
    const f = find(img, name); if (!f) return false;
    const g = geo(img), o = g.rootOff + f.entry * 32;
    let c = g.v.getUint16(o + 26, true);
    while (c >= 2 && c < 0xFFF8) { const nx = fatGet(g, c); fatSet(g, c, 0); c = nx; }
    img[o] = 0xE5;
    for (let i = f.entry - 1; i >= 0 && img[g.rootOff + i * 32 + 11] === 0x0F && img[g.rootOff + i * 32] !== 0xE5; i--) img[g.rootOff + i * 32] = 0xE5;
    return true;
  }

  // a short name for a long one: BASE~N.EXT, unique in the folder
  function shortName(name, taken) {
    const dot = name.lastIndexOf('.');
    const clean = (s) => s.toUpperCase().replace(/[^A-Z0-9!#$%&'()\-@^_`{}~]/g, '');
    const base = clean(dot > 0 ? name.slice(0, dot) : name) || 'FILE', ext = clean(dot > 0 ? name.slice(dot + 1) : '').slice(0, 3);
    const fits = base.length <= 8 && (dot > 0 ? name.slice(dot + 1) : '').length <= 3 && name.toUpperCase() === (ext ? base + '.' + ext : base);
    if (fits && !taken.has(name.toUpperCase())) return { base, ext, lossy: false };
    for (let n = 1; n < 1000000; n++) { const t = '~' + n, b = base.slice(0, 8 - t.length) + t; if (!taken.has(ext ? b + '.' + ext : b)) return { base: b, ext, lossy: true }; }
    throw new Error('too many similar names');
  }

  // writes (or replaces) a file in the root folder
  function write(img, name, data, when) {
    if (!name || /[\\/:*?"<>|]/.test(name)) throw new Error('not a valid file name: ' + name);
    remove(img, name);
    const g = geo(img);
    const need = Math.max(1, Math.ceil(data.length / g.csize)), chain = [];
    for (let c = 2; c < g.clusters + 2 && chain.length < need; c++) if (fatGet(g, c) === 0) chain.push(c);
    if (chain.length < need) throw new Error('the card is full');
    const taken = new Set(list(img).map((f) => f.short));
    const sn = shortName(name, taken);
    const nEnt = sn.lossy ? Math.ceil(name.length / 13) + 1 : 1;
    let start = -1;
    for (let i = 0, run = 0; i < g.re; i++) {
      const b = img[g.rootOff + i * 32];
      if (b === 0 || b === 0xE5) { run++; if (run === nEnt) { start = i - nEnt + 1; break; } } else run = 0;
    }
    if (start < 0) throw new Error('the card\'s folder is full');
    chain.forEach((c, i) => { fatSet(g, c, i + 1 < chain.length ? chain[i + 1] : 0xFFFF); const o = clusterOff(g, c); img.fill(0, o, o + g.csize); img.set(data.subarray(i * g.csize, Math.min(data.length, (i + 1) * g.csize)), o); });
    const sfn = new Uint8Array(11); sfn.set(enc(sn.base, 8), 0); sfn.set(enc(sn.ext, 3), 8);
    let sum = 0; for (let i = 0; i < 11; i++) sum = (((sum & 1) << 7) + (sum >> 1) + sfn[i]) & 0xFF;
    const parts = nEnt - 1, at = [1, 3, 5, 7, 9, 14, 16, 18, 20, 22, 24, 28, 30];
    for (let p = 0; p < parts; p++) {
      const o = g.rootOff + (start + parts - 1 - p) * 32; img.fill(0, o, o + 32);
      img[o] = (p + 1) | (p === parts - 1 ? 0x40 : 0); img[o + 11] = 0x0F; img[o + 13] = sum;
      for (let k = 0; k < 13; k++) { const i = p * 13 + k; const c = i < name.length ? name.charCodeAt(i) : i === name.length ? 0 : 0xFFFF; img[o + at[k]] = c & 0xFF; img[o + at[k] + 1] = c >> 8; }
    }
    const o = g.rootOff + (start + parts) * 32; img.fill(0, o, o + 32); img.set(sfn, o); img[o + 11] = 0x20;
    const d = when || new Date();
    const time = (d.getHours() << 11) | (d.getMinutes() << 5) | (d.getSeconds() >> 1), date = ((d.getFullYear() - 1980) << 9) | ((d.getMonth() + 1) << 5) | d.getDate();
    for (const p of [14, 22]) g.v.setUint16(o + p, time, true);
    for (const p of [16, 18, 24]) g.v.setUint16(o + p, date, true);
    g.v.setUint16(o + 26, chain[0], true); g.v.setUint32(o + 28, data.length, true);
    if (data.length === 0) { fatSet(g, chain[0], 0); g.v.setUint16(o + 26, 0, true); }
  }

  function free(img) { const g = geo(img); let n = 0; for (let c = 2; c < g.clusters + 2; c++) if (fatGet(g, c) === 0) n++; return n * g.csize; }

  const API = { format, list, read, write, remove, free };
  if (typeof module !== 'undefined' && module.exports) module.exports = API; else root.FAT50 = API;
})(typeof self !== 'undefined' ? self : this);
