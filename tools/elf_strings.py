"""Find Japanese strings in the ELF and every reference to them -> work/source/text/ELF.json"""
import json, re, struct, sys, os, collections
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from sjis_scan import scan
d = open('work/source/elf/SCPS_150.01', 'rb').read(); FS = struct.unpack_from('<I', d, 0x34 + 16)[0]
va = lambda o: o - 0x1000 + 0x200000
GP = 0x420ff0
LO, HI = 0x212000, 0x217c00   # string area (file offsets)
def main():
    words = struct.unpack_from('<%dI' % (FS // 4), d, 0x1000)
    ptr = collections.defaultdict(list)
    for i, w in enumerate(words):
        if 0x410000 <= w < 0x41a000: ptr[w].append(0x200000 + i * 4)
    code = collections.defaultdict(list); hi = {}
    for i, w in enumerate(words[:(0x410000 - 0x200000) // 4]):
        a = 0x200000 + i * 4; op = w >> 26; rs, rt = w >> 21 & 31, w >> 16 & 31; im = w & 0xffff
        if op == 0xf: hi[rt] = (im << 16, a)
        elif op == 9 and rs in hi and a - hi[rs][1] < 0x140:
            code[(hi[rs][0] + (im - 65536 if im & 0x8000 else im)) & 0xffffffff].append((hi[rs][1], a))
    gpref = collections.defaultdict(list)       # small-data strings: addiu rt, gp, offset
    for i, w in enumerate(words[:(0x410000 - 0x200000) // 4]):
        if w >> 26 == 9 and w >> 21 & 31 == 28: gpref[GP + ((w & 0xffff) ^ 0x8000) - 0x8000].append(0x200000 + i * 4)
    out = []
    for lo, hi_, least in ((LO, HI, 2), (0x219500 + 0x1000, 0x219730 + 0x1000, 1)): walk(out, ptr, code, gpref, lo, hi_, least)
    json.dump(out, open('work/source/text/ELF.json', 'w', encoding='utf-8'), ensure_ascii=False, indent=0)
    nr = [x for x in out if not x['ptr'] and not x['code'] and not x['gp']]
    print(len(out), 'strings; without refs:', len(nr)); print([(x['va'], x['jp']) for x in nr][:60])
def walk(out, ptr, code, gpref, p, HI, least):
    while p < HI:                       # walk NUL-terminated strings, 8-byte aligned slots
        if d[p] == 0: p += 1; continue
        e = d.index(b'\0', p); raw = d[p:e]
        slot = ((e - p) // 8 + 1) * 8       # only the string's own padding: zeros after it can be live variables
        try: t = raw.decode('cp932')
        except UnicodeDecodeError: p = e; continue
        if len(re.findall('[\u3041-\u30fc\u4e00-\u9fff\uff10-\uff5a]', t)) >= least and all(c >= ' ' for c in t):
            v = va(p); out.append(dict(va=f'{v:x}', jp=t, slot=slot, ptr=[f'{x:x}' for x in ptr.get(v, [])], code=[[f'{x:x}', f'{y:x}'] for x, y in code.get(v, [])], gp=[f'{x:x}' for x in gpref.get(v, [])]))
        p = e
main()
