#!/usr/bin/env python3
"""B2 only: patch fields of one of B2's own candidates. Usage: B2_fix.py CAND_ID <<'JSON' {"field":"new"} JSON"""
import sys, json
p='work/teamB/B2_candidates.jsonl'
cid=sys.argv[1]; patch=json.loads(sys.stdin.read())
rows=[json.loads(l) for l in open(p,encoding='utf-8') if l.strip()]
hit=False
for r in rows:
    if r['cand_id']==cid:
        r.update(patch); hit=True
if not hit: sys.exit('no such id')
open(p,'w',encoding='utf-8').write(''.join(json.dumps(r,ensure_ascii=False)+'\n' for r in rows))
print('patched',cid,list(patch))
