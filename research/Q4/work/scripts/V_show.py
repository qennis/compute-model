import json,glob,sys
ids=set(sys.argv[1].split(',')) if len(sys.argv)>1 else None
for f in sorted(glob.glob('work/r*/candidates.jsonl')):
    for l in open(f):
        if not l.strip(): continue
        d=json.loads(l)
        if ids and d['cand_id'] not in ids and d['cand_id'].split('-')[0] not in ids: continue
        print(f"{d['cand_id']}|{d.get('proposed_grade')}|{d.get('chip_model','')}|v={d.get('value')} [{d.get('low')},{d.get('high')}] {d.get('unit')}|Q:{str(d.get('quantity'))[:150]}|QUOTE:{str(d.get('quote'))[:260]}|pg:{d.get('page_or_figure','')}|url:{d.get('url','')[:90]}")
