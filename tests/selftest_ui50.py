"""The self-test as a person runs it (Settings > Self-test, dist/HP-50g.html in Chrome): the four display patterns
(each key press goes on), then every one of the 51 keys in order, top left to bottom right, with a wrong key first
(the test says which key it was and waits for the right one), then the known answers. It must end with "Self-test
passed", the calculator's memory untouched.   xvfb-run -a python3 tests/selftest_ui50.py (from the 48GX's selftest_ui48.py)"""
import os, sys, time
from playwright.sync_api import sync_playwright
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
fails = []
def check(what, ok, detail=''):
    print(('PASS ' if ok else 'FAIL ') + what + (' -> ' + str(detail) if detail != '' else ''), flush=True)
    if not ok: fails.append(what)
with sync_playwright() as pw:
    b = pw.chromium.launch(executable_path='/usr/bin/google-chrome', headless=False)
    p = b.new_page(viewport={'width': 1200, 'height': 1000}); errs = []; p.on('pageerror', lambda e: errs.append(str(e)))
    p.goto('file://' + os.path.join(ROOT, 'dist', 'HP-50g.html'))
    p.wait_for_function("!document.querySelector('#calc').classList.contains('off')", timeout=30000); time.sleep(1.5)
    for k in ('MODE', '+/-', 'F6', '7', 'ENTER'): p.locator('.key[data-k="%s"]' % k).click(); time.sleep(0.3)
    time.sleep(1.5); before = p.evaluate('window.__HP50.levels().map(l => l.text)')
    p.click('#bMenu'); p.click('#bSelfTest'); time.sleep(0.3)
    msgs = []
    for i in range(4):
        msgs.append(p.inner_text('#stmsg'))
        lit = p.evaluate("(() => { const d = document.querySelector('#dots').getContext('2d').getImageData(0, 0, 131, 80).data; let n = 0; for (let i = 3; i < d.length; i += 4) if (d[i]) n++; return n; })()")
        want = [131 * 80, 131 * 80 // 2, 131 * 80 // 2, 0][i]
        check('display pattern %d: %d dots lit' % (i + 1, want), abs(lit - want) <= 1, lit)
        p.locator('.key[data-k="ENTER"]').click(); time.sleep(0.15)
    check('the four patterns are announced', all(m.startswith('Display test %d of 4' % (i + 1)) for i, m in enumerate(msgs)), msgs)
    p.locator('.key[data-k="ON"]').click(); time.sleep(0.15)       # a wrong key
    m = p.inner_text('#stmsg'); check('a wrong key is named and the right one asked for', m.startswith('That was') and 'key 1 of 51' in m, m)
    # the order a person works through the 50g's keyboard: the F-key row, the two rows beside the cursor pad, the four arrows, then row by row
    order = p.evaluate("(() => { const L = window.HP50LAYOUT; return [].concat(...L.ROWS.slice(0, 3).map(r => r.map(k => k[0])), L.ARROWS.map(a => a[0]), ...L.ROWS.slice(3).map(r => r.map(k => k[0]))); })()")
    check('the keyboard test covers all 51 keys, each once', len(order) == 51 == len(set(order)), len(order))
    for k in order:
        tgt = p.evaluate("document.querySelector('#keys button.target') ? document.querySelector('#keys button.target').dataset.k : null")
        if tgt != k or p.evaluate("document.querySelectorAll('#keys .target').length") != 1: check('the key to press, and only it, is outlined (%s)' % k, False, tgt); break
        p.locator('.key[data-k="%s"]' % k).click(); time.sleep(0.05)
    check('one key outlined at a time, cursor keys included', p.evaluate("document.querySelectorAll('#keys .target').length") == 0)
    p.wait_for_function("document.querySelector('#stmsg').textContent.startsWith('Self-test')", timeout=60000)
    m = p.inner_text('#stmsg'); check('the self-test passes in full', m.startswith('Self-test passed: all 4 display patterns shown, all 51 keys right, 9 of 9 known answers right'), m)
    p.locator('.key[data-k="ENTER"]').click(); time.sleep(1.5)
    check('the self-test bar closes', p.evaluate("document.querySelector('#stbar').hidden"))
    after = p.evaluate('window.__HP50.levels().map(l => l.text)')
    check('the calculator\'s memory is untouched', after == before and after[:1] == ['7'], (before, after))
    check('no page errors', not errs, errs[:2])
    print('RESULT', 'FAIL' if fails else 'PASS', len(fails), 'failures'); os._exit(1 if fails else 0)
