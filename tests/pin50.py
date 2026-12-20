"""Pin (HP 50g, from the 48GX's pin48.py): the calculator floats in its own always-on-top window (Document Picture-in-Picture), as a user uses it beside
Excel: keys by mouse and by the PC keyboard work there, the page says it is floating, closing the floating window
brings the calculator back, and nothing is left behind after pinning ten times.
Usage: xvfb-run -a python3 tests/pin50.py [urls]  (default: the single file)"""
import os, sys, time
from playwright.sync_api import sync_playwright
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
URLS = sys.argv[1:] or ['file://' + os.path.join(ROOT, 'dist', 'HP-50g.html')]
_try = os.path.join(ROOT, 'dist', 'mock', 'wp50g.html')       # the Try page, inside the theme replica, when pages.py has made it
if not sys.argv[1:] and os.path.exists(_try): URLS.append('file://' + _try)
fails, total = [], 0


def check(what, ok, detail=''):
    global total
    total += 1
    print(('PASS ' if ok else 'FAIL ') + what + ('' if ok else '  -> %r' % (detail,)), flush=True)
    if not ok: fails.append(what)


with sync_playwright() as pw:
    b = pw.chromium.launch(executable_path='/usr/bin/google-chrome', headless=False)
    for url in URLS:
        ctx = b.new_context(viewport={'width': 1280, 'height': 1000}, permissions=['clipboard-read', 'clipboard-write']); p = ctx.new_page(); errs = []
        p.on('pageerror', lambda e: errs.append(str(e)))
        p.goto(url); time.sleep(2)
        r = p if not p.frames[1:] else next(f for f in p.frames if f != p.main_frame)
        tag = ('Try page' if r is not p else 'single file') + ': '
        if r is not p: p.evaluate("document.querySelector('iframe').scrollIntoView({ block: 'center' })"); time.sleep(0.5)   # as a user scrolls to it
        r.wait_for_function("!document.querySelector('#calc').classList.contains('off')", timeout=30000); time.sleep(1.5)
        for k in ('MODE', '+/-', 'F6'): r.locator('#keys button[data-k="%s"]' % k).click(); time.sleep(0.3)   # RPN
        time.sleep(1)
        r.evaluate("window.__HP50.send({ cmd: 'type', text: '-34 CF', enter: true })"); time.sleep(4)          # infrared printing (HP's flag -34)
        lv = lambda: [l['text'] for l in r.evaluate('window.__HP50.levels()')]
        if r.evaluate("document.querySelector('#bPrinter').getAttribute('aria-pressed')") != 'true': r.locator('#bPrinter').click(); time.sleep(0.5)   # the printer shown, as when printing
        check(tag + 'Pin button offered', r.evaluate("!document.querySelector('#bPin').hidden"))
        for round_ in range(10):
            with ctx.expect_page(timeout=10000) as pi: r.locator('#bPin').click()
            pip = pi.value; time.sleep(1)
            if round_ == 0:
                check(tag + 'Pin opens the floating window with the calculator (51 keys)', pip.evaluate("document.querySelectorAll('#keys button.key').length") == 51)
                size = pip.evaluate("[innerWidth, innerHeight]")
                box = pip.evaluate("(() => { const b = document.querySelector('#calc').getBoundingClientRect(); return [b.left, b.top, b.right, b.bottom]; })()")
                check(tag + 'the whole calculator fits the floating window', box[0] >= -1 and box[1] >= -1 and box[2] <= size[0] + 1 and box[3] <= size[1] + 1, [box, size])
                for k in ('5', 'ENTER'):                                             # 5 ENTER by mouse in the floating window
                    pip.locator('#keys button[data-k="%s"]' % k).click(); time.sleep(0.35)
                time.sleep(1)
                check(tag + 'keys work in the floating window (5 ENTER)', lv()[:1] == ['5'], lv()[:3])
                pip.keyboard.type('6'); pip.keyboard.press('*'); time.sleep(1.5)
                check(tag + 'the PC keyboard works in the floating window (6 *)', lv()[:1] == ['30'], lv()[:3])
                check(tag + 'the page says the calculator is floating', r.evaluate("!document.querySelector('#pinned').hidden"))
                # the annunciators keep working in the floating window: left shift lights and goes out
                lsa = lambda: pip.evaluate("document.querySelector('#ann .a-ls').classList.contains('on')")
                pip.locator('button[aria-label="left shift"]').click(); time.sleep(0.8)
                check(tag + 'the left-shift annunciator lights in the floating window', lsa())
                pip.locator('button[aria-label="left shift"]').click(); time.sleep(0.8)
                check(tag + 'the left-shift annunciator goes out in the floating window', not lsa())
                # beside Excel: Ctrl+C copies level 1, Ctrl+V pastes an amount copied from Excel (then dropped again)
                pip.evaluate("navigator.clipboard.writeText('')"); pip.locator('#lcd').click(); pip.keyboard.press('Control+c'); time.sleep(1)
                clip = pip.evaluate('navigator.clipboard.readText()')
                check(tag + 'Ctrl+C in the floating window copies level 1 (30)', clip.strip() == '30', clip)
                pip.evaluate("navigator.clipboard.writeText('$1,234.50')"); pip.keyboard.press('Control+v'); time.sleep(2.5)
                check(tag + 'Ctrl+V in the floating window pastes 1234.5', lv()[:2] == ['1234.5', '30'], lv()[:3])
                pip.keyboard.press('Backspace'); time.sleep(1)
                check(tag + 'DROP leaves 30 on level 1 again', lv()[:1] == ['30'], lv()[:3])
                # printing beside Excel: a program pasted and run in the floating window prints on the paper strip there;
                # Copy takes the printout to the clipboard, and Print... sends it to the computer's printer
                pip.evaluate("navigator.clipboard.writeText('\u00ab 42 PR1 \u00bb')"); pip.keyboard.press('Control+v'); time.sleep(2.5)
                pip.locator('#keys button[data-k="EVAL"]').click(); time.sleep(8)
                paper = pip.evaluate("(document.querySelector('#paper') || {}).innerText || ''")
                check(tag + 'PR1 run in the floating window prints 42 on the paper strip there', '42' in paper, paper[-40:])
                pip.evaluate("navigator.clipboard.writeText('')"); pip.locator('#bPrCopy').click(); time.sleep(1)
                clip = pip.evaluate('navigator.clipboard.readText()')
                check(tag + 'Copy in the floating window copies the printout', '42' in clip, clip[-40:])
                r.evaluate('''(() => { window.__printed = null; const ap = document.body.appendChild.bind(document.body);
                    document.body.appendChild = (n) => { const x = ap(n); if (n.tagName === 'IFRAME' && n.title === 'Printout') {
                        const w = n.contentWindow; w.print = () => { const im = n.contentDocument.querySelector('img'); window.__printed = im ? im.alt : '?'; }; } return x; }; })()''')
                pip.locator('#bPrPrint').click(); time.sleep(3)
                printed = r.evaluate('window.__printed')
                check(tag + 'Print... in the floating window sends the printout to the printer', bool(printed) and '42' in printed, printed)
                pip.keyboard.press('Backspace'); time.sleep(1)                                        # drop the 42: 30 again
            pip.close(); time.sleep(0.8)
        check(tag + 'closing it brings the calculator back', r.evaluate("!!document.querySelector('#stage #keys') && document.querySelector('#pinned').hidden"))
        r.locator('#keys button[data-k="1"]').click(); time.sleep(0.35); r.locator('#keys button[data-k="ENTER"]').click(); time.sleep(1)
        check(tag + 'keys work again on the page after pinning ten times (1 ENTER)', lv()[:2] == ['1', '30'], lv()[:3])
        check(tag + 'one calculator on the page after pinning ten times', r.evaluate("document.querySelectorAll('#keys').length") == 1)
        check(tag + 'no page errors', not errs, errs[:2])
        ctx.close()
    print('RESULT', 'FAIL' if fails else 'PASS', '%d checks, %d failures' % (total, len(fails)), flush=True)
    os._exit(1 if fails else 0)
