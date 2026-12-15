#!/usr/bin/env python3
"""B3b: read JSON on stdin with extra key 'excerpt' (saved to work/sources/<cand_id>.txt, line 1 = url + access date), pass rest to append_cand.py."""
import sys, json, subprocess, os
obj = json.loads(sys.stdin.read())
ex = obj.pop("excerpt", "")
cid = obj["cand_id"]
obj.setdefault("team","B"); obj.setdefault("researcher","B3")
obj.setdefault("local_copy", f"work/sources/{cid}.txt")
p = f"work/sources/{cid}.txt"
if os.path.exists(p): sys.exit("source exists "+p)
open(p,"w",encoding="utf-8").write(f"{obj['url']} accessed 2026-10-15\n{ex}\n")
r = subprocess.run(["python3","work/scripts/append_cand.py","work/teamB/B3b_candidates.jsonl"],input=json.dumps(obj,ensure_ascii=False),text=True,capture_output=True)
print(r.stdout, r.stderr)
if r.returncode: os.remove(p)
