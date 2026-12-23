"""show.py SCN001 [from] [count] : compact listing for translating (repeated messages are skipped, marked in the count)"""
import json,sys,glob,os
seen=set(); want=sys.argv[1]; fr=int(sys.argv[2]) if len(sys.argv)>2 else 0; cnt=int(sys.argv[3]) if len(sys.argv)>3 else 9999
fil=lambda l:[x for x in l if not x['jp'].startswith('例外処理')]
for p in sorted(glob.glob('work/source/text/S*.json')+glob.glob('work/source/text/ENDING.json')):
    n=os.path.basename(p)[:-5]; out=[]; lab=None; dup=0
    for u in json.load(open(p,encoding='utf-8')):
        k=u['kind']
        if k=='title': out.append(f"== {u['text']}"); continue
        if k=='line': continue
        key=(u.get('name','?') if k=='msg' else '?',*[s['jp'] for s in fil(u['segs' if k=='msg' else 'opts'])])
        if key in seen: dup+=1; continue
        seen.add(key)
        if u.get('label')!=lab: lab=u.get('label'); out.append(f'-- {lab}')
        out.append(f"{u['id']} "+(u['name']+': ' if k=='msg' else 'CHOICE ')+'|'.join(key[1:]))
    if n==want: print(len(out),'dup',dup); print('\n'.join(out[fr:fr+cnt]))
