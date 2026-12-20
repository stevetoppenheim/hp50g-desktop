# License of the engine's parts

- **arm.c, arm.h, shim/, tests/**: written for this calculator by CryptSecure (Opey's IT), GPL-2.0-or-later.
- **x49gp/** (the S3C2410 peripherals, with marked changes): x49gp by Eddie C. Dost, with Egan Ford, Claudio Daniel
  Lapilli, Christian Wendt and Nicholas Kirchner (commit authors in github.com/chwdt/x49gp; credits on hpcalc.org).
  Its source files carry no license notice and the repository has no license file; the x49gp project on SourceForge
  (sourceforge.net/projects/x49gp) states its license as the GNU General Public License, version 2.0, and x49gp was
  always built with QEMU, itself GPL version 2. It is used here under GPL version 2. Every change is marked
  "CryptSecure port" in the source.
- **HP's firmware 2.15 and the 50g boot loader** (© Hewlett-Packard): the calculator's own software; HP published
  firmware 2.15 as a free update for the 49g+ and 50g. Taken from x49gp's repository (4950_215.bin, 2MB_215f.bin, boot-50g.bin).
