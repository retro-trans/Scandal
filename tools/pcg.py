"""PCG/CPG image reader. Types: 0 raw, 1 CPG (LZ), 2 IPU (needs ffmpeg)."""
import ctypes, os, struct, sys
import numpy as np
from PIL import Image
_dll = ctypes.CDLL(os.path.join(os.path.dirname(os.path.abspath(__file__)), 'native', 'cpg.dll'))
WRAP = {4: 31, 8: 63, 16: 63, 24: 511, 32: 511}
class Pcg:
    def __init__(self, d):
        self.d = d
        self.magic, self.size, self.data_off, self.w, self.h, self.bpp, self.type = struct.unpack_from('<4sIIIIHH', d)
        self.pal = d[32:self.data_off]
    def raw(self):
        n = self.w * self.h * self.bpp // 8
        if self.type == 0: return self.d[self.data_off:self.data_off + n]
        assert self.type == 1, 'IPU image'
        out = ctypes.create_string_buffer(n + 8); src = self.d[self.data_off:]
        self.used = _dll.cpg_dec(src, len(src), out, n, max(1, self.bpp // 8), WRAP[self.bpp])
        if self.used < 0: raise ValueError('CPG decode error')
        return out.raw[:n]
    def palette(self):
        p = np.frombuffer(self.pal, np.uint8).reshape(-1, 4).copy()
        if len(p) == 256:  # CSM1 swizzle
            idx = np.arange(256); a = (idx & 0xe7) | ((idx & 8) << 1) | ((idx & 16) >> 1); p = p[a]
        p[:, 3] = np.minimum(p[:, 3].astype(int) * 2, 255); return p
    def image(self):
        r = np.frombuffer(self.raw(), np.uint8)
        if self.bpp == 4:
            i = np.empty(len(r) * 2, np.uint8); i[0::2] = r & 15; i[1::2] = r >> 4
            return Image.fromarray(self.palette()[i.reshape(self.h, self.w)], 'RGBA')
        if self.bpp == 8: return Image.fromarray(self.palette()[r.reshape(self.h, self.w)], 'RGBA')
        return Image.fromarray(r.reshape(self.h, self.w, self.bpp // 8)[:, :, :3], 'RGB')
if __name__ == '__main__':
    src, out = sys.argv[1:3]
    for dp, _, fs in os.walk(src):
        for f in fs:
            if f.endswith(('.PCG', '.CPG')):
                p = Pcg(open(os.path.join(dp, f), 'rb').read())
                n = os.path.relpath(os.path.join(dp, f), src).replace(os.sep, '_')
                if p.type == 2: continue
                try: p.image().save(os.path.join(out, n + '.png'))
                except Exception as e: print('FAIL', n, e, p.w, p.h, p.bpp, p.type)
