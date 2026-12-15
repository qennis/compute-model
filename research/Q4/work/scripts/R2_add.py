#!/usr/bin/env python3
"""R2 helper: stdin = JSON object or list; key _excerpt (str) is written to work/sources/<cand_id>.txt
(first line URL + access date) and removed; then candidate appended to work/r2/candidates.jsonl via same checks as append_cand.py."""
import sys, json, os, subprocess
base = os.path.expanduser("~/mnt/MATCH/research/Q4/work")
data = json.loads(sys.stdin.read())
if isinstance(data, dict): data = [data]
for obj in data:
    ex = obj.pop("_excerpt", None)
    if ex:
        with open(f"{base}/sources/{obj['cand_id']}.txt", "w", encoding="utf-8") as f:
            f.write(f"{obj.get('url','')} | accessed 2026-10-15\n{ex}\n")
        obj["local_copy"] = f"work/sources/{obj['cand_id']}.txt"
    obj.setdefault("researcher", "R2")
    obj.setdefault("analogue", "n")
    p = subprocess.run([sys.executable, f"{base}/scripts/append_cand.py", f"{base}/r2/candidates.jsonl"], input=json.dumps(obj, ensure_ascii=False), text=True, capture_output=True)
    print(p.stdout.strip(), p.stderr.strip())
