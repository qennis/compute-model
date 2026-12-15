#!/usr/bin/env python3
"""C2b helper: stdin JSON with extra key 'excerpt'; writes work/sources/<cand_id>.txt then calls append_cand.py."""
import sys, json, subprocess
obj = json.loads(sys.stdin.read())
ex = obj.pop("excerpt", "")
cid = obj["cand_id"]
obj.setdefault("team","C"); obj.setdefault("researcher","C2")
obj.setdefault("local_copy", f"work/sources/{cid}.txt")
open(f"work/sources/{cid}.txt","w",encoding="utf-8").write(f"{obj['url']} (accessed 2026-10-15)\n{ex}\n")
r = subprocess.run([sys.executable,"work/scripts/append_cand.py","work/teamC/C2b_candidates.jsonl"],input=json.dumps(obj,ensure_ascii=False),text=True,capture_output=True)
print(r.stdout, r.stderr)
