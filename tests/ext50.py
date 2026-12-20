"""The extension on a fresh Chrome profile, as just installed: the window opens at its own size, no error or warning
anywhere (window, worker, background), the calculator works by its keys, a program typed with the paste route runs,
the self-test's maths, memory kept when the window is closed and opened again.   xvfb-run -a python3 tests/ext50.py  (made from the 48GX's ext48.py)"""
import os, sys, tempfile, time
from playwright.sync_api import sync_playwright
EXT = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), 'dist', 'extension')
fails = []
def wait_for(p, js, timeout=30):
    t = time.time()
    while time.time() - t < timeout:
        if p.evaluate(js): return True
        p.wait_for_timeout(150)
    raise TimeoutError(js)
def check(what, ok, detail=''):
    print(('PASS ' if ok else 'FAIL ') + what + (' -> ' + str(detail) if detail != '' else ''), flush=True)
    if not ok: fails.append(what)
with sync_playwright() as pw:
    ctx = pw.chromium.launch_persistent_context(tempfile.mkdtemp(), executable_path='/usr/bin/google-chrome', headless=False, no_viewport=True,
        args=['--disable-extensions-except=' + EXT, '--load-extension=' + EXT, '--disable-features=DisableLoadExtensionCommandLineSwitch'])
    errs = []
    def watch(pg):
        pg.on('console', lambda m: errs.append('page ' + m.type + ': ' + m.text) if m.type in ('error', 'warning') else None)
        pg.on('pageerror', lambda e: errs.append('pageerror: ' + str(e)))
        pg.on('worker', lambda w: w.on('console', lambda m: errs.append('worker ' + m.type + ': ' + m.text) if m.type in ('error', 'warning') else None))
    ctx.on('page', watch)
    sw = (ctx.service_workers or [ctx.wait_for_event('serviceworker', timeout=60000)])[0] if ctx.service_workers else ctx.wait_for_event('serviceworker', timeout=20000)
    sw.on('console', lambda m: errs.append('background ' + m.type + ': ' + m.text) if m.type in ('error', 'warning') else None)
    def open_calc():
        time.sleep(0.5)
        with ctx.expect_page(timeout=15000) as pi: sw.evaluate('openCalculator()')
        return pi.value
    p = open_calc()
    wait_for(p, "!document.querySelector('#calc').classList.contains('off')")
    p.wait_for_timeout(2000)
    shown = p.evaluate("[...document.querySelectorAll('.sheet.open,[role=alert],.err:not(:empty),#toast.show')].map(e=>e.textContent.trim().slice(0,200))")
    check('first run: no error or warning anywhere', not errs and not shown, (errs, shown))
    # the window as Chrome made it (the background's own record of it)
    size = sw.evaluate("(async () => { const { winId } = await chrome.storage.local.get('winId'); const w = await chrome.windows.get(winId); return [w.type, w.width, w.height]; })()")
    check('the window opens as its own window, 440 x 860', size[0] == 'popup' and 430 <= size[1] <= 460 and 840 <= size[2] <= 880, size)
    k = lambda n: (p.locator('.key[data-k="%s"]' % n).click(), p.wait_for_timeout(180))
    for n in ('MODE', '+/-', 'F6'): k(n)                             # RPN
    p.wait_for_timeout(1000)
    for n in ('1', '2', 'ENTER', '3', '0', '+'): k(n)
    p.wait_for_timeout(1500); lv = p.evaluate('window.__HP50.levels().map(l => l.text)')
    check('12 ENTER 30 + by the keys', lv[:1] == ['42'], lv[:2])
    p.evaluate("window.__HP50.send({cmd:'paste', kind:'object', value:'\u00ab 2 * \u00bb'})")
    p.wait_for_timeout(600); wait_for(p, '!window.__HP50.busy()', 60); p.wait_for_timeout(1500)
    k('EVAL'); p.wait_for_timeout(1500); lv = p.evaluate('window.__HP50.levels().map(l => l.text)')
    check('a program typed in and run (EVAL)', lv[:1] == ['84'], lv[:2])
    p.evaluate("document.querySelector('#menu').classList.add('open')"); p.click('#bSelfTest'); p.click('#stSkip'); p.click('#stSkip')
    wait_for(p, "document.querySelector('#stmsg').textContent.startsWith('Self-test')", 60)
    m = p.inner_text('#stmsg'); check('self-test maths in the extension', '9 of 9 known answers right' in m, m)
    p.click('#stStop'); p.wait_for_timeout(1500)
    p.close(); time.sleep(1.5)
    p = open_calc()
    wait_for(p, "!document.querySelector('#calc').classList.contains('off')")
    p.wait_for_timeout(2500)
    lv = p.evaluate('window.__HP50.levels().map(l => l.text)')
    check('memory kept after closing and opening the window again', lv[:1] == ['84'], lv[:2])
    # Pin: the desktop app floats above Excel and Word; keys and the PC keyboard work in the floating window
    check('Pin offered in the desktop app', p.evaluate("!document.querySelector('#bPin').hidden"))
    with ctx.expect_page(timeout=10000) as pi: p.locator('#bPin').click()
    pip = pi.value; time.sleep(1)
    pip.locator('.key[data-k="2"]').click(); pip.wait_for_timeout(200); pip.keyboard.press('Enter'); pip.wait_for_timeout(300)
    pip.keyboard.type('2'); pip.keyboard.press('*'); p.wait_for_timeout(1500)
    lv = p.evaluate('window.__HP50.levels().map(l => l.text)')
    check('Pin: 2 ENTER 2 * by mouse and keyboard in the floating window', lv[:2] == ['4', '84'], lv[:3])
    pip.close(); p.wait_for_timeout(800)
    check('Pin: closing it brings the calculator back', p.evaluate("!!document.querySelector('#stage #keys') && document.querySelector('#pinned').hidden"))
    check('still no error or warning', not errs, errs)
    ctx.close()
print('RESULT', 'FAIL' if fails else 'PASS')
sys.exit(1 if fails else 0)
