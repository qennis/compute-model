#!/usr/bin/env python3
"""Append verdicts. Usage (run from research/Q4 for Q4, or research/Q4/Q6 for Q6):
python3 <path>/V_verdict.py <<'JSONL'
{"cand_id":"R1-001","claim_id":"Q4-1-001","grade":"A","provenance":"official","verifier_status":"accepted","verifier_notes":"...","correction_class":"","set":{"value":"..."}}
JSONL
One JSON object per line. Copies the candidate from work/r*/candidates.jsonl (or from a "candidate" key for verifier-found claims),
applies "set", writes to work/verdicts.jsonl. Refuses duplicates; never rewrites the file."""
import sys, json, os, glob
OUT = "work/verdicts.jsonl"
cands = {}
for f in sorted(glob.glob("work/r*/candidates.jsonl")):
    for line in open(f, encoding="utf-8"):
        line = line.strip()
        if line:
            try: d = json.loads(line); cands[d["cand_id"]] = d
            except Exception as e: print("bad line in", f, e)
done = set()
if os.path.exists(OUT):
    for line in open(OUT, encoding="utf-8"):
        if line.strip(): done.add(json.loads(line)["cand_id"])
for l in [x for x in sys.stdin.read().split("\n") if x.strip()]:
    v = json.loads(l); cid = v["cand_id"]
    if cid in done: print("REFUSED duplicate " + cid); continue
    base = dict(v.get("candidate") or cands.get(cid) or {})
    if not base: print("REFUSED unknown " + cid); continue
    base.update(v.get("set", {}))
    for k in ["claim_id", "grade", "provenance", "verifier_status", "verifier_notes", "correction_class"]:
        base[k] = v.get(k, "")
    if base["verifier_status"] not in ("accepted", "corrected", "rejected"):
        print("REFUSED bad status " + cid); continue
    with open(OUT, "a", encoding="utf-8") as f: f.write(json.dumps(base, ensure_ascii=False) + "\n")
    done.add(cid); print("ok", cid, base["claim_id"], base["verifier_status"], base["grade"], len(done))
