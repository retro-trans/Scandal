"""Put English captions over Japanese lettering in still pictures (PIC/*.PCG type 2 = one IPU intra frame).
usage: still_text.py     reads work/translation/en/stills.json, writes work/translation/en/files/<still>.PCG
Only macroblocks touched by the caption are re-quantised; all other blocks keep their exact coefficients."""
import json, os, struct, subprocess, sys
import numpy as np
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from isofs import Iso
from movie_text import SRC, OUT, W, H, text_layer, draw
CFG = 'work/translation/en/stills.json'
# MPEG table B-14: per run, (code, length) for level 1, 2, ...
AC = ['3,2 4,4 5,5 6,7 26,8 21,8 a,10 1d,12 18,12 13,12 10,12 1a,13 19,13 18,13 17,13 1f,14 1e,14 1d,14 1c,14 1b,14 1a,14 19,14 18,14 17,14 16,14 15,14 14,14 13,14 12,14 11,14 10,14 18,15 17,15 16,15 15,15 14,15 13,15 12,15 11,15 10,15',
 '3,3 6,6 25,8 c,10 1b,12 16,13 15,13 1f,15 1e,15 1d,15 1c,15 1b,15 1a,15 19,15 13,16 12,16 11,16 10,16', '5,4 4,7 b,10 14,12 14,13', '7,5 24,8 1c,12 13,13', '6,5 f,10 12,12', '7,6 9,10 12,13', '5,6 1e,12 14,16',
 '4,6 15,12', '7,7 11,12', '5,7 11,13', '27,8 10,13', '23,8 1a,16', '22,8 19,16', '20,8 18,16', 'e,10 17,16', 'd,10 16,16', '8,10 15,16', '1f,12', '1a,12', '19,12', '17,12', '16,12', '1f,13', '1e,13', '1d,13', '1c,13', '1b,13', '1f,16', '1e,16', '1d,16', '1c,16', '1b,16']
ENC = {}
for r, s in enumerate(AC):
    for l, x in enumerate(s.split(), 1): c, n = x.split(','); ENC[r, l] = format(int(c, 16), f'0{n}b')
DEC = {v: k for k, v in ENC.items()}; DEC['10'] = 'EOB'; DEC['000001'] = 'ESC'; assert len(DEC) == 113
DCY = ['100', '00', '01', '101', '110', '1110', '11110', '111110', '1111110']; DCC = ['00', '01', '10', '110', '1110', '11110', '111110', '1111110', '11111110']
def scan(alt):
    if alt: return [0, 8, 16, 24, 1, 9, 2, 10, 17, 25, 32, 40, 48, 56, 57, 49, 41, 33, 26, 18, 3, 11, 4, 12, 19, 27, 34, 42, 50, 58, 35, 43, 51, 59, 20, 28, 5, 13, 6, 14, 21, 29, 36, 44, 52, 60, 37, 45, 53, 61, 22, 30, 7, 15, 23, 31, 38, 46, 54, 62, 39, 47, 55, 63]
    return sorted(range(64), key=lambda i: (i // 8 + i % 8, (i // 8 if (i // 8 + i % 8) % 2 else i % 8)))
QM = np.array('8 16 19 22 26 27 29 34 16 16 22 24 27 29 34 37 19 22 26 27 29 34 34 38 22 22 26 27 29 34 37 40 22 26 27 29 32 35 40 48 26 27 29 32 35 40 48 58 26 27 29 34 38 46 56 69 27 29 35 38 46 56 69 83'.split(), int)
C = np.array([[np.sqrt((1 if u == 0 else 2) / 8) * np.cos((2 * x + 1) * u * np.pi / 16) for x in range(8)] for u in range(8)])
def parse(b):
    """-> flags, [(quantiser code or None, 6 blocks: [absolute DC, 63 levels in scan order])]"""
    f = b[0]; assert f & 0xef == 0, hex(f); s = ''.join(format(x, '08b') for x in b[1:]); p = 0; dc = [128] * 3; mb = []
    for m in range(W // 16 * (H // 16)):
        if m: assert s[p] == '1'; p += 1
        if s[p] == '1': p += 1; q = None
        else: assert s[p + 1] == '1'; q = int(s[p + 2:p + 7], 2); p += 7
        blk = []
        for k in range(6):
            t, c = (DCY, 0) if k < 4 else (DCC, k - 3)
            n = next(i for i, x in enumerate(t) if s.startswith(x, p)); p += len(t[n])
            if n: v = int(s[p:p + n], 2); p += n; dc[c] += v if v >> n - 1 else v - (1 << n) + 1
            a = [0] * 64; a[0] = dc[c]; i = 0
            while True:
                n = 2
                while s[p:p + n] not in DEC: n += 1; assert n < 17
                e = DEC[s[p:p + n]]; p += n
                if e == 'EOB': break
                if e == 'ESC': i += int(s[p:p + 6], 2) + 1; v = int(s[p + 6:p + 18], 2); a[i] = v - 4096 if v > 2047 else v; p += 18
                else: i += e[0] + 1; a[i] = -e[1] if s[p] == '1' else e[1]; p += 1
            blk.append(a)
        mb.append((q, blk))
    assert '1' not in s[p:-32] and len(s) - 32 - p < 8 and b[-4:] == b'\0\0\1\xb0', 'trailing data'
    return f, mb
def write(f, mb):
    o = []; dc = [128] * 3
    for m, (q, blk) in enumerate(mb):
        o.append(('1' if m else '') + ('1' if q is None else '01' + format(q, '05b')))
        for k, a in enumerate(blk):
            t, c = (DCY, 0) if k < 4 else (DCC, k - 3); d = a[0] - dc[c]; dc[c] = a[0]; n = abs(d).bit_length(); o.append(t[n] + (format(d if d > 0 else d + (1 << n) - 1, f'0{n}b') if n else '')); r = 0
            for v in a[1:]:
                if not v: r += 1; continue
                o.append(ENC[r, abs(v)] + ('1' if v < 0 else '0') if (r, abs(v)) in ENC else '000001' + format(r, '06b') + format(v & 4095, '012b')); r = 0
            o.append('10')
    s = ''.join(o); s += '0' * (-len(s) % 8); return bytes([f]) + int(s, 2).to_bytes(len(s) // 8, 'big') + b'\0\0\1\xb0'
def view(b):
    h = b'ipum' + struct.pack('<IHHI', len(b), W, H, 1) + b
    return np.frombuffer(subprocess.run(['ffmpeg', '-v', 'error', '-f', 'ipu', '-i', 'pipe:', '-frames:v', '1', '-f', 'rawvideo', '-pix_fmt', 'yuv420p', '-'], input=h, capture_output=True, check=True).stdout, np.uint8).reshape(480, W)
def caption(d, c):
    o = struct.unpack_from('<I', d, 8)[0]; size = struct.unpack_from('<I', d, 4)[0]; b = d[o:]; f, mb = parse(b); assert write(f, mb) == b, 'round trip'
    z = scan(f & 0x10); old = view(b); new = old.copy(); draw(new, 1., text_layer(c['text'], c.get('size', 24), c.get('y', 26))); q = 1; out = []
    uv0, uv1 = (x[H:].reshape(2, H // 2, W // 2) for x in (old, new)); touched = 0
    for m, (qq, blk) in enumerate(mb):
        q = q if qq is None else qq; x, y = m % 40 * 16, m // 40 * 16; hit = (old[y:y + 16, x:x + 16] != new[y:y + 16, x:x + 16]).any() or (uv0[:, y // 2:y // 2 + 8, x // 2:x // 2 + 8] != uv1[:, y // 2:y // 2 + 8, x // 2:x // 2 + 8]).any()
        n = q
        if hit:
            n = min(q, 3); touched += 1; px = [new[y + j:y + j + 8, x + i:x + i + 8] for j in (0, 8) for i in (0, 8)] + [uv1[k, y // 2:y // 2 + 8, x // 2:x // 2 + 8] for k in (0, 1)]; blk = []
            for t in px:
                F = (C @ t.astype(float) @ C.T).ravel(); L = np.rint(F * 16 / (QM * 2 * n)).astype(int); L[0] = min(255, max(0, round(F[0] / 8))); blk.append([int(L[i]) for i in z])
        out.append((n, blk))
    prev = 1; res = []
    for n, blk in out: res.append((None if n == prev and res else n, blk)); prev = n
    r = write(f, res); now = view(r); a = d[:4] + struct.pack('<I', size + len(r) - len(b)) + d[8:o] + r
    err = np.abs(now.astype(int) - new).max(); far = np.abs(now[64:H].astype(int) - old[64:H]).max(); return a, f'{touched} blocks redrawn, {len(d)} -> {len(a)} bytes, largest error {err}, change below caption {far}'
if __name__ == '__main__':
    iso = Iso(SRC)
    for c in json.load(open(CFG, encoding='utf-8')):
        a, m = caption(iso.read(c['file']), c); p = f"{OUT}/{c['file']}"; os.makedirs(os.path.dirname(p), exist_ok=True); open(p, 'wb').write(a); print(c['file'] + ': ' + m)
