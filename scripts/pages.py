#!/usr/bin/env python3
"""Builds the opey.org pages for the HP 50g: dist/hp50g-product-page.html and dist/hp50g-try-page.html, each one
WordPress Custom HTML block. The calculator runs in a sealed frame (iframe srcdoc) holding dist/HP-50g.html.
Run scripts/build.py first. (From the 48GX's scripts/pages.py.)"""
import base64, os, re, sys
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(ROOT, 'scripts'))
from ascii import esc_html
from build import VERSION, KEY
SITE = 'https://www.opey.org/opeyit/'
SLUG = 'hp50g'
REV = '1.0'
TEMPLATE = os.path.join(ROOT, 'web', 'page-template.html')    # the shared CryptSecure product-page template (HP-41CX page)
UP = 'https://www.opey.org/opeyit/wp-content/uploads/2026/12/'
GH = 'https://github.com/stevetoppenheim/'
N, S = 'HP 50g', '50g'
ZIP, PDF = 'HP-50g-Desktop-Calculator-v%s.zip' % VERSION, 'HP-50g-User-Guide.pdf'
# HP's manuals, included byte for byte (as the owner supplied them), under these names
MANUALS = [('hp50g-um-en.pdf', 'HP 50g User&rsquo;s Manual'), ('hp50g-quick-start-en.pdf', 'HP 50g Quick Start Guide (F2229-90201)'),
           ('hp49gplus-um-en.pdf', 'HP 49g+ User&rsquo;s Manual'), ('hp49gplus-48gII-aur-en.pdf', 'HP 49g+ / 48gII Advanced User&rsquo;s Reference')]
# the guide's real page count and the download's real size, read from the files (release order: build, pages, shots,
# guide, package, pages, package); until they exist the page says PENDING, which the deployment audit refuses
_ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
_pdf = os.path.join(_ROOT, 'dist', 'HP-50g-User-Guide.pdf')
import glob as _glob
_zs = _glob.glob(os.path.join(_ROOT, 'dist', 'release', 'HP-50g-Desktop-Calculator-v*.zip'))
try:
    import pypdf as _pp
    GUIDE_PAGES = len(_pp.PdfReader(_pdf).pages) if os.path.exists(_pdf) else 'PAGES-PENDING'
except ImportError:
    GUIDE_PAGES = 'PAGES-PENDING'
ZIPSIZE = '%.1f MB' % (os.path.getsize(_zs[0]) / 1e6) if len(_zs) == 1 else 'SIZE-PENDING'


def svg(t, i):
    return re.findall(r'<svg.*?</svg>', t, flags=re.S)[i]


def section(t, name):
    a = t.index('<!-- ================= ' + name)
    b = t.index('<!-- =================', a + 10)
    return a, b


# how fast it runs, as measured by tests/speed50.js against published HP 50g timings; until measured the page says
# SPEED-PENDING, which the deployment audit refuses
try:
    SPEED = open(os.path.join(_ROOT, 'dist', 'speed50.txt'), encoding='utf-8').read().strip()
except OSError:
    SPEED = 'SPEED-PENDING'
FIRMWARE = 'HP&rsquo;s 50g firmware 2.15'
ENGINE = 'an emulated ARM920T processor with x49gp&rsquo;s S3C2410 peripherals'


def product():
    t = open(TEMPLATE, encoding='utf-8').read()
    PLAY, DL = svg(t, 0), svg(t, 1)
    try_url, page_url, gh = SITE + SLUG + '-try-page/', SITE + SLUG + '/', GH + SLUG + '-desktop'
    img = base64.b64encode(open(os.path.join(ROOT, 'docs', 'img', 'hp50g-hero.webp'), 'rb').read()).decode()

    def rep(a, b, must=True):
        nonlocal t
        if must: assert a in t, 'template text not found: ' + a[:60]
        t = t.replace(a, b)
    h0 = t.index('<!--\n====='); h1 = t.index('-->', h0) + 3
    t = t[:h0] + '''<!--
=====================================================
HP 50g DESKTOP CALCULATOR PAGE  (opey.org/opeyit/%s/)
Page rev %s  |  2026-12-20  |  calculator %s (HP 50g firmware 2.15 on CryptSecure's ARM920T interpreter with x49gp's
S3C2410 peripherals, GPL-2.0)
Built on the CryptSecure page system: same navy and gold palette, type, buttons and sections.
Self-contained: scoped CSS under #h41, no JavaScript (FAQ uses native <details>).
Paste into ONE Custom HTML block on a page with the slug  %s
Before publishing, upload to Media (December 2026, so the files land in /2026/12/):
  %s
  %s
%s
=====================================================
-->''' % (SLUG, REV, VERSION, SLUG, ZIP, PDF, '\n'.join('  ' + f for f, _ in MANUALS)) + t[h1:]
    a, b = section(t, 'HERO')
    hero = '''<!-- ================= HERO ================= -->
<header class="x41-hero">
  <div class="x41-wrap">
    <div class="x41-hero-g" style="grid-template-columns:1fr !important">
      <div class="x41-hero-t">
        <div class="x41-badges">
          <span class="x41-bdg x41-bdg-gold">Version %(v)s</span>
          <span class="x41-bdg x41-bdg-new">Free &amp; open source</span>
          <span class="x41-bdg x41-bdg-line">Desktop &middot; Phone &middot; Tablet</span>
        </div>
        <h1>HP 50g Desktop Calculator</h1>
        <p class="x41-tag">HP&rsquo;s last great graphing calculator, RPN and algebraic, on every screen you own.</p>
        <p class="x41-sub">The HP 50g of 2006, running HP&rsquo;s own firmware 2.15: its computer algebra system, plotting, the equation and matrix writers, units, the numeric solver and finance, the Equation Library and the periodic table, RPL programming and its SD card. <strong>Every function of the 50g, with its keyboard, its infrared printer and its own hardware tests.</strong> Tap it on your iPhone, iPad or Android phone, run it in any browser, or install the desktop app that floats beside Excel and Word.</p>
        <div class="x41-ctas">
          <a href="%(try)s" class="x41-btn x41-btn-gold">%(PLAY)sOpen it now, on any device</a>
          <a href="%(zip)s" class="x41-btn x41-btn-ghost" download>%(DL)sDownload for desktop</a>
        </div>
        <p class="x41-hnote">iPhone &middot; iPad &middot; Android &middot; Windows &middot; Mac &middot; Linux &middot; Chromebook &middot; Free, no account</p>
        <div class="x41-tlinks">
          <a class="x41-tlink" href="#heritage">1999&ndash;2015</a>
          <a class="x41-tlink" href="#faithful">What&rsquo;s faithful</a>
          <a class="x41-tlink" href="#programs">Programs</a>
          <a class="x41-tlink" href="#install">Install</a>
          <a class="x41-tlink" href="#library">50g library</a>
        </div>
      </div>
      <div class="x41-hero-pic" style="max-width:760px !important;margin:6px auto 0 !important">
        <img src="data:image/webp;base64,%(img)s" alt="The HP 50g Desktop Calculator showing a plot of SIN(X), with the stack view (a matrix, a unit, a number and a program) and the HP 82240B printer strip holding the same plot" width="2188" height="1904" loading="eager" decoding="async" style="width:100%%%% !important;max-width:100%%%% !important;height:auto !important;border-radius:14px !important;transform:none !important">
      </div>
    </div>
  </div>
</header>
<div class="x41-trim" aria-hidden="true"></div>

''' % {'v': VERSION, 'try': try_url, 'PLAY': PLAY, 'DL': DL, 'zip': UP + ZIP, 'img': img}
    t = t[:a] + hero.replace('%%', '%') + t[b:]
    rep('Original 41CX ROM', 'HP&rsquo;s own 50g firmware')
    rep('Programs to disk', 'Copy, paste &amp; print with Excel')
    rep('The 41 was built to go wherever its owner went: the lab, the cockpit, the field, orbit. This one does too.', 'The 50g went to every engineering class, exam room and lab of its decade. This one goes everywhere too.')
    rep('Either way it comes up as a genuine HP-41CX, ready to use.', 'Either way it comes up as a new HP 50g, on HP&rsquo;s factory settings, ready to use.', must=False)
    rep('Made for touch: tap the keys like the real 41', 'Made for touch: tap the keys and the shift legends')
    rep('Save and load programs and backups', 'HP 49/50 files, the SD card and backups')
    rep('<span class="x41-lcd">41CX</span>', '<span class="x41-lcd">50g</span>')
    rep('Free &middot; PDF &middot; 10 pages', 'Free &middot; PDF &middot; %s pages' % GUIDE_PAGES)
    rep('Install, first start, keyboard shortcuts, the stack view, saving and loading programs, memory backups, plug-in modules and troubleshooting, with real screenshots.',
        'Install on every device, the keyboard and its shifts, RPN and algebraic, worked examples, plotting, programs, the SD card and files, the printer, Excel and Word, backups, the self-tests and troubleshooting, with real screenshots. HP&rsquo;s own 50g manuals come with it.')
    rep('<span>Programs</span><span>Backups</span><span>Modules</span>', '<span>Plotting</span><span>Programs</span><span>SD card</span>')
    rep('1.4 MB &middot; Chrome or Edge 116+', ZIPSIZE + ' &middot; Chrome or Edge 116+')
    rep('Free and open source (GPL-3.0)', 'Free and open source (GPL-2.0, as x49gp)')
    a, b = section(t, 'HERITAGE')
    tape = [('1999', 'HP 49G', 'Released in August 1999: the 48&rsquo;s successor, with a computer algebra system and flash memory, so its software could be updated.'),
            ('2003', 'HP 49g+', 'Released in August 2003: a new ARM processor running the 49&rsquo;s software, a bigger display, an SD card slot and USB.'),
            ('2006', 'HP 50g', 'Introduced in 2006 with the 49g+&rsquo;s features and a serial port, in black with white and orange shift legends. HP discontinued it in 2015.'),
            ('Today', 'x49gp', 'x49gp, by Eddie C. Dost with others, emulated the 49g+ and 50g&rsquo;s Samsung S3C2410 chip, free under the GPL.')]
    tp = ''.join('<div class="x41-yr%s"><div class="x41-yr-n">%s</div><h4>%s</h4><p>%s</p></div>\n' % (' x41-key' if k == 2 else '', y, h, p) for k, (y, h, p) in enumerate(tape))
    her = '''<!-- ================= HERITAGE ================= -->
<section class="x41-sec x41-her" id="heritage">
  <div class="x41-wrap">
    <div class="x41-head">
      <span class="x41-kicker"><span class="x41-kc">PLOT</span>A Hewlett-Packard classic</span>
      <h2 class="x41-h2">The last of HP&rsquo;s great RPL calculators.</h2>
      <p class="x41-lead">The HP 50g joined RPN and algebraic entry to a computer algebra system, a graphics display, units, an SD card and RPL, the language that could build anything. It was the calculator of engineering students, surveyors and scientists for a decade.</p>
    </div>
    <div class="x41-tape x41-n4">
%s    </div>
    <div class="x41-her-now">
      <div class="x41-yr-n">2026</div>
      <div><h3>On every screen, alongside your work.</h3><p>This edition runs %s on %s, compiled for the browser and checked task by task as a 50g user works: HP&rsquo;s own examples, the applications, programs, printing and the 50g&rsquo;s own hardware tests.</p></div>
    </div>
    <p class="x41-her-fine">Sources: <a href="https://en.wikipedia.org/wiki/HP_49/50_series" target="_blank" rel="noopener">HP 49/50 series (Wikipedia)</a> &middot; <a href="https://sourceforge.net/projects/x49gp/" target="_blank" rel="noopener">x49gp</a></p>
  </div>
</section>

''' % (tp, FIRMWARE, ENGINE)
    t = t[:a] + her + t[b:]
    a, b = section(t, 'FAITHFUL')
    cards = [('ON', 'HP&rsquo;s own 50g firmware', 'The calculator runs HP&rsquo;s firmware 2.15 and boot loader on an emulation of the 50g&rsquo;s ARM processor and Samsung chip: every application, menu, message and quirk is HP&rsquo;s.'),
             ('&#8624;', 'Four functions per key', 'The key&rsquo;s own, the white left-shift function, the orange right-shift one and the yellow ALPHA letter, printed as on the 50g. Tap a legend or press the shift key.'),
             ('CAS', 'Algebra and calculus', 'The 50g&rsquo;s computer algebra system: exact integers of thousands of digits, factoring, solving, derivatives, integrals, series, matrices and complex numbers.'),
             ('PLOT', 'Every kind of plot', 'Function, polar, parametric, differential equations, conics, truth, statistics and the 3D plots, with ZOOM, TRACE and the FCN tools, as HP made them.'),
             ('SD', 'Continuous memory and the SD card', 'Close the window or restart the computer: everything is still there. The SD card holds files you load from your computer and files the 50g writes, as on the 50g.'),
             ('I/O', 'The printer and the hardware tests', 'PR1 and PRLCD print by infrared to an HP 82240B on screen; print it on your own printer or copy it into Word. ON with F4 opens HP&rsquo;s own system tests.')]
    fa = '''<!-- ================= FAITHFUL ================= -->
<section class="x41-sec" id="faithful">
  <div class="x41-wrap">
    <div class="x41-head">
      <span class="x41-kicker"><span class="x41-kc">MODE</span>Faithful to the original</span>
      <h2 class="x41-h2">It works like your 50g, key for key.</h2>
      <p class="x41-lead">The faceplate follows the HP 50g: its 51 keys, the white and orange shift keys and legends, the yellow ALPHA letters, the cursor pad, the 131&times;80 dot display and its six indicators.</p>
    </div>
    <div class="x41-fgrid">
%s    </div>
  </div>
</section>

''' % ''.join('      <div class="x41-fc"><span class="x41-kc">%s</span><h4>%s</h4><p>%s</p></div>\n' % c for c in cards)
    t = t[:a] + fa + t[b:]
    a, b = section(t, 'DESK')
    desk = t[a:b]
    regs = ''.join('        <div class="x41-reg%s"><b>%s</b><span>%s</span></div>\n' % (' x41-x' if k == '1:' else '', k, v) for k, v in
                   [('4:', '[[1 2] [3 4]]'), ('3:', '3.5_km'), ('2:', '1.41421356237'), ('1:', '\u00ab Program \u00bb')])
    desk = re.sub(r'(<div class="x41-stk-h">)(.*?)(</div>\n)(.*?)(        <p class="x41-stk-n">)', lambda m_: m_.group(1) + 'Stack <span>EVERY OBJECT</span>' + m_.group(3) + regs + m_.group(5), desk, flags=re.S)
    desk = desk.replace('The stack view opens beside the calculator. Click any value to copy it.', 'The stack view opens beside the calculator. Each level has its own copy button; in algebraic mode it lists the results, ANS(1) first.')
    desk = desk.replace('A 41 that works alongside Excel.', 'A 50g that works alongside Excel and Word.')
    desk = desk.replace('<li><b>Ctrl+Shift+4</b> brings it up from Excel, Word or any program</li>', '<li><b>Ctrl+Shift+%s</b> brings it up from Excel, Word or any program</li>' % KEY)
    desk = desk.replace('<li><b>On top</b> keeps it floating above other windows while you work</li>', '<li><b>Pin</b> keeps it floating above other windows while you work</li>')
    desk = desk.replace('See <b>T, Z, Y, X, LASTx and ALPHA</b> at full precision', 'See <b>every level of the stack</b>: numbers at full precision, exact integers, matrices, units, programs')
    desk = desk.replace('<li><kbd>Ctrl</kbd>+<kbd>C</kbd> copies X into a spreadsheet cell</li>', '<li><kbd>Ctrl</kbd>+<kbd>C</kbd> copies level 1 into a cell; a matrix copies as rows and columns, a program as the 50g&rsquo;s own listing</li>')
    desk = desk.replace('<li><kbd>Ctrl</kbd>+<kbd>V</kbd> keys a number in, separators and exponents included</li>', '<li><kbd>Ctrl</kbd>+<kbd>V</kbd> pastes numbers in your own number format, a block of cells as a matrix, and programs in RPN or algebraic syntax</li>')
    desk = desk.replace('<li>Resize it freely: the faceplate stays sharp at any size</li>', '<li>The printer prints to your own printer, or copies into Word</li>')
    t = t[:a] + desk + t[b:]
    a, b = section(t, 'PROGRAMS')
    prog = '''<!-- ================= PROGRAMS ================= -->
<section class="x41-sec" id="programs">
  <div class="x41-wrap">
    <div class="x41-prog">
      <div class="x41-prog-vis" aria-hidden="true">
        <div class="x41-ptape"><pre>&laquo; &rarr; r
  &laquo; r SQ &pi; * &rarr;NUM
    "AREA" &rarr;TAG
  &raquo;
&raquo;</pre><small>an RPL program &middot; as the 50g lists it</small></div>
      </div>
      <div>
        <span class="x41-kicker"><span class="x41-kc">PRG</span>Programs and files</span>
        <h3 style="font-size:24px !important;font-weight:800 !important;color:#1a2a3a !important;margin:0 0 10px !important">Write it, load it, share it.</h3>
        <p style="font-size:15px !important;color:#5a6573 !important;margin:0 0 6px !important">The 50g programs in RPL, with local variables, loops, tests, menus, input forms and graphics, written in RPN or algebraic syntax. Here you can also paste programs in from text, copy them out as listings, and keep them as HP 49/50 files.</p>
        <div class="x41-fmt">
          <div><b>HP 49/50 files</b><span>Binary (HPHP49) files and text, saved from level 1 or loaded onto the SD card and into memory.</span></div>
          <div><b>The SD card</b><span>Port 3, as on the 50g: the filer reads it, STO and RCL use it, and your computer&rsquo;s files go onto it.</span></div>
          <div><b>Libraries</b><span>Store a library in a port, warm start, and it is attached, as on the 50g.</span></div>
          <div><b>Memory backups</b><span>One file restores the whole calculator, the SD card included, on any computer.</span></div>
        </div>
      </div>
    </div>
  </div>
</section>

'''
    t = t[:a] + prog + t[b:]
    a = t.index('<!-- ================= HP-41 LIBRARY'); b = t.index('<!-- =================', a + 10)
    lib = [('HP', 'HP heritage', 'History and specifications', '', [
              ('https://en.wikipedia.org/wiki/HP_49/50_series', 'HP 49/50 series', 'Wikipedia', 'The 49G, 49g+, 48gII and 50g: their history, hardware and software.'),
              ('https://www.hpcalc.org/hp49/programming/libs/', 'HP 49/50 library tools', 'hpcalc.org', 'Tools for making and managing 49g+ and 50g libraries, at hpcalc.org, the largest HP calculator archive, with programs of every kind.')]),
           ('SRC', 'The software', 'Where it comes from', ' x41-key', [
              ('https://sourceforge.net/projects/x49gp/', 'x49gp, by Eddie C. Dost and others', 'SourceForge', 'The emulation of the 50g&rsquo;s Samsung S3C2410 peripherals this calculator builds on, free under the GNU GPL v2.'),
              (gh, 'This calculator&rsquo;s source', 'GitHub', 'The browser edition, its ARM interpreter, the tests, and the x49gp source it is built from with its changes.')]),
           ('DOC', 'Manuals', 'HP&rsquo;s reference, included', ' x41-gold', [
              (UP + f, n + ' (on this site)', 'opey.org', d) for (f, n), d in zip(MANUALS, [
                  'HP&rsquo;s own guide: the user&rsquo;s manual for the 50g, its keystrokes and examples apply as printed; it comes in the download too (PDF).',
                  'HP&rsquo;s step-by-step start for the 50g, its worked examples checked on this calculator (PDF).',
                  'The 49g+ manual, the 50g&rsquo;s twin in software: applications and examples in depth (PDF).',
                  'Every command with its arguments and results, for the 49g+, 48gII and 50g (PDF).'])]),
           ('USER', 'Community', 'The people who keep it going', ' x41-grn', [
              ('https://www.hpmuseum.org/forum/', 'HP Forum', 'hpmuseum.org', 'A very active HP calculator community, with years of HP 50g knowledge in its archives.'),
              ('https://hpcc.org/', 'Handheld and Portable Computer Club', 'hpcc.org', 'The HPCC, a club for users of HP calculators, and its journal, Datafile.')])]
    blocks = ''
    for kc, h3, sub, cls, links in lib:
        lis = ''.join('          <li><a href="%s" target="_blank" rel="noopener"><b>%s</b><i>%s</i><span>%s</span></a></li>\n' % l for l in links)
        blocks += '      <div class="x41-lc%s">\n        <div class="x41-lc-h"><span class="x41-kc">%s</span><div><h3>%s</h3><span class="x41-lc-s">%s</span></div></div>\n        <ul class="x41-ll">\n%s        </ul>\n      </div>\n' % (cls, kc, h3, sub, lis)
    t = t[:a] + '''<!-- ================= HP 50g LIBRARY (links checked 19 December 2026) ================= -->
<section class="x41-sec x41-gray" id="library">
  <div class="x41-wrap">
    <div class="x41-head">
      <span class="x41-kicker"><span class="x41-kc">LIB</span>The 50g library</span>
      <h2 class="x41-h2">Where the 50g still lives.</h2>
      <p class="x41-lead">Its story, the software it runs on, HP&rsquo;s manuals and the community that never put it down.</p>
    </div>
    <div class="x41-lib">
%s    </div>
  </div>
</section>

''' % blocks + t[b:]
    a, b = section(t, 'FAQ')
    faq = [('Is it the real HP 50g software?', 'Yes. It runs HP&rsquo;s firmware 2.15 for the 50g, which HP published as a free update for the 49g+ and 50g, with HP&rsquo;s boot loader, on an emulation of the 50g&rsquo;s ARM processor and Samsung S3C2410 chip. Every application, menu and message is HP&rsquo;s.'),
           ('RPN or algebraic?', 'Both, as on the 50g. It starts in algebraic mode, as HP ships it; MODE, then +/&minus; and OK, switches to RPN and back. Pastes and copies follow the mode, as the 50g&rsquo;s own listings do.'),
           ('Does it need an internet connection?', 'No. The desktop app and the <code>HP-50g.html</code> file run entirely offline. The web app needs a connection only to open the page. Your calculations never leave your device.'),
           ('Does it work with Excel and Word?', 'Yes. <kbd>Ctrl</kbd>+<kbd>C</kbd> copies level 1 at full precision in your computer&rsquo;s own number format; a matrix copies as rows and columns, a program as the 50g&rsquo;s listing. <kbd>Ctrl</kbd>+<kbd>V</kbd> pastes numbers, amounts, blocks of cells and programs. Pin floats the calculator above your work, and the printer prints to your own printer or copies into Word.'),
           ('Can I load my HP 49 and 50 programs and libraries?', 'Yes. Files &gt; Load files (or drop them on the calculator) puts them on the SD card, as you would with a real card, and can store them straight into memory. HP 49/50 binary files and text both work.'),
           ('How fast is it?', SPEED),
           ('Which devices and browsers does it work on?', 'Practically all of them. The <strong>web app</strong> runs in Safari, Chrome, Edge, Firefox and Samsung Internet on iPhone, iPad, Android, Mac, Windows, Linux and Chromebook. The <strong>desktop app</strong> adds its own window, the Ctrl+Shift+%s hotkey and Pin, and installs in Chrome or Edge.' % KEY),
           ('Is there an iPhone or Android app?', 'No app store needed. Open <a href="%s">the web app</a> and choose <strong>Add to Home Screen</strong>. It gets its own icon and opens full screen like an app.' % try_url),
           ('Is it really free?', 'Yes, and open source under the GNU GPL v2, as x49gp is. No ads, no tracking, nothing collected. <a href="%s" target="_blank" rel="noopener">The user guide</a> covers everything else, and HP&rsquo;s own 50g manuals are included.' % (UP + PDF))]
    fq = '''<!-- ================= FAQ ================= -->
<section class="x41-sec">
  <div class="x41-wrap">
    <div class="x41-head">
      <span class="x41-kicker"><span class="x41-kc">?</span>Questions</span>
      <h2 class="x41-h2">Frequently Asked Questions</h2>
    </div>
    <div class="x41-faq">
%s    </div>
  </div>
</section>

''' % ''.join('      <details%s><summary>%s</summary><div class="x41-ans">%s</div></details>\n' % (' open' if k == 0 else '', q, a_) for k, (q, a_) in enumerate(faq))
    t = t[:a] + fq + t[b:]
    rep('The HP-41 was one of the great machines of its era: programmable, expandable and built to last. I worked at HP, and this project is my thank-you to the people who designed it and to everyone who still keeps one within reach.',
        'The HP 50g was the last of a great line: RPL, a computer algebra system and a keyboard engineers trusted with their work. I worked at HP, and this project is my thank-you to the people who designed it, to Eddie C. Dost and the x49gp authors, and to everyone who still keeps one within reach.')
    rep('Put a 41 back on your desk, and in your pocket.', 'Put a 50g back on your desk, and in your pocket.')
    rep('The original HP-41CX software, on every screen you own.', 'The original HP 50g software, on every screen you own.')
    rep('HP, HP-41 and HP-41CX are trademarks of HP Inc.', 'HP and HP 50g are trademarks of HP Inc.')
    rep('HP-41CX ROM image from the Nonpareil project.', 'HP 50g firmware 2.15 and boot loader &copy; Hewlett-Packard, published by HP as a free update for the 49g+ and 50g.', must=False)
    rep('Processor emulation ported from Nonpareil by Eric Smith (GPL-3.0);', 'Processor emulation: CryptSecure&rsquo;s ARM920T interpreter with the S3C2410 peripherals of x49gp by Eddie C. Dost, with Egan Ford, Claudio Daniel Lapilli, Christian Wendt and Nicholas Kirchner (GPL-2.0);', must=False)
    rep('HP41CX-Desktop-Calculator-v1.0.0.zip', ZIP); rep('HP41CX-User-Guide.pdf', PDF)
    rep(SITE + 'hp41cx-try-page/', try_url); rep('opey.org/opeyit/hp41cx-try-page', 'opey.org/opeyit/' + SLUG + '-try-page', must=False)
    rep(SITE + 'hp41cx/', page_url, must=False); rep('https://github.com/stevetoppenheim/hp41cx-desktop', gh)
    rep('Ctrl+Shift+4', 'Ctrl+Shift+' + KEY, must=False); rep('Control+Shift+4', 'Control+Shift+' + KEY, must=False)
    rep('HP41CX-extension', 'HP-50g-extension', must=False); rep('HP41CX.html', 'HP-50g.html', must=False)
    rep('Documents\\HP41CX', 'Documents\\HP-50g', must=False); rep('Documents/HP41CX', 'Documents/HP-50g', must=False)
    rep('<b>0.0000</b>', '<b>RAD XYZ HEX R= &#39;X&#39; ALG</b>', must=False)
    rep('Your 41 is ready.', 'Your 50g is ready.', must=False)
    rep('HP-41CX', N, must=False); rep('HP-41 links', N + ' links', must=False)
    rep('&middot; GPL-3.0</p>', '&middot; GPL-2.0</p>')
    rep('an &ldquo;On top&rdquo; mode that floats over Excel and Word', 'a Pin button that floats it over Excel and Word', must=False)
    rep('Get it &middot; version 1.0.0', 'Get it &middot; version ' + VERSION); rep('Desktop Calculator 1.0.0 &middot;', 'Desktop Calculator %s &middot;' % VERSION, must=False)
    t = t.replace('/* keycap: the HP-41 key, used as the section marker */', '/* keycap: a calculator key, used as the section marker */')
    t = t.replace('/* PROGRAMS: printer tape + magnetic card */', '/* PROGRAMS: a program listing and the file formats */')
    # section badges: keys of the 50g, not of the 41's keyboard the template was drawn for
    t = t.replace('<span class="x41-kc">X&#8807;Y</span>', '<span class="x41-kc">ENTER</span>').replace('<span class="x41-kc">SST</span>', '<span class="x41-kc">APPS</span>')
    text = re.sub(r'data:image/[a-z]+;base64,[A-Za-z0-9+/=]+', '', t)          # the words, not the picture's data
    leftovers = [w for w in ('41CX', 'hp41', '.h41', '42S', 'Free42', '48GX', 'x48', 'Goodies', 'plug-in module', 'Plug-in module', 'Nonpareil', 'ROM image', 'magnetic', 'GPL-3', 'gold label', 'Gold label', 'personal copy') if w in text]
    return t, leftovers


def trypage():
    css = open(os.path.join(ROOT, 'web', 'try-page.css'), encoding='utf-8').read()
    css = css.replace('grid-template-columns:repeat(3,minmax(0,1fr))', 'grid-template-columns:repeat(2,minmax(0,1fr))')   # four cards, two by two
    app = open(os.path.join(ROOT, 'dist', 'HP-50g.html'), encoding='ascii').read()
    esc = (app.replace('&', '&amp;').replace('"', '&quot;').replace("'", '&#39;').replace('<', '&lt;').replace('>', '&gt;')
           .replace('[', '&#91;').replace(']', '&#93;').replace('\r', '').replace('\n', '&#10;'))
    return """<!-- wp:html -->
<!--
=====================================================
HP 50g DESKTOP CALCULATOR: TRY IT IN YOUR BROWSER  (opey.org/opeyit/%(slug)s-try-page/)
Page rev %(rev)s  |  2026-12-20  |  calculator %(v)s (HP 50g firmware 2.15; CryptSecure ARM920T interpreter with x49gp's
S3C2410 peripherals, GPL-2.0)
Paste this ENTIRE file into ONE Custom HTML block on a page with the slug  %(slug)s-try-page
The calculator runs in a sealed frame (iframe srcdoc), so the theme can't touch it.
Visitors' memory, SD card and programs are kept in their own browser.
Do not edit the long iframe line by hand. Regenerate it with scripts/pages.py.
=====================================================
-->
<div id="h41t">
<style>%(css)s</style>
<div class="t41-top">
  <span class="t41-kick"><span class="t41-kc">ON</span>Try it in your browser</span>
  <h1>The HP 50g, right here.</h1>
  <p class="t41-lead">Tap or click the keys, or use your keyboard: it works on iPhone, iPad, Android, Mac, PC and Chromebook. It starts as a new HP 50g in algebraic mode, as HP ships it: type 1+1 and press ENTER. MODE, +/&minus; and OK switch to RPN. On a phone, choose <b>Add to Home Screen</b> so it opens like an app. Nothing to install, and nothing you do leaves your device.</p>
</div>
<div class="t41-trim" aria-hidden="true"></div>
<div class="t41-stage"><div class="t41-frame"><iframe title="HP 50g Desktop Calculator" loading="eager" allow="clipboard-read; clipboard-write" srcdoc="%(esc)s"></iframe></div></div>
<div class="t41-tips">
  <h2>Quick start</h2>
  <ul class="t41-grid">
    <li class="t41-tip"><b>Keyboard</b><span>Digits, <kbd>+</kbd> <kbd>-</kbd> <kbd>*</kbd> <kbd>/</kbd>, <kbd>Enter</kbd>, <kbd>Backspace</kbd>, the arrow keys and <kbd>Esc</kbd> (ON) work as expected; <kbd>F1</kbd> to <kbd>F6</kbd> are the six menu keys, and letters press the key with that letter. The keyboard button lists the rest.</span></li>
    <li class="t41-tip"><b>Shifts and menus</b><span>Tap a white or orange legend for that function, or the white or orange shift key (<kbd>Tab</kbd>, <kbd>Shift</kbd>+<kbd>Tab</kbd>) and then a key. Menus appear on the bottom line of the display and are run by F1 to F6.</span></li>
    <li class="t41-tip"><b>Plotting</b><span>Y= (the white legend over F1, held with the left shift) takes the equation, then GRAPH (over F3) draws it. In the picture, FCN finds roots, slopes and areas, and ZOOM and TRACE work as on the 50g.</span></li>
    <li class="t41-tip"><b>With Excel and Word</b><span><kbd>Ctrl</kbd>+<kbd>C</kbd> copies level 1 at full precision (a program as its listing), <kbd>Ctrl</kbd>+<kbd>V</kbd> pastes numbers, cells and programs. The printer prints to your own printer or copies its output. Files puts HP 49/50 programs on the SD card.</span></li>
  </ul>
</div>
<div class="t41-cta">
  <h2>Want it one keystroke away?</h2>
  <p>Install the free Chrome &amp; Edge extension for its own window, the Ctrl+Shift+%(key)s hotkey and Pin on top of Excel.</p>
  <div class="t41-btns">
    <a class="t41-btn t41-navy" href="%(site)s%(slug)s/#download">Get the desktop version</a>
    <a class="t41-btn t41-line" href="%(site)s%(slug)s/">About the calculator</a>
  </div>
  <p class="t41-fine">HP and HP 50g are trademarks of HP Inc. Independent, non-commercial tribute; not affiliated with HP Inc. Calculator software: HP's 50g firmware 2.15 and boot loader (&copy; Hewlett-Packard), published by HP as a free update for the 49g+ and 50g; processor emulation: CryptSecure's ARM920T interpreter with the S3C2410 peripherals of x49gp by Eddie C. Dost and others (GNU GPL v2).</p>
</div>
</div>
<!-- /wp:html -->
""" % dict(slug=SLUG, rev=REV, v=VERSION, css=css, esc=esc, key=KEY, site=SITE)


if __name__ == '__main__':
    pt, left = product()
    open(os.path.join(ROOT, 'dist', SLUG + '-product-page.html'), 'w', encoding='ascii').write(esc_html(pt))
    print('product page', len(pt), 'bytes; words left over from the template:', left)
    out = os.path.join(ROOT, 'dist', SLUG + '-try-page.html')
    t = esc_html(trypage())
    open(out, 'w', encoding='ascii').write(t)
    # for the tests, in dist/mock/: each page inside a replica of the opey.org theme (web/theme-mock.css), as on a
    # computer (the theme's 693 px column beside its sidebar) and as on a phone (the column fills the screen)
    theme = open(os.path.join(ROOT, 'web', 'theme-mock.css'), encoding='utf-8').read()
    desk = ('<!doctype html><html><head><meta charset=utf-8><title>%s</title><style>' + theme + '</style></head><body><div class=top></div><div class=ban></div>'
            '<div class=wrapc><div class=side></div><div class="main"><h1 class=ttl>%s</h1><div class="entry-content">%s</div></div></div></body></html>')
    phone = ('<!doctype html><html><head><meta charset=utf-8><meta name=viewport content="width=device-width,initial-scale=1"><title>%s</title><style>' + theme +
             ' .m{padding:0 12px}</style></head><body><div class="m entry-content"><h1 class=ttl>%s</h1>%s</div></body></html>')
    os.makedirs(os.path.join(ROOT, 'dist', 'mock'), exist_ok=True)
    for name, title, block in (('wp50g', 'HP 50g Try Page', t), ('prod50g', 'HP 50g', esc_html(pt))):
        open(os.path.join(ROOT, 'dist', 'mock', name + '.html'), 'w', encoding='utf-8').write(desk % (title, title, block))
        open(os.path.join(ROOT, 'dist', 'mock', name + '-phone.html'), 'w', encoding='utf-8').write(phone % (title, title, block))
    print(out, len(t), 'bytes')
