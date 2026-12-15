#!/usr/bin/env python3
"""R4 helper: read JSON (or list of JSON objects) from stdin. Optional key 'excerpt' -> work/sources/<cand_id>.txt
(first line URL + access date). Then appends the candidate (without 'excerpt') via append_cand.py."""
import sys, json, subprocess
raw = json.loads(sys.stdin.read())
objs = raw if isinstance(raw, list) else [raw]
for o in objs:
    ex = o.pop("excerpt", None)
    o.setdefault("researcher", "R4")
    o.setdefault("analogue", "n")
    if ex:
        p = f"work/sources/{o['cand_id']}.txt"
        open(p, "w", encoding="utf-8").write(f"{o['url']}  accessed 2026-10-15\n{ex}\n")
        o.setdefault("local_copy", p)
    r = subprocess.run(["python3", "work/scripts/append_cand.py", "work/r4/candidates.jsonl"], input=json.dumps(o, ensure_ascii=False), text=True, capture_output=True)
    print(r.stdout.strip(), r.stderr.strip())
