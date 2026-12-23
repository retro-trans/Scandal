"""Show every message and choice of a scene in script order, without playing the routes: sweep.py ISO [SCENES]
The scene's code in memory is replaced by a plain list of its text calls (0x71 name, 0x72 text, 0x84/0x85 choice); strings and renderer are the
real ones of the build. Output: work/source/sweep.txt (what the game's text buffer held, compared with the script) and
work/source/sweep_<scene>.npy (pictures of the subtitle area, one per text, in script order)."""
import struct, sys
from kit import *
from emu import load_state, SHOTS, PORT
import cv2, numpy as np
from isofs import Iso
from ssc import Ssc, ops
from extract_ssc import full as _full
full = lambda s, o: bytes(_full(s, o))
W = lambda kind, op, *a: struct.pack(f'<{1 + len(a)}I', op << 16 | kind, *a)
HOLD = 0x5a5a1234; HOLD_B = struct.pack('<I', HOLD)      # stands for a run of blanks behind the code: typing it keeps the line on screen for the photograph
wait = lambda n: W(2, 0xffff, n) + W(1, 0xffc0, 0x24) + W(0, 0)
def items(s):
    """-> ('msg', name push, [text pushes]) and ('choice', function, [argument pushes])"""
    st = []; cur = None; out = []
    for i, lo, hi, a in ops(s):
        if hi == 0xffff: st.append((lo, a))
        elif hi == 0xffc0:
            args = st[-lo:] if lo else []; pre = st[-lo - 1] if len(st) > lo else None; st = []
            if a == 0x71: cur = ['msg', args, []]; out.append(cur)
            elif a == 0x72:
                if s.s(args[0][1])[:1] in (b'\x05', b'\x07') or b'exception occurred' in s.s(args[0][1]) or cur is None: cur = None
                else: cur[2].append(args)
            elif a in (0x84, 0x85): out.append(['choice', a, args, pre])
    return out
call = lambda f, args: b''.join(W(k, 0xffff, v) for k, v in args) + W(len(args), 0xffc0, f)
def text(b):
    r = ''; i = 0
    while i < len(b):
        if b[i] < 0x0b: i += 2; r += ' ' * (b[i - 2] in (6, 7))
        elif b[i] >= 0x81: r += '\uffff'; i += 2
        else: r += chr(b[i]); i += 1
    return r
def flat(t):
    """compare letters and digits only: the buffer and the script name some punctuation differently"""
    return ''.join(c for c in t if c.isalnum())
def strip(d):
    x = cv2.imread(str(d.shot(f't_sweep{PORT}'))); return cv2.resize(x, (640, 448), interpolation=cv2.INTER_AREA)
def scene_sweep(d, iso, n):
    s = Ssc(iso.read(f'SSC/{SCRIPTS[n]}.SSC')); it = items(s); end = next(a for _, lo, hi, a in ops(s) if hi == 0xffff and lo == 4 and s.s(a) == b'\x05'); shots = []; bad = 0
    base = d.u32(P_SCENE); live = d.u32(base + SCENE_CODE + 4 * n); assert s.code[1] == 0x610; head = struct.pack('<%dI' % (0x62c // 4), *s.code[:0x62c // 4])   # shared functions and the start of the scene (word 1 points to it)
    for k in range(0, len(it), 12):                 # 12 at a time: the text buffer is only emptied by a new scene or a choice
        load_state(d, 'en_ready'); d.adv(20); base = d.u32(P_SCENE); part = it[k:k + 12]; c = head
        for x in part:
            if x[0] == 'msg': c += (call(0x71, x[1]) + W(0, 0) + b''.join(call(0x72, a) + W(0, 0) for a in x[2]) + call(0x72, [(4, HOLD)]) + W(0, 0) + call(0x72, [(4, end)]) + W(0, 0) + wait(4))
            else: c += W(*(x[3][0], 0xffff, x[3][1])) + call(x[1], x[2]) + W(0, 0x80) + W(0, 0) + wait(4)
        loop = len(c); c += wait(60) + W(0, 0xff40, loop); blank = len(c); c += b' ' * 32 + bytes(8); assert len(c) <= s.d.__len__() and len(c) <= s.code_size, (n, len(c), s.code_size)
        d.write(live, c.replace(HOLD_B, struct.pack('<I', live + blank - d.u32(base + SCENE_STR + 4 * n) & 0xffffffff))); jump(d, n); d.press('circle', 2, 2); idle = 0; i = 0; pos = 0
        while i < len(part) and idle < 4000:
            d.adv(6); idle += 6; t = flat(''.join(lines(cells(d)[0]))); x = part[i]; strs = [full(s, a[1]) for a in (([x[1][0]] + [y[0] for y in x[2]]) if x[0] == 'msg' else [a for a in x[2] if a[0] == 4])]
            if x[0] == 'choice':
                if idle < 90: continue
                im = strip(d); shots.append(im); print(f'{SCRIPTS[n]} {k + i} choice', ' | '.join(text(b) for b in strs)); d.press('circle', 3, 60); i += 1; idle = 0; pos = 0; continue
            want = flat(''.join(text(b) for b in strs))
            f = t.find(want, min(pos, len(t)) if len(t) >= pos else 0)
            if len(t) < pos: pos = 0
            if f >= 0 and idle >= 12:
                pos = f + len(want)
                d.adv(24); shots.append(strip(d)); i += 1; idle = 0
        if i < len(part): bad += 1; print(f'{SCRIPTS[n]} {k + i} NOT SHOWN', [text(b) for b in strs], 'buffer', t[-200:])
        sys.stdout.flush()
    print(f'=== {SCRIPTS[n]}: {len(it)} texts, {len(shots)} photographed, {bad} batches stopped', flush=True); return shots
if __name__ == '__main__':
    iso = Iso(sys.argv[1]); d = Dbg(30); sys.stdout = open('work/source/sweep.txt', 'a', encoding='utf-8')
    for n in [int(x, 16) for x in sys.argv[2:]] or range(1, 14):
        sh = scene_sweep(d, iso, n); np.save(f'work/source/sweep_{n:X}.npy', np.array(sh, np.uint8))
