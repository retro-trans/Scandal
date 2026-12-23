"""Scan files for runs of valid Shift-JIS containing kana/kanji. Writes TSV: file, offset, bytes, text."""
import os, re, sys
# double byte SJIS, half-width kana, ASCII and newline are all accepted
RUN = re.compile(rb'(?:[\x81-\x9f\xe0-\xea][\x40-\x7e\x80-\xfc]|[\x20-\x7e\xa1-\xdf\n\r\t])+')
JP = re.compile('[\u3041-\u30ff\u4e00-\u9fff]')
def scan(d, mn=2):
    for m in RUN.finditer(d):
        try: t = m.group().decode('cp932')
        except UnicodeDecodeError: continue
        if len(JP.findall(t)) >= mn: yield m.start(), m.group(), t
if __name__ == '__main__':
    root, out = sys.argv[1:3]; mn = int(sys.argv[3]) if len(sys.argv) > 3 else 2
    with open(out, 'w', encoding='utf-8') as o:
        for dp, _, fs in os.walk(root):
            for f in fs:
                p = os.path.join(dp, f); n = 0
                for off, b, t in scan(open(p, 'rb').read(), mn):
                    n += 1; o.write(f"{os.path.relpath(p, root)}\t{off:x}\t{len(b)}\t{t!r}\n")
                if n and (f.endswith(('.SSC', '.01', '.DAT', '.INF')) or n > 30): print(p, n)
