"""Pure-ASCII output: special characters written as escapes, so a page or script reads the same
whatever character set a browser assumes (a file opened from disk on Windows is read as
Windows-1252, which garbles UTF-8)."""
import re


def esc_js(t):
    out = []
    for ch in t:
        o = ord(ch)
        if o < 128: out.append(ch)
        elif o > 0xffff:
            o -= 0x10000; out.append('\\u%04x\\u%04x' % (0xd800 + (o >> 10), 0xdc00 + (o & 0x3ff)))
        else: out.append('\\u%04x' % o)
    return ''.join(out)


def esc_css(t):
    return re.sub(r'[^\x00-\x7f]', lambda m: '\\%x ' % ord(m.group(0)), t)


def _ref(t):
    return re.sub(r'[^\x00-\x7f]', lambda x: '&#x%x;' % ord(x.group(0)), t)


def esc_html(t):
    parts = re.split(r'(<script\b[^>]*>.*?</script>|<style\b[^>]*>.*?</style>)', t, flags=re.S | re.I)
    out = []
    for p in parts:
        m = re.match(r'(<(script|style)\b[^>]*>)(.*?)(</\2>)$', p, flags=re.S | re.I)
        if m:
            body = esc_js(m.group(3)) if m.group(2).lower() == 'script' else esc_css(m.group(3))
            out.append(_ref(m.group(1)) + body + m.group(4))
        else:
            out.append(_ref(p))
    return ''.join(out)


def for_file(path, text):
    if path.endswith(('.html', '.htm')): return esc_html(text)
    if path.endswith('.css'): return esc_css(text)
    if path.endswith(('.js', '.json')): return esc_js(text)
    return text
