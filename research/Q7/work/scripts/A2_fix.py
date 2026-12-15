import json,sys
p='work/teamA/A2_candidates.jsonl'
fixes=json.load(open(sys.argv[1]))
out=[]
for l in open(p,encoding='utf-8'):
    o=json.loads(l)
    if o['cand_id'] in fixes: o.update(fixes[o['cand_id']])
    out.append(json.dumps(o,ensure_ascii=False))
open(p,'w',encoding='utf-8').write('\n'.join(out)+'\n')
print('fixed',list(fixes))
