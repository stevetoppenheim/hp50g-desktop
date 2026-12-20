"""The HP 50g page in Chrome, used as a person uses it: mouse clicks on the keys and on the white and orange legends
(the plot legends as a chord), this computer's keyboard, the Stack panel and its copy buttons, Ctrl+C and Ctrl+V with
the real clipboard (Excel cells in, rows and columns out), the Printer panel (the 50g printing its screen over
infrared), Print to this computer's printer, the SD card in Files (load, list, save), Settings (Theme, Key click,
Beeper), the self-test, a backup saved and restored, and no page errors.
Usage: xvfb-run -a python3 tests/browser50.py [url]  (default: dist/HP-50g.html)"""
import os, sys, time, json
from playwright.sync_api import sync_playwright
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
URL = sys.argv[1] if len(sys.argv) > 1 else 'file://' + os.path.join(ROOT, 'dist', 'HP-50g.html')
fails, total = [], 0


def check(what, ok, detail=''):
    global total
    total += 1
    print(('PASS ' if ok else 'FAIL ') + what + ('' if ok else '  -> %r' % (detail,)), flush=True)
    if not ok: fails.append(what)


with sync_playwright() as pw:
    b = pw.chromium.launch(executable_path='/usr/bin/google-chrome', headless=False)
    ctx = b.new_context(viewport={'width': 1300, 'height': 1000}, permissions=['clipboard-read', 'clipboard-write'], accept_downloads=True)
    p = ctx.new_page(); errs = []
    p.on('pageerror', lambda e: errs.append(str(e)))
    p.on('console', lambda m: m.type == 'error' and errs.append(m.text))
    t0 = time.time(); p.goto(URL)
    p.wait_for_function("window.__HP50 && !document.querySelector('#calc').classList.contains('off')", timeout=60000)
    check('the calculator is ready within 15 s (%.1f s)' % (time.time() - t0), time.time() - t0 < 15)
    time.sleep(1)
    lv = lambda: [l['text'] for l in p.evaluate('window.__HP50.levels()')]
    kinds = lambda: [l['kind'] for l in p.evaluate('window.__HP50.levels()')]
    def click(*keys, gap=0.18):
        for k in keys: p.locator('#keys button[data-k="%s"]' % k).click(); time.sleep(gap)
    def settle(s=1.2): time.sleep(s)
    def done(extra=1.0):          # until the calculator has finished what it was given (keys, a paste, a copy), however long it takes
        time.sleep(0.4); p.wait_for_function('!window.__HP50.busy()', timeout=120000); time.sleep(extra)
    def stack_shown():
        p.evaluate("window.__HP50.send({ cmd: 'stack' })"); time.sleep(0.4)

    # RPN, by the keys: MODE, +/- (Operating Mode), OK
    click('MODE', '+/-', 'F6'); settle()
    # mouse: 12 ENTER 30 +
    click('1', '2', 'ENTER', '3', '0', '+'); settle(); stack_shown()
    check('mouse clicks: 12 ENTER 30 + gives 42', lv()[:1] == ['42'], lv())
    # a white legend: x squared (left shift over the square root key)
    p.locator('.sh [data-k="SQRT"][data-shift="l"]').click(); settle(); stack_shown()
    check('the white legend x\u00b2 squares level 1: 1764', lv()[:1] == ['1764'], lv())
    # an orange legend: right shift over 8 is TRIG: a menu opens, CANCEL closes it
    p.locator('.sh [data-k="8"][data-shift="r"]').click(); settle()
    shot_trig = p.evaluate('Array.from(window.__HP50.lcd())')
    click('ON'); settle()
    # the plot legend Y= over F1: the left shift held with F1 (a chord): the PLOT - FUNCTION screen
    p.locator('.sh [data-k="F1"][data-shift="l"]').click(); settle(3)
    lcd = p.evaluate('Array.from(window.__HP50.lcd())'); top = sum(1 for v in lcd[:131 * 8] if v > 7)
    if os.environ.get('DUMP'): open(os.environ['DUMP'], 'w').write(json.dumps(lcd))
    click('ON'); settle()
    # the home screen's top 8 rows have 119 dark dots; PLOT - FUNCTION's title bar, checkered, has 341
    check('the Y= legend (shift held with F1) opens PLOT - FUNCTION (its checkered title bar)', top > 250, top)
    # this computer's keyboard: digits, Enter, and a letter as its key: 7 Enter, S (SIN) needs RAD...: use 9 Enter * (multiply)
    p.keyboard.type('9'); p.keyboard.press('Enter'); settle(0.5); p.keyboard.type('*'); settle(); stack_shown()
    check('the computer\u2019s keyboard: 9 Enter * gives 1764 \u00d7 9 = 15876', lv()[:1] == ['15876'], lv())
    # Delete is DEL (left shift, back arrow): typing 123, two lefts, Delete leaves 13
    p.keyboard.type('123'); p.keyboard.press('ArrowLeft'); p.keyboard.press('ArrowLeft'); settle(0.4); p.keyboard.press('Delete'); settle(0.4); p.keyboard.press('Enter'); settle(); stack_shown()
    check('the Delete key is DEL: 123, two lefts, Delete, Enter gives 13', lv()[:1] == ['13'], lv()[:2])
    p.keyboard.press('Backspace'); settle(0.6); stack_shown()
    p.click('#bHelp'); settle(0.4)
    helptext = p.inner_text('#helpTable')
    check('the keyboard help names the 50g\u2019s shift colours (white, orange) and no other calculator\u2019s', 'white' in helptext and 'orange' in helptext and 'purple' not in helptext and 'green' not in helptext, helptext[:120])
    p.keyboard.press('Escape'); settle(0.4)

    # the Stack panel: open it, its levels, the copy button of level 1
    p.click('#bStack'); settle(1); stack_shown()
    shown = p.locator('#levels .lv span').all_inner_texts()
    check('the Stack panel shows level 1 as 15876', any('15876' in s for s in shown[:1]), shown[:3])
    p.locator('#levels .lv').first.locator('.cp').click(); settle(0.5)
    clip = p.evaluate('navigator.clipboard.readText()')
    check('the copy button puts level 1 on the clipboard: 15876', clip == '15876', clip)
    # paste Excel cells: a 2 x 3 block, with tabs and new lines, as Excel copies them
    p.evaluate("navigator.clipboard.writeText('1.5\\t2\\t3\\r\\n4\\t5\\t-6\\r\\n')"); p.keyboard.press('Control+v'); done(); stack_shown()
    l1 = p.evaluate('window.__HP50.levels()[0]')
    check('Ctrl+V with Excel cells puts a 2 \u00d7 3 matrix on the stack', l1['kind'] == 'Matrix' and len(l1.get('cells', [])) == 2 and len(l1['cells'][0]) == 3, l1)
    # Ctrl+C: the matrix back as rows and columns (tabs and new lines), ready for Excel
    p.keyboard.press('Control+c'); settle(0.8)
    clip = p.evaluate('navigator.clipboard.readText()')
    rows = [r.split('\t') for r in clip.split('\r\n')]
    check('Ctrl+C copies the matrix as rows and columns for Excel', len(rows) == 2 and len(rows[0]) == 3 and rows[1][2].startswith('-6'), clip)
    # a number with this computer's format and a currency sign, as copied from a spreadsheet cell
    p.evaluate("navigator.clipboard.writeText('$1,234.50')"); p.keyboard.press('Control+v'); done(); stack_shown()
    check('pasting $1,234.50 gives 1234.5', lv()[:1] == ['1234.5'], lv()[:1])
    # a program pasted as text, then run
    p.evaluate("navigator.clipboard.writeText('\\u00ab 1 2 3 4 5 6 7 8 9 10 + + + + + + + + + \\u00bb')"); p.keyboard.press('Control+v'); done(); stack_shown()
    check('a pasted program arrives as a program', kinds()[:1] == ['Program'], kinds()[:1])
    p.keyboard.type('EVAL') if False else click('EVAL'); settle(2); stack_shown()
    check('and runs: 1 to 10 summed is 55', lv()[:1] == ['55'], lv()[:1])
    # Copy writes out a program with the 50g's own decompiler
    p.evaluate("navigator.clipboard.writeText('\\u00ab 2 3 * \\u00bb')"); p.keyboard.press('Control+v'); done()
    p.evaluate("navigator.clipboard.writeText('')"); p.keyboard.press('Control+c')
    for _ in range(100):          # the 50g writes the program out first (->STR): until the clipboard is filled
        time.sleep(0.2)
        if p.evaluate('navigator.clipboard.readText()'): break
    clip = p.evaluate('navigator.clipboard.readText()')
    check('Ctrl+C on a program writes it out: \u00ab 2 3 * \u00bb', '2 3 *' in clip, clip)

    # the printer: the panel, then -34 CF PRLCD typed in ALPHA... sent as typed text by the page's own typing
    p.click('#bPrinter'); settle(0.5)
    p.evaluate("window.__HP50.send({ cmd: 'type', text: '-34 CF PRLCD', enter: true })")
    p.wait_for_function("document.querySelectorAll('#paper canvas').length >= 10", timeout=90000)
    check('PRLCD prints the display: 10 lines of graphics on the paper', p.locator('#paper canvas').count() >= 10, p.locator('#paper canvas').count())
    # Print to this computer's printer: the print dialog is opened with the printout (window.print is watched)
    p.evaluate("window.__printed = 0; const op = HTMLIFrameElement.prototype; const d = Object.getOwnPropertyDescriptor(op, 'contentWindow'); Object.defineProperty(op, 'contentWindow', { get() { const w = d.get.call(this); if (w && !w.__w) { w.__w = 1; w.print = () => { window.__printed++; }; } return w; } });")
    p.click('#bPrPrint'); time.sleep(2)
    check('Print\u2026 sends the printout to this computer\u2019s printer (the print dialog)', p.evaluate('window.__printed') == 1, p.evaluate('window.__printed'))
    p.click('#bPrCopyPic'); settle(1)
    has_png = p.evaluate("navigator.clipboard.read().then(items => items.some(i => i.types.includes('image/png')))")
    check('Copy picture puts the printout on the clipboard as a picture', has_png, has_png)

    # Files: load a file onto the SD card; it is listed; Save brings it back as a download
    p.click('#bFiles'); settle(0.5)
    path = '/tmp/HELLO50.TXT'; open(path, 'w').write('"Hello from a file"')
    with p.expect_file_chooser() as fc: p.click('#bLoad')
    fc.value.set_files(path); settle(2)
    p.click('#bFiles'); settle(1)
    names = p.locator('#cardList .row span:first-child').all_inner_texts()
    check('a loaded file is on the SD card, in the Files list', any('HELLO50.TXT' in n for n in names), names)
    with p.expect_download() as dl: p.locator('#cardList .row', has_text='HELLO50.TXT').locator('button', has_text='Save').click()
    d = dl.value; data = open(d.path(), 'rb').read()
    check('Save brings the file back from the card unchanged', data == b'"Hello from a file"', data[:40])
    p.locator('#files [data-close]').click(); settle(0.5)

    # Settings: Theme, Key click, Beeper are kept
    p.click('#bMenu'); settle(0.3)
    p.locator('#theme button[data-v="dark"]').click(); settle(0.3)
    check('Theme: dark is applied to the page', p.evaluate('document.documentElement.dataset.theme') == 'dark')
    p.click('#swClick'); settle(0.2)
    s = json.loads(p.evaluate("localStorage.getItem('hp50g.settings')"))
    check('Key click off is kept in the settings', s.get('click') is False, s)
    p.click('#swClick'); p.locator('#theme button[data-v=""]').click(); settle(0.2)
    # the self-test: display and keyboard steps skipped, the known answers checked on a separate calculator
    p.click('#bSelfTest'); settle(0.5)
    p.click('#stSkip'); settle(0.3); p.click('#stSkip')
    p.wait_for_function("/Self-test (passed|finished|FAILED)/.test(document.querySelector('#stmsg').textContent)", timeout=180000)
    msg = p.inner_text('#stmsg')
    check('the self-test\u2019s known answers are all right', 'answers right' in msg and 'FAILED' not in msg, msg)
    p.click('#stStop'); settle(0.3)

    # a backup: saved, the stack changed, restored
    p.evaluate("window.__HP50.send({ cmd: 'type', text: '\"KEEP\"', enter: true })"); done(); stack_shown()
    p.click('#bFiles'); settle(0.3)
    with p.expect_download() as dl: p.click('#bBackup')
    bk = dl.value.path(); bkname = dl.value.suggested_filename
    p.locator('#files [data-close]').click(); click('BKSP'); settle(1)
    p.click('#bFiles'); settle(0.3)
    with p.expect_file_chooser() as fc: p.click('#bRestore')
    fc.value.set_files(bk); time.sleep(6); stack_shown()
    import datetime
    check('the backup is named with this computer\'s date, not London\'s', bkname == 'HP 50g backup %s.h50' % datetime.date.today().isoformat(), bkname)
    check('a saved backup (%s) restores the stack' % bkname, '"KEEP"' in lv()[:1], lv()[:2])
    check('no page errors', not errs, errs[:3])
    b.close()
print(('FAIL ' if fails else 'PASS ') + '%d of %d passed' % (total - len(fails), total))
sys.exit(1 if fails else 0)
