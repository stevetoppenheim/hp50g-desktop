"""Draws the app icon for each model: the CryptSecure gold tile with the model number."""
import sys, os
from PIL import Image, ImageDraw, ImageFont
def icon(text, size, out, top='#f7c35a', bot='#e08a12'):
    S = 512
    im = Image.new('RGBA', (S, S), (0, 0, 0, 0)); d = ImageDraw.Draw(im)
    # gradient tile
    g = Image.new('RGBA', (S, S)); gd = ImageDraw.Draw(g)
    t = tuple(int(top[i:i+2], 16) for i in (1, 3, 5)); b = tuple(int(bot[i:i+2], 16) for i in (1, 3, 5))
    for y in range(S):
        f = y / S; gd.line([(0, y), (S, y)], fill=tuple(int(t[k] + (b[k] - t[k]) * f) for k in range(3)) + (255,))
    mask = Image.new('L', (S, S)); ImageDraw.Draw(mask).rounded_rectangle([0, 0, S - 1, S - 1], radius=122, fill=255)
    im.paste(g, (0, 0), mask)
    d = ImageDraw.Draw(im)
    # calculator silhouette: dark display bar and key rows
    d.rounded_rectangle([70, 70, 442, 180], radius=22, fill='#1a2230')
    fnt = ImageFont.truetype('/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf', 96 if len(text) <= 3 else 78)
    w = d.textlength(text, font=fnt); d.text(((S - w) / 2, 76), text, font=fnt, fill='#f2a93b')
    for r in range(3):
        for c in range(5):
            x = 78 + c * 74; y = 222 + r * 74
            d.rounded_rectangle([x, y, x + 56, y + 50], radius=10, fill='#1a2230')
    im.resize((size, size), Image.LANCZOS).save(out)
if __name__ == '__main__':
    text, outdir = sys.argv[1], sys.argv[2]
    os.makedirs(outdir, exist_ok=True)
    for s in (16, 32, 48, 128, 180, 192, 512):
        icon(text, s, os.path.join(outdir, '%d.png' % s))
