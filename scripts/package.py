#!/usr/bin/env python3
"""Packages the HP 50g for release (after build.py, speed50.js, pages.py, shots.py and guide.py; from the 48GX's
scripts/package.py):

dist/release/
  HP-50g-Desktop-Calculator-v<V>.zip   end-user download: extension, web app, guide, HP's manuals, README, licenses
  HP-50g-User-Guide.pdf                the guide, named for the website
  hp50g-um-en.pdf ... (HP's manuals)   for the website and the GitHub release, as the owner supplied them
  store/chrome-web-store-v<V>.zip      Chrome Web Store upload
  store/edge-addons-v<V>.zip           Microsoft Edge Add-ons upload
  hp50g-desktop-github-v<V>.zip        GitHub repository package (source, engine source, firmware, tests, docs)
  hp50g-product-page.html, hp50g-try-page.html   opey.org pages
"""
import hashlib, json, os, shutil, sys, zipfile
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(ROOT, 'scripts'))
import docs
from build import VERSION as V
from pages import MANUALS
DIST = os.path.join(ROOT, 'dist'); REL = os.path.join(DIST, 'release')
REF = os.path.join(ROOT, 'ref')                 # HP's manuals for the 50g, byte for byte as the owner supplied them
# the owner's files, by SHA-256, so a changed or re-saved copy is refused
MANUAL_SHA = {'hp50g-um-en.pdf': 'fbab42f5c2235ecf', 'hp50g-quick-start-en.pdf': '4686f7ac041cc44d',
              'hp49gplus-um-en.pdf': '8cb42bb9821ba471', 'hp49gplus-48gII-aur-en.pdf': 'b0f3527a3e3c9dcf'}
# never in any package: build output, caches, the native builds, HP's private modules
SKIP = shutil.ignore_patterns('__pycache__', 'obj', 'node_modules', '*.pyc', 'run', '*.mod', '*.MOD', 'hp50g-native', 'sim50')


def sha(p):
    return hashlib.sha256(open(p, 'rb').read()).hexdigest()


def zipdir(zpath, items):
    os.makedirs(os.path.dirname(zpath), exist_ok=True)
    with zipfile.ZipFile(zpath, 'w', zipfile.ZIP_DEFLATED) as z:
        for disk, arc in items:
            if os.path.isdir(disk):
                for r, ds, fs in os.walk(disk):
                    ds.sort()
                    for f in sorted(fs):
                        p = os.path.join(r, f); z.write(p, os.path.join(arc, os.path.relpath(p, disk)))
            else:
                z.write(disk, arc)


def package():
    shutil.rmtree(REL, ignore_errors=True); os.makedirs(REL)
    txt = os.path.join(DIST, 'docs-text'); shutil.rmtree(txt, ignore_errors=True); docs.write_all(txt)
    ext, page, pdf = os.path.join(DIST, 'extension'), os.path.join(DIST, 'HP-50g.html'), os.path.join(DIST, 'HP-50g-User-Guide.pdf')
    mans = [os.path.join(REF, f) for f, _ in MANUALS]
    for f in [ext, page, pdf] + mans:
        assert os.path.exists(f), f
    for f in mans:
        assert sha(f).startswith(MANUAL_SHA[os.path.basename(f)]), 'not the owner\'s file: ' + f
    pk = 'HP-50g-Desktop-Calculator'
    zipdir(os.path.join(REL, '%s-v%s.zip' % (pk, V)), [
        (ext, pk + '/HP-50g-extension'), (page, pk + '/HP-50g.html'), (pdf, pk + '/HP-50g-User-Guide.pdf')] +
        [(m, pk + '/HP-manuals/' + os.path.basename(m)) for m in mans] + [
        (os.path.join(txt, 'README.txt'), pk + '/README.txt'), (os.path.join(ROOT, 'licenses'), pk + '/licenses')])
    for r, _, fs in list(os.walk(ext)) + [(DIST, None, ['HP-50g.html'])]:
        for f in fs:
            t = open(os.path.join(r, f), 'rb').read()
            assert (b'/home/' + b'claude') not in t and (b'/ro' + b'ot/') not in t, 'workspace path in ' + f
    shutil.copy(pdf, REL)
    for m in mans: shutil.copy(m, REL)
    # store uploads: a neutral listing name (the HP trademark does not lead the product name)
    sd = os.path.join(DIST, 'store-build'); shutil.rmtree(sd, ignore_errors=True); shutil.copytree(ext, sd)
    man = json.load(open(os.path.join(sd, 'manifest.json')))
    man['name'] = '50g Desktop Calculator'; man['short_name'] = '50g'
    man['description'] = 'An HP 50g graphing calculator (HP firmware 2.15) in its own window: RPN and algebraic, stack view, printer, SD card, copy and paste with Excel.'
    json.dump(man, open(os.path.join(sd, 'manifest.json'), 'w'), indent=2)
    for name in ('chrome-web-store', 'edge-addons'):
        zipdir(os.path.join(REL, 'store', '%s-v%s.zip' % (name, V)), [(sd, '')])
    shutil.rmtree(sd)
    # GitHub repository package: everything needed to rebuild and retest (HP's manuals go with the release, not the source)
    repo = os.path.join(DIST, 'github', 'hp50g-desktop'); shutil.rmtree(os.path.dirname(repo), ignore_errors=True); os.makedirs(repo)
    for sub in ('app', 'ext', 'scripts', 'tests', 'web', 'licenses', 'rom', 'engine'):
        shutil.copytree(os.path.join(ROOT, sub), os.path.join(repo, sub), ignore=SKIP)
    os.makedirs(os.path.join(repo, 'docs', 'img'))
    shutil.copy(os.path.join(ROOT, 'docs', 'hp50g-guide.html'), os.path.join(repo, 'docs', 'user-guide.html'))
    for f in ('AUDIT-PLAN-50g.md', 'ENGINE-CHANGES.md', 'ENGINE-LICENSE-NOTES.md'):
        shutil.copy(os.path.join(ROOT, 'docs', f), os.path.join(repo, 'docs'))
    for f in os.listdir(os.path.join(ROOT, 'docs', 'img')):
        shutil.copy(os.path.join(ROOT, 'docs', 'img', f), os.path.join(repo, 'docs', 'img'))
    for k in ('README.md', 'CREDITS.md', 'CHANGELOG.md', 'PRIVACY.md', 'SECURITY.md', 'docs/BUILDING-AND-TESTING.md'):
        shutil.copy(os.path.join(txt, k), os.path.join(repo, k))
    shutil.copy(os.path.join(ROOT, 'licenses', 'GPL-2.0.txt'), os.path.join(repo, 'LICENSE'))
    open(os.path.join(repo, '.gitignore'), 'w').write('dist/\nengine/obj/\nnode_modules/\n__pycache__/\n')
    # checks: no workspace path in our own files, no HP private modules, no other calculator's ROM, no third-party books
    bad = []
    for r, _, fs in os.walk(repo):
        for f in fs:
            p = os.path.join(r, f); rel = os.path.relpath(p, repo)
            if f.upper().endswith('.MOD') or 'DIAGNOSTIC' in f.upper() or 'ADVANTAGE' in f.upper(): bad.append('module: ' + rel)
            if f.lower().endswith('.pdf'): bad.append('a book or manual in the source: ' + rel)
            if f.endswith(('.wasm', '.png', '.webp', '.zip', '.bin')): continue
            t = open(p, 'rb').read()
            # spelled in pieces so this check does not match itself
            if (b'/home/' + b'claude') in t or (b'/ro' + b'ot/') in t: bad.append('workspace path: ' + rel)
    assert not bad, bad
    zipdir(os.path.join(REL, 'hp50g-desktop-github-v%s.zip' % V), [(repo, 'hp50g-desktop')])
    for f in ('hp50g-product-page.html', 'hp50g-try-page.html'):
        shutil.copy(os.path.join(DIST, f), REL)
    for r, _, fs in os.walk(REL):
        for f in sorted(fs): print('%10d  %s' % (os.path.getsize(os.path.join(r, f)), os.path.relpath(os.path.join(r, f), REL)))


if __name__ == '__main__':
    package()
