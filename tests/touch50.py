"""Phones and tablets, by touch (Pixel 7, iPhone 13, iPad Pro 11): every key and every white and orange shift legend
tapped; what each tap sends to the engine is recorded: a key sends that key once (pressed and released); a legend sends
its shift and the key below it, once (over F1 to F6, the shift held with the key: a chord). A calculation by touch gives the right answer. Layout: the whole calculator on
the screen, no sideways scrolling; the stack panel opens below the calculator on a phone and scrolls into view.
    xvfb-run -a python3 tests/touch50.py [URL ...]   (default: dist/HP-50g.html; made from the 48GX's touch48.py)"""
import os, sys, time
from playwright.sync_api import sync_playwright
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
URLS = sys.argv[1:] or ['file://' + os.path.join(ROOT, 'dist', 'HP-50g.html')]
RECORD = """(() => { const post = Worker.prototype.postMessage; window.__sent = [];
  Worker.prototype.postMessage = function (m) { if (m && ['down', 'up', 'keys'].includes(m.cmd)) window.__sent.push(m); return post.apply(this, arguments); }; })()"""
fails, total = [], 0


def check(what, ok, detail=''):
    global total; total += 1
    if not ok: fails.append(what); print('FAIL ' + what + (' -> ' + str(detail) if detail != '' else ''), flush=True)


with sync_playwright() as pw:
    b = pw.chromium.launch(executable_path='/usr/bin/google-chrome', headless=False)
    for dev in ('Pixel 7', 'iPhone 13', 'iPad Pro 11'):
        for url in URLS:
            ctx = b.new_context(**pw.devices[dev]); ctx.add_init_script(RECORD)
            p = ctx.new_page(); errs = []; p.on('pageerror', lambda e: errs.append(str(e)))
            p.goto(url); time.sleep(2)
            r = p if not p.frames[1:] else next(f for f in p.frames if f != p.main_frame)
            if r is not p: p.evaluate("document.querySelector('iframe').scrollIntoView({ block: 'center' })"); time.sleep(0.5)
            r.wait_for_function("!document.querySelector('#calc').classList.contains('off')", timeout=30000); time.sleep(1.5)
            tag = '%s, %s: ' % (dev, 'Try page' if r is not p else 'single file')
            sent = lambda: r.evaluate("window.__sent.splice(0)")
            keys = r.evaluate("[...document.querySelectorAll('#keys button.key')].map(b => b.dataset.k)")
            check(tag + '51 keys', len(keys) == 51, len(keys))
            # the screen: the whole calculator visible, nothing sideways
            box = r.evaluate("(() => { const b = document.querySelector('#calc').getBoundingClientRect(); return [b.left, b.top, b.right, b.bottom, innerWidth, innerHeight]; })()")
            check(tag + 'the whole calculator on the screen', box[0] >= -1 and box[1] >= -1 and box[2] <= box[4] + 1 and box[3] <= box[5] + 1, [round(x) for x in box])
            # a calculation by touch: RPN (MODE, +/-, OK), then 12 ENTER 30 +
            for k in ('MODE', '+/-', 'F6'): r.locator('#keys button[data-k="%s"]' % k).tap(); time.sleep(0.4)
            time.sleep(1)
            for k in ('1', '2', 'ENTER', '3', '0', '+'): r.locator('#keys button[data-k="%s"]' % k).tap(); time.sleep(0.35)
            time.sleep(2.5)
            lv = r.evaluate("window.__HP50.levels().map(l => l.text)")
            check(tag + '12 ENTER 30 + by touch gives 42', lv[:1] == ['42'], lv[:3]); sent()
            for k in keys:
                el = r.locator('#keys button[data-k="%s"]' % k)
                el.tap(); time.sleep(0.05)
                s = sent(); downs = [m['key'] for m in s if m['cmd'] == 'down']; ups = [m['key'] for m in s if m['cmd'] == 'up']
                check(tag + 'key %s sends itself once' % k, downs == [k] and ups == [k], s)
            time.sleep(1.5)
            for _ in range(3): r.locator('#keys button[data-k="ON"]').tap(); time.sleep(0.25)   # ON: cancel whatever the keys did
            sent()
            legends = r.evaluate("[...document.querySelectorAll('#keys .sh [data-k]')].map(g => [g.dataset.k, g.dataset.shift])")
            check(tag + '83 shift legends', len(legends) == 83, len(legends))
            for k, sh in legends:
                g = r.locator('#keys .sh [data-k="%s"][data-shift="%s"]' % (k, sh)); g.tap(); time.sleep(0.05)
                s = sent(); seqs = [m['keys'] for m in s if m['cmd'] == 'keys']; downs = [m for m in s if m['cmd'] == 'down']
                shk = 'LSHIFT' if sh == 'l' else 'RSHIFT'
                want = [[[shk, k]]] if k in ('F1', 'F2', 'F3', 'F4', 'F5', 'F6') else [[shk, k]]
                check(tag + '%s legend above key %s sends shift + key once' % (sh, k), seqs == want and not downs, s)
            time.sleep(3)
            for _ in range(4): r.locator('#keys button[data-k="ON"]').tap(); time.sleep(0.3)
            # the stack panel: below the calculator on a phone, scrolled to
            r.locator('#bStack').tap(); time.sleep(1)
            vis = r.evaluate("(() => { const s = document.querySelector('#stack'); s.scrollIntoView(); const b = s.getBoundingClientRect(); return [getComputedStyle(s).display, b.top >= -1 && b.bottom <= innerHeight + 2, b.width > 100]; })()")
            check(tag + 'the stack panel opens and can be scrolled into view', vis[0] != 'none' and vis[1] and vis[2], vis)
            ov = p.evaluate("document.documentElement.scrollWidth - innerWidth")
            check(tag + 'no sideways scrolling', ov <= 1, ov)
            check(tag + 'no page errors', not errs, errs[:2])
            print(tag + 'done', flush=True)
            ctx.close()
    print('RESULT', 'FAIL' if fails else 'PASS', '%d checks, %d failures' % (total, len(fails)), flush=True)
    os._exit(1 if fails else 0)
