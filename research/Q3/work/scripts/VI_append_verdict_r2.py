#!/usr/bin/env python3
"""Team I verifier: append one verdict line.
Usage: python3 VI_append_verdict.py <<'JSON'
{"cand_id":"I2-006", "verifier_status":"accepted", "grade":"A", "provenance":"official", "verifier_notes":"...", "correction_class":"", ...overrides}
JSON
Merges overrides onto the candidate record (looked up in teamI/r*_candidates.jsonl, or taken whole for V*-ids),
assigns claim_id Q3-I-### in order of accepted/corrected verdicts, replaces an existing verdict for the same cand_id."""
import json, sys, glob, os
base = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
out = os.path.join(base, 'teamI', 'verdicts_r2.jsonl')
ov = json.loads(sys.stdin.read())
cid = ov['cand_id']
cands = {}
for f in sorted(glob.glob(os.path.join(base, 'teamI', 'r*b_candidates.jsonl'))):
    for l in open(f, encoding='utf-8'):
        if l.strip():
            d = json.loads(l); cands[d['cand_id']] = d
rec = dict(cands.get(cid, {}))
if not rec and not cid.startswith('VI-'):
    sys.exit('unknown cand_id ' + cid)
rec.update(ov)
rows = []
if os.path.exists(out):
    rows = [json.loads(l) for l in open(out, encoding='utf-8') if l.strip()]
old = next((r for r in rows if r['cand_id'] == cid), None)
rows = [r for r in rows if r['cand_id'] != cid]
if rec['verifier_status'] in ('accepted', 'corrected'):
    if old and old.get('claim_id'):
        rec['claim_id'] = old['claim_id']
    else:
        used = [int(r['claim_id'].split('-')[-1]) for r in rows if r.get('claim_id')]
        rec['claim_id'] = 'Q3-I-%03d' % (max(used + [49]) + 1)
else:
    rec['claim_id'] = ''
for k in ('grade', 'provenance', 'verifier_status', 'verifier_notes', 'correction_class'):
    rec.setdefault(k, '')
rows.append(rec)
with open(out, 'w', encoding='utf-8') as fh:
    for r in rows:
        fh.write(json.dumps(r, ensure_ascii=False) + '\n')
print(cid, rec['claim_id'], rec['verifier_status'], rec['grade'])
