#!/usr/bin/python3.12
"""Runs the HP 50g in WebKit (the engine of Safari, iPhone and iPad) and drives it like a person.
    webkit50_run.py URL CHARSET UA WIDTH HEIGHT          -> prints one JSON result
CHARSET is the browser's default character set ('' = WebKit's own default); UA 'iphone', 'ipad' or 'mac'.
Called by tests/webkit50.py. Made from the 48GX's webkit48_run.py."""
import json, sys
import gi
gi.require_version('Gtk', '3.0'); gi.require_version('WebKit2', '4.1')
from gi.repository import Gtk, WebKit2, GLib

url, charset, ua, w, h = sys.argv[1], sys.argv[2], sys.argv[3], int(sys.argv[4]), int(sys.argv[5])
UAS = {
    'iphone': 'Mozilla/5.0 (iPhone; CPU iPhone OS 18_1 like Mac OS X) AppleWebKit/605.1.15 (KHTML, like Gecko) Version/18.1 Mobile/15E148 Safari/604.1',
    'ipad': 'Mozilla/5.0 (iPad; CPU OS 18_1 like Mac OS X) AppleWebKit/605.1.15 (KHTML, like Gecko) Version/18.1 Mobile/15E148 Safari/604.1',
    'mac': 'Mozilla/5.0 (Macintosh; Intel Mac OS X 14_6) AppleWebKit/605.1.15 (KHTML, like Gecko) Version/18.1 Safari/605.1.15',
}
BODY = r"""
const sleep = (ms) => new Promise(r => setTimeout(r, ms));
const W = () => { const f = document.querySelector('iframe'); return f ? f.contentWindow : window; };
const out = { errors: [] };
for (let i = 0; i < 80 && !(W().document && W().document.querySelector('#calc') && !W().document.querySelector('#calc').classList.contains('off')); i++) await sleep(250);
const w = W(), d = w.document;
if (!d.querySelector('#calc')) { out.fatal = 'no calculator'; return JSON.stringify(out); }
const ev = (el, type) => el.dispatchEvent(new (w.PointerEvent || PointerEvent)(type, { bubbles: true, cancelable: true, pointerId: 1, pointerType: 'touch', isPrimary: true }));
const press = async (el, wait) => { ev(el, 'pointerdown'); await sleep(120); ev(el, 'pointerup'); await sleep(wait || 350); };
const key = (k, wait) => press(d.querySelector('#keys button[data-k="' + k + '"]'), wait);
const legend = (k, sh, wait) => press(d.querySelector('#keys .sh [data-k="' + k + '"][data-shift="' + sh + '"]'), wait);
const levels = () => w.__HP50.levels().map(l => l.text);
const idle = async () => { await sleep(500); for (let i = 0; i < 240 && w.__HP50.busy(); i++) await sleep(250); await sleep(1200); };
out.charset = d.characterSet;
out.legends = Array.from(d.querySelectorAll('#keys .kc')).map(k => k.innerText.replace(/\s+/g, ' ').trim()).join(' | ');
await sleep(1500); for (const k of ['MODE', '+/-', 'F6']) await key(k); await sleep(1000);   // RPN
for (const k of ['1', '2', 'ENTER', '3', '0', '+']) await key(k);
await sleep(1500); out.sum = levels().slice(0, 1);
await legend('SQRT', 'l', 1500); out.square = levels().slice(0, 1);
w.__HP50.send({ cmd: 'paste', kind: 'object', value: '\u00ab 1 2 + \u00bb' }); await idle();
await key('EVAL', 1500); out.prog = levels().slice(0, 1);
w.__HP50.send({ cmd: 'paste', kind: 'matrix', value: [['1', '2'], ['3', '4']] }); await idle();
w.__HP50.send({ cmd: 'type', text: 'DET', enter: true }); await idle(); out.det = levels().slice(0, 1);
// the display canvas shows exactly the engine's dots
const px = d.querySelector('#dots').getContext('2d').getImageData(0, 0, 131, 80).data, lcd = w.__HP50.lcd(); let diff = 0, lit = 0;
for (let i = 0; i < 131 * 80; i++) { const on = px[i * 4 + 3] > 0; if (on) lit++; if (on !== !!lcd[i]) diff++; }
out.dotsDiff = diff; out.dotsLit = lit;
d.querySelector('#menu').classList.add('open'); d.querySelector('#bSelfTest').click(); await sleep(200);
d.querySelector('#stSkip').click(); await sleep(100); d.querySelector('#stSkip').click();
for (let i = 0; i < 240 && !d.querySelector('#stmsg').textContent.startsWith('Self-test'); i++) await sleep(250);
out.selftest = d.querySelector('#stmsg').textContent;
d.querySelector('#stStop').click();
out.errors = (window.__errs || []).concat(w.__errs || []);
return JSON.stringify(out);
"""

win = Gtk.OffscreenWindow(); win.set_default_size(w, h)
ucm = WebKit2.UserContentManager()
ucm.add_script(WebKit2.UserScript.new("window.__errs=[];addEventListener('error',e=>window.__errs.push(String(e.message)));",
               WebKit2.UserContentInjectedFrames.ALL_FRAMES, WebKit2.UserScriptInjectionTime.START, None, None))
view = WebKit2.WebView(user_content_manager=ucm, web_context=WebKit2.WebContext.new_ephemeral())   # a fresh profile every run
s = view.get_settings()
if charset: s.set_default_charset(charset)
if ua in UAS: s.set_user_agent(UAS[ua])
s.set_allow_file_access_from_file_urls(True); s.set_allow_universal_access_from_file_urls(True)
s.set_enable_write_console_messages_to_stdout(False)
win.add(view); win.show_all()
result = {'error': 'timeout'}


def done(v, res):
    global result
    try:
        result = json.loads(v.call_async_javascript_function_finish(res).to_string())
    except Exception as e:
        result = {'error': str(e)}
    Gtk.main_quit()


def run():
    view.call_async_javascript_function(BODY, -1, None, None, None, None, done)
    return False


def loaded(v, ev):
    if ev == WebKit2.LoadEvent.FINISHED:
        GLib.timeout_add(2500, run)


view.connect('load-changed', loaded)
GLib.timeout_add(170000, Gtk.main_quit)
view.load_uri(url)
Gtk.main()
print(json.dumps(result))
