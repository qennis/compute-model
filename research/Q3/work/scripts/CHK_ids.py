import re, pandas as pd, sys
c=pd.read_csv('claims.csv',dtype=str,keep_default_na=False)
ids=set(c.claim_id)
pat=re.compile(r'Q3-([ID])-(\d{3})((?:\s*(?:/|,|\.\.|and)\s*(?:Q3-[ID]-)?\d{3}(?!\d))*)')
def expand(txt):
    out=[]
    for m in pat.finditer(txt):
        t=m.group(1); first=int(m.group(2)); out.append((t,first))
        rest=m.group(3)
        # handle ranges
        toks=re.findall(r'(\.\.|/|,|and)\s*(?:Q3-([ID])-)?(\d{3})',rest)
        prev=first; pt=t
        for sep,tt,num in toks:
            num=int(num); tt=tt or pt
            if sep=='..':
                for n in range(prev+1,num+1): out.append((tt,n))
            else: out.append((tt,num))
            prev=num; pt=tt
    return out
files=sys.argv[1:]
allcited={}
for f in files:
    txt=open(f).read()
    cited=expand(txt)
    miss=sorted({f"Q3-{t}-{n:03d}" for t,n in cited if f"Q3-{t}-{n:03d}" not in ids})
    allcited[f]={f"Q3-{t}-{n:03d}" for t,n in cited}
    print(f, 'cited', len(allcited[f]), 'missing', miss)
