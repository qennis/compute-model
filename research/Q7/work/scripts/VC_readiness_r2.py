#!/usr/bin/env python3
"""Team C verifier: build round-2 readiness.csv = round-1 rows (VC_readiness_rows*.tsv) updated with round-2 claims."""
import csv, os, glob
d = os.path.dirname(os.path.abspath(__file__))
H = ['step','model_group','vendor','product','readiness','date','qualification_evidence','hbm_named','cxmt_xmc_named','volumes','gap','grade','claim_ids']
rows = []
for f in sorted(glob.glob(d + '/VC_readiness_rows*.tsv')):
    for l in open(f):
        if l.strip(): rows.append(dict(zip(H, l.rstrip('\n').split('\t'))))
def upd(step, vend, **kw):
    hit = [r for r in rows if r['step'] == step and r['vendor'].startswith(vend)]
    assert len(hit) == 1, (step, vend, len(hit))
    r = hit[0]
    for k, v in kw.items():
        if k.endswith('_add'): r[k[:-4]] = (r[k[:-4]] + '; ' + v) if r[k[:-4]] else v
        else: r[k] = v
upd('tsv_etch','AMEC', qualification_evidence_add='Primo TSV launched 2010 (CIS/MEMS/WLP); H1-26 packaging new orders up strongly (no number)', gap_add='Depends on OVERSEAS core parts, buffered by strategic stocking (IR 2026-08): output exposed to a parts cut after the buffer', claim_ids_add='Q7-C-118;Q7-C-119;Q7-C-135')
upd('tsv_fill','ACM', vendor='ACM Shanghai 盛美上海 (Entity-Listed 2 Dec 2024 per own filings; controlling shareholder ACM Research Inc., US)', volumes_add='2,000 ECP plating chambers delivered (milestone, all ECP types, H1-26); Gartner plating 9.6% global (#2); backlog RMB 17.07bn all products (2026-09-29)', gap_add='Ultra ECP 3d spec: void-free Cu at AR >10:1; ACM itself needs licences for EAR items (parts exposure)', claim_ids_add='Q7-C-120;Q7-C-122;Q7-C-123;Q7-C-124;Q7-C-121')
upd('cmp','Hwatsing', volumes_add='CMP backlog 307 units (2026-05-31); capacity 300/yr, >400/yr by 2028; China CMP market share (revenue/SEMI) 1.05% 2018 -> 6.12% 2019 -> 12.64% 2020; 2 CMP to CXMT parent 睿力 in 2020', cxmt_xmc_named='yes (front end): CXMT and XMC named among customers with high Hwatsing CMP share (unquantified); 睿力 bought 2 CMP in 2020', claim_ids_add='Q7-C-100;Q7-C-101;Q7-C-109;Q7-C-110;Q7-C-111;Q7-C-112')
upd('thinning','Hwatsing', readiness='production (GP300/GM300; batch orders since 2025); sampling (GH300; validation at XMC)', cxmt_xmc_named='XMC (新芯股份) named: thinning under validation (2026-06)', volumes='>20 thinning units shipped cumulatively (mid-2026); backlog 39 units + >60 intent orders (2026-05-31); max output ~72/yr (+30/yr planned Shanghai); line revenue RMB 30.65m (2024), 121.0m (2025), 92.3m (Q1-26); value share of China thinning market <=4.0% (2025) to <=7.4% (2026 run-rate), upper bounds', gap='Vendor claims <5 um stack thinning, TTV <0.2 um; no WPH; capacity-bound (72/yr vs ~520-620 grinder imports/yr)', claim_ids_add='Q7-C-096;Q7-C-097;Q7-C-098;Q7-C-099;Q7-C-102')
upd('die_bond (hybrid D2W)','NAURA', gap='On paper (U-Precision filing) Qomola HPD30 = BESI-class: align <100 nm, bond <500 nm, 2000 UPH dry cycle; no field data', claim_ids_add='Q7-C-104')
upd('die_bond (hybrid D2W)','U-Precision', vendor='U-Precision 华卓精科 (STAR applicant); Maxwell 迈为', readiness='sampling (U-Precision D2W: customer validation, zero revenue at 2026-06-30); development (Maxwell)', qualification_evidence='U-Precision D2W at 公司AB and Huajin (validation); W2W hybrid small-batch; fusion/D2W backlog RMB 182m; Maxwell own IR silent', volumes='zero D2W revenue; China wafer-bonding market 2025: Piotech bonding 8.28% + U-Precision 3.39% = 11.67% (QY, revenue)', gap='Vendor table: UP D2W HBS align <100 nm, bond <300 nm, 2000 UPH dry cycle vs ASMPT >1000 UPH', grade='A (B for spec/market tables)', claim_ids_add='Q7-C-103;Q7-C-104;Q7-C-106')
upd('die_bond (TC/TC-NCF)','PrecixioNext', gap_add='SEMI-China listing: ±1 um@3σ, 300 N, multi-layer die stacking; no UPH', claim_ids_add='Q7-C-132')
upd('metrology/inspection','Skyverse', volumes_add='China inspection+metrology share 0.35% (2018) -> 1.74% (2020); Tongfu, JCET, Huatian named customers (2023 prospectus, general packaging)', claim_ids_add='Q7-C-113;Q7-C-114')
upd('test','Jingzhida', gap_add='Advantest 61% of $2.1B global memory-tester market CY25 (A)', claim_ids_add='Q7-C-133')
new = [
['tsv_barrier_seed','hbm_depo','Wuxi Shangji 无锡尚积 (being acquired by Piotech)','PVD for TSV/TGV Cu seed (AR >=15:1)','sampling (memory advanced-packaging PVD shipped to customer)','2026-10-15','Shipped to customer site; no acceptance or customer named','no','no','none','vendor claim AR >=15:1','A','Q7-C-127'],
['cmp (consumable)','unmodelled','Dinglong 鼎龙; Anji 安集','TSV CMP slurry and pads','qualified (Dinglong TSV slurry); production (Anji TSV/hybrid-bond slurries, first-choice at domestic customers)','2026-09','Issuer replies on investor platforms; customers unnamed','asked, not confirmed','asked, not confirmed','none','consumables not the binding constraint for CMP','A','Q7-C-116;Q7-C-128'],
['temp_bond (consumable)','unmodelled','Phichem 飞凯材料','Temporary bonding adhesive','sampling (most customers validating; some passed; small-batch orders)','2026-08-28','Issuer reply; CXMT not addressed','no','no','small-batch','adhesive lags the domestic temp-bond tool; foreign adhesives (US/JP) may bind first','A','Q7-C-117'],
['bump (consumable)','unmodelled','Aisen 艾森','Packaging photoresist (bump/RDL/TSV); HBM TSV plating additive','production (photoresist); undisclosed (TSV additive)','2026-09-22','Issuer replies; declined to give additive status','asked','no','none','n/a','A','Q7-C-129'],
['die_bond (TC, FOREIGN reference)','hbm_bond','Hanmi 한미반도체 (KR)','TC bonder','installed at a Chinese memory maker (2024); CXMT attribution disputed','2024; 2025-06; 2026-09','Seoul Economic: multiple TCBs to a Chinese memory-chip company in 2024; SemiAnalysis via Ajunews: to CXMT; Hanmi via thebell: CXMT not a customer','yes','CXMT (disputed)','"multiple" units','CXMT HBM3E likely stacks on stockpiled Korean TCBs; no domestic TCB on an HBM line','C','Q7-C-090;Q7-C-130;Q7-C-131'],
]
for r in new: rows.append(dict(zip(H, r)))
out = d + '/../teamC/readiness.csv'
with open(out, 'w', newline='') as fo:
    w = csv.DictWriter(fo, fieldnames=H); w.writeheader(); w.writerows(rows)
print(len(rows), 'rows ->', out)
