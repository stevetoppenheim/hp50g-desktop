"""Working with Excel, Word and other desktop programs, as a US computer and as a German one (dist/HP-50g.html), in
Chrome with real clicks and keys (from the 48GX's desktop48.py): amounts as Excel and accounts copy them paste as the
right number; Ctrl+C gives the computer's own format; a block of Excel cells goes in as a matrix and comes back
unchanged; a program copied out (as into Word) is the 50g's own listing and pastes back in as the same program, in RPN
and in Algebraic mode (where the 50g writes Algebraic syntax); the infrared printout copies out as text; level 1 saves
as an HP 49/50 binary file and loads back from the file onto the SD card and into memory; a backup made on one computer
restores on the other.
    xvfb-run -a python3 tests/desktop50.py"""
import os, sys, tempfile, time, json
from playwright.sync_api import sync_playwright
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
URL = 'file://' + os.path.join(ROOT, 'dist', 'HP-50g.html')
fails = []


def check(what, ok, detail=''):
    print(('PASS ' if ok else 'FAIL ') + what + (' -> ' + repr(detail) if detail != '' else ''), flush=True)
    if not ok: fails.append(what)


CASES = {
    'en-US': [('$1,234.50', '1234.5'), ('(12.5)', '-12.5'), ('\u221212.5', '-12.5'), ('1,234,567.25', '1234567.25'), (' 42 ', '42'), ('1.5E-3', '0.0015')],
    'de-DE': [('1.234,56', '1234,56'), ('\u20ac 1.234,50', '1234,5'), ('-0,25', '-0,25'), ('(12,5)', '-12,5')],
}
with sync_playwright() as pw:
    tmp = tempfile.mkdtemp(); backup = None
    for loc in ('en-US', 'de-DE'):
        ctx = pw.chromium.launch_persistent_context(tempfile.mkdtemp(), executable_path='/usr/bin/google-chrome', headless=False, locale=loc,
                                                    accept_downloads=True, viewport={'width': 1400, 'height': 1000})
        ctx.grant_permissions(['clipboard-read', 'clipboard-write'])
        p = ctx.pages[0]; errs = []; p.on('pageerror', lambda e: errs.append(str(e)))
        p.goto(URL); p.wait_for_function("!document.querySelector('#calc').classList.contains('off')", timeout=30000); time.sleep(3)
        key = lambda k: (p.locator('.key[data-k="%s"]' % k).click(), time.sleep(0.25))
        for k in ('MODE', '+/-', 'F6'): key(k)                       # RPN, for the HP listings
        time.sleep(1); p.click('#bStack'); time.sleep(0.5)
        lv = lambda: [l['text'] for l in p.evaluate('window.__HP50.levels()')]
        def settle(s=1.2): time.sleep(s)
        def done(extra=1.5):          # until the calculator has taken every typed key and any transfer has finished
            time.sleep(0.6); p.wait_for_function('!window.__HP50.busy()', timeout=90000); time.sleep(extra)
        def paste(t):
            p.evaluate('t => navigator.clipboard.writeText(t)', t); p.locator('#lcd').click(); p.keyboard.press('Control+v'); done()
        def typed(cmd):
            p.evaluate("t => window.__HP50.send({cmd:'type', text:t, enter:true})", cmd); done()
        def copy():                   # Ctrl+C, then the clipboard as soon as it is filled (a program is written out by the 50g first)
            p.evaluate("navigator.clipboard.writeText('')"); p.locator('#lcd').click(); p.keyboard.press('Control+c'); t = ''
            for _ in range(120):
                time.sleep(0.25); t = p.evaluate('navigator.clipboard.readText()')
                if t: return t
            return t
        def drop(): key('BKSP'); settle(0.4)
        for text, want in CASES[loc]:
            paste(text); got = lv()[0] if lv() else None
            check('%s: paste %r, shown in this computer\'s format' % (loc, text), got == want, got); drop()
        paste('1234.5' if loc == 'en-US' else '1234,5'); got = copy()
        check('%s: Ctrl+C gives this computer\'s format' % loc, got == ('1234.5' if loc == 'en-US' else '1234,5'), got)
        block = '1\t2.5\n3\t4' if loc == 'en-US' else '1\t2,5\n3\t4'
        paste(block + '\r\n'); check('%s: a block of Excel cells becomes a matrix' % loc, lv()[0] == ('[[1 2.5] [3 4]]' if loc == 'en-US' else '[[1 2,5] [3 4]]'), lv()[:1])
        got = copy(); check('%s: the matrix copies back as the same cells' % loc, got.replace('\r', '') == block, got)
        # a program out to Word and back (RPN: the 50g's RPN listing)
        paste('\u00ab 2 * "TWICE" DROP \u00bb')
        word = copy(); check('%s: RPN: a program copies out as the 50g\'s own listing (for Word)' % loc, word == '\u00ab 2 * "TWICE" DROP\n\u00bb', word)
        settle(1); drop(); drop(); paste(word)
        check('%s: RPN: the listing pasted back is a program again' % loc, lv()[0] == '\u00ab Program \u00bb', lv()[:2])
        again = copy(); check('%s: RPN: ... the same program' % loc, again == word, again)
        # print to the HP 82240B by infrared (flag -34 clear) and copy the printout out
        p.click('#bPrinter'); typed('-34 CF 42 PR1'); settle(2)
        p.click('#bPrCopy'); time.sleep(0.5); pr = p.evaluate('navigator.clipboard.readText()')
        check('%s: PR1 prints by infrared and the printout copies out as text' % loc, '42' in pr, pr[:40])
        # save level 1 as a calculator file, then load the file back: onto the SD card and into memory
        paste('\u00ab 3 3 + \u00bb')
        with p.expect_download() as d: p.click('#bSaveObj')
        name = 'PROG' + loc.replace('-', '').upper()
        f50 = os.path.join(tmp, name + '.HP'); d.value.save_as(f50)
        data = open(f50, 'rb').read(); check('%s: level 1 saves as an HP 49/50 binary file' % loc, data[:8] == b'HPHP49-X', data[:8])
        p.click('#bFiles'); time.sleep(0.4)
        if p.evaluate("document.querySelector('#swInto').getAttribute('aria-checked')") != 'true': p.click('#swInto')
        p.locator('#ofile').set_input_files(f50); done(3)
        check('%s: the file is on the SD card, in the Files list' % loc, p.evaluate("[...document.querySelectorAll('#cardList .row')].some(r => r.textContent.includes(%r))" % (name + '.HP')))
        p.evaluate("document.querySelectorAll('.sheet').forEach(s => s.classList.remove('open'))")
        typed(name)
        check('%s: the file loads back into memory (%s) and runs' % (loc, name), lv()[0] == '6', lv()[:2])
        # Algebraic mode: the 50g writes the program in Algebraic syntax, and it pastes back
        for k in ('MODE', '+/-', 'F6'): key(k)
        time.sleep(1)
        typed('\u00ab\u2192 a b \u00ab a*b+1 \u00bb\u00bb')
        alg = copy(); check('%s: Algebraic: a program copies out in Algebraic syntax' % loc, 'a*b+1' in alg, alg)
        settle(1.5); paste(alg); again = copy()
        for _ in range(30):           # the copy's ->STR is undone by the 50g (UNDO): the panel then shows the program again
            if p.evaluate('window.__HP50.view()[0].kind') == 'Program': break
            time.sleep(0.2)
        check('%s: Algebraic: pasted back, the same program' % loc, again == alg and p.evaluate('window.__HP50.view()[0].kind') == 'Program', (alg, again, p.evaluate('window.__HP50.view()[0]')))
        settle(1.5); typed('ANS(1)'); key('STO'); typed('F'); typed('F(6,7)')
        check('%s: Algebraic: and it runs as Algebraic syntax, so the mode was kept: F(6,7) is 43' % loc, p.evaluate('window.__HP50.view()[0].text') == '43', p.evaluate('window.__HP50.view().slice(0,2)'))
        # backup on the US computer, restore on the German one
        if loc == 'en-US':
            p.click('#bFiles')
            with p.expect_download() as d: p.click('#bBackup')
            backup = os.path.join(tmp, 'b.h50'); d.value.save_as(backup)
            j = json.load(open(backup)); check('the backup holds the memory, the SD card and the state', all(k in j['files'] for k in ('flash', 'sram', 'sdcard', 'config')), list(j['files']))
            p.evaluate("document.querySelectorAll('.sheet').forEach(s => s.classList.remove('open'))")
        else:
            p.locator('#bfile').set_input_files(backup); settle(6)
            typed('PROGENUS')
            check('a backup made on the US computer restores on the German one (PROGENUS runs: 6)', p.evaluate('window.__HP50.view()[0].text') == '6', p.evaluate('window.__HP50.view().slice(0,2)'))
        check('%s: no page errors' % loc, not errs, errs[:3])
        ctx.close()
    print('RESULT', 'FAIL' if fails else 'PASS', len(fails), 'failures', flush=True)
    os._exit(1 if fails else 0)
