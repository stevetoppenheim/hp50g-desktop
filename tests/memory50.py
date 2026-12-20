"""Memory of the page over long use (dist/HP-50g.html in Chrome): 600 key presses, a printout of 2,500 lines (the
strip keeps the last 2,000, as a roll of paper), 20 backups restored, the stack panel open. The JS heap and the DOM
must level off, not grow with use.   xvfb-run -a python3 tests/memory50.py (from the 48GX's memory48.py)"""
import os, sys, time, json, tempfile
from playwright.sync_api import sync_playwright
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
fails = []
def check(what, ok, detail=''):
    print(('PASS ' if ok else 'FAIL ') + what + (' -> ' + str(detail) if detail != '' else ''), flush=True)
    if not ok: fails.append(what)
with sync_playwright() as pw:
    b = pw.chromium.launch(executable_path='/usr/bin/google-chrome', headless=False, args=['--js-flags=--expose-gc', '--enable-precise-memory-info'])
    ctx = b.new_context(viewport={'width': 1500, 'height': 1000}, accept_downloads=True)
    p = ctx.new_page(); errs = []; p.on('pageerror', lambda e: errs.append(str(e)))
    p.goto('file://' + os.path.join(ROOT, 'dist', 'HP-50g.html'))
    p.wait_for_function("!document.querySelector('#calc').classList.contains('off')", timeout=30000); time.sleep(1.5)
    for n in ('MODE', '+/-', 'F6'): p.locator('.key[data-k="%s"]' % n).click(); time.sleep(0.3)   # RPN
    time.sleep(1.5)
    p.click('#bStack'); p.click('#bPrinter')
    def mem():
        p.evaluate('window.gc && window.gc()'); time.sleep(0.5); p.evaluate('window.gc && window.gc()')
        # elements outside the stack panel, the paper and the SD card's file list, whose rows come and go with what is on the stack and printed
        return p.evaluate('[Math.round(performance.memory.usedJSHeapSize / 1024), [...document.getElementsByTagName("*")].filter(e => !e.closest("#levels, #paper, #cardList")).length, document.querySelector("#levels").getElementsByTagName("*").length, window.__HP50.levels().length, document.querySelectorAll("#cardList .row").length]')
    m0 = mem(); print('start: heap %d KB, %d elements, stack panel %d elements for %d levels, %d card files' % tuple(m0), flush=True)
    keys = ['1', '2', 'ENTER', '3', '+', '4', '*', '7', 'SIN', 'Y^X', 'SQRT', 'EEX', 'BKSP']
    for rnd in range(2):
        for i in range(300):
            p.locator('.key[data-k="%s"]' % keys[i % len(keys)]).click(); time.sleep(0.02)
        time.sleep(3); print('after %d keys: heap %d KB, %d elements, stack panel %d for %d levels, %d card files' % ((rnd + 1) * 300, *mem()), flush=True)
    m1 = mem()
    # a long printout: 2,500 lines through the 50g's own PR1 (infrared, flag -34 clear)
    p.evaluate("window.__HP50.send({cmd:'speed', speed:0})")
    p.evaluate("window.__HP50.send({cmd:'paste', kind:'object', value:'\u00ab -34 CF 1 2500 START 1 PR1 DROP NEXT \u00bb'})")
    time.sleep(1); p.wait_for_function('!window.__HP50.busy()', timeout=90000); time.sleep(2)
    p.locator('.key[data-k="EVAL"]').click()
    p.wait_for_function("document.querySelector('#paper').childElementCount >= 2000", timeout=600000); time.sleep(20)
    lines = p.evaluate("document.querySelector('#paper').childElementCount")
    check('the printer strip keeps at most 2,000 lines', 1990 <= lines <= 2000, lines)
    m2 = mem(); print('after the printout: heap %d KB, %d elements, stack panel %d for %d levels, %d card files' % tuple(m2), flush=True)
    p.click('#bPrClear'); p.evaluate("window.__HP50.send({cmd:'speed', speed:1})")
    # 20 backups restored
    p.click('#bFiles')
    with p.expect_download() as d: p.click('#bBackup')
    bk = os.path.join(tempfile.mkdtemp(), 'b.h50'); d.value.save_as(bk)
    for i in range(20):
        p.locator('#bfile').set_input_files(bk); time.sleep(1.2)
    time.sleep(3); m3 = mem(); print('after 20 restores: heap %d KB, %d elements, stack panel %d for %d levels, %d card files' % tuple(m3), flush=True)
    check('the heap levels off with use (600 keys, a long printout torn off, 20 restores)', m3[0] < m0[0] * 1.6 + 2048, (m0, m1, m2, m3))
    check('the page does not grow: the same elements outside the stack rows, the paper and the card list', m3[1] == m0[1], (m0[1], m3[1]))
    # a row is 7 elements (the row, its number, the value, the copy button and its picture of 3), 8 with a kind label
    check('the stack panel has one row per level shown (no rows left behind)', 7 * m3[3] <= m3[2] <= 8 * m3[3], m3[2:])
    check('the card list has one row per file (the long paste\'s PASTE50.TXT, reused, not one per paste)', m3[4] == 1, m3[4])
    check('no page errors', not errs, errs[:2])
    print('RESULT', 'FAIL' if fails else 'PASS', len(fails), 'failures'); os._exit(1 if fails else 0)
