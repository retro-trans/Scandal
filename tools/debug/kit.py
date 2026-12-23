"""Inspection tools on top of emu.py (the emulator must be running unless noted).
  kit.py jump SCENE [ENTRY]     scene preview: start a script, e.g. jump 007 0 (0 = DEMO, 00E = ENDING)
  kit.py log [N]                last N lines of the subtitle/backlog buffer
  kit.py hot                    hot reload: rebuild code, font, menus and scripts and write them into the running game
  kit.py trace ADDR [HITS]      log registers and caller each time ADDR runs
  kit.py halt ADDR              run until ADDR, then stay paused; 'kit.py go' continues
  kit.py play FRAMES [SEED]     autoplay with random choices; logs lines, checks for Japanese and hangs
  kit.py state FILE [ADDR LEN]  read a save state without the emulator
  kit.py cover ISO              check a built image: scripts and executable, Japanese left (no emulator)
"""
import json, os, random, re, struct, sys, time, zipfile
from pathlib import Path
ROOT = Path(__file__).resolve().parents[2]; os.chdir(ROOT); sys.path[:0] = [str(ROOT / 'tools'), str(ROOT / 'tools/debug')]
from addr import *
from emu import Dbg, STATES
class Mem:
    """save state memory with the same read interface as Dbg"""
    def __init__(self, f):
        f = Path(f); f = f if f.exists() else STATES / f'{f}.p2s'; self.m = zipfile.ZipFile(f).read('eeMemory.bin')
    def read(self, a, n): a &= 0x1ffffff; return self.m[a:a + n]
    def u32(self, a): return struct.unpack('<I', self.read(a, 4))[0]
def is_jp(c): return c >= 0x829f and c < 0xeaa5
def cells(m, start=0):
    o = m.u32(P_TEXT) + LOG; p, cap, w = struct.unpack('<3I', m.read(o, 12))
    if not 0 < p < 0x2000000 or w > 0x4000: return [], 0
    d = m.read(p + start * CELL, max(0, w - start) * CELL); return [x[0] for x in struct.iter_unpack('<HHbb', d)], w
def lines(c):
    r = ['']
    for x in c:
        if x == 0: r.append('')
        elif x < 0x80: r[-1] += {'{': '\u201c', '}': '\u201d'}.get(chr(x), chr(x))
        else: r[-1] += x.to_bytes(2, 'big').decode('cp932', 'replace')
    return [l for l in r if l.strip()]
def scene(m): return m.u32(m.u32(P_SCENE) + SCENE_CUR) & 0xff
def jump(d, s, e=0): d.w32(d.u32(P_SCENE) + SCENE_REQ, s << 8 | e if s else 0xff00); d.adv(30)
def hot(d):
    import build, vwf
    lo = struct.unpack('<h', d.read(0x200074, 2))[0]; hi = struct.unpack('<H', d.read(0x20006c, 2))[0]
    if (hi << 16) + lo != vwf.BASE + vwf.RESERVE: raise SystemExit('this game was booted from an older build with another heap start: boot the new image first')
    rep = dict(missing=[], segs=[], rows=[], wide=[], ids=[], elf=[], names=set(), titles=set())
    files = build.text(rep); elf = build.build_elf(rep); n = 0
    # code and constants only: writable game data after 0x40e000 is live, so menu strings are written one by one below it
    orig = open('work/source/elf/SCPS_150.01', 'rb').read(); a = 0x1000
    for i in range(0x1000, len(orig) & ~3, 4):
        va = i + 0x1ff000
        if elf[i:i + 4] != orig[i:i + 4] and va not in (0x40e4f4, 0x20006c, 0x200074): d.write(va, elf[i:i + 4]); n += 1
    off, base, _, size = struct.unpack_from('<4I', elf, 0x34 + 32 + 4); d.write(base, elf[off:off + size])
    m = d.u32(P_SCENE)
    for k, b in files.items():
        i = SCRIPTS.index(k[4:-4]); co, _, cs, so, ss = struct.unpack_from('<5I', b)
        live = d.u32(m + SCENE_STR + 4 * i); room = d.u32(live - 4) & ~7        # malloc chunk size
        if ss > room: print('no room for', k, ss, room); continue
        d.write(live, b[so:so + ss]); d.write(d.u32(m + SCENE_CODE + 4 * i), b[co:co + cs])
    print('words patched', n, 'blob', size)
REGS = ['a0', 'a1', 'a2', 'a3', 's0', 's1', 's2', 'v0', 'sp', 'ra']
def trace(d, a, hits=5, keep=False):
    d.call('set_breakpoint', address=a); d.call('emulation', action='resume')
    try:
        for _ in range(hits):
            if not d.wait_break(15): print('not reached'); return
            r = d.regs(); print(hex(a), ' '.join(f'{k}={r[k]:x}' for k in REGS if k in r))
            if keep: return
            d.call('step'); d.call('emulation', action='resume')
    finally:
        if not keep: d.call('clear_breakpoints'); d.call('emulation', action='pause')
def play(d, frames, seed=1, shots=0):
    rnd = random.Random(seed); n = 0; w0 = 0; quiet = 0; seen = []; jp = 0; sc = None; k = 0; last = b''
    while n < frames:
        d.adv(30); n += 30; c, w = cells(d); s = scene(d)
        if s != sc: sc = s; print(f'[{n}] scene {SCRIPTS[s] if s < 15 else s}', flush=True)
        if w < w0: w0 = 0
        if w > w0:
            quiet = 0
        else:
            quiet += 1
            t = lines(c[len(seen) and 0:])
            new = [l for l in t if l not in seen[-600:]]
            if new:
                for l in new: print('   ', l, flush=True)
                seen += new; jp += sum(is_jp(ord(ch)) if 0 else ord(ch) > 0x3000 for l in new for ch in l)
                if shots and k < shots: d.shot(f't{k}'); k += 1
            if quiet % 2:
                if rnd.random() < .5: d.press('down', 2, 2); n += 4
                d.press('circle', 2, 2); n += 4
        w0 = w
        if quiet >= 130: print(f'[{n}] no new text for {quiet * 30} frames, stopped: see the screenshot (menu, end of a branch, or a hang)'); break
    print('lines', len(seen), 'japanese characters', jp)
def state(f, a=None, n='64'):
    m = Mem(f); print('scene', scene(m)); print('\n'.join(lines(cells(m)[0])[-12:]))
    if a: print(m.read(int(a, 16), int(n, 0)).hex(' ', 4))
def cover(iso):
    from isofs import Iso
    from ssc import Ssc, ops
    i = Iso(iso); left = 0; ok = re.compile(rb'(?:[\x82-\x9f\xe0-\xea][\x40-\xfc]){3,}')
    for k in SCRIPTS:
        s = Ssc(i.read(f'SSC/{k}.SSC')); n = 0
        for _, lo, hi, a in ops(s):
            if hi == 0xffff and lo == 4 and a < len(s.strs):
                n += 1; t = s.s(a)
                if any(ord(c) > 0x3000 for c in t.decode('cp932', 'replace')): left += 1; print(k, hex(a), len(t), 'bytes of Japanese still used')
        print(k, 'strings used', n)
    e = i.read('SCPS_150.01'); keep = {int(x['va'], 16) for x in json.load(open('work/source/text/ELF.json', encoding='utf-8'))}
    for va in sorted(keep):
        o = va - 0x1ff000; t = e[o:e.index(b'\0', o)]; r = t.decode('cp932', 'replace')
        if any('\u3040' <= c <= '\u9fff' for c in r): print('ELF', hex(va), len(t), 'bytes: original slot still holds Japanese (unused if relocated)')
    print('script strings with Japanese:', left)
if __name__ == '__main__':
    c, *a = sys.argv[1:] or ['help']
    if c == 'state': state(*a)
    elif c == 'cover': cover(a[0])
    elif c == 'help': print(__doc__)
    else:
        d = Dbg(20)
        if c == 'jump': jump(d, int(a[0], 16), int((a + ['0'])[1], 0))
        elif c == 'log': print('\n'.join(lines(cells(d)[0])[-int((a + ['12'])[0]):]))
        elif c == 'hot': hot(d)
        elif c == 'trace': trace(d, int(a[0], 16), int((a + ['5'])[1]))
        elif c == 'halt': trace(d, int(a[0], 16), 1, True)
        elif c == 'go': d.reset()
        elif c == 'play': play(d, int(a[0]), int((a + ['1'])[1]), int((a + ['1', '0'])[2]) if len(a) > 2 else 0)
        else: print(__doc__)
