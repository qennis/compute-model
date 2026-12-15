#!/usr/bin/env python3
"""B2b helper: stdin JSON with extra 'excerpt'; writes work/sources/<cand_id>.txt then appends via append_cand.py."""
import sys, json, subprocess, os
obj = json.loads(sys.stdin.read())
ex = obj.pop("excerpt", "")
cid = obj["cand_id"]
base = os.path.expanduser("~/mnt/MATCH/research/Q7")
obj.setdefault("team","B"); obj.setdefault("researcher","B2")
obj.setdefault("local_copy", f"work/sources/{cid}.txt")
p = os.path.join(base, "work/sources", cid + ".txt")
with open(p, "w", encoding="utf-8") as f:
    f.write(f"{obj.get('url','')} | accessed 2026-10-15\n{ex}\n")
r = subprocess.run(["python3", os.path.join(base,"work/scripts/append_cand.py"), os.path.join(base,"work/teamB/B2b_candidates.jsonl")], input=json.dumps(obj, ensure_ascii=False), text=True, capture_output=True)
print(r.stdout, r.stderr)
