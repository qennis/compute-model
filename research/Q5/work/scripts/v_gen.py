import json,re,collections
rows=[]
for k in (1,2,3):
    for l in open(f'r{k}_candidates.jsonl'):
        rows.append(json.loads(l))
def norm(s):
    s=s.replace('’',"'").replace('‘',"'").replace('“','"').replace('”','"').replace('–','-').replace('—','-').replace(' ',' ')
    s=s.replace('``','"').replace("''",'"')
    return re.sub(r'\s+',' ',s).strip().lower()
by=collections.defaultdict(list)
for c in rows:
    q=c.get('quote') or ''
    frags=[f.strip(' "\'') for f in re.split(r'\.\.\.|…|\[\.\.\.\]|\s/\s',q)]
    probes=[]
    for f in frags:
        f=norm(f)
        if len(f)<12: continue
        probes.append(f[:45])
        if len(f)>90: probes.append(f[-30:])
    by[c['url']].append([c['cand_id'],probes])
json.dump(by,open('verify/probes.json','w'))
JS="""const N=s=>s.replace(/[‘’]/g,"'").replace(/[“”]/g,'"').replace(/[–—]/g,'-').replace(/``|''/g,'"').replace(/\\s+/g,' ').toLowerCase(),T=N(document.body.innerText);T.length+' '+%s.map(([i,p])=>i.slice(5)+':'+p.map(x=>T.includes(x)?1:0).join('')).join(' ')"""
out={}
for u,v in by.items():
    out[u]=JS%json.dumps(v,ensure_ascii=False)
json.dump(out,open('verify/js.json','w'),ensure_ascii=False)
print(len(out), sum(len(x) for x in out.values()))
