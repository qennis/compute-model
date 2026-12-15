#!/usr/bin/env python3
"""Team D verifier: append one verdict. stdin JSON: {"cand_id":..., "claim_id":..., "grade":..., "provenance":..., "verifier_status":..., "verifier_notes":..., "correction_class":..., "set":{field:newvalue,...}}
Copies all candidate fields from r*_candidates.jsonl (or from 'candidate' key for verifier-found claims), applies 'set', writes one line to work/teamD/verdicts_r1.jsonl. Refuses duplicate cand_id."""
import sys, json, os, glob
OUT = os.environ.get("VD_OUT","work/teamD/verdicts_r1.jsonl")
cands = {}
for f in sorted(glob.glob("work/teamD/r*_candidates.jsonl")):
    for line in open(f, encoding="utf-8"):
        line=line.strip()
        if line:
            d=json.loads(line); cands[d["cand_id"]]=d
done=set()
if os.path.exists(OUT):
    for line in open(OUT, encoding="utf-8"):
        if line.strip(): done.add(json.loads(line)["cand_id"])
for _l in [x for x in sys.stdin.read().split("\n") if x.strip()]:
  v=json.loads(_l); cid=v["cand_id"]
  if cid in done: print("REFUSED duplicate "+cid); continue
  base = dict(v.get("candidate") or cands.get(cid) or {})
  if not base: print("REFUSED unknown "+cid); continue
  base.update(v.get("set",{}))
  for k in ["claim_id","grade","provenance","verifier_status","verifier_notes","correction_class"]:
      base[k]=v.get(k,"")
  assert base["verifier_status"] in ("accepted","corrected","rejected")
  with open(OUT,"a",encoding="utf-8") as f: f.write(json.dumps(base,ensure_ascii=False)+"\n")
  print("ok",cid,base["claim_id"],base["verifier_status"],base["grade"],len(done)+1); done.add(cid)
