#!/usr/bin/env python3
"""Assembles the HP 50g master record (after package.py and the test suites; from the 48GX's scripts/master.py):
master/HP-50g-Master-Record-v<V>/ and master/HP-50g-Master-Record-v<V>.zip.
    python3 scripts/master.py [test summary file] [page preview folder] [deployment audit file]"""
import hashlib, os, shutil, sys, zipfile
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(ROOT, 'scripts'))
from build import VERSION as V, KEY
from pages import MANUALS
DIST, REL, OUT = os.path.join(ROOT, 'dist'), os.path.join(ROOT, 'dist', 'release'), os.path.join(ROOT, 'master')
TESTS = open(sys.argv[1], encoding='utf-8').read().strip() if len(sys.argv) > 1 and os.path.exists(sys.argv[1]) else 'See 00-PROJECT-MEMORY.md.'
PREVIEWS = sys.argv[2] if len(sys.argv) > 2 else ''
VISUAL = sys.argv[3] if len(sys.argv) > 3 else ''   # the visual audit's photographs and LEGIBILITY.md (scripts/visual_audit.py)
AUDIT = sys.argv[4] if len(sys.argv) > 4 else ''
MAN = ', '.join('`%s`' % f for f, _ in MANUALS)


def sha(p):
    h = hashlib.sha256()
    with open(p, 'rb') as f:
        for b in iter(lambda: f.read(1 << 16), b''): h.update(b)
    return h.hexdigest()


START = f'''# HP 50g Desktop Calculator {V}: master record

Everything needed to install, publish and maintain the HP 50g Desktop Calculator, in the order you use it.

## What this is

The HP 50g graphing calculator (2006), running **HP's own boot loader and firmware 2.15** on an ARM920T interpreter
written for this project, with the Samsung S3C2410 peripherals of **x49gp** (Eddie C. Dost and others, GPL v2),
compiled to WebAssembly. HP published firmware 2.15 as a free update for the 49g+ and 50g; it is built in and credited.
It runs at a real 50g's speed (Real), or faster. It ships as:

* a **desktop app** for Chrome and Edge (own window, Ctrl+Shift+{KEY} hotkey, Pin on top of Excel and Word);
* a **web app** in one HTML file for Safari, Chrome, Edge, Firefox and Samsung Internet on iPhone, iPad, Android,
  Mac, Windows, Linux and Chromebook;
* RPN and algebraic, the **stack view** with copy buttons, **copy and paste** with Excel and Word in the computer's own
  number format and in either syntax, the **SD card** (files in and out), **libraries**, the **HP 82240B printer** (to
  your own printer, PDF, text or picture), **memory backups**, a **self-test** and **HP's own system tests**;
* **HP's own manuals** for the 50g ({MAN}), as you supplied them, unchanged;
* a **user guide** (PDF), the **opey.org product page** and **Try page**, a **GitHub** package and **store** uploads.

## Folders

| Folder | Contents | Use it to |
|---|---|---|
| `01-Install-and-Use` | `HP-50g-Desktop-Calculator-v{V}.zip` (HP's manuals inside, in `HP-manuals/`), `HP-50g.html`, `HP-50g-User-Guide.pdf`, `README.txt`, `HP-Original-Guide/` (the one copy of HP's four manuals, also uploaded to WordPress and attached to the GitHub release) | Install it yourself, or give it to someone |
| `02-GitHub` | `hp50g-desktop-github-v{V}.zip`, `UPLOAD-TO-GITHUB.md` | Publish the source and the release |
| `03-Website-WordPress` | `hp50g-product-page.html`, `hp50g-try-page.html`, `media/` (the guide the pages link to; the zip is in `01-Install-and-Use`), `preview-screenshots/`, `WORDPRESS-INSTRUCTIONS.md` | Publish on opey.org |
| `04-Store-Submissions` | Chrome Web Store and Edge Add-ons zips, `STORE-NOTES.md` | Submit to the browser stores (optional) |
| `05-Developer-Documentation` | README, building and testing, engine changes and license notes, audit plan, credits, changelog, privacy, security, licenses | Maintain and rebuild |
| `00-PROJECT-MEMORY.md` | Decisions, faults found and fixed, tests | Pick the project up later |
| `00-DEPLOYMENT-AUDIT.md` | The audit this record passed before delivery | Confirm it is ready to publish |
| `07-Visual-Audit/` | Photographs of the faceplate at four screen sizes in light and dark, the keyboard alone at twice its size, and `LEGIBILITY.md`: the smallest key text on each screen and any letter cut off or covered (none) | Check the faceplate by eye against HP's original |
| `CHECKSUMS-SHA256.txt` | SHA-256 of every file | Check nothing changed |

## Publish in this order

1. **WordPress media:** upload `01-Install-and-Use/HP-50g-Desktop-Calculator-v{V}.zip`, `03-Website-WordPress/media/HP-50g-User-Guide.pdf`
   and HP's four manuals from `01-Install-and-Use/HP-Original-Guide/` (December 2026, so they land in
   `/wp-content/uploads/2026/12/`), as `WORDPRESS-INSTRUCTIONS.md` step 1 says.
2. **Try page** (slug `hp50g-try-page`) and **product page** (slug `hp50g`): follow
   `03-Website-WordPress/WORDPRESS-INSTRUCTIONS.md`.
3. **GitHub:** follow `02-GitHub/UPLOAD-TO-GITHUB.md` (repository `stevetoppenheim/hp50g-desktop`).
4. **Browser stores** (optional): `04-Store-Submissions/STORE-NOTES.md`.

## HP's firmware

HP's boot loader and firmware 2.15 are included everywhere: in the calculator, in the GitHub package (`rom/`) and in
the store uploads, credited in the credits; their status is stated in `licenses/README.txt`.

## Tested on this exact build

{TESTS}

Not possible in this workspace, so not claimed: Firefox, a real iPhone or iPad (the Safari engine was tested as
WebKit with iPhone, iPad and Mac profiles), Windows and macOS themselves, a real printer, a real HP 50g side by side,
and the live opey.org pages.
'''

MEMORY = f'''# HP 50g Desktop Calculator: project memory

Version {V}, 20 December 2026. Part of the HP Calculator Collection, with the HP-41CX, the Voyagers (11C, 12C, 15C),
the HP-42S, the HP 48GX and the HP 35s; next is the 28S.

Version 1.0.1 (the owner's visual audit, 20 December): the legends, letters and symbols on the keys were too small
(about 7 px on a laptop). Shift legends 12.5 px (at least 9.5 px as drawn on 1280x720 and larger), crowded pairs
narrowed, the yellow letters 13.5 px, arrows and symbol legends larger, and the key labels y^x, sqrt x and 1/x kept in
one piece. Every letter checked whole and uncovered at every size (tests/layout50.py; 07-Visual-Audit).

## Decisions

* **Route:** HP's own firmware 2.15 on an ARM interpreter of our own, with x49gp's S3C2410 peripherals (the owner's
  "route 1"). x49gp itself needs QEMU's CPU, which does not build for the browser; the interpreter (`engine/arm.c`)
  and a stand-in for QEMU's interfaces (`engine/shim`) replace it. Engine about 133 KB; single file about 1.3 MB.
* **Speed:** a cycle model (a taken branch 3 cycles as ARM documents, a data access 6.8 more) fitted to the HP Museum's
  N-Queens benchmark on a real 50g (90.3 s). The firmware's own clock and the page's Real speed agree with it.
* **Typing:** typed and pasted keys go down only when the 50g has taken the last one (it runs at a real 50g's speed
  and a key pressed while it is busy can be lost), up to 3 s for a long job.
* **Pastes:** in algebraic mode an object is read first as RPN syntax through the SD card and STR->, and typed on the
  algebraic command line only if the 50g answers Invalid Syntax, because the 50g writes objects in the syntax of the
  mode it is in. ASCII listings (<< >> ->) are translated; long text, nested programs and characters no key types go
  through the SD card.
* **Printer:** the 50g prints to the HP 82240B by infrared through SPI 0; the shell decodes HP's Red Eye code, with
  the half-bit measured from each frame's start bursts.
* **Firmware and manuals:** HP's boot loader and firmware 2.15 built in and credited. HP's four manuals ({MAN}) bundled
  byte for byte, checked by SHA-256. HP's Diagnostic ROM and the owner's Advantage Pac are never in any package.
* **Hotkey:** Ctrl+Shift+{KEY} (41CX 4, 11C 1, 12C 2, 15C 5, 42S 6, 48GX 8, 35s 3).

## Faults found and fixed

In x49gp (each in `docs/ENGINE-CHANGES.md`, marked in the code): the FIQ line kept up after a cleared edge interrupt
(the beep lasted one cycle); FIQ not masked by INTMSK; a signed `1 << 31` (UBSan); timer periods one tick short; the
watchdog 18.75 times too slow, its count read stale and restarted by WTCON writes; SPI transfers finishing at once; the
SRAM mirror mapped as separate memory.

In this edition, during the audit:
1. The stack panel showed algebraic-mode entries as "Program"; it now shows results with what was typed.
2. Objects pasted in algebraic mode failed (RPN listings) or ran (STR-> evaluates); now the 50g decides the syntax.
3. Units showed and copied as "3.5_km{{ }}{{ }}" (the 48GX's operator addresses); the 50g's are used.
4. A typed degree sign was dropped, turning 25_°C into 25_C (coulombs); such text goes through the SD card.
5. A program inside a program pasted wrongly; it goes through the SD card.
6. ASCII listings (<< >> ->) did not paste as programs; they are translated.
7. Character 160 read as a space; on the 49/50 it is the euro, as the firmware draws it.
8. The emulated clock ran 3.7 times fast (one cycle an instruction); the cycle model fixes it.
9. Keys typed at a fixed pace were lost while the firmware was busy; typing now waits for it.
   At Max a busy 50g ran several times real time while a key was held, so a tap could autorepeat (a pasted matrix
   came out wrong about one run in two); the calculator's time now runs at the person's pace while a key is down.
   The page also showed idle in the middle of a two-step paste; it now stays busy until the last key.
10. Backups were named with the UTC date (the same in the 48GX, 42S and 35s, for their next versions).
11. The self-test left the cursor keys outlined; "Use it here" could copy the other tab's old value; the keyboard
    help named the 48GX's shift colours; Delete did nothing; typed » took one step where it needs two.
12. The page linked hpcc.org as the "HP Calculator Club"; it is the Handheld and Portable Computer Club (the shared
    template, so every earlier page has it, for their next versions).

## Open

* HP's BUZZER test labels its key tone 120 ms; here it sounds 61 ms, timed by timer 4. Not explained; not compared
  with a real 50g.
* ON pressed in the GRAPH view shows "Interrupted"; whether a real 50g does the same has not been checked.

## Tests

{TESTS}
'''

GH_UPLOAD = f'''# Upload to GitHub

## If the repository does not exist yet

1. Create **stevetoppenheim/hp50g-desktop** (public, no README, no .gitignore, no license: the folder has them).
2. Unzip `hp50g-desktop-github-v{V}.zip`, then:
   ```
   cd hp50g-desktop
   git init -b main && git add . && git commit -m "HP 50g Desktop Calculator {V}"
   git remote add origin https://github.com/stevetoppenheim/hp50g-desktop.git
   git push -u origin main
   ```
   or GitHub Desktop: File, Add local repository, choose the folder, Publish repository.

## If a previous release is already there

1. Clone it: `git clone https://github.com/stevetoppenheim/hp50g-desktop.git` (or GitHub Desktop: File, Clone).
2. In the clone, delete everything except the hidden `.git` folder, then copy in the contents of the `hp50g-desktop`
   folder from `hp50g-desktop-github-v{V}.zip`.
3. `git add -A && git commit -m "HP 50g Desktop Calculator {V}" && git push` (or Commit to main, then Push origin).

## Then the release

Releases, Draft a new release: tag `v{V}`, title "HP 50g Desktop Calculator {V}". Attach
`HP-50g-Desktop-Calculator-v{V}.zip` from `01-Install-and-Use` and `HP-50g-User-Guide.pdf` from `03-Website-WordPress/media`, HP's four manuals
from `01-Install-and-Use/HP-Original-Guide`, and `HP-50g.html` from `01-Install-and-Use`. Paste the {V} section of
`CHANGELOG.md` as the description. Publish.

The package rebuilds the shipped engine byte for byte from its own sources (`docs/BUILDING-AND-TESTING.md`); this was
checked by unpacking it into an empty folder, building, and running its tests there.
'''

WP = f'''# WordPress instructions (opey.org/opeyit)

1. Media: if `HP-50g-User-Guide.pdf` from a previous release is already in the Media Library, open it and **Delete
   permanently** first; otherwise WordPress saves the new guide under another name (ending -1) and the pages keep
   linking the old one. Then Add New: upload `../01-Install-and-Use/HP-50g-Desktop-Calculator-v{V}.zip`, `media/HP-50g-User-Guide.pdf`
   and HP's four manuals from `../01-Install-and-Use/HP-Original-Guide/` ({MAN}; the product page links them). Open
   each and check its File URL is `.../wp-content/uploads/2026/12/` followed by exactly that name. If WordPress refuses
   a manual as larger than the site's maximum upload size (shown under Media, Add New), ask the host to raise the limit,
   or put it into `/wp-content/uploads/2026/12/` under the same name with the host's file manager.
2. Product page, slug `hp50g`: if it exists, open it, replace its Custom HTML block with all of
   `hp50g-product-page.html`, and click **Update**. Otherwise Pages, Add New, title "HP 50g", slug `hp50g`, one
   **Custom HTML** block with all of `hp50g-product-page.html`, **Publish**.
3. Try page, slug `hp50g-try-page`: the same, with `hp50g-try-page.html` (title "HP 50g: try it"; about 1.4 MB,
   because the whole calculator is inside it; paste it in one go).
4. Open both pages on a phone and a computer. The Try page shows the 50g in algebraic mode: type 1+1 and ENTER.
5. On the product page, click Download the User Guide: its cover must say version {V}. Click Download the .zip: it
   must be `HP-50g-Desktop-Calculator-v{V}.zip`. Click each of HP's manuals in the 50g library section: each must open.

`preview-screenshots/` shows both pages in the site's column and on a phone. If you use a tracking snippet on your
pages, add it after the block as on the other calculator pages.
'''

STORE = '''# Store notes

The two zips are ready for the Chrome Web Store and Microsoft Edge Add-ons. Their listing name is "50g Desktop
Calculator" (the HP trademark is not used as the product name). Single purpose: a graphing calculator. Permission:
`storage` only (window position). Content security policy adds `wasm-unsafe-eval` only, for the calculator's own
WebAssembly engine file. No remote code, no data collected (PRIVACY.md). The extension contains HP's firmware 2.15; its
status is stated in `licenses/README.txt`.
'''


def build():
    root = os.path.join(OUT, 'HP-50g-Master-Record-v%s' % V); shutil.rmtree(root, ignore_errors=True)
    def put(src, sub, name=None):
        dst = os.path.join(root, sub); os.makedirs(dst, exist_ok=True)
        shutil.copy(src, os.path.join(dst, name or os.path.basename(src)))
    txt = os.path.join(DIST, 'docs-text')
    put(os.path.join(REL, 'HP-50g-Desktop-Calculator-v%s.zip' % V), '01-Install-and-Use')
    put(os.path.join(DIST, 'HP-50g.html'), '01-Install-and-Use')
    put(os.path.join(DIST, 'HP-50g-User-Guide.pdf'), '01-Install-and-Use')
    put(os.path.join(txt, 'README.txt'), '01-Install-and-Use')
    for f, _ in MANUALS: put(os.path.join(REL, f), '01-Install-and-Use/HP-Original-Guide')
    open(os.path.join(root, '01-Install-and-Use', 'HP-Original-Guide', 'ABOUT.txt'), 'w').write(
        "HP's manuals for the HP 50g and 49g+, as published by Hewlett-Packard (copyright Hewlett-Packard), included for\n"
        "owners of this calculator: the files as supplied, unchanged (checked by SHA-256). The calculator runs HP's own\n"
        "firmware 2.15, so their keystrokes and examples apply as printed.\n")
    put(os.path.join(REL, 'hp50g-desktop-github-v%s.zip' % V), '02-GitHub')
    open(os.path.join(root, '02-GitHub', 'UPLOAD-TO-GITHUB.md'), 'w').write(GH_UPLOAD)
    for f in ('hp50g-product-page.html', 'hp50g-try-page.html'): put(os.path.join(REL, f), '03-Website-WordPress')
    # the download zip is kept once, in 01-Install-and-Use (15 MB; a second copy only doubled the record)
    put(os.path.join(REL, 'HP-50g-User-Guide.pdf'), '03-Website-WordPress/media')
    if PREVIEWS and os.path.isdir(PREVIEWS):
        from PIL import Image
        dst = os.path.join(root, '03-Website-WordPress', 'preview-screenshots'); os.makedirs(dst, exist_ok=True)
        for f in sorted(os.listdir(PREVIEWS)):
            Image.open(os.path.join(PREVIEWS, f)).convert('RGB').save(os.path.join(dst, f.replace('.png', '.jpg')), 'JPEG', quality=78)
    open(os.path.join(root, '03-Website-WordPress', 'WORDPRESS-INSTRUCTIONS.md'), 'w').write(WP)
    if VISUAL and os.path.isdir(VISUAL):
        for f in sorted(os.listdir(VISUAL)): put(os.path.join(VISUAL, f), '07-Visual-Audit')
    for f in os.listdir(os.path.join(REL, 'store')): put(os.path.join(REL, 'store', f), '04-Store-Submissions')
    open(os.path.join(root, '04-Store-Submissions', 'STORE-NOTES.md'), 'w').write(STORE)
    for k in ('README.md', 'CREDITS.md', 'CHANGELOG.md', 'PRIVACY.md', 'SECURITY.md', 'docs/BUILDING-AND-TESTING.md'):
        put(os.path.join(txt, k), '05-Developer-Documentation')
    for f in ('AUDIT-PLAN-50g.md', 'ENGINE-CHANGES.md', 'ENGINE-LICENSE-NOTES.md'):
        put(os.path.join(ROOT, 'docs', f), '05-Developer-Documentation')
    for f in os.listdir(os.path.join(ROOT, 'licenses')): put(os.path.join(ROOT, 'licenses', f), '05-Developer-Documentation/licenses')
    open(os.path.join(root, '00-PROJECT-MEMORY.md'), 'w').write(MEMORY)
    open(os.path.join(root, '00-START-HERE.md'), 'w').write(START)
    if AUDIT and os.path.exists(AUDIT): shutil.copy(AUDIT, os.path.join(root, '00-DEPLOYMENT-AUDIT.md'))
    files = []
    for r, _, fs in os.walk(root):
        for f in sorted(fs): files.append(os.path.relpath(os.path.join(r, f), root))
    with open(os.path.join(root, 'CHECKSUMS-SHA256.txt'), 'w') as c:
        for f in sorted(files):
            c.write('%s  %s\n' % (sha(os.path.join(root, f)), f))
    z = os.path.join(OUT, 'HP-50g-Master-Record-v%s.zip' % V)
    with zipfile.ZipFile(z, 'w', zipfile.ZIP_DEFLATED) as zf:
        for r, ds, fs in os.walk(root):
            ds.sort()
            for f in sorted(fs): p = os.path.join(r, f); zf.write(p, os.path.relpath(p, OUT))
    print(z, os.path.getsize(z), 'bytes,', len(files) + 1, 'files')


if __name__ == '__main__':
    os.makedirs(OUT, exist_ok=True)
    build()
