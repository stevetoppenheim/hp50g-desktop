// layout50.js: the HP 50g keyboard. Each key: [engine key name (engine/shim/keys50.h), face, left-shift legend (white),
// right-shift legend (orange), ALPHA letter (yellow), kind]. Legends as on the 50g in HP's Quick Start Guide
// (F2229-90201, the keyboard photo, and its words: "the white and orange functions printed above the keys", "ALPHA
// characters printed in yellow"), checked against firmware 2.15 by tests/legends50.js. Kinds: m menu key, ls/rs the
// shift keys, a ALPHA, on ON, n a digit, op an arithmetic sign, w ENTER, arrow a cursor key, s a small key.
(function (root) {
  'use strict';
  const ROWS = [
    [['F1', '', 'Y=', '', 'A', 'm'], ['F2', '', 'WIN', '', 'B', 'm'], ['F3', '', 'GRAPH', '', 'C', 'm'], ['F4', '', '2D/3D', '', 'D', 'm'], ['F5', '', 'TBLSET', '', 'E', 'm'], ['F6', '', 'TABLE', '', 'F', 'm']],
    [['APPS', 'APPS', 'FILES', 'BEGIN', 'G', 's'], ['MODE', 'MODE', 'CUSTOM', 'END', 'H', 's'], ['TOOL', 'TOOL', '', '<i>i</i>', 'I', 's']],
    [['VAR', 'VAR', 'UPDIR', 'COPY', 'J', 's'], ['STO', 'STO&#9654;', 'RCL', 'CUT', 'K', 's'], ['NXT', 'NXT', 'PREV', 'PASTE', 'L', 's']],
    [['HIST', 'HIST', 'CMD', 'UNDO', 'M'], ['EVAL', 'EVAL', 'PRG', 'CHARS', 'N'], ["'", '&#8217;', 'MTRW', 'EQW', 'O'], ['SYMB', 'SYMB', 'MTH', 'CAT', 'P'], ['BKSP', '<svg class="bk" viewBox="0 0 20 12" width="22" height="13"><title>backspace</title><path d="M1 6 L7 1 L7 4 L19 4 L19 8 L7 8 L7 11 Z" fill="currentColor"/></svg>', 'DEL', 'CLEAR', '']],
    [['Y^X', '<i>y</i><sup><i>x</i></sup>', '<i>e</i><sup><i>x</i></sup>', 'LN', 'Q'], ['SQRT', '&radic;<i>x</i>', '<i>x</i><sup>2</sup>', '<sup><i>x</i></sup>&radic;<i>y</i>', 'R'], ['SIN', 'SIN', 'ASIN', '&Sigma;', 'S'], ['COS', 'COS', 'ACOS', '&part;', 'T'], ['TAN', 'TAN', 'ATAN', '&int;', 'U']],
    [['EEX', 'EEX', '10<sup><i>x</i></sup>', 'LOG', 'V'], ['+/-', '+/&minus;', '&ne;', '=', 'W'], ['X', '<i>X</i>', '&le;', '&lt;', 'X'], ['1/X', '1/<i>x</i>', '&ge;', '&gt;', 'Y'], ['/', '&divide;', 'ABS', 'ARG', 'Z']],
    [['ALPHA', 'ALPHA', 'USER', 'ENTRY', '', 'a'], ['7', '7', 'S.SLV', 'NUM.SLV', '', 'n'], ['8', '8', 'EXP&amp;LN', 'TRIG', '', 'n'], ['9', '9', 'FINANCE', 'TIME', '', 'n'], ['*', '&times;', '[ ]', '" "', '', 'op']],
    [['LSHIFT', '', '', '', '', 'ls'], ['4', '4', 'CALC', 'ALG', '', 'n'], ['5', '5', 'MATRICES', 'STAT', '', 'n'], ['6', '6', 'CONVERT', 'UNITS', '', 'n'], ['-', '&minus;', '( )', '_', '', 'op']],
    [['RSHIFT', '', '', '', '', 'rs'], ['1', '1', 'ARITH', 'CMPLX', '', 'n'], ['2', '2', 'DEF', 'LIB', '', 'n'], ['3', '3', '#', 'BASE', '', 'n'], ['+', '+', '{ }', '&laquo; &raquo;', '', 'op']],
    [['ON', 'ON', 'CONT', 'OFF', '', 'on'], ['0', '0', '&infin;', '&rarr;', '', 'n'], ['.', '.', ': :', '&#8629;', '', 'n'], ['SPC', 'SPC', '&pi;', ',', '', 'n'], ['ENTER', 'ENTER', 'ANS', '&rarr;NUM', '', 'w']]
  ];
  // the cursor pad, to the right of rows 1 and 2
  const ARROWS = [['UP', '&#9650;'], ['LEFT', '&#9664;'], ['RIGHT', '&#9654;'], ['DOWN', '&#9660;']];
  const LSHIFT = 'LSHIFT', RSHIFT = 'RSHIFT', ALPHA = 'ALPHA', ON = 'ON';
  // keys of this computer's keyboard: letters press the key with that letter (which types it in ALPHA mode), F1 to F6
  // the menu keys, Esc is ON (CANCEL), Tab the left shift, Shift+Tab the right, as on the 48GX page
  const PCKEYS = {
    Enter: 'ENTER', Backspace: 'BKSP', Escape: 'ON', Tab: 'LSHIFT', ArrowUp: 'UP', ArrowDown: 'DOWN', ArrowLeft: 'LEFT', ArrowRight: 'RIGHT',
    F1: 'F1', F2: 'F2', F3: 'F3', F4: 'F4', F5: 'F5', F6: 'F6',
    '0': '0', '1': '1', '2': '2', '3': '3', '4': '4', '5': '5', '6': '6', '7': '7', '8': '8', '9': '9',
    '.': '.', '+': '+', '-': '-', '*': '*', '/': '/', ' ': 'SPC', "'": "'"
  };
  // the key with each ALPHA letter
  const LETTERS = {};
  for (const row of ROWS) for (const k of row) if (k[4]) LETTERS[k[4]] = k[0];
  const API = { ROWS, ARROWS, PCKEYS, LETTERS, LSHIFT, RSHIFT, ALPHA, ON };
  if (typeof module !== 'undefined' && module.exports) module.exports = API; else root.HP50LAYOUT = API;
})(typeof self !== 'undefined' ? self : this);
