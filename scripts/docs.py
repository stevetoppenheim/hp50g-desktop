#!/usr/bin/env python3
"""Writes the text documents of the HP 50g package into a folder:
README.md (GitHub), README.txt (quick start in the zip), CREDITS.md, CHANGELOG.md, PRIVACY.md, SECURITY.md and
docs/BUILDING-AND-TESTING.md. docs/ENGINE-CHANGES.md, docs/ENGINE-LICENSE-NOTES.md and docs/AUDIT-PLAN-50g.md are kept
in docs/ as written. (From the 48GX's scripts/docs.py.)"""
import os, sys
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(ROOT, 'scripts'))
from build import VERSION as V, KEY
from pages import MANUALS
SITE = 'https://www.opey.org/opeyit/'
MAN = '\n'.join('  * `HP-manuals/%s`: %s' % (f, n.replace('&rsquo;', "'")) for f, n in MANUALS)

README_MD = f'''# HP 50g Desktop Calculator

The HP 50g graphing calculator (2006) for every screen you own: a Chrome and Edge desktop app, and a single-file web
app for Safari, Chrome, Edge, Firefox and Samsung Internet on iPhone, iPad, Android, Mac, Windows, Linux and
Chromebook.

It runs **HP's own HP 50g firmware 2.15** and boot loader on an emulation of the 50g's ARM920T processor (written for
this project) with the Samsung S3C2410 peripherals of **x49gp** by Eddie C. Dost and others, compiled to WebAssembly.
Every key, application, menu and message is HP's: the computer algebra system, all sixteen plot types, the equation
and matrix writers, units, the numeric solver, finance, statistics, the Equation Library, the periodic table, RPL
programming in RPN or algebraic syntax, libraries and the SD card.

* **Try it:** {SITE}hp50g-try-page/
* **About and download:** {SITE}hp50g/
* **User guide:** `HP-50g-User-Guide.pdf` in the release, with HP's own guide and manuals in `HP-manuals/` (the 50g user's
  guide, Quick Start Guide, and the 49g+/50g Advanced User's Reference, as HP published them)

## Features

* **The complete HP 50g**, from HP's firmware: RPN and algebraic, exact and approximate, 2 MB of flash and 512 KB of
  RAM, ports 0 to 3, and HP's own system tests (ON held with F4: LCD, KEY, FLASH, SRAM, RS232, BUZZER, IRDA, CARD).
* **Real speed:** Real runs as fast as an HP 50g: HP Museum's N-Queens benchmark takes 90 seconds, as on a real 50g,
  and the 50g's own clock (TICKS) agrees (`tests/speed50.js`); 2x, 10x and Max run faster.
* **Faithful faceplate:** the 51 keys, the white left shift and orange right shift with their legends, the yellow
  ALPHA letters, the cursor pad, the 131 x 80 dot display and its six annunciators.
* **Every device:** desktop app for Chrome and Edge; web app for any modern browser; Add to Home Screen on phones and
  tablets. Tap a shifted legend to get it in one touch; the plot legends over F1 to F6 are pressed with the shift held,
  as HP's manual asks.
* **On the desk:** its own window, the hotkey Ctrl+Shift+{KEY} (Mac: Control+Shift+{KEY}), **Pin** to float above Excel
  and Word, the stack view with a copy button on every level (in algebraic mode the results, ANS(1) first, under what
  was typed).
* **Copy and paste with Excel and Word:** numbers in the computer's own format, a block of cells as a matrix and a
  matrix as cells; programs, lists and algebraics as the 50g's own listing, in the syntax of the mode it is in;
  listings in plain ASCII as websites print them (`<< >> ->`); long pastes and the 50g's own characters through the SD
  card.
* **The SD card:** an 8 MB card in port 3; files from your computer go on it (and into memory if you wish), files on
  it come back; any object saves as an HP 49/50 binary file (HPHP49-X).
* **Libraries:** stored in port 0, 1 or 2 and attached after a warm start, as on the 50g; made with CRLIB.
* **The HP 82240B printer:** PR1, PRST, PRVAR and PRLCD by infrared (flag -34 clear) to an on-screen strip; print it
  on your own printer or to PDF, copy it as text or as a picture, save it.
* **Self-test:** Settings runs a self-test (display patterns, all 51 keys in order, known answers), and HP's own
  system tests run from the keyboard as on the 50g.
* **Continuous Memory:** everything is kept between sessions; full backup and restore, the SD card included.
* **PC keyboard:** type numbers, operators, the arrow keys and Delete on your own keyboard; the user guide lists every
  PC key.
* **Private:** no account, no telemetry, no network requests.

## Install

**Phone or tablet:** open the Try page and choose Add to Home Screen.

**Desktop (Chrome or Edge):** unzip the release, open `chrome://extensions` (or `edge://extensions`), turn on
Developer mode, Load unpacked, choose `HP-50g-extension`. Press Ctrl+Shift+{KEY}. To use the hotkey from any program,
set it to Global at `chrome://extensions/shortcuts`.

**Any browser, offline:** open `HP-50g.html`.

## Repository

| Path | What it is |
|---|---|
| `app/` | The page: faceplate and panels (`app.js`, `layout50.js`, `style.css`, `index.html`), the engine host and worker (`engine-host50.js`, `engine-worker50.js`), the object reader (`objects50.js`), the SD card's file system (`fat50.js`), the measured character map (`keymap50.js`) |
| `ext/` | The extension's background script |
| `engine/` | The ARM920T interpreter (`arm.c`), the stand-in for QEMU's interfaces (`shim/`), x49gp's S3C2410 peripherals with every CryptSecure change marked (`x49gp/`, `docs/ENGINE-CHANGES.md`), the build script, the engine's own tests, and the built `hp50g.wasm` |
| `rom/` | HP's boot loader and firmware 2.15 for the 50g (see `licenses/README.txt`) |
| `scripts/` | Build, pages, screenshots, guide, documents, packaging |
| `tests/` | The test suites (`docs/BUILDING-AND-TESTING.md`) |
| `web/` | The opey.org page template and the theme replica used by the tests |
| `docs/` | Audit plan, engine changes and license notes, user guide source, building and testing, screenshots |
| `licenses/` | GPL v2, and the status of HP's firmware |

## License

GNU General Public License version 2 (`LICENSE`), as x49gp. HP's boot loader and firmware 2.15 are not covered by the
GPL: HP published firmware 2.15 as a free update for the 49g+ and 50g (`licenses/README.txt`). HP, HP 50g and HP 82240B
are trademarks of HP Inc.; this is an independent tribute, not affiliated with HP.
'''

README_TXT = f'''HP 50g Desktop Calculator {V}
==============================

The HP 50g graphing calculator, running HP's own firmware 2.15.

1. ANY BROWSER, OFFLINE
   Double-click HP-50g.html. It works in Safari, Chrome, Edge and Firefox,
   with no internet connection.

2. DESKTOP APP (CHROME OR EDGE)
   a. Keep this folder somewhere permanent, for example Documents.
   b. Open chrome://extensions (or edge://extensions).
   c. Turn on Developer mode.
   d. Click Load unpacked and choose the HP-50g-extension folder.
   e. Press Ctrl+Shift+{KEY} (Mac: Control+Shift+{KEY}) to open the calculator.
      To use the shortcut from any program, set it to Global at
      chrome://extensions/shortcuts.

3. PHONE OR TABLET
   Open {SITE}hp50g-try-page/ and choose Add to Home Screen.

4. FIRST START
   It starts as HP ships the 50g: algebraic mode. Type 1+1 and press ENTER.
   MODE, then +/- and OK (F6), switches to RPN and back.

5. HP'S MANUALS
   The HP-manuals folder holds HP's own manuals for the 50g; their
   keystrokes and examples apply as printed.

The user guide is HP-50g-User-Guide.pdf. Licenses: the licenses folder.

HP, HP 50g and HP 82240B are trademarks of HP Inc. This is an independent
tribute, not affiliated with HP.
'''

CREDITS = f'''# Credits

* **HP 50g boot loader and firmware 2.15**, copyright Hewlett-Packard: the calculator's software. HP published
  firmware 2.15 as a free update for the 49g+ and 50g. Not covered by the GPL.
* **x49gp** by Eddie C. Dost, with Egan Ford, Claudio Daniel Lapilli, Christian Wendt and Nicholas Kirchner
  (https://sourceforge.net/projects/x49gp/): the emulation of the Samsung S3C2410's peripherals used here, under the GNU
  General Public License version 2. The source used is in `engine/x49gp`, each change marked
  (`docs/ENGINE-CHANGES.md`).
* **The ARM920T interpreter** (`engine/arm.c`) and the stand-in for QEMU's interfaces (`engine/shim`): written for
  this project, checked against the Unicorn engine instruction by instruction (`engine/tests/armdiff.py`).
* **HP's manuals** in `HP-manuals/`, copyright Hewlett-Packard, as HP published them:
{MAN}
* **The HP 50g** was designed by Hewlett-Packard. HP, HP 50g and HP 82240B are trademarks of HP Inc. This independent
  tribute is not affiliated with or endorsed by HP.
* The faceplate was drawn for this project after the HP 50g; its legends were checked against firmware 2.15.
* Real-speed calibration: the Museum of HP Calculators' N-Queens benchmark and its HP 50g timing (90.3 s).
* With thanks to the Museum of HP Calculators (hpmuseum.org), hpcalc.org and the HP calculator community.

CryptSecure / Opey's IT, {V}.
'''

CHANGELOG = f'''# Changelog

## {V} (20 December 2026)

* **CANCEL sits clear below the ON key**, as printed on the 50g (it ran over the key's bottom edge). The case is 872
  pixels tall instead of 860 to make room, closer to a real 50g's proportions (183 by 87.5 mm). The visual audit now
  checks that no legend touches a key.
* **The faceplate is easier to read** (the owner's visual audit). The shift legends were 8.4 px (about 7 px on a
  laptop screen); now 12.5 px, at least 9.5 px as drawn on a 1280x720 or larger screen, crowded pairs narrowed rather
  than shrunk. The yellow letters on the keys, the key labels and CANCEL are larger; arrows and symbol legends are drawn
  larger; the labels y<sup>x</sup>, &radic;x and 1/x no longer come apart. Every letter is checked whole and uncovered at
  every window size (`tests/layout50.py` and the master's visual audit).

## 1.0.0 (20 December 2026)

First release of the HP 50g Desktop Calculator: HP's boot loader and firmware 2.15 on an ARM920T interpreter written
for this project, with x49gp's S3C2410 peripherals (nine faults in them fixed: `docs/ENGINE-CHANGES.md`), compiled to
WebAssembly; desktop app for Chrome and Edge; single-file web app; opey.org product and Try pages; user guide; HP's own
manuals for the 50g. Its speed is set to a real 50g's by a cycle model fitted to the HP Museum's N-Queens timing.
'''

PRIVACY = '''# Privacy

The calculator collects nothing. It makes no network requests, has no account, analytics or telemetry. Your
calculator memory, SD card and settings are kept in your own browser's storage on your own device, and leave it only
if you save a backup or a file, or copy something yourself. The extension asks for one permission, `storage`, to
remember its window position.
'''

SECURITY = '''# Security

* The extension runs with Chrome's Manifest V3 security policy: no remote code, no inline scripts, no eval. The only
  addition is `wasm-unsafe-eval`, which lets an extension page compile its own WebAssembly engine file.
* No network access is used or needed. The pages are pure ASCII and self-contained.
* The engine runs in a Web Worker, apart from the page. Its C code was run under AddressSanitizer,
  UndefinedBehaviorSanitizer and LeakSanitizer (`engine/tests/sim50.c`, a session from first start through typing,
  exact arithmetic, an application, a save and a minute of running); the one fault found, a signed shift in x49gp's
  interrupt controller, is fixed (`docs/ENGINE-CHANGES.md`).
* Files loaded into the calculator are data for the 50g: they go onto its SD card and run only on the emulated
  calculator.
* Report a problem through the GitHub repository's Issues.
'''

BUILDING = '''# Building and testing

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
'''


def write_all(out):
    files = {'README.md': README_MD, 'README.txt': README_TXT, 'CREDITS.md': CREDITS, 'CHANGELOG.md': CHANGELOG,
             'PRIVACY.md': PRIVACY, 'SECURITY.md': SECURITY, 'docs/BUILDING-AND-TESTING.md': BUILDING}
    for name, text in files.items():
        p = os.path.join(out, name); os.makedirs(os.path.dirname(p), exist_ok=True)
        open(p, 'w', encoding='utf-8', newline='\r\n' if name.endswith('.txt') else '\n').write(text)
    return sorted(files)


if __name__ == '__main__':
    print(write_all(sys.argv[1] if len(sys.argv) > 1 else os.path.join(ROOT, 'dist', 'docs-text')))
