import json, subprocess, sys, os
ROOT=os.path.expanduser("~/mnt/MATCH/research/Q7")
OUT="work/teamB/B1b_candidates.jsonl"
BASE={"team":"B","researcher":"B1","topic":"foreign_controls","fab_id":"CN_ALL","step":"all","model_group":"n/a","tool_type":"","vendor":"","vendor_country":"","generation":"all","bill_text":"n/a","controlled":"","mechanism":"","section":"","readiness":"","quantity":"","value":"","low":"","high":"","unit":"","uncertainty_type":"qualitative","as_of":"","source_title":"","url":"","date":"","page_or_figure":"","quote":"","quote_en":"","source_type":"","provenance":"","proposed_grade":"","opened":"chrome page text","local_copy":"","depends_on":"","derivation":"","analogue":"n","researcher_notes":""}
def add(**kw):
    d=dict(BASE); d.update(kw)
    d["local_copy"]=d.get("local_copy") or f"work/sources/{d['cand_id']}.txt"
    r=subprocess.run(["python3","work/scripts/append_cand.py",OUT],input=json.dumps(d,ensure_ascii=False),text=True,capture_output=True,cwd=ROOT)
    print(r.stdout.strip(), r.stderr.strip())
