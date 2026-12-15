import json,sys,re,os
W='/mnt/user-data/outputs/Q5/work/'
f=W+'verify/results.json'
r=json.load(open(f)) if os.path.exists(f) else {}
probes=json.load(open(W+'verify/probes.json')); us=json.load(open(W+'verify/urls.json'))
idx=[int(x) for x in sys.argv[1].split(',')]
segs=sys.stdin.read().strip().split('\n')
for i,seg in zip(idx,segs):
    ids={c[0][5:]:c[0] for c in probes[us[i]]}
    toks=seg.split()
    r[f'url{i}_len']=toks[0]
    for t in toks[1:]:
        k,v=t.split(':'); r[ids[k]]={'url_idx':i,'probe':v}
json.dump(r,open(f,'w'),indent=0)
print(len([k for k in r if k.startswith('Q5')]))
