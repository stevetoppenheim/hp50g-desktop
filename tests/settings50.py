#!/usr/bin/env python3
"""The HP 50g settings a person changes, and what the collection standard asks of every calculator: Key click
(mouse, touch, PC keyboard; off; kept after a reload), Escape closing Settings, Theme (Dark, kept, Light, System),
one live calculator across two tabs (the second takes over with the same memory, the first steps aside, "Use it
here" brings it back with the other tab's work) and Ctrl+C of the number shown.
    xvfb-run -a python3 tests/settings50.py [URL]   (from the 48GX's settings48.py)"""
import os, sys, time
from playwright.sync_api import sync_playwright
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
URL = sys.argv[1] if len(sys.argv) > 1 else 'file://' + os.path.join(ROOT, 'dist', 'HP-50g.html')
READY = "!!(window.__HP50 && window.__HP50.lcd() && !window.__HP50.busy())"            # JavaScript: true once the calculator is running
fails, total = [], 0


def check(what, ok, detail=''):
    global total
    total += 1
    print(('PASS ' if ok else 'FAIL ') + what + ('' if ok else '  -> %r' % (detail,)), flush=True)
    if not ok: fails.append(what)


COUNT_CLICKS = """window.__clicks = 0; const _AC = window.AudioContext || window.webkitAudioContext;
  const _co = _AC.prototype.createOscillator;
  _AC.prototype.createOscillator = function () { const o = _co.call(this); const _st = o.start.bind(o);
    o.start = (t) => { if (o.frequency.value === 2200) window.__clicks++; return _st(t); }; return o; };"""
KEY = """(d) => [...document.querySelectorAll('#keys button')].find(b => ((b.getAttribute('aria-label') || b.textContent).trim().split(/[ ,]/)[0]) === d)"""


def ready(p):
    for _ in range(150):
        try:
            if p.evaluate(READY): break
        except Exception: pass
        time.sleep(0.1)
    time.sleep(0.8)


def digit(p, d):
    el = p.query_selector('#keys .key[data-k="%s"]' % d)
    if not el: raise RuntimeError('no key ' + d)
    return el


def x_value(p):
    for _ in range(100):          # the calculator has reported its stack (a tab just opened or taken back)
        if p.evaluate('window.__HP50.view().length'): break
        time.sleep(0.1)
    p.evaluate("navigator.clipboard.writeText('')"); p.keyboard.press('Control+c')
    for _ in range(50):           # in Algebraic mode the 50g makes the text itself (->STR), so wait for it
        time.sleep(0.2); t = p.evaluate('navigator.clipboard.readText()').strip()
        if t: return t
    return ''


def enter_number(p, n):
    p.keyboard.type(n); time.sleep(0.2); p.keyboard.press('Enter'); time.sleep(0.8)


with sync_playwright() as pw:
    b = pw.chromium.launch(executable_path='/usr/bin/google-chrome', args=['--autoplay-policy=no-user-gesture-required'])
    ctx = b.new_context(viewport={'width': 1200, 'height': 1000}, permissions=['clipboard-read', 'clipboard-write'])
    ctx.add_init_script(COUNT_CLICKS)
    p = ctx.new_page(); errs = []; p.on('pageerror', lambda e: errs.append(str(e)))
    p.goto(URL); ready(p)
    time.sleep(2)
    clicks = lambda pg=p: pg.evaluate('window.__clicks')
    sw = lambda: p.evaluate("document.querySelector('#swClick').getAttribute('aria-checked')")
    theme = lambda: p.evaluate('document.documentElement.dataset.theme')

    c0 = clicks(); digit(p, '7').click(); time.sleep(0.3)
    check('Key click: a mouse click on a key clicks', clicks() - c0 == 1, clicks() - c0)
    el = digit(p, '8'); c0 = clicks()
    el.dispatch_event('pointerdown', {'pointerId': 2, 'pointerType': 'touch', 'isPrimary': True, 'bubbles': True})
    el.dispatch_event('pointerup', {'pointerId': 2, 'pointerType': 'touch', 'isPrimary': True, 'bubbles': True}); time.sleep(0.3)
    check('Key click: a touch on a key clicks', clicks() - c0 == 1, clicks() - c0)
    c0 = clicks(); p.keyboard.press('9'); time.sleep(0.3)
    check('Key click: a PC keypress clicks', clicks() - c0 == 1, clicks() - c0)
    p.locator('#bMenu').click(); time.sleep(0.3)
    check('Key click is on by default and shown on in Settings', sw() == 'true', sw())
    p.locator('#swClick').click(); p.keyboard.press('Escape'); time.sleep(0.3)
    check('Escape closes Settings', p.evaluate("!document.querySelector('.sheet.open')"))
    c0 = clicks(); digit(p, '1').click(); p.keyboard.press('2'); time.sleep(0.3)
    check('Key click off: no click from the mouse or the PC keyboard', clicks() == c0, clicks() - c0)
    p.reload(); ready(p); p.locator('#bMenu').click(); time.sleep(0.3)
    check('Key click off is kept after a reload', sw() == 'false', sw())
    p.locator('#swClick').click(); time.sleep(0.2)

    p.locator('#theme button[data-v="dark"]').click(); time.sleep(0.3)
    check('Theme: Dark', theme() == 'dark', theme())
    p.reload(); ready(p)
    check('Theme: Dark is kept after a reload', theme() == 'dark', theme())
    p.locator('#bMenu').click(); time.sleep(0.3); p.locator('#theme button[data-v="light"]').click(); time.sleep(0.3)
    check('Theme: Light', theme() == 'light', theme())
    p.locator('#theme button[data-v=""]').click(); time.sleep(0.3)
    check('Theme: System follows the computer again', theme() in (None, ''), theme())
    p.keyboard.press('Escape'); time.sleep(0.3)

    p.keyboard.press('Escape'); time.sleep(0.3)
    enter_number(p, '42')
    check('Ctrl+C copies the number shown (42)', x_value(p).startswith('42'), x_value(p))
    time.sleep(1.5)
    q = ctx.new_page(); q.on('pageerror', lambda e: errs.append('tab 2: ' + str(e))); q.goto(URL); ready(q)
    v = x_value(q); check('a second tab opens the same calculator: 42 is there', v.startswith('42'), v)
    check('the first tab steps aside and says so', p.evaluate("document.querySelector('#away').classList.contains('open')"))
    q.bring_to_front(); enter_number(q, '8')
    time.sleep(1.5)
    p.bring_to_front(); p.locator('#bUseHere').click(); ready(p)
    v = x_value(p); check('"Use it here" brings the calculator back with the second tab\'s work (8)', v.startswith('8'), v)
    check('and the second tab steps aside', q.evaluate("document.querySelector('#away').classList.contains('open')"))
    q.close()
    check('no page errors', not errs, errs)
    b.close()
print('RESULT', 'FAIL' if fails else 'PASS', total, 'checks,', len(fails), 'failures')
sys.exit(1 if fails else 0)
