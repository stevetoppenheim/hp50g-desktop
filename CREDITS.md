# Credits

* **HP 50g boot loader and firmware 2.15**, copyright Hewlett-Packard: the calculator's software. HP published
  firmware 2.15 as a free update for the 49g+ and 50g. Not covered by the GPL.
* **x49gp** by Eddie C. Dost, with Egan Ford, Claudio Daniel Lapilli, Christian Wendt and Nicholas Kirchner
  (https://sourceforge.net/projects/x49gp/): the emulation of the Samsung S3C2410's peripherals used here, under the GNU
  General Public License version 2. The source used is in `engine/x49gp`, each change marked
  (`docs/ENGINE-CHANGES.md`).
* **The ARM920T interpreter** (`engine/arm.c`) and the stand-in for QEMU's interfaces (`engine/shim`): written for
  this project, checked against the Unicorn engine instruction by instruction (`engine/tests/armdiff.py`).
* **HP's manuals** in `HP-manuals/`, copyright Hewlett-Packard, as HP published them:
  * `HP-manuals/hp50g-um-en.pdf`: HP 50g User's Manual
  * `HP-manuals/hp50g-quick-start-en.pdf`: HP 50g Quick Start Guide (F2229-90201)
  * `HP-manuals/hp49gplus-um-en.pdf`: HP 49g+ User's Manual
  * `HP-manuals/hp49gplus-48gII-aur-en.pdf`: HP 49g+ / 48gII Advanced User's Reference
* **The HP 50g** was designed by Hewlett-Packard. HP, HP 50g and HP 82240B are trademarks of HP Inc. This independent
  tribute is not affiliated with or endorsed by HP.
* The faceplate was drawn for this project after the HP 50g; its legends were checked against firmware 2.15.
* Real-speed calibration: the Museum of HP Calculators' N-Queens benchmark and its HP 50g timing (90.3 s).
* With thanks to the Museum of HP Calculators (hpmuseum.org), hpcalc.org and the HP calculator community.

CryptSecure / Opey's IT, 1.0.1.
