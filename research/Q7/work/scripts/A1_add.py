#!/usr/bin/env python3
"""A1 helper: read JSON on stdin with extra key '_excerpt'; write work/sources/<cand_id>.txt (line1: URL + access date) then append candidate (sans _excerpt) to teamA/A1_candidates.jsonl using append_cand.py."""
import sys, json, subprocess, datetime
obj = json.loads(sys.stdin.read())
ex = obj.pop("_excerpt", "")
cid = obj["cand_id"]
obj.setdefault("team","A"); obj.setdefault("researcher","A1")
obj.setdefault("local_copy", f"work/sources/{cid}.txt")
with open(f"work/sources/{cid}.txt","w",encoding="utf-8") as f:
    f.write(f"{obj.get('url','')} accessed 2026-10-15\n\n{ex}\n")
p = subprocess.run(["python3","work/scripts/append_cand.py","work/teamA/A1_candidates.jsonl"],input=json.dumps(obj,ensure_ascii=False),text=True,capture_output=True)
print(p.stdout.strip(), p.stderr.strip())
