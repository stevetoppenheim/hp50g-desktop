#!/usr/bin/env python3
"""Screenshots for the user guide and the pages, taken from the built calculator (dist/HP-50g.html), every one of
them produced by keying the calculator as a person would (through the page), nothing drawn by hand
(from the 48GX's scripts/shots.py)."""
import os, time
from playwright.sync_api import sync_playwright
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
IMG = os.path.join(ROOT, 'docs', 'img'); os.makedirs(IMG, exist_ok=True)
URL = 'file://' + os.path.join(ROOT, 'dist', 'HP-50g.html')
with sync_playwright() as pw:
    b = pw.chromium.launch(executable_path='/usr/bin/google-chrome')
    ctx = b.new_context(viewport={'width': 1340, 'height': 1000}, device_scale_factor=2); p = ctx.new_page(); p.goto(URL)
    p.wait_for_function("!document.querySelector('#calc').classList.contains('off')", timeout=30000); time.sleep(3)
    s = lambda m: p.evaluate('m => window.__HP50.send(m)', m)
    done = lambda: (time.sleep(0.6), p.wait_for_function('!window.__HP50.busy()', timeout=120000), time.sleep(1.5))
    key = lambda k, t=0.4: (p.locator('.key[data-k="%s"]' % k).click(), time.sleep(t))
    p.locator('#calc').screenshot(path=os.path.join(IMG, 'hp50g-first.png'))     # as it first opens: Algebraic, the TOOL menu
    for k in ('MODE', '+/-', 'F6'): key(k)                             # RPN
    time.sleep(1)
    s({'cmd': 'speed', 'speed': 0})
    s({'cmd': 'type', 'text': '-105 SF', 'enter': True}); done()      # approximate mode (R~): numbers as numbers
    s({'cmd': 'paste', 'kind': 'matrix', 'value': [['1', '2'], ['3', '4']]}); done()
    s({'cmd': 'type', 'text': '3.5_km', 'enter': True}); done()
    s({'cmd': 'type', 'text': '2', 'enter': False}); done(); key('SQRT'); done()
    s({'cmd': 'paste', 'kind': 'object', 'value': "\u00ab -34 CF RAD 'SIN(X)' STEQ FUNCTION ERASE DRAX DRAW PRLCD \u00bb"}); done()
    p.locator('#calc').screenshot(path=os.path.join(IMG, 'hp50g-stack-display.png'))
    p.click('#bStack'); p.click('#bPrinter'); time.sleep(0.5)
    key('EVAL', 0.2)                                                   # the plot, printed by infrared
    p.wait_for_function("document.querySelectorAll('#paper canvas').length >= 8", timeout=180000); time.sleep(3)
    s({'cmd': 'keys', 'keys': [['LSHIFT', 'F3']]}); time.sleep(3)    # GRAPH (left shift held with F3): the picture
    p.locator('#fit').screenshot(path=os.path.join(IMG, 'hp50g-hero.png'))
    p.locator('#calc').screenshot(path=os.path.join(IMG, 'hp50g-plot.png'))
    key('F6', 1.5)                                                     # CANCL, the graph menu's own way back to the stack
    s({'cmd': 'speed', 'speed': 1}); time.sleep(1)
    p.locator('#fit').screenshot(path=os.path.join(IMG, 'hp50g-stack.png'))
    p.click('#bPrinter'); p.click('#bStack'); time.sleep(0.4)
    p.locator('#calc').screenshot(path=os.path.join(IMG, 'hp50g-calculator.png'))
    p.click('#bFiles'); time.sleep(0.4)
    p.locator('#files .card').screenshot(path=os.path.join(IMG, 'hp50g-files.png'))
    p.evaluate("document.querySelectorAll('.sheet').forEach(x => x.classList.remove('open'))")
    p.click('#bMenu'); time.sleep(0.4)
    p.locator('#menu .card').screenshot(path=os.path.join(IMG, 'hp50g-settings.png'))
    p.click('#bSelfTest'); time.sleep(0.5)
    p.screenshot(path=os.path.join(IMG, 'hp50g-selftest.png'))
    ctx.close()
    # HP's own system menu and hardware tests: ON held with F4 (HP 50g User's Manual); 1 LCD ... A AUTOTEST
    ctx = b.new_context(viewport={'width': 1340, 'height': 1000}, device_scale_factor=2); p = ctx.new_page(); p.goto(URL)
    p.wait_for_function("!document.querySelector('#calc').classList.contains('off')", timeout=30000); time.sleep(3)
    p.evaluate("window.__HP50.send({cmd:'keys', keys:[['ON','F4']]})"); time.sleep(4)
    p.locator('#calc').screenshot(path=os.path.join(IMG, 'hp50g-system-tests.png'))
    ctx.close()
    d = dict(pw.devices['iPhone 13']); d.pop('default_browser_type', None)
    ctx = b.new_context(**d); p = ctx.new_page(); p.goto(URL)
    p.wait_for_function("!document.querySelector('#calc').classList.contains('off')", timeout=30000); time.sleep(3)
    p.screenshot(path=os.path.join(IMG, 'hp50g-phone.png')); ctx.close()
    b.close()
print('screenshots in docs/img')
