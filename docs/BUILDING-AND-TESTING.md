# Building and testing

## Tools

Ubuntu with: `clang-18`, `lld-18`, `llvm-18`, `wasi-libc`, `libclang-rt-18-dev-wasm32` (the WebAssembly engine);
`gcc` (the native build and its sanitizer run); Node 22; Python 3 with Playwright, Pillow and pypdf; Unicorn (Python)
for the instruction comparison; Google Chrome; for the Safari engine, Python 3.12 with WebKitGTK 4.1 (`gi`); `xvfb`;
`poppler-utils`.

## Build

```
sh engine/build_wasm.sh                      # the engine -> engine/hp50g.wasm
python3 scripts/build.py                     # dist/HP-50g.html and dist/extension/
node tests/speed50.js                        # the speed against a real 50g -> dist/speed50.txt (for the pages)
python3 scripts/pages.py                     # the opey.org product and Try pages, and the theme mock-ups
xvfb-run -a python3 scripts/shots.py         # screenshots for the guide and pages
python3 scripts/guide.py                     # dist/HP-50g-User-Guide.pdf (its examples are keyed on the calculator)
python3 scripts/package.py                   # the release zips and the GitHub package
```

## Tests

| Command | What it checks |
|---|---|
| `sh tests/run_all.sh` | Every test below, in order: a summary, each test's full log, and any test that crashes or exits non-zero reported as a failure |
| `engine/tests/armunit.c` | 41 checks of the ARM920T interpreter: instructions, modes, exceptions, the MMU |
| `python3 engine/tests/armdiff.py 10000` | The interpreter against the Unicorn engine on random instructions (with and without the fast path, `FAST=1`) |
| `node tests/wasmboot.js FLASH WASM NATIVE.pgm` | The browser engine against the native build: identical display after the first start and typing |
| `node tests/keymap50.js FLASH WASM` | The 107 characters the keyboard types, measured from the firmware |
| `node tests/features50.js` | Both modes: typing, pastes (numbers, Excel cells, text, programs short and long), copy, files on the SD card and into memory, objects saved, PRLCD, BEEP, backup, the self-test, reset |
| `node tests/stack50.js` | The stack panel's reading in both modes (entries and results), objects pasted in algebraic mode in either syntax, a program copied out and pasted back |
| `node tests/units50.js` | Units shown and copied as the 50g writes them, both modes; the degree sign and the euro |
| `node tests/manual50.js` | HP's Quick Start Guide worked examples, keyed as printed, against HP's printed answers |
| `node tests/apps50.js` | All 14 APPS entries and the applications used: solver, finance, matrix and equation writers, statistics, units, time, plotting, the Equation Library, the periodic table |
| `node tests/diag50.js` | HP's system tests (ON+F4): FLASH, SRAM, IRDA and RS232 loopback, CARD, LCD, KEY with all 51 keys, BUZZER |
| `node tests/lib50.js` | Libraries: CRLIB, ports 0 and 2, attached after a warm start, saved as a file and installed from the SD card on a fresh calculator |
| `node tests/stress50.js` | 2^9999, 200!, a 10,000-step loop, memory filled to Insufficient Memory and recovered, a burst of keys, an hour of time, auto-off |
| `node tests/speed50.js` | HP Museum's N-Queens benchmark: 876, 90.3 s by the 50g's own clock as on a real 50g, the page's pace at Real |
| `xvfb-run -a python3 tests/browser50.py` | Chrome: mouse, legends, the PC keyboard (Delete included), the clipboard with Excel, programs, the printer and Print, files, Theme, Key click, backup |
| `xvfb-run -a python3 tests/desktop50.py` | Excel and Word round trips as a US and a German computer: numbers, matrices as cells, programs in RPN and algebraic syntax; printing; files; backup across computers |
| `xvfb-run -a python3 tests/sound50.py` | BEEP at the 50g's own pitch and length, two BEEPs in order, the error beep, flag -56, and the Beeper and Key click settings |
| `xvfb-run -a python3 tests/settings50.py` | Key click (mouse, touch, keyboard; off; kept), Escape, Theme, one live calculator across two tabs, Ctrl+C |
| `xvfb-run -a python3 tests/selftest_ui50.py` | The Settings self-test: display patterns, all 51 keys in order, known answers, memory untouched |
| `xvfb-run -a python3 tests/memory50.py` | Page and DOM memory level off over long use: 600 keys, a 2,000-line printout, 20 restores |
| `xvfb-run -a python3 tests/pin50.py` | Pin in the single file and on the Try page: the floating window, keys, printing there, ten times over |
| `xvfb-run -a python3 tests/ext50.py` | The extension in a fresh profile: no error, its own window, keys, a program, the self-test, memory kept, Pin |
| `xvfb-run -a python3 tests/touch50.py` | Every key and every shifted legend by touch: Pixel 7, iPhone 13, iPad Pro |
| `xvfb-run -a python3 tests/webkit50.py` | The Safari engine (WebKit): Mac, iPhone, iPad, four character sets |
| `xvfb-run -a python3 tests/layout50.py` | 12 window sizes from 320 px to 2560 px, with the panels |

The firmware is in `rom/`; `scripts/build.py` makes the flash image from it. The Try page tests use
`dist/mock/wp50g.html` and `dist/mock/wp50g-phone.html`, the page inside a replica of the opey.org theme.
