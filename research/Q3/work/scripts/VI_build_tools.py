#!/usr/bin/env python3
"""VI: writes research/Q3/tools_by_fab.csv. CTS scanner rows are taken from B14_fabs.csv / CTS Appendix E tables
(cited as CTS T24/T29-T33/T40 via B14); everything else from verified Q3-I claims."""
import csv, os
root = os.path.expanduser('~/mnt/MATCH/research/Q3')
cols=['fab_id','tool_type','vendor','vendor_country','count_low','count_central','count_high','unit','status','as_of','claim_ids','grade','derivation','notes']
R=[]
def r(*v):
    R.append(dict(zip(cols,v)))
CTS='CTS Appendix E via B14_fabs.csv'
# --- scanners (CTS) ---
r('SMIC_SN','scanner_ArFi','ASML (NXT:1980i 19/24/28; NXT:2050i 6/7/8)','NL',25,31,36,'tools','installed (cumulative imports)','2026Q1',f'{CTS} (Table 24/30)','B','','CTS "SMIC Shanghai" includes SMIC_SH; assumes no NXT:1980i after 2023; forum ledger + SemiAnalysis')
r('CXMT_HF','scanner_ArFi','ASML (NXT:1980i, 5 NXT:2100i, 2 NXT:2050i)','NL',19,32,42,'tools','installed','2026Q1',f'{CTS} (Table 29)','B','','12 NXT:1980i foundations delivered + 13 on order (Jiufu); prospectus capital stock implies 39 (CTS)')
r('CXMT_BJ','scanner_ArFi','ASML (8 NXT:1980i foundations; 1 2050i, 1 2100i central)','NL',8,10,15,'tools','installed','2026Q1',f'{CTS} (Table 29)','B','','')
r('NEW_CXMT_ALL','scanner_ArFi','ASML (NXT:1980i 20/33/44; 2050i 3; 2100i 6)','NL',29,42,53,'tools','installed','2026Q1',f'{CTS} (Table 24)','B','','')
r('CXMT_HF','scanner_ArF_dry','ASML NXT:1470 / NXT:870 (foundations)','NL',24,24,'','tools (foundations delivered, lower bound on dry/KrF)','installed','2025',f'{CTS} (Table 40, Jiufu)','B','','')
r('CXMT_BJ','scanner_ArF_dry','ASML NXT:1470 / NXT:870 (foundations)','NL',10,10,'','tools (foundations, lower bound)','installed','2025',f'{CTS} (Table 40)','B','','')
r('PXW','scanner_ArFi','ASML NXT:1980i (allocation)','NL',3,6,22,'tools','allocation, not observed','2026Q1',f'{CTS} (Guangdong advanced allocation)','C','Guangdong 1980i-priced imports 32/41/54 less PST 10 foundations','shared PXW + SWAYSURE; do not add to SWAYSURE')
r('PST','scanner_ArFi','ASML NXT:1980i (foundations)','NL',10,17,27,'tools','installed (10) / ordered (17 outstanding, model unknown)','2025',f'{CTS} (Table 40)','B','low = 10 delivered; central = midpoint (B14)','')
r('PST','scanner_ArF_dry','ASML NXT:870 (5), XT:400 (1) foundations','NL',6,6,'','tools (foundations)','installed','2025',f'{CTS} (Table 40)','B','','')
r('HLMC_F6','scanner_ArFi','ASML (1 NXT:1980i, 1 NXT:2050i, 4 unknown DUVi)','NL',2,6,10,'tools','installed','2026Q1',f'{CTS} (Table 32)','C','','inside CTS Shanghai-other 5/19/49')
r('XMC','scanner_ArFi','ASML NXT:1980i (foundation)','NL',1,1,1,'tools','installed','2025',f'{CTS} (Table 40)','B','','+4 XT:860 dry foundations')
r('SMIC_BJ','scanner_ArFi','ASML NXT:1980i','NL',6,9,12,'tools','installed','2026Q1',f'{CTS} (Table 30)','B','','Beijing residual 32/46/64 unassigned (may be SMIC_BJ/SMIC_JC)')
r('SMIC_TJ','scanner_ArFi','ASML','NL',0,0,0,'tools','installed','2025',f'{CTS} (Table 40)','B','','7 scanner foundations, none immersion')
r('YMTC','scanner_ArFi','ASML (incl. NXT:2050i 5/7/9)','NL',30,45,60,'tools','installed','2026Q1',f'{CTS} (Tables 28, 31) via B14','C','B14 reading of Hubei residual 32/41/54 + 2050i; upper bound for YMTC/XMC/Chuxing cluster','only the 2050i count is a CTS fab estimate')
r('JHICC','scanner_ArFi','ASML','NL',1,3,30,'tools','allocation','2026Q1',f'{CTS} (Table 32/33)','C','other-provinces advanced allocation','')
r('NEW_ALL_CN','scanner_ArFi','ASML NXT:1980i (other Jiufu-listed fabs: Shanghai #1 5, #2 5, UNT 1, NAURA N8 1, Jihai 1, Guangzhou #2 1, Chengdu 1)','NL',15,15,'','tools (foundations, floor)','installed','2025',f'{CTS} (Table 40)','B','','anonymous sites may overlap SMIC/Hua Hong')
r('NEW_ALL_CN','scanner_ArFi','ASML (unallocated Chinese-owned residual)','NL',120,165,220,'tools','installed (location unknown)','2026Q1','B14_fabs.csv (343 less attributed rows)','C','343 minus fab rows (rows overlap; approximate)','includes 29/45/69 NXT:1970i and older')
r('NEW_ALL_CN','scanner_ArFi','ASML (all Chinese-owned fabs)','NL',312,343,383,'tools','imported 2012-2026Q1 (not net of retirements)','2026Q1',f'{CTS} (Table 24/25); Q3-I-045','B','','Dutch vintages 2019-25 implied immersion 197/348/406 (A3) vs CTS 280/301/328 Chinese-owned (+~6% foreign)')
for fid,l,c,h in [('SAMSUNG_XA',7,11,17),('SKH_WX',22,32,44),('SKH_DL',6,8,11),('UMC_XM',2,4,6)]:
    r(fid,'scanner_ArFi','ASML','NL',l,c,h,'tools','installed','2026Q1',CTS if fid!='UMC_XM' else 'B14 arithmetic','C','' if fid!='UMC_XM' else 'capacity x ~18 exposures / 145k per tool-month','excluded (foreign)')
# --- HH_WX whole-fab table ---
H='Q3-I-001..007 (acceptance report 2022, 表2-2)'
for tt,v,ctry,n,unit,notes in [('scanner_all','ASML NXT/XT, Nikon S3xx','NL/JP',17,'tools','immersion vs dry not split; ~5 immersion per CTS Jiangsu allocation (B14)'),
 ('track','TEL ACT12/Lithius (by model name)','JP',21,'tools',''),
 ('etch_unspecified','Lam Kiyo/2300/Syndion/Coronus/Flex, TEL Vigus/SCCM (by model name)','US/JP',66,'tools','dielectric 9-20, conductor 46-57 (split not stated; Lam Flex rows may be dielectric)'),
 ('dep_CVD','AMAT Producer/Ultima/Centura, Lam Speed/Vector/C3 (by model name)','US',58,'tools','plus 52 deposition furnaces (FORMULA/INDY, Kokusai) not counted here'),
 ('dep_unspecified','Kokusai/TEL furnaces (FORMULA/INDY Plus)','JP',52,'tools','furnace deposition SiN/SiO2/poly'),
 ('dep_PVD','AMAT Endura, Lam/Novellus Sigma/Extensa (by model name)','US',30,'tools',''),
 ('dep_EPI','AMAT Centura / Intrepid','US',9,'tools',''),
 ('implant','AMAT VIISta, Axcelis Purion, SEN/others','US/JP',44,'tools','22 high-current, 5 high-energy, 17 medium-current'),
 ('CMP','AMAT Reflexion, Ebara','US/JP',28,'tools',''),
 ('clean','Screen, ACM Ultra-C, Lam DV, TEL (by model name)','JP/US/CN',90,'tools','wet etch/strip/clean rows 5,8,14,30,32,40,44,45,47'),
 ('thermal','Kokusai INDY, AMAT Vantage/Helios/SLD, Centura ACP','JP/US',91,'tools','anneal/oxidation/bake/RTP'),
 ('metrology','KLA, Hitachi, Onto, Nova, ASML YieldStar (by model name)','US/JP/IL/NL',107,'tools','metrology + inspection rows 50-71; excludes 60 probers')]:
    r('HH_WX',tt,v,ctry,n,n,n,unit,'installed (as built = EIA design)','2022-08',H,'A','sum of 表2-2 rows (VI_fleet_split.py section C)' ,notes)
r('HH_WX','all_tools','all','mixed',615,615,615,'tools (front-end rows)','installed','2022-08',H,'A','718 units in 72 rows less back-end/probe/packing rows','9.5 tools per k wpm at 65k wpm; etch/scanner 3.9')
# --- other counts ---
r('CRMICRO','dep_EPI','not stated','',8,8,12,'tools','installed 8 of 12 planned; 4 deferred','2023-12','Q3-I-015','A','','')
r('CRMICRO','all_tools','not stated','',66,66,66,'tools added vs EIA (also 3 removed, 6 deferred)','installed','2023-12','Q3-I-016','A','','Table 11 body blank: no per-type counts')
r('YMTC','all_tools','not stated','',2000,2000,2000,'tool sets (process + ancillary), phase 1','planned (EIA)','2019-10','Q3-I-103','A','','for 100k wpm phase 1; process tools a subset')
# --- explicit gaps for AI fabs ---
for fid in ['SMIC_SN','CXMT_HF','CXMT_BJ','PXW','SWAYSURE','CXMT_SH','HLMC_F6','PST','SIEN','XMC']:
    for tt in ['etch_unspecified','dep_unspecified','track','metrology']:
        r(fid,tt,'all','','','','','tools','no public count','2026-10','Q3-I-009; Q3-I-012; Q3-I-019; Q3-I-024; Q3-I-102; Q3-I-104 (redaction pattern)','unsourced','', 'no public count: EIA/acceptance tables withheld (商业秘密/涉密) or no document; OEM filings anonymise customers')
r('SMIC_SN','track','all','',25,'',45,'tools (derived bound)','derived','2026Q1','HH_WX ratio Q3-I-002 x CTS scanners','C','scanners 25/31/36 x tracks-per-scanner 1.0-1.24 (HH_WX 21/17); wide','illustrative only; mature-fab ratio applied to an advanced fab')
# --- countrywide customs ---
r('NEW_ALL_CN','etch_unspecified','all origins (2025: JP 26%, US 18%, MY 17%, DE 11%, KR 9%, TW 9%)','mixed',10571,10571,10571,'customs units (84862041), 2019-25 cumulative','imported','2025-12','Q3-I-013','B','','unit values US$0.01-9m: modules/parts mixed with tools; incl. foreign fabs')
r('NEW_ALL_CN','dep_unspecified','all origins (SG 53-56% of CVD value 2023-25)','mixed',17210,17210,17210,'customs units (84862021/22/29), 2019-25 cumulative','imported','2025-12','Q3-I-014','B','ex one NLD-2019 unit error','not tools')
# --- OEM (global, per vendor) ---
O='NEW_OEM_GLOBAL'
r(O,'etch_dielectric','AMEC CCP','CN',5000,5000,'','reaction chambers (cumulative installed, worldwide)','installed','2025-12','Q3-I-060; Q3-I-066','A','','>2,800 (2023), >4,000 (2024), >5,000 (2025); >1,000 shipped in 2025')
r(O,'dep_CVD','Piotech','CN',3400,3400,'','reaction chambers (cumulative shipped, worldwide)','shipped','2025-12','Q3-I-083','A','','~100 production lines; ~2.85 chambers per platform (C)')
r(O,'dep_PVD','NAURA','CN',1000,1000,'','tools (cumulative delivered)','delivered','2025-12','Q3-I-067','A','','NAURA vertical furnaces >1,000; NAURA etch also passed 1,000 earlier (no date)')
for v,tt,n,yr,cid in [('Piotech','dep_CVD',391,'2025-12','Q3-I-071'),('AMEC (chambers, etch+MOCVD+LPCVD)','etch_unspecified',1010,'2025-12','Q3-I-069'),('Kingsemi','track',199,'2025-12','Q3-I-070'),('Hwatsing','CMP',324,'2025-12','Q3-I-072'),('Skyverse','metrology',324,'2025-12','Q3-I-073'),('Mattson','etch_unspecified',110,'2025-12','Q3-I-074'),('ACM','clean',201,'2024-12','Q3-I-086')]:
    r(O,tt,v,'CN' if v!='Mattson' else 'CN/US (Mattson HQ Fremont, Beijing-owned)',n,n,n,'tools in year-end inventory (mainly shipped awaiting acceptance; AMEC = chambers)','shipped, not accepted (kind 2 at customers)',yr,cid,'A','','worldwide customers, not per fab')
# --- tenders (8-inch/specialty bias) ---
r('NEW_MULTI','etch_unspecified','domestic 40 of ~80 awards','CN',80,80,80,'tender awards (5 unnamed fabs, H1 2022)','awarded','2022-06','Q3-I-101','C','40 / 0.50','12-inch fabs mostly skip public tender; imported refurbished etch inside "domestic" (source caveat)')
r('NEW_MULTI','dep_unspecified','domestic 30 of ~97 awards','CN',97,97,97,'tender awards (5 fabs, H1 2022)','awarded','2022-06','Q3-I-101','C','30 / 0.31','')
r('NEW_MULTI','etch_unspecified','NAURA','CN',42,42,42,'tender awards 2021 (Jita, Hua Hong and others)','awarded','2021','Q3-I-099','C','','plus 28 deposition, 24 thermal')
r('NEW_MULTI','CMP','Hwatsing vs AMAT/Ebara','CN/US/JP',181,181,181,'tenders 2019-21 at YMTC, HH Wuxi, Huali, Jita (38/82/61); Hwatsing won 8/33/27','awarded','2019-2021','Q3-I-084','A','38+82+61','')
r('NEW_MULTI','dep_CVD','Piotech share','CN','','16.65%','','share of PECVD machines tendered by YMTC, Huali, HH Wuxi, GTA 2019-20','awarded','2019-2020','Q3-I-054','A','','')
# --- HBM back end (B21, implied) ---
for tt,v,l,h in [('hbm_TSV_etch','Lam, AMAT, KLA/SPTS; AMEC, NAURA',2,10),('hbm_other','deposition (AMAT, Lam; NAURA, Piotech)',2,10),('hbm_other','plating (Lam Sabre 3D, ACM)',2,8),('hbm_other','CMP (AMAT, Ebara, Hwatsing)',2,8),('hbm_thinning','DISCO, Accretech; Hwatsing',3,15),('hbm_other','temporary bond/debond (EVG, SUSS, TEL; Kingsemi)',2,8),('hbm_bonding','Hanmi, ASMPT, Hanwha, Shinkawa; PrecixioNext',20,100),('hbm_other','metrology (KLA, Onto, Camtek; Skyverse)',10,40)]:
    r('CXMT_HBM_BE',tt,v,'mixed',l,'',h,'tools (implied, not observed)','implied','2026','B21_tools.csv','C','from 10-60k HBM wpm and per-tool throughput (B21)','no observed count; CXMT filings show no HBM line')
with open(f'{root}/tools_by_fab.csv','w',newline='',encoding='utf-8') as f:
    w=csv.DictWriter(f,fieldnames=cols); w.writeheader(); [w.writerow(x) for x in R]
print(len(R),'rows')
