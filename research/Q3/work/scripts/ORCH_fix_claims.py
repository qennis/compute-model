# Orchestrator corrections to claims.csv after the independent check (work/CHECK.md). Run after ORCH_build_claims.py.
import csv
rows=list(csv.DictReader(open('claims.csv',encoding='utf-8'))); cols=list(rows[0].keys())
def note(r,t): r['verifier_notes']=(r['verifier_notes']+' | ORCH (CHECK.md): '+t).strip(' |')
for r in rows:
    c=r['claim_id']
    if c in ('Q3-I-084','Q3-I-085','Q3-I-095','Q3-I-096','Q3-D-085','Q3-D-086','Q3-D-087'):
        r['analogue']='n'; note(r,'analogue flag cleared: a China event (non-AI or non-scanner precedent), not a foreign analogue (CHECK #15).')
    if c=='Q3-I-085':
        r['grade']='C'; note(r,'grade B->C: a single broker note relayed in a prospectus is one secondary (CHECK #15).')
    if c=='Q3-D-004':
        r['value']=r['value'].replace('over 9 quarters','over 8 quarters'); note(r,'2Q24 peak to 2Q26 is 8 quarters (CHECK #26).')
    if c=='Q3-I-025':
        note(r,'the excerpt gives 成新率 80.68%, not 80.39% as an earlier note said (CHECK #30).')
    if c=='Q3-D-085':
        note(r,'firm names (SMIC, Hua Hong Grace, Huali, ASML Shanghai, Applied Materials China, Merck, Red Avenue) are on the second source https://www.dramx.com/News/IC/20220418-31295.html; the 8 days is the time to set up the list (lockdown 28 Mar to mechanism 5 Apr), not to take effect (CHECK #16).')
    if c=='Q3-D-078':
        note(r,'no start date in the source, so no conversion duration can be read from it (CHECK #11).')
    if c=='Q3-D-096':
        note(r,'a plan as of 30 Mar 2021, not an outcome (CHECK #12).')
    if c=='Q3-D-058':
        note(r,'contract deeming clause for a refurbished 200 mm i-line tool; not an observed install time; not used for lags (CHECK #1).')
with open('claims.csv','w',newline='',encoding='utf-8') as f:
    w=csv.DictWriter(f,fieldnames=cols); w.writeheader(); w.writerows(rows)
print('ok',len(rows))
