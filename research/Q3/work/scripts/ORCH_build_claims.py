import json, csv, collections
files=[('I','work/teamI/verdicts_r1.jsonl',1),('I','work/teamI/verdicts_r2.jsonl',2),('D','work/teamD/verdicts_r1.jsonl',1),('D','work/teamD/verdicts_r2.jsonl',2)]
cols=['claim_id','team','round','cand_id','topic','fab_id','tool_type','vendor','channel','quantity','value','low','high','unit','uncertainty_type','as_of','source_title','url','date','page_or_figure','quote','quote_en','source_type','provenance','grade','derivation','depends_on','analogue','verifier_status','verifier_notes','correction_class','opened','local_copy']
rows=[]; extra=collections.Counter()
for team,f,rnd in files:
    for line in open(f,encoding='utf-8'):
        line=line.strip()
        if not line: continue
        o=json.loads(line); o['team']=team; o['round']=rnd
        for k in o:
            if k not in cols: extra[k]+=1
        r={c:o.get(c,'') for c in cols}
        for c in cols:
            if isinstance(r[c],(list,dict)): r[c]=json.dumps(r[c],ensure_ascii=False)
        if not r['claim_id']: r['claim_id']='REJ-'+r['cand_id']
        rows.append(r)
ids=collections.Counter(r['claim_id'] for r in rows)
print('rows',len(rows),'dupe ids',[k for k,v in ids.items() if v>1][:20], 'blank ids', sum(1 for r in rows if not r['claim_id']))
print('status',collections.Counter((r['team'],r['verifier_status']) for r in rows))
print('grade',collections.Counter((r['team'],r['grade']) for r in rows if r['verifier_status']!='rejected'))
print('extra keys',extra.most_common(15))
def key(r):
    cid=r['claim_id'] or 'zz'; 
    try: return (r['team'], int(cid.split('-')[-1]))
    except: return (r['team'],10**6)
rows.sort(key=key)
with open('claims.csv','w',newline='',encoding='utf-8') as fh:
    w=csv.DictWriter(fh,fieldnames=cols); w.writeheader(); w.writerows(rows)
