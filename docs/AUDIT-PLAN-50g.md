# HP 50g Desktop Calculator: audit plan

Built on the HP 48GX and HP 35s plans and their lessons. Every item is checked on the shipped build, in every edition,
before delivery; nothing is reported as passing that was not run. The audit is done three times over: the audit
(every item below, run), the audit of the audit (each test read again for what it really proves: a check that cannot
fail, a test that skips an edition, a fixed pause standing in for a result), and the audit of the audit of the audit
(the package rebuilt from its own sources in an empty folder, the master's files against their checksums, every
stated fact against its source).

Engine: HP's boot loader and firmware 2.15 on an ARM920T interpreter written for this project, with x49gp's S3C2410
peripherals (GPL v2), compiled to WebAssembly. HP published firmware 2.15 as a free update for the 49g+ and 50g; it is
built in and credited. HP's Diagnostic ROM and the owner's Advantage Pac are never in any package.

## 0. Features, matching the earlier editions of the collection

| Feature | 50g edition | Test |
|---|---|---|
| Real speed and faster | Real as a real 50g (HP Museum's N-Queens, 90.3 s, by the 50g's own clock and by the wall clock), 2x, 10x, Max | speed50 |
| Stack view | Levels with copy buttons; in algebraic mode the results, ANS(1) first, under what was typed | stack50, browser50 |
| Programs and objects | Paste and copy in RPN and algebraic syntax, ASCII listings, nested programs; HP 49/50 binary files; libraries | features50, stack50, lib50, desktop50 |
| SD card | Port 3, an 8 MB card; files in and out; into memory in either mode | features50, browser50, desktop50, diag50 (CARD) |
| Memory backup | One file restores the whole calculator, the SD card included; across computers | features50, browser50, desktop50, memory50 |
| Printer | HP 82240B by infrared (flag -34 clear): PR1, PRLCD; Print, Copy, Copy picture, Save; the strip keeps 2,000 lines | features50, browser50, pin50, memory50 |
| Desktop | Own window, Ctrl+Shift+0, Pin on top of Excel and Word, the computer's number format, blocks of cells to and from matrices | ext50, pin50, desktop50, settings50 |
| Sound | BEEP at the 50g's own pitch and length, in order, the error beep, flag -56, the Beeper and Key click settings | sound50 |
| Self-test | Our display, keyboard (51 keys) and known-answer checks; HP's own system tests (ON+F4) | selftest_ui50, diag50 |
| Keys | Every key and legend by mouse and touch; the plot legends as chords; the PC keyboard, Delete included | browser50, touch50 |
| Lost-key protection | ON+F3 (warm start) and ON+F1+F6 (clear) reachable; typing waits for the 50g to take each key | features50, lib50 |
| HP's own examples | The Quick Start Guide's worked examples against HP's printed answers | manual50 |
| Applications | All 14 APPS entries, and the solver, finance, writers, statistics, units, time, plotting, Equation Library, periodic table | apps50 |
| Limits | 2^9999, 200!, long loops, memory full and recovered, key bursts, an hour of time, auto-off | stress50 |

## 1. Editions

Single file (web app), Try page in the opey.org theme (desktop column and phone), Chrome/Edge extension (fresh
profile, first run free of errors), phones and tablets (Pixel 7, iPhone 13, iPad Pro 11), the Safari engine (Mac,
iPhone, iPad, four character sets), 12 window sizes from 320 px to 2560 px.

## 2. Engine

The interpreter against Unicorn instruction by instruction (with and without the fast path); its unit checks; the
browser build against the native build, pixel for pixel; the native build under AddressSanitizer,
UndefinedBehaviorSanitizer and LeakSanitizer; every change to x49gp marked and listed (`docs/ENGINE-CHANGES.md`).

## 3. Documents and pages

Every stated fact has a source: HP's manuals, the firmware itself (read off its screen or memory), Wikipedia, the HP
Museum, the Linux source. The guide's worked examples are keyed on the calculator when the guide is made. The pages'
links are fetched and their targets confirmed; the download size, the guide's page count and the speed line are read
from the files, and the pages say PENDING, which the deployment audit refuses, until they exist. HP's manuals are
bundled byte for byte, checked by SHA-256.

## 4. Not possible in this workspace, so not claimed

Firefox, a real iPhone or iPad, Windows and macOS themselves, a real printer, a real HP 50g side by side, and the live
opey.org pages.
