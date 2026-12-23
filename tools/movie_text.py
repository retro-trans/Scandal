"""Put English captions over Japanese lettering that is painted into the movies.
usage: movie_text.py [name ...]     reads work/translation/en/movies.json, writes work/translation/en/files/<movie>.PSS
Only the picture groups (GOPs) that carry a caption are re-encoded. Everything else stays byte-identical: file size, sound,
packet layout, picture count and types. Each new group is never larger than the one it replaces (zero stuffing fills the rest),
so the data rate the disc drive and the decoder see does not go up."""
import json, os, re, struct, subprocess, sys
from concurrent.futures import ThreadPoolExecutor
import numpy as np
from PIL import Image, ImageDraw, ImageFont
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from isofs import Iso
SRC = 'work/source/iso_src/Scandal (Japan).iso'; CFG = 'work/translation/en/movies.json'; OUT = 'work/translation/en/files'
W, H, FB = 640, 320, 640 * 480; FONT = 'C:/Windows/Fonts/segoeuib.ttf'
TICK = 3000                                 # 90 kHz clock, 30 pictures per second
def ts(b): return (b[0] >> 1 & 7) << 30 | b[1] << 22 | (b[2] >> 1) << 15 | b[3] << 7 | b[4] >> 1
def put_ts(mark, t): return bytes([mark << 4 | (t >> 30 & 7) << 1 | 1, t >> 22 & 255, (t >> 15 & 127) << 1 | 1, t >> 7 & 255, (t & 127) << 1 | 1])
def demux(d):
    """-> video stream, [(file offset, header length, payload length, stream offset)]"""
    p = 0; es = bytearray(); pes = []
    while p + 4 <= len(d):
        c = struct.unpack_from('>I', d, p)[0]
        if c == 0x1ba: p += 14 + (d[p + 13] & 7); continue
        if c == 0x1b9: break
        assert c >> 8 == 1, hex(p); n = struct.unpack_from('>H', d, p + 4)[0] + 6
        if c == 0x1e0: h = 9 + d[p + 8]; pes.append((p, h, n - h, len(es))); es += d[p + h:p + n]
        p += n
    return es, pes
def pictures(es):
    """-> [(unit offset incl. sequence/GOP headers, picture header offset, type 1=I 2=P 3=B, GOP, display index)], end of last picture"""
    out = []; i = 0; g = -1; u = None; base = 0; end = len(es)
    while True:
        i = es.find(b'\0\0\1', i)
        if i < 0: break
        c = es[i + 3]
        if c in (0xb3, 0xb8) and u is None: u = i
        if c == 0xb8: g += 1; base = len(out)
        if c == 0xb7: end = i
        if c == 0: out.append((i if u is None else u, i, es[i + 5] >> 3 & 7, g, base + (es[i + 4] << 2 | es[i + 5] >> 6))); u = None
        i += 3
    return out, end
def headers(d, pes, pic, first):
    """rewrite the time stamps so that every packet carries those of the first picture that starts in it"""
    k = 0
    for n, (a, h, l, o) in enumerate(pes):
        if n == 0: continue                 # first packet holds picture 0 and an extension; both never change
        while k < len(pic) and pic[k][1] < o: k += 1
        assert h == 19, h
        if k < len(pic) and pic[k][1] < o + l:
            pts = first[0] + (pic[k][4] - pic[0][4]) * TICK; dts = first[1] + k * TICK
            t, f = (put_ts(2, pts), 0x80) if pic[k][2] == 3 else (put_ts(3, pts) + put_ts(1, dts), 0xc0)
        else: t, f = b'', 0
        d[a + 7:a + 19] = bytes([f, 10]) + t.ljust(10, b'\xff')
def decode(p): return np.frombuffer(subprocess.run(['ffmpeg', '-v', 'error', '-f', 'mpegvideo', '-i', 'pipe:', '-fps_mode', 'passthrough', '-f', 'rawvideo', '-pix_fmt', 'yuv420p', '-'], input=bytes(p), capture_output=True, check=True).stdout, np.uint8).reshape(-1, 480, W)
def probe(es): return subprocess.run(['ffmpeg', '-v', 'warning', '-f', 'mpegvideo', '-i', 'pipe:', '-fps_mode', 'passthrough', '-f', 'null', '-'], input=bytes(es), capture_output=True).stderr
def complaints(e):
    """decoder warnings without addresses; a few original movies carry damaged pictures, the result must show exactly the same ones"""
    return re.sub(r'(0x)?[0-9a-f]{8,}', '', e.decode()).split('\r\n') if e.strip() else []
def text_layer(t, size, y):
    """-> outline and fill coverage 0..1, drawn at 4x and reduced"""
    f = ImageFont.truetype(FONT, size * 4); r = []
    for sw in (10, 0):
        im = Image.new('L', (W * 4, H * 4)); ImageDraw.Draw(im).text((W * 2, y * 4), t, 255, f, anchor='mm', stroke_width=sw); r.append(np.asarray(im.resize((W, H), Image.LANCZOS)) / 255.)
    x = np.flatnonzero(r[0].max(0) > .1); assert x[0] >= 24 and x[-1] < W - 24, 'caption too wide: ' + t
    return r
def draw(f, a, lay):
    """burn one caption into a planar 4:2:0 frame"""
    o, t = (x * a for x in lay); y = f[:H].astype(float); y = y * (1 - o) + 16 * o; f[:H] = np.rint(y * (1 - t) + 232 * t)
    c = o.reshape(H // 2, 2, W // 2, 2).mean((1, 3)); uv = f[H:].reshape(2, H // 2, W // 2).astype(float); f[H:] = np.rint(uv * (1 - c) + 128 * c).astype(np.uint8).reshape(H // 2, W)
def alpha(c, i):
    a = 1.
    if c.get('fade_in'): a = min(a, (i - c['from'] + 1) / c['fade_in'])
    if c.get('fade_out'): a = min(a, (c['to'] - i + 1) / c['fade_out'])
    return a
def encode(fr, first_key, gop, q):
    keys = [0] + list(range(first_key, len(fr), gop)) if first_key else [0] + list(range(gop, len(fr), gop))
    sel = '+'.join(f'eq(n,{k})' for k in keys)
    r = subprocess.run(['ffmpeg', '-v', 'error', '-f', 'rawvideo', '-pix_fmt', 'yuv420p', '-s', f'{W}x{H}', '-r', '30', '-i', 'pipe:', '-c:v', 'mpeg2video', '-threads', '1', '-bf', '2', '-b_strategy', '0', '-g', '600', '-sc_threshold', '1000000000',
        '-force_key_frames', 'expr:' + sel, '-qscale:v', str(q), '-qmin', '1', '-mbd', 'rd', '-trellis', '1', '-profile:v', 'main', '-level:v', 'main', '-f', 'mpeg2video', '-'], input=fr.tobytes(), capture_output=True)
    assert not r.returncode, r.stderr[-500:]; return r.stdout
def body(es, pic, end, k): return es[pic[k][1]:pic[k + 1][0] if k + 1 < len(pic) else end]
def caption(name, caps, data):
    d = bytearray(data); es, pes = demux(d); pic, end = pictures(es); a0, h0 = pes[0][:2]; first = ts(d[a0 + 9:]), ts(d[a0 + 14:])
    chk = bytearray(d); headers(chk, pes, pic, first); assert chk == d, 'time stamp rule does not hold: ' + name
    N = len(pic); start = [k for k in range(N) if k == 0 or pic[k][3] != pic[k - 1][3]] + [N]; gop = start[2] - start[1]; old = decode(es); assert len(old) == N, (len(old), N)
    want = np.zeros(len(start) - 1, bool)
    for c in caps:
        for g in range(len(start) - 1): want[g] |= start[g] <= c['to'] and c['from'] < start[g + 1]
        g = np.searchsorted(start, c['to'], 'right') - 1
        if g + 2 < len(start) and start[g + 1] - c['to'] < 4: want[g + 1] = True   # pictures that lean on the last captioned one
    new = bytearray(es); npic = list(pic); g = 0; rep = []
    while g < len(want):
        if not want[g]: g += 1; continue
        e = g
        while e < len(want) and want[e]: e += 1
        s, t = start[g], start[e]; lead = 1 if s else 0; fr = old[s - lead:t].copy()
        for c in caps:
            lay = text_layer(c['text'], c.get('size', 24), c.get('y', 26))
            for i in range(max(s, c['from']) if 'clean_box' not in c else s, min(t, N if 'clean_box' in c else c['to'] + 1)):
                f = fr[i - s + lead]
                if 'clean_box' in c and i >= c['from'] - 2:      # put the clean picture back over the Japanese caption first
                    x0, y0, x1, y1 = c['clean_box']; b = old[c['clean_from']]; f[y0:y1, x0:x1] = b[y0:y1, x0:x1]
                    for p in range(2): f[H:].reshape(2, H // 2, W // 2)[p, y0 // 2:y1 // 2, x0 // 2:x1 // 2] = b[H:].reshape(2, H // 2, W // 2)[p, y0 // 2:y1 // 2, x0 // 2:x1 // 2]
                if c['from'] <= i <= c['to']: draw(f, max(0, alpha(c, i)), lay)
        enc = {}
        def at(q):
            if q not in enc:
                b = bytearray(encode(fr, 3 if lead else 0, gop, q)); p, z = pictures(b); assert [x[2] for x in p[lead:]] == [x[2] for x in pic[s:t]], (name, 'picture types differ', ''.join(' IPB'[x[2]] for x in p), ''.join(' IPB'[x[2]] for x in pic[s:t]))
                assert len(p) == t - s + lead; enc[q] = b, p, z
            return enc[q]
        for j in range(g, e):
            for q in (1, 1.5, 2, 2.5, 3, 3.5, 4, 5, 6, 7, 8, 10, 12, 16, 20, 25, 31):
                b, p, z = at(q); pos = pic[start[j]][0]; stop = pic[start[j + 1]][0] if start[j + 1] < N else end; put = []; late = 0
                left = sum(len(body(b, p, z, k - s + lead)) for k in range(start[j], start[j + 1])) + pic[start[j]][1] - pic[start[j]][0]
                for k in range(start[j], start[j + 1]):
                    x = body(b, p, z, k - s + lead); hd = bytes(es[pic[k][0]:pic[k][1]]) if k == start[j] else b''
                    x = bytearray(x); r = es[pic[k][1] + 4] << 2 | es[pic[k][1] + 5] >> 6; x[4] = r >> 2; x[5] = x[5] & 0x3f | (r & 3) << 6   # original temporal reference
                    pos = max(pos, min(pic[k][0], stop - left)); left -= len(hd) + len(x); put.append((k, pos, hd, x)); pos += len(hd) + len(x)
                    late = max(late, pos - (pic[k + 1][0] if k + 1 < N else end))
                if pos <= stop and late <= 24576: break
            else: raise SystemExit(f'{name}: group {j} does not fit; now {[len(x[3]) for x in put]} was {[pic[k + 1][0] - pic[k][0] for k in range(start[j], start[j + 1] - 1)]} end {pos - stop} late {late}')
            new[pic[start[j]][0]:stop] = bytes(stop - pic[start[j]][0])
            for k, pos, hd, x in put: new[pos:pos + len(hd) + len(x)] = hd + x; npic[k] = (pos, pos + len(hd), *pic[k][2:])
            rep.append((q, late))
        g = e
    assert len(new) == len(es); chk, _ = pictures(new); assert [x[1:] for x in chk] == [x[1:] for x in npic]
    for (u, x, *_), (u2, y, *_) in zip(chk, pic):            # coding flags: same as the original apart from the zigzag/alternate scan bit
        x, y = (b[b.find(b'\0\0\1\xb5', q) + 6:][:3] for b, q in ((new, x), (es, y))); assert (x[0] & 15, x[1] & ~4, x[2]) == (y[0] & 15, y[1] & ~4, y[2]), (name, x.hex(), y.hex())
    for a, h, l, o in pes: d[a + h:a + h + l] = new[o:o + l]
    headers(d, pes, npic, first); assert len(d) == len(data)
    # checks: sound and pack headers untouched, every picture decodes, pictures outside the captions unchanged
    vid = np.zeros(len(d), bool)
    for a, h, l, o in pes: vid[a:a + h + l] = True
    assert (np.frombuffer(bytes(d), np.uint8)[~vid] == np.frombuffer(data, np.uint8)[~vid]).all()
    r = subprocess.run(['ffmpeg', '-v', 'warning', '-f', 'mpegvideo', '-i', 'pipe:', '-fps_mode', 'passthrough', '-f', 'rawvideo', '-pix_fmt', 'yuv420p', '-'], input=bytes(demux(d)[0]), capture_output=True); assert complaints(r.stderr) == complaints(probe(es)), (name, r.stderr[-300:]); now = np.frombuffer(r.stdout, np.uint8).reshape(-1, 480, W); assert len(now) == N, (len(now), N)
    same = np.array([(now[i] == old[i]).all() for i in range(N)]); low = [i for i in range(N) if not same[i]]
    psnr = min(10 * np.log10(65025 / max(1e-9, ((now[i][60:240].astype(float) - old[i][60:240]) ** 2).mean())) for i in low)
    os.makedirs(os.path.dirname(f'{OUT}/{name}'), exist_ok=True); open(f'{OUT}/{name}', 'wb').write(d)
    return f'{name}: {N} pictures, {len(low)} re-encoded, q {sorted({x[0] for x in rep})}, latest {max(x[1] for x in rep)} bytes, worst picture {psnr:.1f} dB'
def main():
    cfg = json.load(open(CFG, encoding='utf-8')); iso = Iso(SRC); names = [n for n in dict.fromkeys(c['file'] for c in cfg) if not sys.argv[1:] or any(a in n for a in sys.argv[1:])]
    jobs = [(n, [c for c in cfg if c['file'] == n], iso.read(n)) for n in names]
    with ThreadPoolExecutor(4) as ex:
        for f in [ex.submit(caption, *j) for j in jobs]: print(f.result(), flush=True)
if __name__ == '__main__': main()
