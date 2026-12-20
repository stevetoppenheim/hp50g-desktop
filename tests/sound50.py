#!/usr/bin/env python3
"""Sound on the HP 50g page, checked against HP's own words and the two sound settings, by listening to what reaches
the speaker: the beeper's pitch, when each tone starts and how long it plays (from the page's WebAudio calls).
  HP 50g User's Guide: BEEP sounds a tone of the frequency in level 2 (Hz) for the time in level 1 (seconds);
  system flag -56 set turns the beep off (HP 50g Advanced User's Reference, flag -56 "Beep On/Off": clear beep on).
  The engine plays the 50g's own beeper (timer 2 on its buzzer pin), so the pitch is what the 50g's timer gives, not
  the number asked for: firmware 2.15 runs timer 2 at 26,041.67 Hz (PCLK 18.75 MHz / 45 / 16) and loads TCNTB2 with
  round(26041.67 / f), and the S3C2410's timer period is TCNTB2 + 1 counts, so 440 Hz sounds at 434.0 Hz, 880 at
  840.1, 1000 at 964.5 and 1400 (the error beep) at 1302.1 (read from the timer registers in a native run).
  Checked within 0.5% of that, and the length within 40 ms.
  Settings: "Beeper" off silences BEEP but not Key click; Key click off silences only the click.
    xvfb-run -a python3 tests/sound50.py [URL]   (from the 48GX's sound48.py; the 50g's beeper is one tone generator
    switched on and off, as the hardware is, so the listener follows its frequency and gain changes)"""
import os, sys, time
from playwright.sync_api import sync_playwright
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
URL = sys.argv[1] if len(sys.argv) > 1 else 'file://' + os.path.join(ROOT, 'dist', 'HP-50g.html')
READY = "!!(window.__HP50 && window.__HP50.lcd() && !window.__HP50.busy())"
INIT = """window.__ev = []; window.__clicks = 0;
const AC = window.AudioContext || window.webkitAudioContext, co = AC.prototype.createOscillator;
AC.prototype.createOscillator = function () { const o = co.call(this), st = o.start.bind(o), cn = o.connect.bind(o);
  o.start = (t) => { if (o.frequency.value === 2200) window.__clicks++; return st(t); };
  o.connect = (g) => { if (g && g.gain) g.gain.__osc = o; return cn(g); };
  const fs = o.frequency.setValueAtTime.bind(o.frequency);
  o.frequency.setValueAtTime = (v, t) => { o.__beeper = true; o.__hz = v; return fs(v, t); };
  return o; };
const cg = AC.prototype.createGain;
AC.prototype.createGain = function () { const g = cg.call(this), gs = g.gain.setValueAtTime.bind(g.gain);
  g.gain.setValueAtTime = (v, t) => { const o = g.gain.__osc; if (o && o.__beeper) window.__ev.push({ on: v > 0, f: o.__hz, t: t * 1000 }); return gs(v, t); };
  return g; };
window.__tones = () => { const out = []; let cur = null;
  for (const e of window.__ev.slice().sort((a, b) => a.t - b.t)) {
    if (e.on && (!cur || Math.abs(e.f - cur.f) > 1)) { if (cur) { cur.ms = e.t - cur.at; out.push(cur); } cur = { f: e.f, at: e.t }; }
    else if (!e.on && cur) { cur.ms = e.t - cur.at; out.push(cur); cur = null; } }
  if (cur) out.push(cur); return out; };"""
res = []


def check(n, ok, info=''):
    res.append(bool(ok)); print(('PASS ' if ok else 'FAIL ') + n + '   ' + repr(info), flush=True)


with sync_playwright() as pw:
    b = pw.chromium.launch(executable_path='/usr/bin/google-chrome', args=['--autoplay-policy=no-user-gesture-required'])
    ctx = b.new_context(viewport={'width': 1200, 'height': 1000}); ctx.add_init_script(INIT)
    p = ctx.new_page(); errs = []; p.on('pageerror', lambda e: errs.append(str(e)))
    p.goto(URL)
    for _ in range(300):
        try:
            if p.evaluate(READY): break
        except Exception: pass
        time.sleep(0.1)
    time.sleep(2)
    for k in ('MODE', '+/-', 'F6'): p.locator('#keys .key[data-k="%s"]' % k).click(); time.sleep(0.4)   # RPN
    time.sleep(1)

    def run(text, settle):
        p.evaluate("(t) => window.__HP50.send({ cmd: 'type', text: t, enter: true })", text); time.sleep(0.5)
        for _ in range(100):
            if not p.evaluate('window.__HP50.busy()'): break
            time.sleep(0.1)
        time.sleep(settle)

    def heard(text, settle=1.5):
        p.evaluate('window.__ev = []; window.__clicks = 0'); run(text, settle)
        return [{'f': round(t['f']), 'at': round(t['at']), 'ms': round(t.get('ms') or 0)} for t in p.evaluate('window.__tones()')]

    TICK = 18750000 / 45 / 16
    hp = lambda f: TICK / (round(TICK / f) + 1)                    # the pitch the 50g's timer makes for f
    near = lambda f, want: abs(f - hp(want)) <= hp(want) * 0.005
    spk = heard('440 .5 BEEP')
    check('440 .5 BEEP: one tone', len(spk) == 1, spk)
    check('440 .5 BEEP: at the 50g\'s 434.0 Hz', spk and near(spk[0]['f'], 440), spk)
    check('440 .5 BEEP: for half a second (within 40 ms)', spk and abs(spk[0]['ms'] - 500) <= 40, spk)
    spk = heard('1000 .2 BEEP')
    check('1000 .2 BEEP: the 50g\'s 964.5 Hz for 0.2 s', len(spk) == 1 and near(spk[0]['f'], 1000) and abs(spk[0]['ms'] - 200) <= 40, spk)
    spk = heard('440 .3 BEEP 880 .3 BEEP', 2.0)
    check('Two BEEPs in a row: two tones, 440 then 880 (434.0 Hz, 840.1 Hz)', len(spk) == 2 and near(spk[0]['f'], 440) and near(spk[1]['f'], 880), spk)
    check('Two BEEPs in a row: the second starts when the first ends', len(spk) == 2 and spk[1]['at'] - spk[0]['at'] >= 280, spk)
    spk = heard('"A" 1 -', 1.5)
    check('An error ("Bad Argument Type") beeps at the 50g\'s 1302 Hz', len(spk) == 1 and near(spk[0]['f'], 1400), spk)
    run('DROP DROP', 0.5); run('-56 SF', 0.5)
    spk = heard('"A" 1 -', 1.5)
    check('Flag -56 set: the error beep is silent too', not spk, spk)
    run('DROP DROP', 0.5)
    spk = heard('440 .3 BEEP')
    check('Flag -56 set: BEEP is silent', not spk, spk)
    run('-56 CF', 0.5)
    spk = heard('440 .3 BEEP')
    check('Flag -56 clear: BEEP sounds again', len(spk) == 1, spk)

    def setting(sel):
        p.locator('#bMenu').click(); time.sleep(0.3); p.locator(sel).click(); p.keyboard.press('Escape'); time.sleep(0.3)
    on = lambda sel: p.evaluate("(s) => document.querySelector(s).getAttribute('aria-checked')", sel)
    check('Both sound settings are on by default', on('#swBeep') == 'true' and on('#swClick') == 'true', (on('#swBeep'), on('#swClick')))
    setting('#swBeep')
    p.evaluate('window.__ev = []; window.__clicks = 0')
    p.locator('#keys .key[data-k="1"]').click(); time.sleep(0.2); p.locator('#keys .key[data-k="BKSP"]').click(); time.sleep(0.2); run('440 .3 BEEP', 1.0)
    check('Beeper off: BEEP is silent', not p.evaluate('window.__tones()'), p.evaluate('window.__tones()'))
    check('Beeper off: Key click still clicks', p.evaluate('window.__clicks') >= 1, p.evaluate('window.__clicks'))
    setting('#swBeep'); setting('#swClick')
    p.evaluate('window.__ev = []; window.__clicks = 0')
    p.locator('#keys .key[data-k="1"]').click(); time.sleep(0.2); p.locator('#keys .key[data-k="BKSP"]').click(); time.sleep(0.2); run('440 .3 BEEP', 1.0)
    check('Key click off: BEEP still sounds', len(p.evaluate('window.__tones()')) == 1, p.evaluate('window.__tones()'))
    check('Key click off: no clicks', p.evaluate('window.__clicks') == 0, p.evaluate('window.__clicks'))
    setting('#swClick')
    check('no page errors', not errs, errs)
    b.close()
print('RESULT', 'FAIL' if False in res else 'PASS', '%d passed, %d failed' % (res.count(True), res.count(False)))
sys.exit(1 if False in res else 0)
