"""Minimal ISO9660 reader (reads in place, no extraction needed)."""
import struct, sys
SEC = 2048
class Iso:
    def __init__(self, path):
        self.f = open(path, 'rb')
        self.f.seek(16 * SEC); pvd = self.f.read(SEC)
        assert pvd[1:6] == b'CD001', 'not ISO9660'
        self.volume = pvd[40:72].decode('ascii', 'replace').strip()
        self.blocks = struct.unpack_from('<I', pvd, 80)[0]
        self.files = {}
        self._walk(*struct.unpack_from('<I4xI', pvd, 156 + 2), '')
    def _walk(self, lba, size, prefix):
        self.f.seek(lba * SEC); d = self.f.read(size); p = 0
        while p < size:
            n = d[p]
            if n == 0:
                p = (p // SEC + 1) * SEC; continue
            l, s = struct.unpack_from('<I4xI', d, p + 2)
            name = d[p + 33:p + 33 + d[p + 32]]
            if name not in (b'\0', b'\1'):
                nm = prefix + name.decode('ascii', 'replace').split(';')[0]
                if d[p + 25] & 2: self._walk(l, s, nm + '/')
                else: self.files[nm] = (l, s)
            p += n
    def read(self, name, off=0, size=None):
        l, s = self.files[name]
        self.f.seek(l * SEC + off)
        return self.f.read(s - off if size is None else min(size, s - off))
if __name__ == '__main__':
    i = Iso(sys.argv[1]); print('volume', i.volume, 'blocks', i.blocks)
    for n, (l, s) in sorted(i.files.items(), key=lambda x: x[1]): print(f'{l:8d} {s:12d} {n}')
