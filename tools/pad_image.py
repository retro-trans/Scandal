"""Redraw SYSTEM/PAD.CPG (controls screen) in English -> work/translation/en/files/SYSTEM/PAD.CPG (uncompressed PCG, same palette)."""
import os, struct, sys
import cv2, numpy as np
from PIL import Image, ImageDraw, ImageFont
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from pcg import Pcg
SRC = 'work/source/files/SYSTEM/PAD.CPG'; OUT = 'work/translation/en/files/SYSTEM/PAD.CPG'
d = open(SRC, 'rb').read(); p = Pcg(d); a = np.array(p.image().convert('RGB')); pal = np.array(p.palette())[:, :3].astype(int)
sym = a[180:295, 130:156].copy()                            # button symbols are kept
mask = ((a.max(2) > 60) & ~((a[..., 2] > a[..., 0] + 25) & (a[..., 2] < 90))).astype(np.uint8)
mask = cv2.dilate(mask, np.ones((9, 9), np.uint8)); bg = cv2.inpaint(a[..., ::-1].copy(), mask, 5, cv2.INPAINT_TELEA)[..., ::-1]
bg = np.where(mask[..., None] > 0, cv2.GaussianBlur(bg, (0, 0), 6), bg); bg[180:295, 130:156] = sym
S = 4; im = Image.fromarray(bg.astype(np.uint8)); F = lambda n, s: ImageFont.truetype('C:/Windows/Fonts/' + n, s * S)
big = im.resize((p.w * S, p.h * S), Image.BICUBIC); dr = ImageDraw.Draw(big)
def t(x, y, s, f, c, anchor='lm'): dr.text((x * S, y * S), s, font=f, fill=c, anchor=anchor)
T = F('arialbd.ttf', 34); N = F('ARIALNB.TTF', 21); W = F('arialbd.ttf', 16)
t(47, 63, 'Controls', T, (170, 20, 40)); t(44, 60, 'Controls', T, (40, 50, 220)); t(224, 60, 'Press the \u25cb button to continue', F('arialbd.ttf', 15), (0, 150, 255))
Y = (240, 240, 20); w = (235, 235, 235)
for y, l, r in ((96, 'L1 button', ['Confirm / Advance message']), (129, 'L2 button', ['Cancel', "Skip scenes you've already seen"]), (164, 'R1 button / R2 button', ['Select item']),
        (192, None, ['Auto-advance ON / OFF']), (220, None, ['Confirm / Advance message']), (251, None, ['Cancel', "Skip scenes you've already seen"]), (282, None, ['Show message log']),
        (313, 'START button', ['Show menu']), (342, 'Left stick / Right stick', ['Control the frame interface (Replay)']), (371, 'D-pad', ['Select item'])):
    if l: t(168, y, l, N, Y, 'mm')
    else: t(160, y, 'button', N, Y)
    for i, s in enumerate(r): t(288, y + (i * 16 - 8 if len(r) > 1 else 0), s, W, w)
rgb = np.array(big.resize((p.w, p.h), Image.LANCZOS)).astype(int); same = (rgb.reshape(-1, 3) == a.reshape(-1, 3)).all(1)
idx = np.empty(p.w * p.h, np.uint8); f = rgb.reshape(-1, 3)
for i in range(0, len(f), 8192): idx[i:i + 8192] = ((f[i:i + 8192, None] - pal[None]) ** 2).sum(2).argmin(1)
off = struct.unpack_from('<I', d, 8)[0]; h = bytearray(d[:off]); struct.pack_into('<H', h, 22, 0); out = bytes(h) + idx.tobytes(); h = bytearray(out)
struct.pack_into('<I', h, 4, len(out)); os.makedirs(os.path.dirname(OUT), exist_ok=True); open(OUT, 'wb').write(h)
os.makedirs('work/source/tex', exist_ok=True)
q = Pcg(bytes(h)); q.image().convert('RGB').save('work/source/tex/PAD_en.png'); print(len(out), q.w, q.h, q.bpp, d[:32].hex(' ', 4))
