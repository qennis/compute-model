#!/usr/bin/env python3
"""stdin: JSON with extra key _excerpt (saved to work/sources/<cand_id>.txt, first line URL + access date) then appended via append_cand.py logic."""
import sys, json, os, subprocess
obj = json.loads(sys.stdin.read())
ex = obj.pop("_excerpt", "")
cid = obj["cand_id"]
obj.setdefault("researcher","Q6-R1"); obj.setdefault("opened","chrome page text")
obj.setdefault("local_copy", f"work/sources/{cid}.txt")
obj.setdefault("analogue","n")
with open(f"work/sources/{cid}.txt","w",encoding="utf-8") as f:
    f.write(f"{obj.get('url','')} | accessed 2026-10-15\n{ex}\n")
p = subprocess.run([sys.executable,"work/scripts/append_cand.py","work/r1/candidates.jsonl"],input=json.dumps(obj,ensure_ascii=False),text=True,capture_output=True)
print(p.stdout.strip(), p.stderr.strip())
