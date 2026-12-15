#!/usr/bin/env python3
"""Team B verifier: append one verdict to teamB/verdicts_r2.jsonl.
stdin JSON: {"cand_id":..., "claim_id":..., "set": {field: value,...}, "grade":..., "provenance":..., "verifier_status":..., "verifier_notes":..., "correction_class":...}
Candidate fields are copied from the researcher's jsonl (or from "cand" for verifier-found claims) and overridden by "set"."""
import sys, json, os, glob
BASE = os.path.join(os.path.dirname(__file__), '..', 'teamB')
OUT = os.path.join(BASE, 'verdicts_r2.jsonl')
v = json.loads(sys.stdin.read())
cands = {}
for f in glob.glob(os.path.join(BASE, 'B*b_candidates.jsonl')):
    for line in open(f, encoding='utf-8'):
        try:
            d = json.loads(line); cands[d['cand_id']] = d
        except Exception: pass
base = dict(cands.get(v['cand_id'], v.get('cand', {})))
base.update(v.get('set', {}))
rec = {'cand_id': v['cand_id'], 'claim_id': v.get('claim_id', '')}
rec.update({k: val for k, val in base.items() if k not in ('cand_id',)})
for k in ('grade','provenance','verifier_status','verifier_notes','correction_class'):
    rec[k] = v.get(k, '')
seen = set()
if os.path.exists(OUT):
    for line in open(OUT, encoding='utf-8'):
        try: seen.add(json.loads(line)['cand_id'])
        except Exception: pass
if rec['cand_id'] in seen:
    sys.exit('REFUSED duplicate ' + rec['cand_id'])
with open(OUT, 'a', encoding='utf-8') as fh:
    fh.write(json.dumps(rec, ensure_ascii=False) + '\n')
print('ok', rec['cand_id'], rec['claim_id'], rec['verifier_status'], rec['grade'])
