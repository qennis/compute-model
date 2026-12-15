#!/usr/bin/env python3
"""C3b helper: stdin JSON with optional _excerpt; writes work/sources/<cand_id>.txt (URL + access date on line 1), then appends via append_cand.py."""
import sys, json, subprocess, os
obj = json.loads(sys.stdin.read())
ex = obj.pop("_excerpt", "")
cid = obj["cand_id"]
obj.setdefault("team","C"); obj.setdefault("researcher","C3")
if ex:
    p = f"work/sources/{cid}.txt"
    with open(p, "w", encoding="utf-8") as f:
        f.write(f"{obj.get('url','')} | accessed 2026-10-15 | {obj.get('source_title','')} | {obj.get('page_or_figure','')}\n\n{ex}\n")
    obj["local_copy"] = p
r = subprocess.run([sys.executable, "work/scripts/append_cand.py", "work/teamC/C3b_candidates.jsonl"], input=json.dumps(obj, ensure_ascii=False), text=True, capture_output=True)
print(r.stdout.strip(), r.stderr.strip())
if not ex: print("WARNING: no _excerpt saved for", cid)
