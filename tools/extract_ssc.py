"""Extract all player-visible text of the SSC scripts to work/source/text/<script>.json (Japanese, never committed).

Unit kinds: msg (speaker + timed segments), line (text outside a message), choice, title.
'site' = byte offset, inside the code block, of the push-string operand; the inserter repoints exactly these."""
import glob, json, os, re, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from ssc import Ssc, ops
JP = re.compile('[\u3040-\u30ff\u4e00-\u9fff\uff01-\uff9f]')
def full(s, o):
    """Raw bytes of a string: control codes 02-0a take one argument byte (often 00)."""
    d = s.strs; p = o
    while p < len(d) and d[p]:
        c = d[p]
        p += 2 if c < 0x0b or 0x81 <= c <= 0x9f or 0xe0 <= c <= 0xfc else 1
    return d[o:p]
def show(b):
    """bytes -> text with {06:00}-style control tags"""
    out = ''; i = 0
    while i < len(b):
        c = b[i]
        if c < 0x0b: out += '{%02x:%02x}' % (c, b[i + 1] if i + 1 < len(b) else 0); i += 2
        elif 0x81 <= c <= 0x9f or 0xe0 <= c <= 0xfc: out += b[i:i + 2].decode('cp932'); i += 2
        else: out += b[i:i + 1].decode('cp932'); i += 1
    return out
CHOICE = {0x84: (1, 2, 3, 4), 0x85: (3, 4, 5, 6)}
def extract(path):
    s = Ssc(open(path, 'rb').read()); units = []; st = []; label = ''; cur = None
    def new(kind, site, **k):
        u = dict(id=f'{site:05x}', kind=kind, label=label, **k); units.append(u); return u
    for i, lo, hi, a in ops(s):
        if hi == 0xffff: st.append((lo, a, i * 4 + 4))
        elif hi == 0xffc0:
            args = st[-lo:] if lo else []; st = []
            sv = [(k, show(full(s, v)), site) for k, (l, v, site) in enumerate(args) if l == 4]
            if a == 0x61: label = sv[0][1].rstrip(':')
            elif a == 0x71:
                t = sv[0][1]; m = re.fullmatch(r'\{07:00\}(.*)\{06:00\}', t); assert m, t
                cur = new('msg', sv[0][2], name=m.group(1), segs=[])
            elif a == 0x72:
                t = sv[0][1]
                if t.startswith('{05'): cur = None; continue
                if t.startswith('{07') or cur is None: cur = None; new('line', sv[0][2], text=t); continue
                cur['segs'].append(dict(site=f'{sv[0][2]:05x}', jp=t))
            elif a in CHOICE:
                o = [dict(site=f'{x[2]:05x}', jp=x[1]) for x in sv]
                if o: new('choice', sv[0][2], opts=o)
            elif a == 6: new('title', sv[0][2], text=sv[0][1])
            else:
                for k, t, site in sv:
                    if JP.search(t): print('UNHANDLED', path, hex(a), t)
    return units
if __name__ == '__main__':
    os.makedirs('work/source/text', exist_ok=True); tot = {}
    for p in sorted(glob.glob('work/source/files/SSC/*.SSC')):
        u = extract(p); n = os.path.basename(p)[:-4]
        json.dump(u, open(f'work/source/text/{n}.json', 'w', encoding='utf-8'), ensure_ascii=False, indent=1)
        c = {}
        for x in u: c[x['kind']] = c.get(x['kind'], 0) + 1; tot[x['kind']] = tot.get(x['kind'], 0) + 1
        print(n, c)
    print(tot)
