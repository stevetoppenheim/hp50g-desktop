# HP 50g Desktop Calculator

The HP 50g graphing calculator (2006) for every screen you own: a Chrome and Edge desktop app, and a single-file web
app for Safari, Chrome, Edge, Firefox and Samsung Internet on iPhone, iPad, Android, Mac, Windows, Linux and
Chromebook.

It runs **HP's own HP 50g firmware 2.15** and boot loader on an emulation of the 50g's ARM920T processor (written for
this project) with the Samsung S3C2410 peripherals of **x49gp** by Eddie C. Dost and others, compiled to WebAssembly.
Every key, application, menu and message is HP's: the computer algebra system, all sixteen plot types, the equation
and matrix writers, units, the numeric solver, finance, statistics, the Equation Library, the periodic table, RPL
programming in RPN or algebraic syntax, libraries and the SD card.

* **Try it:** https://www.opey.org/opeyit/hp50g-try-page/
* **About and download:** https://www.opey.org/opeyit/hp50g/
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
* **On the desk:** its own window, the hotkey Ctrl+Shift+0 (Mac: Control+Shift+0), **Pin** to float above Excel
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
Developer mode, Load unpacked, choose `HP-50g-extension`. Press Ctrl+Shift+0. To use the hotkey from any program,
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
