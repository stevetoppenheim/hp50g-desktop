#!/usr/bin/env python3
"""Builds the HP 50g Desktop Calculator from app/, ext/, engine/hp50g.wasm and rom/ (HP's boot loader and firmware):
  dist/HP-50g.html     the single-file calculator: web app, Try page frame; works offline in any browser
  dist/extension/      the unpacked Chrome and Edge extension (no inline scripts; its own worker file)
Pure ASCII, so every page reads the same whatever character set a browser assumes."""
import base64, gzip, json, os, shutil, subprocess, sys
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(ROOT, 'scripts'))
from ascii import for_file
APP, DIST = os.path.join(ROOT, 'app'), os.path.join(ROOT, 'dist')
VERSION = '1.0.1'
KEY = '0'     # Ctrl+Shift+0 (41CX 4, 11C 1, 12C 2, 15C 5, 42S 6, 48GX 8, 35s 3)
# the worker's scripts, in order: the engine host, the object reader, the SD card, the key maps, the worker
WORKER = ('engine-host50.js', 'objects50.js', 'fat50.js', 'keymap50.js', 'layout50.js', 'engine-worker50.js')


def flash_image():
    # the 50g's 2 MB flash as x49gp's Makefile builds it (engine/tools/mkflash.py): boot loader and firmware 2.15
    rom = os.path.join(ROOT, 'rom')
    img = bytearray(b'\xff' * 0x200000)
    off = 524544
    for blk in range(2, 14):
        img[off:off + 5] = bytes([0xF0, blk, 0, 0, 0]); off += 131072
    fw = open(os.path.join(rom, '2MB_215f.bin'), 'rb').read()
    img[0x4000:0x4000 + len(fw)] = fw
    img[0x4000:0x4010] = b'Kinposhcopyright'
    boot = open(os.path.join(rom, 'boot-50g.bin'), 'rb').read()
    img[0:len(boot)] = boot
    img[0x3FF0:0x3FFA] = b'DEA0000001'
    return bytes(img)


def read(n, base=APP): return open(os.path.join(base, n), encoding='utf-8').read()


def write(path, text):
    os.makedirs(os.path.dirname(path), exist_ok=True)
    open(path, 'w', encoding='ascii').write(for_file(path, text))


def plain(id_, text):
    # a script block that is not run: its text is read by the page (the worker's code, the engine, the ROM)
    assert '</script' not in text.lower()
    return '<script type="text/plain" id="%s">%s</script>' % (id_, text)


def page(css, scripts, icon):
    html = read('index.html').replace('%VERSION%', VERSION)
    html = html.replace('<!--CSS-->', css).replace('<!--ICON-->', icon).replace('<!--SCRIPTS-->', scripts)
    return html.replace('<title>HP 50g Desktop Calculator</title>', '<title>HP 50g Desktop Calculator</title>\n'
                        '<meta name="generator" content="CryptSecure HP 50g %s; engine: ARM920T interpreter with x49gp peripherals (GPL-2.0); HP firmware 2.15">' % VERSION)


def build():
    shutil.rmtree(DIST, ignore_errors=True)
    icons = os.path.join(DIST, 'icons')
    subprocess.check_call([sys.executable, os.path.join(ROOT, 'scripts', 'icons.py'), '50g', icons])
    wasm = open(os.path.join(ROOT, 'engine', 'hp50g.wasm'), 'rb').read()
    rom = flash_image()

    # 1) single file: everything inline; the engine runs in a worker made from the page's own text
    b64 = lambda n: base64.b64encode(open(os.path.join(icons, n), 'rb').read()).decode()
    icon = ('<link rel="icon" type="image/png" href="data:image/png;base64,%s">\n'
            '<link rel="apple-touch-icon" href="data:image/png;base64,%s">' % (b64('32.png'), b64('180.png')))
    pack = lambda data: base64.b64encode(gzip.compress(data, 9, mtime=0)).decode()
    scripts = (plain('engine-host', ''.join(read(f) for f in WORKER[:-1])) + plain('engine-worker', read(WORKER[-1])) +
               plain('engine-wasm', pack(wasm)) + plain('engine-flash', pack(rom)) +
               '<script>' + read('layout50.js') + '</script><script>' + read('app.js') + '</script>')
    write(os.path.join(DIST, 'HP-50g.html'), page('<style>' + read('style.css') + '</style>', scripts, icon))

    # 2) extension: no inline scripts, a worker file, the engine and ROM as files of their own
    ed = os.path.join(DIST, 'extension')
    shutil.copytree(icons, os.path.join(ed, 'icons'))
    shutil.copytree(os.path.join(ROOT, 'licenses'), os.path.join(ed, 'licenses'))
    for f in WORKER + ('app.js', 'style.css'):
        write(os.path.join(ed, f), read(f))
    write(os.path.join(ed, 'worker.js'), 'importScripts(%s);\n' % ', '.join("'%s'" % f for f in WORKER))
    write(os.path.join(ed, 'ext.js'), "window.HP50_EXT = { worker: 'worker.js', wasm: 'hp50g.wasm', flash: 'flash-50g.bin' };\n")
    open(os.path.join(ed, 'hp50g.wasm'), 'wb').write(wasm)
    open(os.path.join(ed, 'flash-50g.bin'), 'wb').write(rom)
    shutil.copy(os.path.join(ROOT, 'ext', 'background.js'), ed)
    write(os.path.join(ed, 'calc.html'), page('<link rel="stylesheet" href="style.css">',
          ''.join('<script src="%s"></script>' % s for s in ('ext.js', 'layout50.js', 'app.js')), '<link rel="icon" href="icons/32.png">'))
    manifest = {
        'manifest_version': 3,
        'name': 'HP 50g Desktop Calculator',
        'short_name': 'HP 50g',
        'version': VERSION,
        'description': 'The HP 50g graphing calculator in its own window: stack view, printer, SD card, copy and paste with Excel.',
        'action': {'default_title': 'Open the HP 50g calculator (Ctrl+Shift+%s)' % KEY, 'default_icon': {s: 'icons/%s.png' % s for s in ('16', '32', '48')}},
        'icons': {s: 'icons/%s.png' % s for s in ('16', '32', '48', '128')},
        'background': {'service_worker': 'background.js'},
        'permissions': ['storage'],
        # the engine is WebAssembly, which extension pages may compile only when the policy says so
        'content_security_policy': {'extension_pages': "script-src 'self' 'wasm-unsafe-eval'; object-src 'self'"},
        'commands': {'open-calculator': {'suggested_key': {'default': 'Ctrl+Shift+' + KEY, 'mac': 'MacCtrl+Shift+' + KEY},
                                         'description': 'Open or bring forward the calculator', 'global': True}},
    }
    write(os.path.join(ed, 'manifest.json'), json.dumps(manifest, indent=2))
    shutil.rmtree(icons)
    for root, _, files in os.walk(DIST):
        for n in files:
            if n.endswith(('.html', '.js', '.css', '.json')):
                assert all(b < 128 for b in open(os.path.join(root, n), 'rb').read()), n
    print('dist/HP-50g.html', os.path.getsize(os.path.join(DIST, 'HP-50g.html')), 'bytes; dist/extension', len(os.listdir(ed)), 'files')


if __name__ == '__main__':
    build()
