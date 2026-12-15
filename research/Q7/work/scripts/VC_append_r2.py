#!/usr/bin/env python3
"""Team C verifier appender, ROUND 2 (verdicts_r2.jsonl; claim_ids continue after r1). stdin: JSON list of verdict overlays.
Each overlay: cand_id (C1-..., or VC-### / VC-D-### for verifier-found with full fields),
grade, provenance, verifier_status, verifier_notes, correction_class, plus any corrected fields.
Merges onto candidate record, assigns claim_id Q7-C-### to accepted/corrected in order, appends."""
import json, sys, os, glob
base = os.path.dirname(os.path.abspath(__file__)) + '/../teamC/'
out = base + 'verdicts_r2.jsonl'
r1 = base + 'verdicts_r1.jsonl'
cands = {}
for f in glob.glob(base + 'C?b_candidates.jsonl'):
    for l in open(f):
        if l.strip():
            d = json.loads(l); cands[d['cand_id']] = d
done = {}; n = 0
for l in open(r1):
    if l.strip():
        d = json.loads(l)
        if d.get('claim_id'): n = max(n, int(d['claim_id'].split('-')[-1]))
if os.path.exists(out):
    for l in open(out):
        if l.strip():
            d = json.loads(l); done[d['cand_id']] = d
            if d.get('claim_id'):
                n = max(n, int(d['claim_id'].split('-')[-1]))
ov = json.load(sys.stdin)
with open(out, 'a') as fo:
    for o in ov:
        cid = o['cand_id']
        if cid in done:
            print('SKIP already verdicted', cid); continue
        rec = dict(cands.get(cid, {}))
        if not rec and not cid.startswith('VC'):
            print('UNKNOWN', cid); continue
        rec.update(o)
        rec.setdefault('correction_class', '')
        if rec['verifier_status'] in ('accepted', 'corrected'):
            n += 1; rec['claim_id'] = 'Q7-C-%03d' % n
        else:
            rec['claim_id'] = ''
        keys = ['cand_id', 'claim_id'] + [k for k in rec if k not in ('cand_id', 'claim_id')]
        fo.write(json.dumps({k: rec[k] for k in keys}, ensure_ascii=False) + '\n')
        done[cid] = rec
        print(cid, rec['claim_id'], rec['verifier_status'], rec.get('grade'))
