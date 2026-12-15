#!/usr/bin/env python3
"""C3b: patch fields of one of MY OWN candidates. usage: C3b_patch.py cand_id <<< json of fields"""
import sys, json
cid=sys.argv[1]; upd=json.loads(sys.stdin.read())
p="work/teamC/C3b_candidates.jsonl"
rows=[json.loads(l) for l in open(p,encoding="utf-8")]
for r in rows:
    if r["cand_id"]==cid: r.update(upd)
open(p,"w",encoding="utf-8").write("".join(json.dumps(r,ensure_ascii=False)+"\n" for r in rows))
print("patched",cid)
