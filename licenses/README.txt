Licenses of the parts of the CryptSecure HP 50g Desktop Calculator

Calculator engine:
- The ARM920T interpreter (engine/arm.c, arm.h) and the layer that runs x49gp's peripherals on it (engine/shim) were
  written for this calculator by CryptSecure (Opey's IT). GNU General Public License, version 2 or later.
- The Samsung S3C2410 peripherals (engine/x49gp) are from x49gp, by Eddie C. Dost, with Egan Ford, Claudio Daniel
  Lapilli, Christian Wendt and Nicholas Kirchner (https://github.com/chwdt/x49gp; the project on SourceForge,
  https://sourceforge.net/projects/x49gp, states its license as the GNU General Public License, version 2.0).
  GNU General Public License, version 2 (GPL-2.0.txt). Each change is marked "CryptSecure port" in the source.

The calculator's software: HP's 50g firmware 2.15 and the 50g boot loader, copyright Hewlett-Packard. HP published
firmware 2.15 as a free update for the HP 49g+ and 50g. It is not covered by the GPL and is not CryptSecure's.

The rest of this program (the page, the worker, the SD card, the extension and the tests) is by CryptSecure
(Opey's IT) and is distributed with the engine under the GNU General Public License, version 2.

HP, HP 50g and HP 82240B are trademarks of HP Inc. This is an independent tribute, not affiliated with HP.
