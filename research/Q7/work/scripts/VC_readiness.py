#!/usr/bin/env python3
"""Team C verifier: build readiness_r1.csv (step x vendor) from scripts/VC_readiness_rows*.tsv (tab-separated rows)."""
import csv, os, glob
d = os.path.dirname(os.path.abspath(__file__))
out = d + '/../teamC/readiness_r1.csv'
H = ['step','model_group','vendor','product','readiness','date','qualification_evidence','hbm_named','cxmt_xmc_named','volumes','gap','grade','claim_ids']
rows = []
for f in sorted(glob.glob(d + '/VC_readiness_rows*.tsv')):
    for l in open(f):
        l = l.rstrip('\n')
        if l.strip():
            r = l.split('\t'); assert len(r) == len(H), (f, len(r), r[:3]); rows.append(r)
with open(out, 'w', newline='') as fo:
    w = csv.writer(fo); w.writerow(H); w.writerows(rows)
print(len(rows), 'rows ->', out)
