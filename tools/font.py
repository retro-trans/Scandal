"""Proportional Latin font: Open Sans SemiBold (tools/fonts, SIL OFL) drawn at its natural width and spacing.
Every glyph carries its own outline and soft shadow, so the game only has to draw one shadow copy of the text.
Pixel values (4bpp): 0 empty, 1-5 shadow only, 6-15 letter coverage 10-100 % on top of full shadow. FONTPAL.DAT holds one palette per text
colour (shadow values transparent, letter values with rising alpha) and the black shadow palette.
Glyphs are stored as strips of 16 x 26 px (8 bytes per row, low nibble first); wide ones use two strips. Codes 0x20-0x7e."""
import os
import numpy as np
from PIL import Image, ImageDraw, ImageFont
GH, BASE, ORG = 26, 19, 2        # rows, baseline row, columns kept free left of the pen position for outline and side bearing
SIZE, SIZE_Y = 22.0, 22.4        # horizontal and vertical size in px (22.4 puts the tops of x and H on whole rows)
OUT_R, DROP, DROP_A, BLUR = 1.3, 1.2, .75, .7   # outline radius, shadow offset, shadow strength, shadow blur
SH_A = (.16, .34, .54, .74, .92)                # opacity of shadow values 1-5
PAD = 4                          # columns a glyph may reach past its advance
K = 8                            # supersampling
TTF = os.path.join(os.path.dirname(os.path.abspath(__file__)), 'fonts', 'OpenSans-SemiBold.ttf')
# Rarely used ASCII codes carry the typographic characters the English script needs.
REMAP = {'\u201c': '{', '\u201d': '}', '\u2014': '~', '\u2026': '^', '\u00e9': '`', '\u266a': '|'}
INV = {v: k for k, v in REMAP.items()}
def encode(t):
    """Unicode English -> game bytes"""
    t = t.replace('\u2019', "'").replace('\u2018', "'").replace('...', '\u2026').replace('--', '\u2014')
    return ''.join(REMAP.get(c, c) for c in t).encode('ascii')
_font = None
def advance(u):
    global _font
    if _font is None: _font = ImageFont.truetype(TTF, 1000)
    return 14. if u == '\u266a' else _font.getlength(u) * SIZE / 1000
def note(d):
    """music note, not in Open Sans"""
    s = K; d.ellipse([1 * s, 14.5 * s, 7.5 * s, 19.5 * s], fill=255); d.rectangle([5.7 * s, 3 * s, 7.5 * s, 17 * s], fill=255)
    d.polygon([(7.5 * s, 3 * s), (12.5 * s, 8 * s), (11.5 * s, 11.5 * s), (7.5 * s, 7 * s)], fill=255)
def glyph(u, adv):
    """-> 26 x 32 array of pixel values"""
    import cv2
    im = Image.new('L', (32 * K, GH * K))
    if u == '\u266a': note(ImageDraw.Draw(im)); a = np.array(im, np.float32) / 255; a = np.roll(a, ORG * K, 1)
    else:
        big = ImageFont.truetype(TTF, round(SIZE_Y * K)); t = Image.new('L', (48 * K, GH * K)); ImageDraw.Draw(t).text((8 * K, BASE * K), u, fill=255, font=big, anchor='ls')
        # horizontal scale to SIZE; half of the advance's rounding error goes to each side
        sx = SIZE / SIZE_Y; x0 = ORG * K + (adv - advance(u)) / 2 * K
        a = cv2.warpAffine(np.array(t, np.float32) / 255, np.float32([[sx, 0, x0 - 8 * K * sx], [0, 1, 0]]), (32 * K, GH * K), flags=cv2.INTER_LINEAR)
    r = round(OUT_R * K); y, x = np.ogrid[-r:r + 1, -r:r + 1]; disc = (x * x + y * y <= r * r).astype(np.uint8)
    out = cv2.GaussianBlur(cv2.dilate(a, disc), (0, 0), .3 * K); m = np.float32([[1, 0, DROP * K], [0, 1, DROP * K]])
    drop = cv2.GaussianBlur(cv2.warpAffine(cv2.dilate(a, disc), m, (32 * K, GH * K)), (0, 0), BLUR * K) * DROP_A
    down = lambda z: z.reshape(GH, K, 32, K).mean((1, 3))
    c = down(a); s = down(np.maximum(out, drop)); lv = np.array((0,) + SH_A); v = np.abs(s[..., None] - lv).argmin(-1); k = np.round(np.clip(c, 0, 1) * 10).astype(int)
    return np.where(k > 0, 5 + k, v).astype(np.uint8)
_tab = None
def tables():
    """-> strips (n * 208 bytes), widths (96), first strip number of each code (96; the next code's number tells whether there are two)"""
    global _tab
    if _tab: return _tab
    strips = []; adv = np.zeros(96, np.uint8); num = np.zeros(96, np.uint8)
    for c in range(0x20, 0x7f):
        u = INV.get(chr(c), chr(c)); w = max(1, round(advance(u))); adv[c - 0x20] = w
        num[c - 0x20] = len(strips); g = glyph(u, w) if c > 0x20 else np.zeros((GH, 32), np.uint8); assert not g[:, w + ORG + PAD:].any() or c == 0x7c, (u, w); p = g[:, 0::2] | g[:, 1::2] << 4; strips.append(p[:, :8])
        if g[:, 16:].any(): strips.append(p[:, 8:])
    assert len(strips) < 256; num[95] = len(strips); _tab = np.array(strips).tobytes(), adv.tobytes(), num.tobytes(); return _tab
def width(b):
    """pixel width of encoded bytes (full-width characters count 24)"""
    adv = tables()[1]; n = i = 0
    while i < len(b):
        c = b[i]
        if c < 0x20: i += 2; continue
        if c >= 0x80: n += 24; i += 2; continue
        n += adv[c - 0x20]; i += 1
    return n
SPACE = 6
def palettes(path='work/source/files/SYSTEM/FONT/FONTPAL.DAT'):
    """FONTPAL.DAT: 8 palettes of 16 RGBA colours (alpha 0x80 = opaque); the last one is the shadow"""
    d = np.frombuffer(open(path, 'rb').read(), np.uint8).reshape(8, 16, 4).copy()
    for p in d[:7]:
        p[:, :3] = p[15, :3].copy(); p[:6, 3] = 0; p[6:, 3] = [round(128 * k / 10) for k in range(1, 11)]
    d[7] = 0; d[7, 1:6, 3] = [round(128 * a) for a in SH_A]; d[7, 6:, 3] = 128; return d.tobytes()
def render(text, bg=None, col=0):
    """preview of one encoded line as the game composes it -> RGB array 26 x 640"""
    st, adv, num = tables(); st = np.frombuffer(st, np.uint8).reshape(-1, GH, 8); im = np.zeros((GH, 700), np.uint8); x = 0
    for c in encode(text):
        n = int(num[c - 0x20])
        for j in range(int(num[c - 0x1f]) - n):
            t = st[n + j]; b = np.empty((GH, 16), np.uint8); b[:, 0::2] = t & 15; b[:, 1::2] = t >> 4; v = im[:, x + j * 16:x + j * 16 + 16]; np.maximum(v, b[:, :v.shape[1]], out=v)
        x += adv[c - 0x20]
    pal = np.frombuffer(palettes(), np.uint8).reshape(8, 16, 4).astype(float); o = np.full((GH, 700, 3), 200.) if bg is None else bg.astype(float).copy()
    for p in (7, col): q = pal[p][im]; al = q[..., 3:] / 128; o = o * (1 - al) + q[..., :3] * al
    return o[:, :640].astype(np.uint8), x
if __name__ == '__main__':
    st, adv, num = tables(); print(len(st) // 208, 'strips', {chr(i + 32): a for i, a in enumerate(adv)})
    L = ['Saki', '\u201cWhy not come with me? Then you can', ' have your men and your shumai too!\u201d', "I can't believe it... 0123456789 -- Lao Shu caf\u00e9 ?! \u266a", 'ABCDEFGHIJKLMNOPQRSTUVWXYZ', "abcdefghijklmnopqrstuvwxyz ()[]/&%#$@*+=:;<>'\"", 'To Yaguchi: AV Tokyo, WAVE illicit fluffy jogging']
    im = np.vstack([render(l)[0] for l in L]); Image.fromarray(im).resize((1280, im.shape[0] * 2), Image.BICUBIC).save('work/source/font_test.png')
