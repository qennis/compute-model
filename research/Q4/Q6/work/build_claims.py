#!/usr/bin/env python3
"""Build research/Q4/Q6/claims.csv from work/verdicts.jsonl (run from research/Q4/Q6)."""
import json, csv
COLS="claim_id,cand_id,workstream,topic,stream,horizon,quantity,value,low,high,unit,uncertainty_type,as_of,source_title,url,date,page_or_figure,quote,quote_en,source_type,provenance,grade,depends_on,derivation,time_to_cut,verifier_status,verifier_notes".split(",")
rows=[json.loads(l) for l in open("work/verdicts.jsonl",encoding="utf-8") if l.strip()]
def ws(r):
    c=r["cand_id"]
    return {"Q6R1":"Q6-R1 rented","Q6R2":"Q6-R2 licensed","Q6R3":"Q6-R3 smuggled"}.get(c[:4],"Q6 verifier")
order={"Q6-1":0,"Q6-2":1,"Q6-3":2,"Q6-V":3,"Q6-D":4}
rows.sort(key=lambda r:(order.get(r["claim_id"][:4],9),r["claim_id"]))
with open("claims.csv","w",newline="",encoding="utf-8") as f:
    w=csv.writer(f); w.writerow(COLS)
    for r in rows:
        r["workstream"]=ws(r)
        out=[]
        for c in COLS:
            v=r.get(c,"")
            if v is None: v=""
            if isinstance(v,(dict,list)): v=json.dumps(v,ensure_ascii=False)
            out.append(str(v))
        w.writerow(out)
print(len(rows),"rows")
from collections import Counter
print(Counter(r["verifier_status"] for r in rows)); print(Counter(r["grade"] for r in rows if r["verifier_status"]!="rejected"))
