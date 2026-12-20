"""The HP 50g in WebKit (Safari, iPhone, iPad engine): the single file under four default character sets as a Mac,
and as an iPhone and an iPad.   xvfb-run -a python3 tests/webkit50.py [URL]"""
import json, os, subprocess, sys
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
URL = sys.argv[1] if len(sys.argv) > 1 else 'file://' + os.path.join(ROOT, 'dist', 'HP-50g.html')
RUNS = [(URL, cs, 'mac', 1200, 1000) for cs in ('', 'windows-1252', 'ISO-8859-1', 'Shift_JIS')] + [(URL, '', 'iphone', 390, 844), (URL, '', 'ipad', 820, 1180)]
fails, n = [], 0
for url, cs, ua, w, h in RUNS:
    tag = '%s %s' % (ua, cs or 'default charset')
    out = subprocess.run(['/usr/bin/python3.12', os.path.join(ROOT, 'tests', 'webkit50_run.py'), url, cs, ua, str(w), str(h)],
                         capture_output=True, text=True, timeout=240).stdout.strip().splitlines()
    r = json.loads(out[-1]) if out else {'error': 'no output'}
    checks = [('12 ENTER 30 + = 42', r.get('sum') == ['42']),
              ('white x\u00b2 legend: 1764', r.get('square') == ['1764']),
              ('a program pasted and run: 3', r.get('prog') == ['3']),
              ('a matrix pasted, DET = -2', r.get('det') == ['-2']),
              ('the display shows the engine\'s dots exactly', r.get('dotsDiff') == 0 and (r.get('dotsLit') or 0) > 200),
              ('self-test maths 9 of 9', '9 of 9 known answers right' in (r.get('selftest') or '')),
              ('key legends readable (no garbled characters)', '\u221a' in (r.get('legends') or '') and '\u00c3' not in (r.get('legends') or '')),
              ('no errors', not r.get('errors') and not r.get('error') and not r.get('fatal'))]
    for name, ok in checks:
        n += 1
        if not ok: fails.append(tag + ': ' + name)
    bad = [c for c, ok in checks if not ok]
    print(('PASS ' if not bad else 'FAIL ') + tag + ('' if not bad else ' -> ' + ', '.join(bad) + ' | ' + json.dumps({k: r.get(k) for k in ('sum', 'square', 'prog', 'det', 'dotsDiff', 'dotsLit', 'selftest', 'errors', 'error', 'fatal')})[:700]), flush=True)
print('RESULT', 'FAIL' if fails else 'PASS', '%d checks, %d failures' % (n, len(fails)))
sys.exit(1 if fails else 0)
