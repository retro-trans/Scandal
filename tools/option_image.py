"""Add FULL and WIDE SUB to the three colour banks in SYSTEM/O_MOJI.PCG
-> work/translation/en/files/SYSTEM/O_MOJI.PCG (uncompressed, same palette)."""
import os, struct, sys
import numpy as np
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from pcg import Pcg
SRC = 'work/source/files/SYSTEM/O_MOJI.PCG'; OUT = 'work/translation/en/files/SYSTEM/O_MOJI.PCG'
F = ['1111111', '1111111', '11     ', '11     ', '111111 ', '111111 ', '11     ', '11     ', '11     ', '11     ']
U = ['11    11'] * 8 + ['11111111', ' 111111 ']
L = ['11      '] * 8 + ['11111111'] * 2
B = ['1111111 ', '11111111', '11    11', '11    11', '1111111 ', '1111111 ', '11    11', '11    11', '11111111', '1111111 ']
d = open(SRC, 'rb').read(); p = Pcg(d); a = np.frombuffer(p.raw(), np.uint8).reshape(p.h, p.w).copy()
def letters(x, y, col, glyphs):
    for g in glyphs:
        ink = [(y + j, x + i) for j, r in enumerate(g) for i, c in enumerate(r) if c == '1']
        for j, i in ink:
            for q in ((j, i - 1), (j + 1, i), (j + 1, i - 1)):
                if not a[q]: a[q] = 1
        for q in ink: a[q] = col
        x += len(g[0]) + 1
for top in (0, 96, 192):
    assert not a[top + 1:top + 22, 252:336].any()
    col = a[top + 8, 192:226].max()
    letters(277, top + 8, col, (F, U, L, L))
    # Keep FREE in its original slot. Two unused cells beside STEREO/MONO
    # hold the regular and narrow (five choices) versions of WIDE SUB.
    slot = a[top + 72:top + 96, 168:252]
    assert not slot.any()
    slot[7:19, 9:43] = a[top + 8:top + 20, 110:144]  # WIDE
    slot[7:19, 47:56] = a[top + 8:top + 20, 6:15]   # S
    letters(168 + 57, top + 79, col, (U, B))
    narrow = a[top + 72:top + 96, 252:336]
    assert not narrow.any()
    narrow[:12, 25:59] = slot[7:19, 9:43]
    narrow[12:, 28:55] = slot[7:19, 47:74]
off = struct.unpack_from('<I', d, 8)[0]; h = bytearray(d[:off]) + a.tobytes(); struct.pack_into('<H', h, 22, 0); struct.pack_into('<I', h, 4, len(h))
os.makedirs(os.path.dirname(OUT), exist_ok=True); open(OUT, 'wb').write(h)
if len(sys.argv) > 1: Pcg(bytes(h)).image().save(sys.argv[1])
