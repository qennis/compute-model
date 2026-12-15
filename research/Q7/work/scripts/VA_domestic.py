import csv
rd=list(csv.DictReader(open('work/teamC/readiness.csv',encoding='utf-8')))
pj={r['step']:r for r in csv.DictReader(open('work/teamC/projection.csv',encoding='utf-8'))}
def key(step):
    s=step.lower()
    if s.startswith('tsv_etch'): return 'tsv_etch'
    if s.startswith('tsv_liner') or s.startswith('tsv_barrier'): return 'tsv_liner + tsv_barrier_seed'
    if s.startswith('tsv_fill'): return 'tsv_fill'
    if s.startswith('cmp'): return 'cmp'
    if s.startswith('temp_bond') or s.startswith('debond'): return 'temp_bond / debond'
    if s.startswith('thinning'): return 'thinning'
    if s.startswith('dicing'): return 'dicing'
    if 'hybrid d2w' in s: return 'die_bond (hybrid D2W; HBM4E+ only)'
    if s.startswith('die_bond'): return 'die_bond (TC / TC-NCF; mass-reflow placement)'
    if s.startswith('mold'): return 'mold_underfill (MR-MUF)'
    if s.startswith('metrology'): return 'metrology / inspection'
    if s.startswith('test'): return 'test (KGD / stack, burn-in)'
    return ''
# verifier adjustments: (y1 l,c,h, y2 l,c,h, y4 l,c,h, flag)
VA={
 'tsv_etch':((0.1,0.4,0.9),(0.3,0.7,1.0),(0.6,0.9,1.0),'WIDENED/LOWERED: Team C y1 central 0.6 assumes a ~12-month HBM qualification, but no CXMT/HBM TSV-etch qualification is on record, no etch-rate spec is public (Q7-C-095) and AMEC relies on stocked overseas core parts (Q7-C-119). Central 0.4 at +1 yr; high kept for the case that CXMT already runs domestic TSV etch (ChinaTalk opinion, Q7-A-084, C).'),
 'tsv_liner + tsv_barrier_seed':((0.1,0.5,0.9),(0.3,0.75,1.0),(0.6,0.9,1.0),'WIDENED: HBM liner at sampling only (Piotech, Leadmicro); NAURA PVD/ALD in volume but not shown on an HBM line; deposition qualification is the slowest kind (Q7-C-107).'),
 'tsv_fill':((0.2,0.6,0.95),(0.4,0.85,1.0),(0.6,0.95,1.0),'LOW WIDENED: ACM Shanghai is Entity-Listed (Q7-C-120/122) and under HouseSub its tools to key facilities are reached; NAURA high-end TSV ECP only released H1-26.'),
 'cmp':((0.5,0.85,1.0),(0.7,0.95,1.0),(0.9,1.0,1.0),'Kept (best evidence of any step: Hwatsing CMP is a baseline tool on "some domestic HBM and other advanced-packaging lines", lines and count unnamed, Q7-C-027, A). Low widened for Hwatsing subsidiaries\' Entity Listing (Q7-B-118/119) and backlog.'),
 'temp_bond / debond':((0.3,0.7,0.9),(0.5,0.85,1.0),(0.8,0.95,1.0),'Kept; low widened: KingSemi is Entity-Listed (parts), and the domestic temporary adhesive is small-batch (Q7-C-117).'),
 'thinning':((0.1,0.3,0.7),(0.3,0.6,0.9),(0.6,0.85,1.0),'LOWERED: HBM-grade GH300 shipped its first unit H1-26 (sampling); XMC only validating; value share of China thinning <=4-7% (Q7-C-102); first-acceptance lag 9-21 months (Q7-C-022) puts qualification in 2027-28. Team C y1 central 0.5 outruns that. Hwatsing also states its thinning delivery capacity "no longer supports existing orders" and the gap will widen (Q7-C-096, A).'),
 'dicing':((0.05,0.3,0.7),(0.2,0.55,0.85),(0.5,0.8,1.0),'LOWERED: HBM uses stealth/laser dicing (Tongfu lists 2 stealth dicers, Q7-A-008); no verified domestic HBM-grade stealth dicer.'),
 'die_bond (TC / TC-NCF; mass-reflow placement)':((0.0,0.1,0.3),(0.1,0.35,0.6),(0.3,0.6,0.9),'Kept. Conflict kept: PrecixioNext claims the only domestic TCB in volume (CoWoS/EMIB, not HBM; vendor PR, Q7-C-086, C) vs Quick sampling (Q7-C-016, A). If Chinese HBM lines use flux/reflow or TC-CUF (Tongfu text, Q7-A-104, C reading), generic placers (Xinyichang-class, Q7-C-044) may substitute sooner: upside risk, unevidenced at HBM.'),
 'die_bond (hybrid D2W; HBM4E+ only)':((0.0,0.2,0.6),(0.1,0.45,0.8),(0.4,0.75,1.0),'WIDENED: no domestic D2W hybrid bonder at an HBM line; U-Precision zero revenue (Q7-C-103); parity is on paper only (Q7-C-104). Irrelevant to HBM3/3E.'),
 'mold_underfill (MR-MUF)':((0.0,0.05,0.2),(0.05,0.2,0.5),(0.2,0.5,0.8),'Kept. No domestic MR-MUF claim exists; the readiness row is Nextec generic transfer/compression molders (Q7-C-045).'),
 'metrology / inspection':((0.1,0.25,0.5),(0.2,0.4,0.7),(0.35,0.6,0.85),'Kept. Note Tongfu\'s line has 29 inspection/metrology tools for 3k wpm (Q7-A-006): the most numerous group, mostly generic AOI where domestic AOI exists (Tongfu names 格兰达/中科飞测/九纵 as domestic options, Q7-A-088).'),
 'test (KGD / stack, burn-in)':((0.05,0.15,0.4),(0.1,0.35,0.7),(0.4,0.7,0.9),'Slightly lowered: HBM test at development only (Q7-C-052/053).'),
}
C=['step','model_group','vendor','product','readiness','date','qualification_evidence','hbm_named','cxmt_xmc_named','volumes','gap','readiness_grade','readiness_claim_ids','projection_metric','teamC_y1_low','teamC_y1_central','teamC_y1_high','teamC_y2_central','teamC_y4_central','VA_y1_low','VA_y1_central','VA_y1_high','VA_y2_low','VA_y2_central','VA_y2_high','VA_y4_low','VA_y4_central','VA_y4_high','projection_grade','projection_claim_ids','binding_constraint','verifier_flag']
out=[]
for r in rd:
    k=key(r['step']); p=pj.get(k,{}); v=VA.get(k)
    row={'step':r['step'],'model_group':r['model_group'],'vendor':r['vendor'],'product':r['product'],'readiness':r['readiness'],'date':r['date'],'qualification_evidence':r['qualification_evidence'],'hbm_named':r['hbm_named'],'cxmt_xmc_named':r['cxmt_xmc_named'],'volumes':r['volumes'],'gap':r['gap'],'readiness_grade':r['grade'],'readiness_claim_ids':r['claim_ids']}
    if p:
        row.update({'projection_metric':'step-level: '+p['metric'],'teamC_y1_low':p['y1_low'],'teamC_y1_central':p['y1_central'],'teamC_y1_high':p['y1_high'],'teamC_y2_central':p['y2_central'],'teamC_y4_central':p['y4_central'],'projection_grade':'C (derived)','projection_claim_ids':p['claim_ids'],'binding_constraint':p['binding_constraint']})
    if v:
        (a,b,c)=v[:3]; row.update({'VA_y1_low':a[0],'VA_y1_central':a[1],'VA_y1_high':a[2],'VA_y2_low':b[0],'VA_y2_central':b[1],'VA_y2_high':b[2],'VA_y4_low':c[0],'VA_y4_central':c[1],'VA_y4_high':c[2],'verifier_flag':v[3]})
    if 'FOREIGN' in r['step']: row['verifier_flag']='Foreign reference row (not a substitute).'
    out.append(row)
with open('domestic_substitutes.csv','w',newline='',encoding='utf-8') as f:
    w=csv.DictWriter(f,fieldnames=C); w.writeheader(); w.writerows(out)
print(len(out), sum(1 for o in out if not o.get('projection_metric')),'rows without projection:',[o['step'] for o in out if not o.get('projection_metric')])
