"""Play any movie in the running game, from first to last picture: movie.py FILE PICTURES [SHOT_AT ...]
Redirects the first movie of scene 00A in memory (S00A/MOV/29C01) and waits for its end. Prints how many video fields it took (2 per picture)."""
import sys
from kit import *
from emu import load_state
def movie(d, name, count, at=(), state='en_ready', tag='m'):
    load_state(d, state); m = d.u32(P_SCENE); code = d.u32(m + SCENE_CODE + 40) + 0; strs = d.u32(m + SCENE_STR + 40)
    want = struct.pack('<4I', 0xffff0004, 0x2c, 0xffff0002, 0xa0); c = d.read(code, 0x1000); o = c.index(want)
    d.write(strs + 0x50, name.replace('/', '\\').encode() + b'\0'); d.w32(code + o + 4, 0x50); d.w32(code + o + 12, count)
    for i, w in enumerate((0xffc00000, 0x22, 0, 0, 0)): d.w32(code + o + 28 + 4 * i, w)      # wait for the end of the movie
    jump(d, 10); d.press('circle', 2, 2); n = 0; w0 = None; at = sorted(at); shots = []
    while n < count * 2 + 1500:
        d.adv(2); n += 2; w = cells(d)[1]
        if at and n >= at[0]: k = at.pop(0); d.shot(f'{tag}_{k}'); shots.append(k)
        if n == 80: w0 = w                 # the choice that was open has left the log by now
        if n > 80 and w != w0: break
    return n, shots
if __name__ == '__main__': print(movie(Dbg(30), sys.argv[1], int(sys.argv[2]), [int(x) for x in sys.argv[3:]]))
