"""Build the English image.
  build.py 0.1.0            patch work/output/Scandal-en-<ver>.iso (copied from the original when missing)
  build.py 0.1.0 --check    lay out all text and report problems without writing
Every run rewrites all patched areas from the original, so it is repeatable."""
import glob, json, os, re, shutil, struct, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from isofs import Iso
from font import encode, width, palettes, SPACE, PAD
import vwf
SRC = 'work/source/iso_src/Scandal (Japan).iso'; TR = 'work/translation/en'; TXT = 'work/source/text'
DEV = '\u4f8b\u5916\u51e6\u7406'
LINE_W, INDENT, ROWS = 552 - PAD, SPACE, 3
CTRL = re.compile(r'\{(\d\d):(\d\d)\}')
def load(p, default=None):
    return json.load(open(p, encoding='utf-8')) if os.path.exists(p) else default
def tr_file(n, strip=1):
    r = {}
    p = f'{TR}/{n}.txt'
    if not os.path.exists(p): return {k: [x.strip() if strip else x for x in v] for k, v in load(f'{TR}/{n}.en.json', {}).items()}
    if os.path.exists(p):
        for k, l in enumerate(open(p, encoding='utf-8'), 1):
            l = l.rstrip('\n')
            if not l.strip() or l.startswith('#'): continue
            i, *s = l.split('|'); assert i not in r, f'{p}:{k} duplicate {i}'; r[i] = [x.strip() if strip else x for x in s]
    return r
def wrap(segs):
    """fewest rows at full width, then the narrowest width that still gives that many rows (no orphan words)"""
    best, rows = greedy(segs, LINE_W); lo, hi = 60, LINE_W
    if rows == 1: return best, rows
    while lo < hi:
        m = (lo + hi) // 2
        if greedy(segs, m)[1] <= rows: hi = m
        else: lo = m + 1
    return greedy(segs, hi)
def greedy(segs, maxw):
    """greedy pixel wrap over timed segments -> (byte segments, rows). A break becomes the game's newline code 06 00."""
    out = []; x = 0; rows = 1; first = True
    for si, s in enumerate(segs):
        b = b''
        for wi, w in enumerate(s.split(' ')):
            if not w: continue
            e = encode(w); ww = width(e); sp = 0 if first else SPACE
            if not first and x + sp + ww > maxw: b += b'\x06\0'; x = INDENT; rows += 1; sp = 0
            elif sp: b += b' '
            b += e; x += sp + ww; first = False
        out.append(b or b' ')
    return out, rows
def build_ssc(name, orig, units, tr, memo, names, titles, rep):
    d = bytearray(orig); code_off, _, csize, soff, _ = struct.unpack_from('<5I', d); strs = bytearray(d[soff:]); pool = {}
    def setstr(site, b):
        """append string, repoint the push operand at code offset 'site'"""
        if b not in pool:
            while len(strs) % 4: strs.append(0)
            pool[b] = len(strs); strs.extend(b + b'\0\0')
        struct.pack_into('<I', d, code_off + int(site, 16), pool[b])
    for u in units:
        k = u['kind']; uid = u['id']
        if k == 'msg':
            nm = names.get(u['name'])
            if nm is None: rep['names'].add(u['name']); continue
            setstr(uid, b'\x07\0' + encode(nm) + b'\x06\0')
            t = tr.get(uid) or memo.get(key(u))
            for s in u['segs']:
                if s['jp'].startswith(DEV): setstr(s['site'], dev(s['jp']))
            segs = real(u['segs'])
            if not t: rep['missing'].append((name, uid)); continue
            if len(t) != len(segs): rep['segs'].append((name, uid, len(segs), len(t))); continue
            t = quote(t, segs)
            bs, rows = wrap(t)
            if rows > ROWS - 1: rep['rows'].append((name, uid, rows, ' '.join(t)))
            for s, b in zip(segs, bs): setstr(s['site'], b)
        elif k == 'choice':
            t = tr.get(uid) or memo.get(('?', *[o['jp'] for o in u['opts']]))
            if not t or len(t) != len(u['opts']): rep['missing'].append((name, uid, 'choice')); continue
            for o, x in zip(u['opts'], t):
                b = encode(x); w = width(b)
                if w > 510: rep['wide'].append((name, uid, w, x))
                if o['jp']: setstr(o['site'], b)
        elif k == 'title':
            if u['text'] in titles: setstr(uid, encode(titles[u['text']]))
            else: rep['titles'].add(u['text'])
        elif k == 'line':
            t = u['text']
            if t.startswith(DEV): setstr(uid, dev(t))
            elif t != '{07:00}': rep['missing'].append((name, uid, 'line', t))
    while len(strs) % 16: strs.append(0)
    struct.pack_into('<I', d, 16, len(strs)); return bytes(d[:soff] + strs)
def real(segs): return [s for s in segs if not s['jp'].startswith(DEV)]
def key(u): return (u['name'], *[s['jp'] for s in real(u['segs'])])
def dev(t):
    m = re.search(r'\u306f\s*([\x21-\x7e]*)\s*\u3067\u3059', CTRL.sub('', t))
    return b'An exception occurred.\x06\0Location: ' + encode(m[1] if m else '?') + b'\x05\0'
def quote(t, segs):
    """quote marks follow the original: spoken lines get curly quotes, thoughts get parentheses"""
    t = list(t); a = segs[0]['jp'].lstrip(); z = segs[-1]['jp'].rstrip('\u3000 ')
    o = {'\u300c': '\u201c', '\u300e': '('}.get(a[:1], ''); c = {'\u300d': '\u201d', '\u300f': ')'}.get(z[-1:], '')
    t = [x.replace('"', "'") for x in t] if o == '\u201c' else t; t[0] = o + t[0]; t[-1] += c; return t
def make_memo(files, trs):
    memo = {}
    for n, us in files.items():
        for u in us:
            t = trs[n].get(u['id'])
            if t and u['kind'] == 'msg': memo.setdefault(key(u), t)
            if t and u['kind'] == 'choice': memo.setdefault(('?', *[o['jp'] for o in u['opts']]), t)
    return memo
def short(b, n):
    i = 0
    while i < len(b) - 1:
        k = 2 if b[i] >= 0x81 else 1
        if i + k > n - 1: break
        i += k
    return b[:i].ljust(n, b'\0')
KEEP = {'415f20': '\uff33\uff23\uff21\uff2e\uff24\uff21\uff2c\uff33\uff59\uff53\uff54\uff45\uff4d', '415f80': '\uff33\uff23\uff21\uff2e\uff24\uff21\uff2c\u3000\uff24\uff41\uff54\uff41\uff10\uff10'}  # save titles must stay full-width Shift-JIS
def ui_bytes(t):
    """menu string: ASCII -> VWF letters, full-width stays full-width; {padN} fills with spaces to N px; ';' separates two credit columns"""
    out = b''
    for p in re.split(r'(\{pad\d+\}|[\u3000-\u9fff\uff00-\uffef]+)', t):
        if m := re.match(r'\{pad(\d+)\}', p):
            w = sum(24 for c in out if c >= 0x81 and c < 0xa0) + width(bytes(c for c in out if c < 0x80)); out += b' ' * max(1, round((int(m[1]) - w) / width(b' ')))
        elif p and p[0] >= '\u3000': out += p.encode('cp932')
        else: out += encode(p.replace(';', ' ' * 8))
    return out
def build_elf(rep):
    elf = bytearray(open('work/source/elf/SCPS_150.01', 'rb').read()); E = load(f'{TXT}/ELF.json')
    tr = {k: '|'.join(v) for k, v in {**tr_file('elf', 0), **tr_file('credits', 0)}.items()}
    # These ending screens crop a fixed rectangle, independent of the regular line wrapper.
    for limit, rows in (
        (vwf.DISCLAIMER_W, ('415850', '415878', '4158a0')),
        (vwf.THANKS_W, ('415758', '415778', '4157a0', '4157c8', '4157e0', '415808', '415828')),
    ):
        for va in rows:
            needed = width(ui_bytes(tr[va])) + PAD
            if needed > limit:
                raise ValueError(f'Ending text {va} needs {needed} px including padding, only {limit} px visible')
    L = vwf.blob()[1]; base = L['EXTRA']; extra = bytearray(); o = lambda a: a - 0x200000 + 0x1000; n = 0
    for x in E:
        t = tr.get(x['va'])
        if t is None: rep['elf'].append(x['va']); continue
        if t == '=': t = KEEP.get(x['va'])
        if t is None: continue
        b = ui_bytes(t) + b'\0'
        a = int(x['va'], 16); n += 1
        if len(b) <= x['slot']: elf[o(a):o(a) + x['slot']] = b.ljust(x['slot'], b'\0'); continue
        if not x['ptr'] and not x['code']: rep['elf'].append((x['va'], 'no reference and too long')); continue
        while len(extra) % 8: extra.append(0)
        na = base + len(extra); extra += b
        elf[o(a):o(a) + x['slot']] = short(b, x['slot'])        # fallback for a reference the scan did not know
        for p in x['ptr']: struct.pack_into('<I', elf, o(int(p, 16)), na)
        for h, l in x['code']:
            h, l = int(h, 16), int(l, 16); w = struct.unpack_from('<I', elf, o(l))[0]; hw = struct.unpack_from('<I', elf, o(h))[0]
            struct.pack_into('<I', elf, o(h), hw & 0xffff0000 | (na + 0x8000) >> 16 & 0xffff); struct.pack_into('<I', elf, o(l), w & 0xffff0000 | na & 0xffff)
    # patches given as code words (screen layout constants etc.)
    from eeasm import asm
    for a, src in load(f'{TR}/../elf_patches.json', {}).items():
        a = int(a, 16); c = asm(src, a, vwf.blob()[1])[0]; elf[o(a):o(a) + len(c)] = c
    # shared lui registers: a high half may serve several strings, so verify every relocated reference
    vwf.patch_elf(elf, bytes(extra)); orig = open('work/source/elf/SCPS_150.01', 'rb').read(); ok = set(range(0x40e4f4, 0x40e4f8))
    for x in E:
        ok.update(range(int(x['va'], 16), int(x['va'], 16) + x['slot']))
        for p in x['ptr']: ok.update(range(int(p, 16), int(p, 16) + 4))
    stray = [hex(v) for v in range(0x290000, 0x1ff000 + len(orig)) if elf[v - 0x1ff000] != orig[v - 0x1ff000] and v not in ok]
    assert not stray, f'data changed outside known strings: {stray[:8]}'
    print('elf strings', n, 'relocated bytes', len(extra)); return bytes(elf)
def patch_iso(out, files):
    """files: {name: bytes}. Same-or-smaller files go in place, larger ones are appended; directory records follow."""
    src = Iso(SRC); recs = {}
    def walk(lba, size, pre):
        src.f.seek(lba * 2048); d = src.f.read(size); p = 0
        while p < size:
            if not d[p]: p = (p // 2048 + 1) * 2048; continue
            l, s = struct.unpack_from('<I4xI', d, p + 2); nm = d[p + 33:p + 33 + d[p + 32]]
            if nm not in (b'\0', b'\1'):
                f = pre + nm.decode().split(';')[0]
                if d[p + 25] & 2: walk(l, s, f + '/')
                else: recs[f] = (lba * 2048 + p, l, s)
            p += d[p]
    src.f.seek(16 * 2048); pvd = src.f.read(2048); walk(*struct.unpack_from('<I4xI', pvd, 158), '')
    end0 = os.path.getsize(SRC); assert end0 == src.blocks * 2048
    prev = load(out + '.json', {'inplace': []}); both = lambda v: struct.pack('<I', v) + struct.pack('>I', v)
    vf = bytearray(src.read('VFILE.INF')); moved = 0
    def vfile(name, lba, size):
        """VFILE.INF is the index the I/O processor module really uses: name[14], u16, dir[8], u32 lba, u32 sectors"""
        dr, _, nm = name.rpartition('/'); old = struct.pack('<2I', recs[name][1], (recs[name][2] + 2047) // 2048)
        i = vf.find(old)
        while i >= 0 and vf[i - 24:i - 10].split(b'\0')[0].decode('latin1') != nm: i = vf.find(old, i + 1)
        if i < 0: assert name in ('SCPS_150.01', 'VFILE.INF'), 'not in VFILE.INF: ' + name; return 0
        struct.pack_into('<2I', vf, i, lba, (size + 2047) // 2048); return 1
    with open(out, 'r+b') as f:
        f.truncate(end0)
        for n in prev['inplace']:                               # undo in-place writes of the previous build
            f.seek(recs[n][1] * 2048); f.write(src.read(n))
        pos = end0; inplace = []
        for n, (r, l, s) in recs.items():
            if n not in files: nl, ns = l, s
            else:
                b = files[n]; ns = len(b)
                if ns <= s: nl = l; inplace.append(n); f.seek(l * 2048); f.write(b.ljust(s, b'\0'))
                else: nl = pos // 2048; f.seek(pos); slot = (ns + 8192 + 65535) // 65536 * 65536; f.write(b.ljust(slot, b'\0')); pos += slot   # roomy slots keep positions stable between builds
            if n in files: moved += vfile(n, nl, ns)
            f.seek(r + 2); f.write(both(nl)); f.write(both(ns))
        f.seek(recs['VFILE.INF'][1] * 2048); f.write(vf); print('VFILE.INF entries updated', moved)
        while pos % 32768: pos += 2048
        f.truncate(pos); f.seek(16 * 2048 + 80); f.write(both(pos // 2048))
    json.dump(dict(inplace=inplace), open(out + '.json', 'w')); return pos
def text(rep):
    files = {os.path.basename(p)[:-5]: load(p) for p in sorted(glob.glob(f'{TXT}/S*.json') + glob.glob(f'{TXT}/ENDING.json'))}
    trs = {n: tr_file(n) for n in files}; memo = make_memo(files, trs)
    g = load('work/glossary/names.json', {}); names = {x['jp']: x['en'] for x in g.get('speakers', [])}; titles = load(f'{TR}/titles.json', {})
    out = {}
    for n, us in files.items():
        bad = set(trs[n]) - {u['id'] for u in us}
        if bad: rep['ids'].append((n, sorted(bad)))
        out[f'SSC/{n}.SSC'] = build_ssc(n, open(f'work/source/files/SSC/{n}.SSC', 'rb').read(), us, trs[n], memo, names, titles, rep)
    return out
def main():
    ver = sys.argv[1]; rep = dict(missing=[], segs=[], rows=[], wide=[], ids=[], elf=[], names=set(), titles=set())
    files = text(rep); files['SCPS_150.01'] = build_elf(rep)
    for p in glob.glob('work/translation/en/files/**/*', recursive=True):
        if os.path.isfile(p): files[os.path.relpath(p, 'work/translation/en/files').replace(os.sep, '/')] = open(p, 'rb').read()
    files['SYSTEM/FONT/FONTPAL.DAT'] = palettes()
    for k, v in rep.items():
        if v: print(f'{k}: {len(v)}', list(v)[:12 if '-v' not in sys.argv else None])
    if '--check' in sys.argv: return
    out = f'work/output/Scandal-en-{ver}.iso'
    os.makedirs('work/output', exist_ok=True)
    if not os.path.exists(out): print('copying original'); shutil.copyfile(SRC, out)
    print('size', patch_iso(out, files), 'files', len(files), [f'{k}:{len(v)}' for k, v in files.items()][:4])
if __name__ == '__main__': main()
