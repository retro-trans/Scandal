"""SSC script container + disassembler.
Header: u32 code_off, u32 code_off, u32 code_size, u32 str_off, u32 entry.
Code: 32-bit words, low u16 = argument kind/count, high u16 = opcode."""
import struct, sys, collections
class Ssc:
    def __init__(self, d):
        self.d = d
        self.code_off, self.x, self.code_size, self.str_off, self.entry = struct.unpack_from('<5I', d)
        self.code = struct.unpack_from('<%dI' % (self.code_size // 4), d, self.code_off)
        self.strs = d[self.str_off:]
    def s(self, o):
        e = self.strs.find(b'\0', o); return self.strs[o:e if e >= 0 else None]
HAS_ARG = {}
def ops(s):
    """yield (word index, kind, op, arg)"""
    i = 0; c = s.code
    while i < len(c):
        w = c[i]; hi = w >> 16; lo = w & 0xffff
        if hi in (0xffff, 0xffc0, 0xff60, 0xff50, 0xff40, 0xff80, 0xff70) and i + 1 < len(c):
            yield i, lo, hi, c[i + 1]; i += 2
        else: yield i, lo, hi, None; i += 1
if __name__ == '__main__':
    s = Ssc(open(sys.argv[1], 'rb').read())
    for i, lo, hi, a in ops(s):
        t = ''
        if hi == 0xffff and lo == 4: t = repr(s.s(a).decode('cp932', 'replace'))
        print(f'{i*4:05x} {lo:04x} {hi:04x} {"" if a is None else hex(a)} {t}')
