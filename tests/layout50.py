"""Layout at every size (dist/HP-50g.html in Chrome; made from the 48GX's layout48.py): from 320 px wide to 2560 px, portrait and landscape, with and
without the stack and printer panels. No key face, legend or letter clipped, no two legends overlapping, the faceplate
inside the window, no sideways scrolling, the calculator at a usable size on a phone. Screenshots in /tmp/layout50/.
    xvfb-run -a python3 tests/layout50.py"""
import os, sys, time
from playwright.sync_api import sync_playwright
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
SIZES = [(320, 568), (360, 740), (390, 844), (430, 932), (568, 320), (768, 1024), (1024, 768), (1280, 720), (1366, 768), (1920, 1080), (2560, 1440), (460, 960)]
JS = """(() => {
  const bad = [], r = (e) => e.getBoundingClientRect();
  for (const e of document.querySelectorAll('#keys .face, #keys .sh > span, #keys .let, #keys .under')) if (e.scrollWidth > e.clientWidth + 1 && getComputedStyle(e).overflow !== 'visible') bad.push('clipped: ' + e.textContent.trim());
  const labs = [...document.querySelectorAll('#keys .sh > span, #keys .let, #keys .under')].filter(g => g.textContent.trim()).map(g => [g.textContent.trim(), r(g)]);
  for (let i = 0; i < labs.length; i++) for (let j = i + 1; j < labs.length; j++) {
    const a = labs[i][1], b = labs[j][1];
    if (a.left < b.right - 0.5 && b.left < a.right - 0.5 && a.top < b.bottom - 0.5 && b.top < a.bottom - 0.5) bad.push('overlap: ' + labs[i][0] + ' / ' + labs[j][0]);
  }
  // a legend must not run into the key face below it or past the next key's column
  const c = r(document.querySelector('#calc'));
  const stacked = document.querySelector('#fit').classList.contains('stacked');
  for (const kc of document.querySelectorAll('#keys .kc')) for (const s of kc.querySelectorAll('.sh > span')) { const a = r(s), k = r(kc); if (a.left < k.left - 6 || a.right > k.right + 6) bad.push('legend outside its key: ' + s.textContent.trim()); }
  if (c.left < -1 || c.top < -1 || c.right > innerWidth + 1 || (!stacked && c.bottom > innerHeight + 1)) bad.push('faceplate outside the window');
  if (document.documentElement.scrollWidth > innerWidth + 1) bad.push('sideways scrolling');
  // legibility (the visual audit, 1.0.1): the smallest shift legend and key label as drawn on the screen
  const px = (sel) => Math.min(...[...document.querySelectorAll(sel)].filter(e => e.textContent.trim()).map(e => parseFloat(getComputedStyle(e).fontSize))) * c.width / 420;
  return { bad, scale: c.width / 420, legend: px('#keys .sh > span'), face: px('#keys .face') };
})()"""
os.makedirs('/tmp/layout50', exist_ok=True)
fails = []
with sync_playwright() as pw:
    b = pw.chromium.launch(executable_path='/usr/bin/google-chrome', headless=False)
    for w, h in SIZES:
        for panels in (False, True):
            p = b.new_page(viewport={'width': w, 'height': h})
            p.goto('file://' + os.path.join(ROOT, 'dist', 'HP-50g.html')); time.sleep(2.5)
            if panels: p.evaluate("document.querySelector('#bStack').click(); document.querySelector('#bPrinter').click()"); time.sleep(0.5)
            r = p.evaluate(JS)
            tag = '%dx%d%s' % (w, h, ' with stack and printer' if panels else '')
            # legends at least 9.5 px on a laptop or larger screen, 9 px on a phone held upright (about 7 px before 1.0.1)
            small = h < 500 and w > h
            # the smallest phones (320 px wide) show the whole calculator at 0.6 of its size: 7 px there
            need = 0 if small else 7.0 if w < 360 else 9.0 if w < 500 else 9.5
            if r['legend'] < need: r['bad'].append('shift legends %.1f px, under %.1f' % (r['legend'], need))
            ok = not r['bad'] and r['scale'] > (0.6 if w < 500 and h > w else 0.3)
            print(('PASS ' if ok else 'FAIL ') + tag + ' (scale %.2f, legends %.1f px, labels %.1f px)' % (r['scale'], r['legend'], r['face']) + ('' if ok else ' -> ' + '; '.join(r['bad'][:6])), flush=True)
            if not ok: fails.append(tag)
            p.screenshot(path='/tmp/layout50/%s.png' % tag.replace(' ', '_')); p.close()
    print('RESULT', 'FAIL' if fails else 'PASS', len(fails), 'failures'); os._exit(1 if fails else 0)
