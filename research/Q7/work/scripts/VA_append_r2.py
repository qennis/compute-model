#!/usr/bin/env python3
"""Team A verifier appender. stdin: one JSON object with cand_id, verifier fields and any corrected fields.
Merges with the candidate row (from teamA/*_candidates.jsonl) unless cand_id starts with 'VA-'.
Assigns next claim_id Q7-A-### unless verifier_status == 'rejected'. Appends to teamA/verdicts_r1.jsonl."""
import json, sys, glob, os, re
base = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
out = os.path.join(base, 'teamA', 'verdicts_r2.jsonl')
v = json.loads(sys.stdin.read())
cid = v['cand_id']
row = {}
if not cid.startswith('VA-'):
    for f in glob.glob(os.path.join(base, 'teamA', 'A?b_candidates.jsonl')):
        for l in open(f, encoding='utf-8'):
            if l.strip():
                d = json.loads(l)
                if d.get('cand_id') == cid:
                    row = d
    if not row:
        sys.exit('candidate not found: ' + cid)
prev = [json.loads(l) for l in open(os.path.join(base,'teamA','verdicts_r1.jsonl'),encoding='utf-8') if l.strip()]
existing = []
if os.path.exists(out):
    existing = [json.loads(l) for l in open(out, encoding='utf-8') if l.strip()]
if any(e['cand_id'] == cid for e in existing):
    sys.exit('already has verdict: ' + cid)
row.update(v)
if row.get('verifier_status') != 'rejected':
    nums = [int(re.search(r'(\d+)$', e['claim_id']).group(1)) for e in existing+prev if e.get('claim_id')]
    row['claim_id'] = 'Q7-A-%03d' % (max(nums + [0]) + 1)
else:
    row['claim_id'] = ''
for k in ['grade', 'provenance', 'verifier_status', 'verifier_notes', 'correction_class']:
    row.setdefault(k, '')
with open(out, 'a', encoding='utf-8') as fh:
    fh.write(json.dumps(row, ensure_ascii=False) + '\n')
print(cid, '->', row['claim_id'], row['grade'], row['verifier_status'])
