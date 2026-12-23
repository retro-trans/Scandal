"""Side-by-side review listing (local only, contains the original text): review.py SCN001 [SCN002 ...]"""
import sys, os
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import build as B
sys.stdout.reconfigure(encoding='utf-8'); sp = {x['jp']: x['en'] for x in B.load('work/glossary/names.json')['speakers']}
for n in sys.argv[1:]:
    us = B.load(f'{B.TXT}/{n}.json'); tr = B.tr_file(n); print('#', n); last = None
    for u in us:
        t = tr.get(u['id'])
        if not t: continue
        if u['kind'] == 'msg':
            j = '/'.join(B.CTRL.sub('', s['jp']) for s in B.real(u['segs'])); nm = sp.get(u['name'], u['name'])
            print(u['id'].lstrip('0'), (nm + ':' if nm != last else ''), j, '=>', '/'.join(t)); last = nm
        else: print(u['id'].lstrip('0'), 'CHOICE', '/'.join(o['jp'] for o in u['opts']), '=>', '/'.join(t)); last = None
