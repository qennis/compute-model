import sys, pandas as pd
c=pd.read_csv('claims.csv',dtype=str,keep_default_na=False).set_index('claim_id')
mx=int(sys.argv[1]) if sys.argv[1].isdigit() else 700
ids=sys.argv[2:] if sys.argv[1].isdigit() else sys.argv[1:]
for i in ids:
    if '..' in i:
        a,b=i.split('..'); pre=a[:5]; ids2=[f"{pre}{n:03d}" for n in range(int(a[5:]),int(b)+1)]
    else: ids2=[i]
    for j in ids2:
        if j not in c.index: print('!!MISSING',j); continue
        r=c.loc[j]
        print(f"## {j} [{r.grade}/{r.provenance}/{r.verifier_status}/an={r.analogue}] fab={r.fab_id} tool={r.tool_type} as_of={r.as_of}")
        print(' Q:',r.quantity[:mx]); print(' V:',r.value[:200],'|',r.low,'|',r.high,'|',r.unit)
        print(' quote:',r.quote[:mx]); 
        if r.derivation: print(' deriv:',r.derivation[:mx])
        print(' vnotes:',r.verifier_notes[:mx]); print(' src:',r.source_title[:100],r.url[:100],r.page_or_figure[:80])
