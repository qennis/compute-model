#!/usr/bin/env python3
"""Append one candidate (JSON object on stdin) to a JSONL file. Usage:
python3 append_cand.py <path.jsonl> <<'JSON'
{...}
JSON
Validates required fields; refuses duplicates of cand_id; never rewrites the file."""
import sys, json, os
REQ = ["cand_id","team","researcher","topic","quantity","source_title","url","quote","source_type","provenance","proposed_grade","opened"]
path = sys.argv[1]
obj = json.loads(sys.stdin.read())
missing = [k for k in REQ if not str(obj.get(k,"")).strip()]
if missing and obj.get("uncertainty_type") != "derived":
    sys.exit(f"REFUSED: missing {missing}")
ids = set()
if os.path.exists(path):
    for line in open(path, encoding="utf-8"):
        try: ids.add(json.loads(line)["cand_id"])
        except Exception: pass
if obj["cand_id"] in ids:
    sys.exit(f"REFUSED: duplicate cand_id {obj['cand_id']}")
with open(path, "a", encoding="utf-8") as f:
    f.write(json.dumps(obj, ensure_ascii=False) + "\n")
print("ok", obj["cand_id"], len(ids)+1)
