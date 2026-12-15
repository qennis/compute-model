#!/usr/bin/env python3
"""A3b: stdin JSON with extra key 'excerpt'. Writes work/sources/<cand_id>.txt (line1 url + date), appends to A3b_candidates.jsonl. Defaults filled."""
import sys, json, os, subprocess
o = json.loads(sys.stdin.read())
ex = o.pop("excerpt", "")
base = dict(team="A", researcher="A3", date="2026-10-15", analogue="n", opened="chrome page text", depends_on="")
for k, v in base.items(): o.setdefault(k, v)
cid = o["cand_id"]
o["local_copy"] = f"work/sources/{cid}.txt"
with open(o["local_copy"], "w", encoding="utf-8") as f:
    f.write(f"{o['url']} (accessed 2026-10-15)\n{ex}\n")
r = subprocess.run([sys.executable, "work/scripts/append_cand.py", "work/teamA/A3b_candidates.jsonl"], input=json.dumps(o, ensure_ascii=False), text=True, capture_output=True)
print(r.stdout, r.stderr)
