#!/usr/bin/env python3
"""Writes the HP 50g user guide (docs/hp50g-guide.html, then dist/HP-50g-User-Guide.pdf). Run scripts/shots.py first
for the pictures, and tests/speed50.js for the speed line. The worked examples are keyed on the calculator when the
guide is made (scripts/examples50.js), and the answers printed are the ones it gives. (From the 48GX's guide.py.)"""
import html, json, os, subprocess, sys
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(ROOT, 'scripts'))
from build import VERSION as VER, KEY
from pages import MANUALS
LOGO = ('<svg viewBox="0 0 36 36"><defs><linearGradient id="g" x1="0" y1="0" x2="1" y2="1"><stop offset="0" stop-color="#f7c35a"/>'        '<stop offset="1" stop-color="#e08a12"/></linearGradient></defs><rect width="36" height="36" rx="8.6" fill="url(#g)"/>'        '<path d="M12.6 16.9V12.9a5.4 5.7 0 0 1 10.8 0v4" fill="none" stroke="#1a2230" stroke-width="3.06" stroke-linecap="round"/>'        '<rect x="9" y="16.2" width="18" height="12.96" rx="2.16" fill="#1a2230"/><circle cx="18" cy="21.6" r="1.62" fill="#f2a93b"/>'        '<rect x="17.35" y="21.6" width="1.3" height="3.6" fill="#f2a93b"/></svg>')
# problem, keys as printed in the guide, the keys as examples50.js keys them (RPN, on an empty stack)
EXAMPLES = [
    ('Multiply 6 by 7', '6 ENTER 7 &times;', ['type:6', 'ENTER', 'type:7', '*']),
    ('2 to the power 10', '2 ENTER 10 y<sup>x</sup>', ['type:2', 'ENTER', 'type:10', 'Y^X']),
    ('Square root of 2, as a number', '2. &radic;x', ['type:2.', 'SQRT']),
    ('Square root of 8, exactly (exact mode, R=)', '8 &radic;x', ['type:8', 'SQRT']),
    ('Cosine of &pi;', '<span class="ls">&pi;</span> COS', ['LSHIFT', 'SPC', 'COS']),
    ('The size of the complex number (3, 4)', '<span class="ls">( )</span> 3 <span class="rs">,</span> 4 ENTER <span class="ls">ABS</span>', ['LSHIFT', '-', 'type:3', 'RSHIFT', 'SPC', 'type:4', 'ENTER', 'LSHIFT', '/']),
    ('1 metre in feet', 'type 1_m ENTER 1_ft ENTER CONVERT ENTER', ['type:1_m', 'ENTER', 'type:1_ft', 'ENTER', 'type:CONVERT', 'ENTER']),
    ('Factor X&sup2; &minus; 9', "' X y<sup>x</sup> 2 &minus; 9 ENTER, then type FACTOR ENTER", ["'", 'X', 'Y^X', 'type:2', '-', 'type:9', 'ENTER', 'type:FACTOR', 'ENTER']),
    ('Solve X&sup2; &minus; 9 = 0 for X', "' X y<sup>x</sup> 2 &minus; 9 ENTER ' X ENTER, then type SOLVE ENTER", ["'", 'X', 'Y^X', 'type:2', '-', 'type:9', 'ENTER', "'", 'X', 'ENTER', 'type:SOLVE', 'ENTER']),
    ('Integral of X from 0 to 1', "0 ENTER 1 ENTER ' X ENTER ' X ENTER <span class=\"rs\">&int;</span>", ['type:0', 'ENTER', 'type:1', 'ENTER', "'", 'X', 'ENTER', "'", 'X', 'ENTER', 'RSHIFT', 'TAN']),
    ('255 as a binary integer (a new 50g shows them in hexadecimal)', '<span class="ls">#</span> 255d ENTER', ['LSHIFT', '3', 'type:255d', 'ENTER']),
]


def results():
    arg = json.dumps([k for _, _, k in EXAMPLES])
    return json.loads(subprocess.check_output(['node', os.path.join(ROOT, 'scripts', 'examples50.js'), arg], cwd=ROOT).decode())


def speed():
    try:
        return open(os.path.join(ROOT, 'dist', 'speed50.txt'), encoding='utf-8').read().strip()
    except OSError:
        return 'SPEED-PENDING'


def guide():
    e = html.escape
    res = results()
    ex = ''.join('<tr><td>%s</td><td><code>%s</code></td><td><b>%s</b></td></tr>' % (a, b, e(r)) for (a, b, _), r in zip(EXAMPLES, res))
    manuals = ''.join('<tr><td><code>%s</code></td><td>%s</td></tr>' % (f, n) for f, n in MANUALS)
    return """<!DOCTYPE html>
<html lang="en"><head><meta charset="utf-8"><title>HP 50g Desktop Calculator: User Guide</title>
<style>
@page{size:Letter;margin:18mm 17mm 18mm 17mm}
body{font:10.5pt/1.5 "Segoe UI",Arial,Helvetica,sans-serif;color:#1c1b19;margin:0}
h1{font-size:26pt;line-height:1.1;margin:0 0 6pt}
h2{font-size:15pt;margin:18pt 0 6pt;padding-top:6pt;border-top:2px solid #e0a32a;break-after:avoid}
h3{font-size:11.5pt;margin:10pt 0 4pt;break-after:avoid}
p,li{margin:4pt 0} ol,ul{padding-left:18pt;margin:4pt 0}
code,kbd{font:9.5pt Consolas,"Cascadia Mono",monospace}
kbd{border:1px solid #bbb;border-bottom-width:2px;border-radius:3px;padding:0 3px;background:#f6f5f2}
pre{font:9.5pt Consolas,monospace;background:#f6f5f2;padding:6pt 8pt;border-radius:4px;margin:6pt 0}
table{border-collapse:collapse;width:100%;margin:6pt 0}
td,th{border-bottom:1px solid #e2ded5;padding:4pt 6pt;text-align:left;vertical-align:top;font-size:10pt}
th{background:#f6f5f2} tr{break-inside:avoid}
.cover{break-after:page;padding-top:4mm}
.sub{font-size:13pt;color:#555;margin-bottom:14pt}
.brand{display:flex;align-items:center;gap:10pt;margin-bottom:18pt} .brand svg{width:44pt;height:44pt} .brand span{font:700 16pt Arial;color:#c9820a}
.note{background:#fff6e3;border-left:4px solid #e0a32a;padding:6pt 10pt;margin:8pt 0;break-inside:avoid}
figure{margin:8pt 0;text-align:center;break-inside:avoid} figure img{max-width:100%;border:1px solid #ddd;border-radius:6px}
figcaption{font-size:9pt;color:#666;margin-top:3pt}
.toc{columns:4;column-gap:12pt;font-size:9pt} .toc li{margin:2pt 0;break-inside:avoid}
.small{font-size:9pt;color:#555} .facts th{width:34%}
.tribute{font-style:italic;color:#3a3833;border-left:3px solid #c9820a;padding-left:10pt}
.ls{color:#4a4a4a;font-weight:700;text-decoration:underline} .rs{color:#d9621c;font-weight:700}
</style></head><body>
<section class="cover">
  <div class="brand">LOGO<span>CryptSecure</span></div>
  <h1>HP 50g Desktop Calculator</h1>
  <div class="sub">User guide &middot; version VER &middot; graphing calculator, RPN and algebraic &middot; for iPhone, iPad, Android, Mac, Windows, Linux and Chromebook</div>
  <figure><img src="img/hp50g-plot.png" alt="The HP 50g showing a plot of SIN(X)" style="max-width:19%"><figcaption>The HP 50g with a plot of SIN(X)</figcaption></figure>
  <p>This is the HP 50g for every screen you own. It runs <b>HP&rsquo;s own firmware 2.15</b> and boot loader on an emulation of the 50g&rsquo;s ARM processor and Samsung S3C2410 chip, so every key, application, menu and message is HP&rsquo;s: the computer algebra system, plotting, the equation and matrix writers, units, the numeric solver, finance, statistics, the Equation Library, the periodic table, RPL programming, libraries and the SD card.</p>
  <p>Use it two ways. The <b>web app</b> runs in any modern browser and can sit on a phone or tablet home screen like an app. The <b>desktop app</b>, a Chrome or Edge extension, opens in its own window with <kbd>Ctrl</kbd>+<kbd>Shift</kbd>+<kbd>KEY</kbd>, floats above Excel or Word with <b>Pin</b>, shows the stack, prints, loads and saves HP 49/50 files, and copies and pastes with your other programs.</p>
  <h3>Contents</h3>
  <ol class="toc">
    <li>The HP 50g: a tribute</li><li>What&rsquo;s in the zip</li><li>Install the desktop app</li><li>Phones, tablets and any browser</li>
    <li>First start, RPN and algebraic</li><li>The keyboard</li><li>Worked examples</li><li>Plotting</li><li>PC keyboard shortcuts</li>
    <li>Stack view, copy and paste</li><li>Pin: floating beside Excel</li><li>Programs</li><li>Files and the SD card</li>
    <li>The printer</li><li>Libraries and ports</li><li>Memory backup</li><li>Settings, self-test and HP&rsquo;s system tests</li>
    <li>Troubleshooting</li><li>Credits and license</li>
  </ol>
</section>

<h2>1. The HP 50g: a tribute</h2>
<p class="tribute">HP released the HP 49G in August 1999, the 48&rsquo;s successor, with a computer algebra system and flash memory, and the 49g+ in August 2003, with an ARM processor, an SD card slot and USB. The HP 50g followed in 2006 with a serial port as well, in black with white and orange shift legends. It joined RPN and algebraic entry to symbolic algebra and calculus, plotting, units and RPL, and HP made it until 2015: the last of HP&rsquo;s RPL calculators, and for many engineers the best.</p>
<table class="facts"><tr><th>Introduced</th><td>2006 (the 49G in 1999, the 49g+ in 2003)</td></tr><tr><th>Discontinued</th><td>2015</td></tr>
<tr><th>Processor</th><td>ARM920T in a Samsung S3C2410, at 75 MHz when busy and 12 MHz when idle (as the firmware sets it)</td></tr><tr><th>Memory</th><td>2 MB of flash (the firmware and port 2) and 512 KB of RAM; SD cards up to 2 GB</td></tr>
<tr><th>Display</th><td>131 &times; 80 dots, with six annunciators</td></tr><tr><th>Ports</th><td>SD card, USB, infrared and serial</td></tr>
<tr><th>Entry and programs</th><td>RPN with an unlimited stack, or algebraic; RPL programs with local variables, loops, tests, menus, input forms and graphics</td></tr></table>
<p class="small">Sources: HP 49/50 series and HP 50g, Wikipedia; HP 50g Quick Start Guide (SD cards); the clock speeds and memory as firmware 2.15 sets them here. This edition keeps the original faithfully: the 51 keys, the white left-shift and orange right-shift keys with their legends, the yellow ALPHA letters, the cursor pad and the display. Only the maker&rsquo;s badge is changed, to the CryptSecure mark: this is an independent tribute, not an HP product.</p>

<h2>2. What&rsquo;s in the zip</h2>
<table><tr><th>Item</th><th>What it is</th></tr>
<tr><td><code>HP-50g-extension</code> folder</td><td>The desktop app for Chrome and Edge (section 3).</td></tr>
<tr><td><code>HP-50g.html</code></td><td>The same calculator as one file. Double-click it to open it in any browser, including Safari and Firefox. Works offline.</td></tr>
<tr><td><code>HP-50g-User-Guide.pdf</code></td><td>This guide.</td></tr>
<tr><td><code>HP-manuals</code> folder</td><td>HP&rsquo;s own guide for the 50g (the user&rsquo;s guide, the Quick Start Guide and the Advanced User&rsquo;s Reference), as HP published them (below).</td></tr>
<tr><td><code>README.txt</code>, <code>licenses</code> folder</td><td>Quick start, and the licenses: the GNU GPL v2 (x49gp and this calculator) and the status of HP&rsquo;s firmware.</td></tr></table>
<p class="small">Nothing else is needed: no account, no internet connection, no firmware file to find.</p>
<p><b>HP&rsquo;s own manuals.</b> The calculator runs HP&rsquo;s own firmware, so their keystrokes and examples apply as printed:</p>
<table><tr><th>File</th><th>Manual</th></tr>MANUALS</table>

<h2>3. Install the desktop app (Chrome or Edge)</h2>
<ol>
<li>Unzip the download somewhere permanent, for example your Documents folder. The browser runs the app from that folder.</li>
<li>Open <code>chrome://extensions</code> in Chrome, or <code>edge://extensions</code> in Edge. Brave, Opera and Vivaldi work the same way.</li>
<li>Turn on <b>Developer mode</b>.</li>
<li>Click <b>Load unpacked</b> and choose the <code>HP-50g-extension</code> folder.</li>
<li>Pin the 50g icon to the toolbar. Click it, or press <kbd>Ctrl</kbd>+<kbd>Shift</kbd>+<kbd>KEY</kbd> (Mac: <kbd>Control</kbd>+<kbd>Shift</kbd>+<kbd>KEY</kbd>), to open the calculator in its own window.</li>
</ol>
<div class="note">To use the shortcut from any program, even when the browser is in the background, open <code>chrome://extensions/shortcuts</code> and set it to <b>Global</b>.</div>

<h2>4. Phones, tablets and any browser</h2>
<p>The web app works in Safari, Chrome, Edge, Firefox and Samsung Internet on iPhone, iPad, Android phones and tablets, Mac, Windows, Linux and Chromebook. Open the HP 50g Try page on opey.org, or the <code>HP-50g.html</code> file, and add it to your home screen so it opens full screen like an app:</p>
<table><tr><th>Device and browser</th><th>Add to Home Screen</th></tr>
<tr><td>iPhone or iPad, Safari</td><td>Share button &#9656; <b>Add to Home Screen</b></td></tr>
<tr><td>iPhone or iPad, Chrome, Edge or Firefox</td><td>Share button in the address bar &#9656; <b>Add to Home Screen</b></td></tr>
<tr><td>Android, Chrome</td><td>&#8942; menu &#9656; <b>Add to Home screen</b></td></tr>
<tr><td>Android, Samsung Internet</td><td>Menu &#9656; <b>Add page to</b> &#9656; <b>Home screen</b></td></tr></table>
<p>On a phone the stack and printer panels open below the calculator; scroll down to them.</p>
<figure><img src="img/hp50g-phone.png" alt="On a phone" style="max-width:22%"><figcaption>On a phone</figcaption></figure>

<h2>5. First start, RPN and algebraic</h2>
<p>The calculator starts as a new HP 50g does after its memory is cleared, on HP&rsquo;s factory settings: <b>algebraic</b> mode (<b>ALG</b> in the header), exact mode (<b>R=</b>), radians, hexadecimal binary integers, and the TOOL menu. Type <code>1+1</code> and press ENTER. From then on your work is kept automatically: close the window or the browser and it comes back as you left it, with the stack, variables, programs, the SD card and settings.</p>
<p><b>RPN or algebraic.</b> Press <b>MODE</b>, then <b>+/&minus;</b> to change the operating mode, and OK (F6); the same keys change it back. The examples in this guide are keyed in RPN, as in HP&rsquo;s Quick Start Guide. <span class="rs">Right shift</span> held with ENTER switches between exact (R=) and approximate (R~) answers.</p>
<p><b>OFF</b> (<span class="rs">right shift</span> ON) switches it off and <b>ON</b> on again. Held with another key, ON gives the 50g&rsquo;s own functions: <b>ON</b> with <b>F3</b> (C) restarts it keeping your memory (a warm start); <b>ON</b> with <b>F1</b> and <b>F6</b> clears all memory; <b>ON</b> with <b>F4</b> opens HP&rsquo;s system menu and hardware tests (section 17).</p>
<figure><img src="img/hp50g-first.png" alt="First start" style="max-width:22%"><figcaption>As it first opens: algebraic mode and the TOOL menu</figcaption></figure>

<h2>6. The keyboard</h2>
<p>Each key has up to four functions: its own, printed on it; the white one printed above it on the left, after the white <b>left-shift</b> key; the orange one above it on the right, after the orange <b>right-shift</b> key; and the yellow letter beside it, after <b>ALPHA</b>. On screen you can also tap a legend itself: it does the shift and that key in one step. The six keys F1 to F6 run the <b>menu</b> shown on the bottom line of the display; <b>NXT</b> pages through longer menus and <span class="ls">PREV</span> goes back.</p>
<p>In RPN mode the white legends over F1 to F6 (Y=, WIN, GRAPH, 2D/3D, TBLSET and TABLE) need the left shift <b>held</b> while the key is pressed, as HP&rsquo;s manual says; tapping the legend does that for you, in either mode. <b>ALPHA</b> once types one letter, twice locks letters on, once more unlocks; with ALPHA, the left shift gives lower-case letters. Every character of the 50g is in <span class="rs">CHARS</span> (right shift EVAL). <b>APPS</b> lists the applications: plotting, I/O, constants, the numeric solver, time, the equation writer, the filer, the matrix writer, the text editor, maths, the CAS, the Equation Library, the periodic table and StreamSmart. <b>ON</b> cancels what you are doing (CANCEL).</p>
<figure><img src="img/hp50g-calculator.png" alt="The calculator" style="max-width:22%"><figcaption>The stack, with a matrix, a unit, a number and a program</figcaption></figure>

<h2>7. Worked examples</h2>
<p>Each answer below is the one this calculator gives: the examples are keyed on it, in RPN, as printed, when this guide is made. <span class="ls">White</span> marks a left-shift legend and <span class="rs">orange</span> a right-shift one. Answers that are not numbers are shown as the 50g writes them.</p>
<table><tr><th>Problem</th><th>Keys</th><th>Level 1 shows</th></tr>EX</table>
<p class="small">HP&rsquo;s Quick Start Guide has more, from 1+1 to solving equations; they all work here as printed (one slip in HP&rsquo;s guide: in step 18 the keys as printed square the 2 and give 4; the 28.44 it shows is 5.33 squared).</p>

<h2>8. Plotting</h2>
<p><span class="ls">Y=</span> (left shift with F1, held together in RPN) takes the equation, for example <code>SIN(X)</code>; <span class="ls">GRAPH</span> (left shift held with F3) draws it. <span class="ls">2D/3D</span> (with F4) chooses the plot type and <span class="ls">WIN</span> (with F2) the ranges. In the picture, <b>ZOOM</b> looks closer, <b>TRACE</b> follows the curve, and <b>FCN</b> finds roots, intersections, slopes, areas and extremes. <b>CANCEL</b> (ON) goes back.</p>
<p>All sixteen plot types of the 50g are there: Function, Polar, Parametric, Diff Eq, Conic, Truth, Histogram, Bar, Scatter, Slopefield, Fast3D, Wireframe, Ps-Contour, Y-Slice, Gridmap and Pr-Surface. <b>PRLCD</b> prints the display on the printer strip, dot for dot (section 14).</p>
<figure><img src="img/hp50g-hero.png" alt="A plot, the stack and the printer" style="max-width:84%"><figcaption>SIN(X) plotted, the stack view, and the same plot printed with PRLCD</figcaption></figure>

<h2>9. PC keyboard shortcuts</h2>
<table><tr><th>PC key</th><th>50g key</th></tr>
<tr><td>0&ndash;9 . + &minus; * / Space</td><td>Digits, point, arithmetic, SPC</td></tr><tr><td>Enter, Backspace, Delete</td><td>ENTER, the back arrow (DROP when nothing is typed), DEL</td></tr>
<tr><td>Esc</td><td>ON (CANCEL); held with another key, ON with that key</td></tr><tr><td>Arrow keys</td><td>The cursor pad</td></tr>
<tr><td>Tab, Shift+Tab</td><td>Left shift (white), right shift (orange)</td></tr><tr><td>F1&ndash;F6</td><td>The six menu keys</td></tr>
<tr><td>A&ndash;Z</td><td>The key with that yellow letter (S is SIN, T is COS...), which types the letter in ALPHA mode</td></tr>
<tr><td>' ( [ { &laquo; &quot; # _ = : ,</td><td>Typed into the command line as the 50g types them; ) ] } &raquo; step past the closing delimiter</td></tr>
<tr><td>Ctrl+C / Ctrl+V</td><td>Copy level 1 / paste onto the stack (section 10)</td></tr></table>
<p class="small">The keyboard button on the toolbar shows this list at any time. Keys you type faster than the calculator takes them wait their turn.</p>

<h2>10. Stack view, copy and paste</h2>
<p>Click <b>Stack</b> on the toolbar to show the stack beside the calculator (below it on a phone): every level, numbers at full precision, exact integers of any length, matrices, units, strings, lists and programs, each with a copy button. In algebraic mode it lists the results, ANS(1) first, each under the line you typed, as the 50g&rsquo;s screen does. <kbd>Ctrl</kbd>+<kbd>C</kbd> copies level 1: a number in your computer&rsquo;s own format, a matrix as rows and columns for Excel, and a program, an algebraic or a list as the 50g&rsquo;s own listing, ready for Word.</p>
<p>To bring something in, copy it in Excel, Word or anywhere else and press <kbd>Ctrl</kbd>+<kbd>V</kbd>. Numbers with currency signs, thousands separators, accounting negatives such as <code>(12.50)</code> and exponents come in as numbers; a block of Excel cells as a matrix; a program, list or vector written as the 50g writes it as that object, in RPN or algebraic syntax, including listings in plain text as websites print them (<code>&lt;&lt; &gt;&gt; -&gt;</code>); any other text as a string. Long pastes, and characters no key types (such as &deg; or &int;), go in through the SD card in a moment.</p>
<figure><img src="img/hp50g-stack.png" alt="Stack view" style="max-width:80%"><figcaption>The stack view and the printer beside the calculator</figcaption></figure>

<h2>11. Pin: floating beside Excel</h2>
<p>Click <b>Pin</b> to float the calculator above every other window, so it stays visible beside a spreadsheet, a document or a browser. Close the floating window to bring the calculator back. Pin works in the desktop app, in the <code>HP-50g.html</code> file and on the Try page, in Chrome and Edge. In the desktop app, <kbd>Ctrl</kbd>+<kbd>Shift</kbd>+<kbd>KEY</kbd> brings the calculator forward from any program.</p>

<h2>12. Programs</h2>
<p>Programs are written in RPL, exactly as on the 50g. This one doubles a number (in RPN):</p>
<table><tr><th>Keys</th><th>What happens</th></tr>
<tr><td><code><span class="rs">&laquo; &raquo;</span>  2  &times;  ENTER</code></td><td>The program <code>&laquo; 2 * &raquo;</code> on the stack</td></tr>
<tr><td><code>'  ALPHA ALPHA D B L  ENTER  STO&#9654;</code></td><td>Stored as DBL; it appears in the VAR menu</td></tr>
<tr><td><code>21  VAR</code>, then the menu key DBL</td><td>42</td></tr></table>
<p>&#9660; (the down arrow) opens level 1 in the editor; the arrow keys move the cursor, DEL and the back arrow delete, ENTER keeps the change. HALT in a program stops it; <span class="ls">CONT</span> (left shift ON) carries on, and ON stops a running program. Programs can also be pasted from text and copied out as listings (section 10), and loaded and saved as files (section 13).</p>

<h2>13. Files and the SD card</h2>
<p>The 50g&rsquo;s SD card is port 3, and so it is here: an 8 MB card is in the slot. <b>Files</b> on the toolbar puts files from your computer on the card (<b>Load files</b>, or drop them on the calculator), lists what is on it, and saves any file on it back to your computer. Switch on <b>Also store each loaded file in the current directory</b> and each file is also stored in the current directory, under its name, as you would with <code>:3:"NAME.EXT" RCL</code>. On the calculator, <span class="ls">FILES</span> (left shift APPS) shows the card as 3:SD, and STO and RCL with <code>:3:</code> use it. <b>Save level 1</b> writes the object in level 1 as an HP 49/50 binary file (it starts with <code>HPHP49-X</code>), as the 50g writes to its card.</p>
<figure><img src="img/hp50g-files.png" alt="Files" style="max-width:56%"><figcaption>Files: the SD card, calculator files and backups</figcaption></figure>

<h2>14. The printer</h2>
<p>Click <b>Printer</b> to show the HP 82240B, the printer the 50g prints to by infrared. Set the 50g to print by infrared with <code>-34 CF</code> (flag &minus;34 clear; a new 50g prints by wire), then <b>PR1</b> prints level 1, <b>PRST</b> the stack, <b>PRVAR</b> variables and <b>PRLCD</b> the display, graphics included.</p>
<ul><li><b>Print&hellip;</b> sends the printout to your own printer, or to a PDF.</li>
<li><b>Copy</b> copies it as text, for Word or email; <b>Copy picture</b> copies it as an image, graphics included.</li>
<li><b>Save as text</b> and <b>Save as picture</b> keep it as a file; <b>Tear off</b> clears the strip. The strip keeps the last 2,000 lines.</li></ul>

<h2>15. Libraries and ports</h2>
<p>As on the 50g, port 0 and port 1 are in RAM, port 2 is in flash, and port 3 is the SD card. Store a library in port 0, 1 or 2 (<code>0 STO</code> with the library in level 2) and warm start (ON with F3): it is attached and its commands work. A library file from your computer goes on the SD card first (section 13), then <code>:3:"NAME.LIB" RCL 2 STO</code>. You can make your own with CRLIB, after <code>256 ATTACH</code>, as HP&rsquo;s Advanced User&rsquo;s Reference describes.</p>

<h2>16. Memory backup</h2>
<p><b>Files &#9656; Save backup</b> writes the whole calculator to one file: memory, flash, the SD card, the stack and settings. <b>Restore backup</b>, or dropping the file on the calculator, puts it all back, on this computer or any other. If the calculator is opened in a second window or tab, the first one saves its memory and steps aside; <b>Use it here</b> takes it back.</p>

<h2>17. Settings, self-test and HP&rsquo;s system tests</h2>
<table><tr><th>Setting</th><th>What it does</th></tr>
<tr><td>Speed</td><td>SPEED</td></tr>
<tr><td>Copy and paste numbers in this computer&rsquo;s format</td><td>On: as Excel on this computer writes numbers. Off: as the calculator writes them.</td></tr>
<tr><td>Key click, Beeper</td><td>A soft click on each key; the calculator&rsquo;s own beeps.</td></tr>
<tr><td>Theme</td><td>Light or dark surroundings.</td></tr>
<tr><td>Self-test</td><td>Four display patterns lighting every dot and annunciator, a keyboard test of all 51 keys in order, and a check of 9 known answers on a separate calculator. Your memory is not touched.</td></tr>
<tr><td>Clear everything</td><td>The same as clearing all memory on the 50g: the calculator starts fresh. The SD card is kept.</td></tr></table>
<p><b>HP&rsquo;s own system tests.</b> Hold ON and press F4: the 50g&rsquo;s system menu lists 1 LCD, 2 KEY, 3 FLASH, 4 SRAM, 5 USB, 6 RS232, 7 BUZZER, 8 IRDA, 9 CARD and A AUTOTEST. Press a number to run a test: FLASH verifies the firmware (ROM VERIFY OK), SRAM tests the memory, IRDA and RS232 test the ports by loopback, CARD tests the SD card, KEY waits for every key, and BUZZER sounds the tones. Hold ON and press F3 to leave it with your memory kept.</p>
<figure><img src="img/hp50g-system-tests.png" alt="HP's system menu" style="max-width:22%"><figcaption>HP&rsquo;s system menu: ON held with F4</figcaption></figure>
<figure><img src="img/hp50g-settings.png" alt="Settings" style="max-width:50%"><figcaption>Settings</figcaption></figure>

<h2>18. Troubleshooting</h2>
<table><tr><th>What you see</th><th>What to do</th></tr>
<tr><td>A blank display, nothing happens</td><td>The calculator is off: press <b>ON</b>.</td></tr>
<tr><td>The calculator does not answer the keys</td><td>A program may be running (the hourglass annunciator): press ON to stop it. If it has crashed, ON with F3 (hold Esc and press F3) restarts it keeping memory.</td></tr>
<tr><td>Invalid Syntax in algebraic mode</td><td>Algebraic mode takes algebraic syntax: 2+3, lists as {1,2}. Switch to RPN (MODE, +/&minus;, OK) for RPN entry such as 2 3 +.</td></tr>
<tr><td>A plot key does nothing</td><td>In RPN, Y=, WIN, GRAPH, 2D/3D, TBLSET and TABLE need the left shift held with the key; tap the white legend instead.</td></tr>
<tr><td>A pasted number comes out wrong</td><td>Check the number-format switch in Settings: it decides whether a comma is a decimal mark or a separator.</td></tr>
<tr><td>&ldquo;Open in another window&rdquo;</td><td>The calculator is in use in another window or tab; click <b>Use it here</b>.</td></tr>
<tr><td>Memory was lost after clearing the browser</td><td>Clearing site data erases the saved memory. Keep a backup of anything important.</td></tr>
<tr><td>The shortcut does nothing</td><td>Another program may use it. Change it at <code>chrome://extensions/shortcuts</code>.</td></tr></table>

<h2>19. Credits and license</h2>
<p><b>Privacy:</b> no account, no tracking and no network requests. Your memory, SD card, backups and settings stay on your own device.</p>
<p>The calculator&rsquo;s software is HP&rsquo;s firmware 2.15 for the 50g and its boot loader, &copy; Hewlett-Packard, published by HP as a free update for the 49g+ and 50g; it is not covered by the GPL. The processor emulation is CryptSecure&rsquo;s own ARM920T interpreter with the Samsung S3C2410 peripherals of <b>x49gp</b> by Eddie C. Dost, with Egan Ford, Claudio Daniel Lapilli, Christian Wendt and Nicholas Kirchner, used under the GNU General Public License version 2. This calculator is free software under the GNU GPL version 2; its source, including the x49gp source it is built from with every change marked, is in the GitHub package. Its speed was set against the Museum of HP Calculators&rsquo; N-Queens timings for the 50g.</p>
<p>HP, HP 50g and HP 82240B are trademarks of HP Inc. This independent tribute is not affiliated with or endorsed by HP. With thanks to Eddie C. Dost and the x49gp authors, the Museum of HP Calculators (hpmuseum.org), hpcalc.org and the HP calculator community.</p>
<p class="small">HP 50g Desktop Calculator VER &middot; CryptSecure &middot; Opey&rsquo;s IT</p>
</body></html>
""".replace('LOGO', LOGO).replace('VER', VER).replace('KEY', KEY).replace('EX</table>', ex + '</table>').replace('MANUALS</table>', manuals + '</table>').replace('<td>SPEED</td>', '<td>' + speed() + '</td>')


def pdf():
    from playwright.sync_api import sync_playwright
    src = os.path.join(ROOT, 'docs', 'hp50g-guide.html'); out = os.path.join(ROOT, 'dist', 'HP-50g-User-Guide.pdf')
    with sync_playwright() as pw:
        b = pw.chromium.launch(executable_path='/usr/bin/google-chrome'); p = b.new_page()
        p.goto('file://' + src); p.wait_for_timeout(800)
        p.pdf(path=out, format='Letter', print_background=True, display_header_footer=True, header_template='<span></span>',
              footer_template='<div style="font-size:8px;color:#888;width:100%;text-align:center">HP 50g Desktop Calculator &middot; User guide &middot; page <span class="pageNumber"></span> of <span class="totalPages"></span></div>',
              margin={'top': '16mm', 'bottom': '16mm', 'left': '16mm', 'right': '16mm'})
        b.close()
    return out


if __name__ == '__main__':
    open(os.path.join(ROOT, 'docs', 'hp50g-guide.html'), 'w', encoding='utf-8').write(guide())
    out = pdf()
    import re
    pages = len(re.findall(rb'/Type\s*/Page[^s]', open(out, 'rb').read()))
    open(os.path.join(ROOT, 'dist', 'guide-pages.txt'), 'w').write(str(pages))
    print('wrote', out, pages, 'pages')
