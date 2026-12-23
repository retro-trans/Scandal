"""Write commit-safe copies of the translation: work/translation/<lang>/*.txt -> *.en.json (ids and English only).
Also refuses to finish if any file git would commit contains a sentence-length run of Japanese (names and UI terms are fine).
Run before every commit:  strip_jp.py [lang]"""
import fnmatch, glob, json, os, re, sys
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__))); os.chdir(ROOT); lang = sys.argv[1] if len(sys.argv) > 1 else 'en'
JP = re.compile(r'[\u3040-\u30ff\u3400-\u9fff]'); RUN = re.compile(r'[\u3040-\u30ff\u3400-\u9fff\u3001\u3002\uff01\uff1f\u2026\u300c\u300d]{16,}')
n = bad = 0
for p in sorted(glob.glob(f'work/translation/{lang}/*.txt')):
    r = {}
    for l in open(p, encoding='utf-8'):
        l = l.rstrip('\n')
        if not l.strip() or l[0] == '#': continue
        i, *s = l.split('|'); assert not JP.search(''.join(s)), f'Japanese in {p} {i}'; r[i] = s
    json.dump(r, open(p[:-4] + '.en.json', 'w', encoding='utf-8', newline='\n'), ensure_ascii=False, indent=0); n += len(r)
skip = [l.strip() for l in open('.gitignore', encoding='utf-8') if l.strip() and l[0] not in '#!']
def ignored(p): return any(p.startswith(s) if s.endswith('/') else fnmatch.fnmatch(p, s) or fnmatch.fnmatch(os.path.basename(p), s) for s in skip) or '__pycache__' in p or p.startswith('.git/')
for d, ds, fs in os.walk('.'):
    d = d.replace(os.sep, '/')[2:]; ds[:] = [x for x in ds if not ignored((d + '/' + x if d else x) + '/')]
    for f in fs:
        p = d + '/' + f if d else f
        if ignored(p) or not p.endswith(('.json', '.md', '.py', '.txt', '.c', '.sh')): continue
        for k, l in enumerate(open(p, encoding='utf-8', errors='replace'), 1):
            if RUN.search(l): print('Japanese text:', p, k); bad += 1
print(n, 'rows written;', bad, 'problems'); sys.exit(bool(bad))
