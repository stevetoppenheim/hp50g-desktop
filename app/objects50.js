// objects50.js: reads the HP 50g stack from the calculator's memory and turns its objects into text, for the Stack
// panel, Copy (Word, Excel, email) and the tests. It only reads memory; the calculator is never changed by it.
// Made from the 48GX's objects48.js: the 50g's RPL system is the 48's, run by a Saturn emulator in the ARM firmware;
// the engine reads its memory through that emulator's page table (engine/shim/machine.c, x49gp_saturn_nibbles).
//
// Where firmware 2.15 keeps the stack (as on the 48GX): the address of level 1 at #806F8 and the end of the stack at
// #806FD; between them is one 5-nibble pointer per level and one more, the end marker. Each object starts with its
// 5-nibble prolog, which says what it is. The 49 and 50 added exact integers (ZINT), symbolic matrices and flash
// pointers to the 48's types (prologs from HP's 49g+/48gII Advanced User's Reference and the 2.15 firmware).
(function (root) {
  'use strict';
  const DSKTOP = 0x806f8, DSKEND = 0x806fd;

  // The HP 49/50 character set: 0-127 as ASCII, 128-159 HP's symbols, 160 the euro sign (the 49/50's change from the
  // 48's set: firmware 2.15 draws CHR(160) as the euro, tests/units50.js), 161-255 as ISO 8859-1.
  // character 129 is x with a bar (x̄): two code points, so the table is built by hand
  const CH = [];
  for (let i = 0; i < 128; i++) CH[i] = String.fromCharCode(i);
  const hi = ['\u2221', 'x\u0304', '\u2207', '\u221a', '\u222b', '\u03a3', '\u25b6', '\u03c0', '\u2202', '\u2264', '\u2265', '\u2260', '\u03b1', '\u2192', '\u2190', '\u2193',
    '\u2191', '\u03b3', '\u03b4', '\u03b5', '\u03b7', '\u03b8', '\u03bb', '\u03c1', '\u03c3', '\u03c4', '\u03c9', '\u0394', '\u03a0', '\u03a9', '\u25a0', '\u221e'];
  for (let i = 0; i < 32; i++) CH[128 + i] = hi[i];
  for (let i = 160; i < 256; i++) CH[i] = String.fromCharCode(i);
  CH[160] = '\u20ac';
  const fromChar = (c) => CH[c];
  const toChar = new Map(CH.map((s, i) => [s, i]));

  const P = {
    BINT: 0x02911, REAL: 0x02933, EREAL: 0x02955, CPLX: 0x02977, ECPLX: 0x0299d, CHAR: 0x029bf, ARRY: 0x029e8, LNKARRY: 0x02a0a,
    CSTR: 0x02a2c, HXS: 0x02a4e, LIST: 0x02a74, RRP: 0x02a96, SYMB: 0x02ab8, EXT: 0x02ada, TAG: 0x02afc, GROB: 0x02b1e,
    LIB: 0x02b40, BAK: 0x02b62, LIBDAT: 0x02b88, COL: 0x02d9d, CODE: 0x02dcc, IDNT: 0x02e48, LAM: 0x02e6d, ROMPTR: 0x02e92, SEMI: 0x0312b,
    ZINT: 0x02614, SYMBMAT: 0x02686, FLASHP: 0x026ac
  };
  const KIND = {
    [P.BINT]: 'System integer', [P.REAL]: 'Real number', [P.EREAL]: 'Long real', [P.CPLX]: 'Complex number', [P.ECPLX]: 'Long complex',
    [P.CHAR]: 'Character', [P.ARRY]: 'Array', [P.LNKARRY]: 'Linked array', [P.CSTR]: 'String', [P.HXS]: 'Binary integer', [P.LIST]: 'List',
    [P.RRP]: 'Directory', [P.SYMB]: 'Algebraic', [P.EXT]: 'Unit', [P.TAG]: 'Tagged', [P.GROB]: 'Graphic', [P.LIB]: 'Library',
    [P.BAK]: 'Backup', [P.LIBDAT]: 'Library data', [P.COL]: 'Program', [P.CODE]: 'Code', [P.IDNT]: 'Name', [P.LAM]: 'Local name',
    [P.ROMPTR]: 'XLIB name', [P.ZINT]: 'Integer', [P.SYMBMAT]: 'Symbolic matrix', [P.FLASHP]: 'Flash pointer'
  };

  function Reader(peekBlock) {
    // memory reads go through a small cache of 4096-nibble pages, cleared for each new read of the stack
    let pages = new Map();
    const nib = (a) => {
      a &= 0xfffff; const base = a & ~0xfff;
      let p = pages.get(base); if (!p) { p = peekBlock(base, 4096); pages.set(base, p); }
      return p[a - base];
    };
    const n5 = (a) => nib(a) | nib(a + 1) << 4 | nib(a + 2) << 8 | nib(a + 3) << 12 | nib(a + 4) << 16;
    const nN = (a, n) => { let v = 0; for (let i = n - 1; i >= 0; i--) v = v * 16 + nib(a + i); return v; };
    const fresh = () => { pages = new Map(); };

    // a real: 3 exponent nibbles (10's complement), 12 mantissa digits, a sign nibble (9 = negative)
    function real(a, ext) {
      const en = ext ? 5 : 3, mn = ext ? 15 : 12;
      let e = bcd(a, en); if (e >= Math.pow(10, en) / 2) e -= Math.pow(10, en);   // BCD, 10's complement
      let m = ''; for (let i = en + mn - 1; i >= en; i--) m += nib(a + i).toString(16);
      const neg = nib(a + en + mn) === 9;
      return { neg, digits: m, exp: e, size: en + mn + 1 };
    }
    function bcd(a, n) { let v = 0; for (let i = n - 1; i >= 0; i--) v = v * 10 + nib(a + i); return v; }

    // the length of an object in nibbles, prolog included (for walking lists and programs)
    function size(a, depth = 0) {
      const p = n5(a);
      switch (p) {
        case P.BINT: return 10;
        case P.REAL: return 21;
        case P.EREAL: return 26;
        case P.CPLX: return 37;
        case P.ECPLX: return 47;
        case P.CHAR: return 7;
        case P.ARRY: case P.LNKARRY: case P.CSTR: case P.HXS: case P.GROB: case P.LIB: case P.BAK: case P.LIBDAT: case P.CODE:
          return 5 + n5(a + 5);
        case P.IDNT: case P.LAM: return 7 + 2 * nN(a + 5, 2);
        case P.ROMPTR: return 11;
        case P.ZINT: return 5 + n5(a + 5);
        case P.FLASHP: return 12;
        case P.TAG: { const n = nN(a + 5, 2); return 7 + 2 * n + size(a + 7 + 2 * n, depth + 1); }
        case P.LIST: case P.SYMB: case P.EXT: case P.COL: case P.SYMBMAT: {
          let q = a + 5, guard = 0;
          while (n5(q) !== P.SEMI) { if (++guard > 100000 || depth > 64) return -1; const s = isObj(q) ? size(q, depth + 1) : 5; if (s <= 0) return -1; q += s; }
          return q + 5 - a;
        }
        case P.RRP: {
          // a directory: 3 nibbles (7FF when no library is attached), the offset from that field to the last entry's
          // name, then the entries: a 5-nibble offset back to the entry before, the name with its length at both
          // ends, and the object. The directory ends with its last object (checked on Goodies disk directories).
          if (nN(a + 5, 3) !== 0x7ff) return -1;
          const off = n5(a + 8);
          if (off === 0) return 18;           // empty: the offset field and a 5-nibble end marker
          const e = a + 8 + off, len = nN(e, 2), o = e + 4 + 2 * len;
          const s = isObj(o) ? size(o, depth + 1) : -1;
          return s > 0 ? o + s - a : -1;
        }
        default: return 5; // a pointer to an object elsewhere (in ROM): 5 nibbles inside a composite
      }
    }
    // inside a list or program, an entry is an object written out (it starts with a prolog) or a 5-nibble pointer to one
    const isObj = (q) => !!KIND[n5(q)];
    // a system flag (1 to 128): firmware 2.15 keeps them at #80F02, four to a nibble (found by switching between RPN and
    // Algebraic, flag -95, and confirmed by setting flag -40, the clock display: tests/flags50.js)
    const sysflag = (f) => (nib(0x80f02 + ((f - 1) >> 2)) >> ((f - 1) & 3)) & 1;
    const str = (a, n) => { let s = ''; for (let i = 0; i < n; i++) s += fromChar(nN(a + 2 * i, 2)); return s; };

    // an object as text (fmt: how numbers are written) and as rows of cells (for Excel)
    function read(a, fmt, depth = 0) {
      if (depth > 32) return { kind: 'Object', text: '\u2026' };
      let p = n5(a);
      if (!KIND[p]) {
        const t = n5(p);
        // inside a list or program, a pointer to a program or code in ROM is a built-in command (HOME, SIN...)
        if (depth > 0 && p < 0x80000 && (t === P.COL || t === P.CODE || !KIND[t])) return { kind: 'Command', text: '\u2026' };
        if (KIND[t]) { a = p; p = t; }   // a pointer to an object in ROM (built-in constants)
      }
      // inside a list or program, an entry that is not an object of these kinds is a built-in command (HOME, +...)
      if (!KIND[p] && depth > 0) return { kind: 'Command', text: '\u2026' };
      const kind = KIND[p] || 'Object';
      switch (p) {
        case P.REAL: case P.EREAL: { const r = real(a + 5, p === P.EREAL); const v = fmt.num(r); return { kind, text: v, cells: [[v]], value: r }; }
        case P.CPLX: case P.ECPLX: {
          const e = p === P.ECPLX; const x = real(a + 5, e), y = real(a + 5 + x.size, e);
          const tx = fmt.num(x), ty = fmt.num(y); return { kind, text: '(' + tx + fmt.sep + ty + ')', cells: [[fmt.cplx(tx, ty)]] };
        }
        case P.BINT: return { kind, text: '<' + n5(a + 5) + 'd>', cells: [[String(n5(a + 5))]] };
        case P.ZINT: {
          // an exact integer: its length, then decimal digits from the lowest, then a sign nibble (9: negative)
          const n = n5(a + 5) - 5; let d = '';
          if (n < 1 || n > 20000) return { kind, text: 'Integer' };
          for (let i = n - 2; i >= 0; i--) d += nib(a + 10 + i);
          d = d.replace(/^0+(?=\d)/, '') || '0';
          const t = (nib(a + 10 + n - 1) === 9 ? '-' : '') + d;
          return { kind, text: t, cells: [[t]] };
        }
        case P.CHAR: return { kind, text: fromChar(nN(a + 5, 2)), cells: [[fromChar(nN(a + 5, 2))]] };
        case P.CSTR: { const n = (n5(a + 5) - 5) >> 1; const s = str(a + 10, Math.min(n, 20000)); return { kind, text: '"' + s + '"', cells: [[s]], string: s }; }
        case P.HXS: {
          // in the calculator's base (system flags -11 and -12) and word size (flags -5 to -10 hold it less one)
          const n = Math.min(n5(a + 5) - 5, 16); let v = 0n;
          for (let i = n - 1; i >= 0; i--) v = (v << 4n) | BigInt(nib(a + 10 + i));
          let ws = 1; for (let f = 5; f <= 10; f++) ws += sysflag(f) << (f - 5);
          v &= (1n << BigInt(Math.min(ws, 64))) - 1n;
          const base = sysflag(11) ? (sysflag(12) ? 16 : 8) : (sysflag(12) ? 2 : 10);
          const t = '# ' + v.toString(base).toUpperCase() + { 16: 'h', 10: 'd', 8: 'o', 2: 'b' }[base];
          return { kind, text: t, cells: [[t.replace(' ', '')]] };
        }
        // a name: in quotes on its own, as the 48 shows it on the stack; inside a list or program without them
        case P.IDNT: case P.LAM: { const n = nN(a + 5, 2); const s = str(a + 7, n); return { kind, text: depth ? s : "'" + s + "'", cells: [[s]] }; }
        case P.TAG: {
          const n = nN(a + 5, 2); const tag = str(a + 7, n); const o = read(a + 7 + 2 * n, fmt, depth + 1);
          return { kind: kind + ' ' + o.kind.toLowerCase(), text: ':' + tag + ': ' + o.text, cells: o.cells ? o.cells.map((r, i) => (i ? [''] : [tag]).concat(r)) : [[tag, o.text]] };
        }
        case P.ARRY: {
          const type = n5(a + 10), dims = n5(a + 15);
          const shape = []; for (let i = 0; i < dims && i < 2; i++) shape.push(n5(a + 20 + 5 * i));
          if (dims < 1 || dims > 2) return { kind, text: 'Array' };
          const rows = dims === 1 ? 1 : shape[0], cols = dims === 1 ? shape[0] : shape[1];
          if (rows * cols > 10000) return { kind, text: 'Array ' + rows + '\u00d7' + cols };
          let q = a + 20 + 5 * dims; const cells = [];
          for (let r = 0; r < rows; r++) {
            const row = [];
            for (let c = 0; c < cols; c++) {
              if (type === P.REAL) { row.push(fmt.num(real(q, false))); q += 16; }
              else if (type === P.CPLX) { const x = real(q, false), y = real(q + 16, false); row.push(fmt.cplx(fmt.num(x), fmt.num(y))); q += 32; }
              else return { kind, text: 'Array' };
            }
            cells.push(row);
          }
          const show = (row) => '[' + row.join(' ') + ']';
          const text = dims === 1 ? show(cells[0]) : '[' + cells.map(show).join(' ') + ']';
          return { kind: dims === 1 ? 'Vector' : 'Matrix', text, cells, shape: [rows, cols] };
        }
        case P.LIST: {
          const items = []; let q = a + 5, guard = 0, cells = [];
          while (n5(q) !== P.SEMI && ++guard < 2000) {
            const o = read(q, fmt, depth + 1); items.push(o.text);
            if (cells && o.cells && o.cells.length === 1 && o.cells[0].length === 1) cells.push(o.cells[0][0]); else cells = null;
            const s = isObj(q) ? size(q) : 5; if (s <= 0) break; q += s;
          }
          return { kind, text: '{ ' + items.join(' ') + ' }', cells: cells ? [cells] : [[ '{ ' + items.join(' ') + ' }' ]] };
        }
        case P.EXT: {
          // a unit: the number, then the unit in postfix order: names (strings), prefixes (characters), powers
          // (numbers, written out or ROM constants) and operators, ending with the end marker (decoded from 1_m,
          // 3_km, 2_m/s, 1_m^2 and 5_N*m on the 50g)
          const o = read(a + 5, fmt, depth + 1);
          let q = a + 5 + (isObj(a + 5) ? size(a + 5) : 5), guard = 0; const parts = [];
          while (n5(q) !== P.SEMI && ++guard < 200) {
            const v = n5(q);
            if (v === P.CSTR) { parts.push(str(q + 10, (n5(q + 5) - 5) >> 1)); q += size(q); }
            else if (v === P.CHAR) { parts.push(fromChar(nN(q + 5, 2))); q += 7; }
            else if (v === P.REAL) { parts.push(fmt.num(real(q + 5, false))); q += 21; }
            else if (UNITOP[v]) { parts.push(UNITOP[v]); q += 5; }
            else if (isObj(q)) { const z = size(q); if (z <= 0) break; parts.push(read(q, fmt, depth + 1).text); q += z; }   // a power written out (an exact integer)
            else { parts.push(read(v, fmt, depth + 1).text); q += 5; }   // a ROM constant (a power)
          }
          const u = unitText(parts);
          return { kind, text: o.text + '_' + u, cells: [[o.text + '_' + u]] };
        }
        case P.SYMBMAT: {
          // a symbolic matrix (the 49 and 50's matrix of exact numbers or expressions): its rows, each a symbolic
          // matrix of elements; a vector is one such row on its own
          const items = (q0) => { const out = []; let q = q0 + 5, guard = 0; while (n5(q) !== P.SEMI && ++guard < 10000) { out.push(q); const z = isObj(q) ? size(q, depth + 1) : 5; if (z <= 0) return null; q += z; } return out; };
          const top = items(a); if (!top) return { kind: 'Matrix', text: 'Matrix' };
          const isRows = top.length && top.every((q) => n5(q) === P.SYMBMAT);
          const rows = isRows ? top.map(items) : [top];
          if (rows.some((r) => !r) || rows.length * (rows[0] || []).length > 10000) return { kind: 'Matrix', text: 'Matrix' };
          const cells = rows.map((r) => r.map((q) => read(q, fmt, depth + 1).text));
          const show = (row) => '[' + row.join(' ') + ']';
          return { kind: isRows ? 'Matrix' : 'Vector', text: isRows ? '[' + cells.map(show).join(' ') + ']' : show(cells[0]), cells, shape: [cells.length, (cells[0] || []).length] };
        }
        case P.GROB: { const h = n5(a + 10), w = n5(a + 15); return { kind, text: 'Graphic ' + w + ' \u00d7 ' + h, size: [w, h] }; }
        case P.SYMB: return { kind, text: 'Algebraic' };
        case P.COL: return { kind, text: '\u00ab Program \u00bb' };
        case P.RRP: return { kind, text: 'Directory' };
        case P.LIB: return { kind, text: 'Library' };
        case P.BAK: return { kind, text: 'Backup' };
        case P.CODE: return { kind, text: 'Code' };
        case P.ROMPTR: return { kind, text: 'XLIB ' + nN(a + 5, 3).toString(16).toUpperCase() + ' ' + nN(a + 8, 3).toString(16).toUpperCase() };
        default: return { kind, text: kind };
      }
    }
    // the unit part of a unit object is stored in postfix: names, numbers and the operators *, /, ^
    // the unit operators in firmware 2.15's ROM (decoded from 3.5_km, 2_m/s, 1_m^2 and 5_N*m: tests/units50.js)
    const UNITOP = { 0x2d74f: '*', 0x2d759: '/', 0x2d763: '^', 0x2d76d: 'prefix', 0x2d777: 'end' };
    function unitText(parts) {
      const st = [];
      for (const p of parts) {
        if (p === '*' || p === '/' || p === '^') { const b = st.pop(), a = st.pop(); st.push(a + p + b); }
        else if (p === 'prefix') { const b = st.pop(), a = st.pop(); st.push(a + b); }
        else if (p !== 'end') st.push(p);
      }
      return st.join('');
    }

    // the stack: an array of levels, level 1 first
    function stack(fmt, max = 64) {
      fresh();
      const top = n5(DSKTOP), end = n5(DSKEND);
      // the pointers are only meaningful while the 48's system runs (not in its self-tests): checked, or no stack
      // (RAM merged from a card can put the stack anywhere above the ROM, so only the shape is checked)
      if (top < 0x40000 || end > 0x100000 || end < top + 5 || (end - top) % 5 || end - top > 5000) return { depth: -1, levels: [] };
      const depth = Math.min(1000, (end - top) / 5 - 1);
      const out = [];
      for (let i = 0; i < depth && i < max; i++) {
        try { const o = n5(top + 5 * i), l = read(o, fmt); entry(o, l, fmt); out.push(l); } catch (e) { out.push({ kind: 'Object', text: '?' }); }
      }
      if (out.some(l => l.kind === 'Object')) return { depth: -1, levels: [] };
      return { depth, levels: out, alg: algebraic() };
    }
    // in Algebraic mode the 50g keeps each line typed as an untitled tag around the compiled entry (:: 42 ; or, for
    // 2+3 and {1,2}, :: <evaluate> '2+3' ; and :: <evaluate> { 1 2 } ;), above its result: on its screen ":42" over 42 (decoded from firmware 2.15's stack,
    // tests/stack50.js). Marked so the panel can show results as the 50g numbers them (ANS(1), ANS(2)...), each under
    // what was typed; the typed text is given when the entry holds only values the panel writes out itself
    function entry(a, l, fmt) {
      if (n5(a) !== P.TAG || nN(a + 5, 2) !== 0 || n5(a + 7) !== P.COL) return;
      l.entry = true;
      const parts = []; let q = a + 12, guard = 0;
      if (!isObj(q) && n5(q) < 0x80000) q += 5;          // the command that evaluates the entry (a pointer into ROM)
      while (n5(q) !== P.SEMI && ++guard < 200) {
        if (!isObj(q)) return;
        const o = read(q, fmt, 1);
        if (!/^(Integer|Real number|Complex number|Binary integer|String|Matrix|Vector|List|Unit|Name|Character)$/.test(o.kind) || /\u2026/.test(o.text)) return;
        parts.push(o.text); const z = size(q); if (z <= 0) return; q += z;
      }
      if (parts.length) l.typed = parts.join(' ');
    }
    // a graphic's dots (for the tests): height, width, then each row in nibbles, the leftmost dot in the lowest bit
    function grob(a) {
      fresh();
      if (n5(a) !== P.GROB) return null;
      const h = n5(a + 10), w = n5(a + 15), rowN = ((w + 7) >> 3) * 2, bits = new Uint8Array(w * h);
      for (let y = 0; y < h; y++) for (let x = 0; x < w; x++) bits[y * w + x] = (nib(a + 20 + y * rowN + (x >> 2)) >> (x & 3)) & 1;
      return { w, h, bits };
    }
    // the address of the object at a stack level (1 is the first)
    const levelAddr = (n) => n5(n5(DSKTOP) + 5 * (n - 1));
    // Algebraic mode (system flag -95 set), read fresh
    const algebraic = () => { fresh(); return !!sysflag(95); };
    return { stack, read, n5, fresh, size, grob, levelAddr, sysflag, algebraic };
  }

  // numbers as text: fmt.dot is the decimal point to use, fmt.sep the separator between parts of a complex number
  function formatter(dot = '.', sep = ',') {
    return {
      dot, sep,
      num(r) {
        const d = r.digits.replace(/0+$/, '') || '0';
        if (d === '0') return '0';
        const e = r.exp; let s;
        if (e >= 0 && e < 12) s = d.length > e + 1 ? d.slice(0, e + 1) + dot + d.slice(e + 1) : d + '0'.repeat(e + 1 - d.length);
        else if (e < 0 && e > -12 && d.length - e <= 13) s = '0' + dot + '0'.repeat(-e - 1) + d;
        else s = d[0] + (d.length > 1 ? dot + d.slice(1) : '') + 'E' + e;
        return (r.neg ? '-' : '') + s;
      },
      cplx(x, y) { return '(' + x + sep + y + ')'; }
    };
  }

  // an object's nibbles (for saving it as an HP 48 binary file); null for a directory or an object not understood
  function objectNibbles(peekBlock, addr) {
    const r = Reader(peekBlock);
    let p = r.n5(addr);
    if (!KIND[p] && KIND[r.n5(p)]) { addr = p; }
    const n = r.size(addr);
    if (!(n > 0) || n > 4 * 1024 * 1024) return null;
    const out = new Uint8Array(n);
    for (let i = 0; i < n; i += 4096) { const b = peekBlock(addr + i, Math.min(4096, n - i)); out.set(b.subarray(0, Math.min(4096, n - i)), i); }
    return out;
  }

  const API = { Reader, formatter, objectNibbles, fromChar, toChar, KIND, DSKTOP, DSKEND };
  if (typeof module !== 'undefined' && module.exports) module.exports = API; else root.HP50Objects = API;
})(typeof self !== 'undefined' ? self : this);
