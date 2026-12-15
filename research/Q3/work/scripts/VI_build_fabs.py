#!/usr/bin/env python3
"""VI: writes research/Q3/fabs.csv from verified claims (Q3-I-###), Team D claims (Q3-D-###) and B14 rows.
Values without a source are written as 'unsourced'. B14 rows are priors (grade C/B), cited as B14_fabs.csv.
Row data live in VI_fabs_rows_*.py (split for size)."""
import csv, os, glob
root = os.path.expanduser('~/mnt/MATCH/research/Q3')
cols = ['fab_id','level','name_en','name_zh','owner_group','legal_entity','location','wafer_size','node','product','capacity_wpm_low','capacity_wpm_central','capacity_wpm_high','capacity_as_of','capacity_path','ai_class','ai_evidence','entity_list','huawei_link','foreign_owned','pre_existing_exempt','scanners_central','etch_central','dep_central','idle_summary','claim_ids','grade','notes']
U='unsourced'
R=[]
def r(**k):
    R.append({c:k.get(c,'') for c in cols})
here = os.path.dirname(os.path.abspath(__file__))
for p in sorted(glob.glob(os.path.join(here,'VI_fabs_rows_*.py'))):
    exec(open(p,encoding='utf-8').read())
with open(f'{root}/fabs.csv','w',newline='',encoding='utf-8') as f:
    w=csv.DictWriter(f,fieldnames=cols); w.writeheader(); [w.writerow(x) for x in R]
print(len(R),'rows')
