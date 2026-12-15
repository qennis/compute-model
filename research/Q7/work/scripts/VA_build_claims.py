#!/usr/bin/env python3
"""Build research/Q7/claims.csv from every non-rejected verdict of Teams A, B, C (rounds 1-2).
One row per claim_id; later rounds override earlier rows with the same claim_id (none expected).
Run from research/Q7: python3 work/scripts/VA_build_claims.py"""
import json, glob, csv, collections, re, sys
COLS = ['claim_id','team','cand_id','topic','fab_id','step','model_group','tool_type','vendor','vendor_country',
        'generation','bill_text','controlled','mechanism','section','readiness','quantity','value','low','high','unit',
        'uncertainty_type','as_of','source_title','url','date','page_or_figure','quote','quote_en','source_type',
        'provenance','grade','derivation','analogue','depends_on','verifier_status','verifier_notes','correction_class']
rows = {}
dups = []
for t in 'ABC':
    for f in sorted(glob.glob(f'work/team{t}/verdicts_r*.jsonl')):
        for l in open(f, encoding='utf-8'):
            if not l.strip():
                continue
            d = json.loads(l)
            if d.get('verifier_status') == 'rejected' or not d.get('claim_id'):
                continue
            cid = d['claim_id']
            m = re.match(r'Q7-([ABC])-\d+$', cid)
            if not m:
                sys.exit('bad claim_id ' + cid)
            d['team'] = m.group(1)
            if cid in rows:
                dups.append(cid)
            def norm(v):
                if v is None: return ''
                if isinstance(v, (list, dict)): return json.dumps(v, ensure_ascii=False)
                return str(v)
            rows[cid] = {c: norm(d.get(c)) for c in COLS}
def key(c):
    t, n = re.match(r'Q7-([ABC])-(\d+)', c).groups()
    return (t, int(n))
with open('claims.csv', 'w', newline='', encoding='utf-8') as fh:
    w = csv.DictWriter(fh, fieldnames=COLS)
    w.writeheader()
    for cid in sorted(rows, key=key):
        w.writerow(rows[cid])
cnt = collections.Counter((r['team'], r['grade'] or '?') for r in rows.values())
print('rows', len(rows), 'duplicate claim_ids overridden:', dups)
for t in 'ABC':
    print(t, {g: cnt[(t, g)] for g in ['A','B','C','D','?'] if cnt[(t, g)]}, 'total', sum(v for (tt, g), v in cnt.items() if tt == t))
