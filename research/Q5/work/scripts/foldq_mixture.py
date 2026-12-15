"""Proposed fold.q (quarters from the cut to the fold, conditional on a fold): mixture of the record's fast mode and a statute slow mode.
fast ~ Tri(0.15, 0.4, 0.75) q : spans the record's retaliation-group folders, 18-53 days = 0.20-0.58 q, widened (A/B dates)
slow ~ Tri(0.75, 1.5, 4)   q : licence-practice drift / rule rewrite / next summit; no folds observed here in the record (C, judgement)
w_fast by text: S4281 & HR8170 0.5 (servicing 'policy of denial': fast relief needs non-enforcement); SA6691 0.6 (rebuttable presumption); HSUB 0.7 (licence only: fast relief lawful)."""
import numpy as np, csv
rng=np.random.default_rng(1); N=400000
fast=rng.triangular(0.15,0.4,0.75,N); slow=rng.triangular(0.75,1.5,4,N)
rows=[]
for text,w in [('record only',1.0),('HSUB',0.7),('SA6691',0.6),('S4281 / HR8170',0.5)]:
    x=np.where(rng.random(N)<w,fast,slow)
    p=np.percentile(x,[5,10,25,50,75,90,95]); rows.append([text,w]+[round(v,2) for v in p]+[round(x.mean(),2)])
    print(text,w,np.round(p,2),round(x.mean(),2))
with open('/mnt/user-data/outputs/Q5/work/foldq_mixture.csv','w',newline='') as f:
    wr=csv.writer(f); wr.writerow(['text','w_fast','p5','p10','p25','p50','p75','p90','p95','mean']); wr.writerows(rows)
