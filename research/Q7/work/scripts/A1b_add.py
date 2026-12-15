#!/usr/bin/env python3
"""A1b helper: stdin JSON with optional 'excerpt' + 'accessed'; writes work/sources/<cand_id>.txt then appends via append_cand.py logic."""
import sys, json, subprocess
obj = json.loads(sys.stdin.read())
ex = obj.pop("excerpt", "")
acc = obj.pop("accessed", "2026-10-15")
obj.setdefault("team","A"); obj.setdefault("researcher","A1")
cid = obj["cand_id"]
obj["local_copy"] = f"work/sources/{cid}.txt"
with open(f"work/sources/{cid}.txt","w",encoding="utf-8") as f:
    f.write(f"{obj.get('url','')}  accessed {acc}\n\n{ex}\n")
p = subprocess.run([sys.executable,"work/scripts/append_cand.py","work/teamA/A1b_candidates.jsonl"],input=json.dumps(obj,ensure_ascii=False),text=True,capture_output=True)
print(p.stdout, p.stderr)
