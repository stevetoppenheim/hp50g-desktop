# Changelog

## 1.0.1 (20 December 2026)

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
