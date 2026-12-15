#!/usr/bin/env python3
"""Patch fields of one R3 candidate. python3 R3_patch.py R3-002 <<'JSON' {...} JSON  (rewrites only work/r3/candidates.jsonl)"""
import sys, json
cid = sys.argv[1]; patch = json.loads(sys.stdin.read())
p = "work/r3/candidates.jsonl"
rows = [json.loads(l) for l in open(p, encoding="utf-8") if l.strip()]
for r in rows:
    if r["cand_id"] == cid: r.update(patch); break
else: sys.exit("not found")
with open(p, "w", encoding="utf-8") as f:
    for r in rows: f.write(json.dumps(r, ensure_ascii=False) + "\n")
print("patched", cid)
