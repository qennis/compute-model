#!/usr/bin/env python3
"""Q6R2 helper: read JSON list from stdin; each item = candidate dict + 'excerpt' (str). Writes work/sources/<cand_id>.txt (first line URL + access date) and appends via same validation as append_cand.py."""
import sys, json, os, subprocess
items = json.load(sys.stdin)
for it in items:
    ex = it.pop("excerpt", None)
    cid = it["cand_id"]
    it.setdefault("researcher","Q6-R2"); it.setdefault("analogue","n"); it.setdefault("opened","chrome page text")
    it.setdefault("local_copy", f"work/sources/{cid}.txt")
    if ex is not None:
        with open(f"work/sources/{cid}.txt","w",encoding="utf-8") as f:
            f.write(f"{it['url']} (accessed 2026-10-15)\n{ex}\n")
    p = subprocess.run([sys.executable,"work/scripts/append_cand.py","work/r2/candidates.jsonl"],input=json.dumps(it,ensure_ascii=False),text=True,capture_output=True)
    print(p.stdout.strip() or p.stderr.strip())
