#!/usr/bin/env python3
"""VI: writes research/Q3/idle_tools.csv from verified claims. CIP balances mix kinds 1 and 2 (noted)."""
import csv, os
root = os.path.expanduser('~/mnt/MATCH/research/Q3')
cols=['fab_id','idle_kind','tool_group','measure','low','central','high','as_of','evidence','claim_ids','grade','notes']
R=[]
def r(*v): R.append(dict(zip(cols,v)))
W,Q,U3='warehoused','unqualified','under_utilised'
# kind 1
r('HH_WX',W,'all front-end','count',0,0,0,'2022-08','as-built = EIA design for all front-end rows at acceptance','Q3-I-008','A','snapshot at acceptance only')
r('CRMICRO',W,'all','share',0.10,0.10,0.10,'2023-12','"生产设备均已采购完毕，其中90%的设备已安装"','Q3-I-017','A','basis (count vs value) not stated')
r('CRMICRO',W,'dep_EPI','count',4,4,4,'2023-12','12 epi planned, 8 built, 4 to be accepted separately','Q3-I-015','A','may be bought-not-installed (all tools purchased)')
r('SIEN',W,'etch, deposition, metrology (US)','count','','','','2024Q4','stockpiled tools "some never used operationally", sold to SMIC SN2 (deal 2024Q4-2025Q1)','Q3-I-044','C','pool absorbed; no count; also PST and HW_DG')
r('PST',W,'etch, deposition, metrology (US)','count','','','','2024Q4','as SIEN (CSIS)','Q3-I-044','C','')
r('SMIC_SN',W,'etch, deposition, metrology (transferred)','count','','','','2025-03','transferred tools "installed at SMIC SN2 or on-site awaiting installation"','Q3-I-048','C','kind 1/2 at the receiving fab; transient')
r('NEW_AMS_HUAIAN',W,'all','count',0,'',344,'2023-07','54 main + 290 auxiliary tools at bankruptcy; scanner auctioned; permit kept under 简化管理 (2025-12)','Q3-D-057; Q3-I-096','C','how many tools remain on site is unknown')
r('NEW_DEHUAI',W,'all','count',0,0,57,'2021-08','57 tool sets in fab sold with the site to Rongxin; reused in place from 2022-10','Q3-D-056; Q3-I-095','C','no longer idle after 2022 (permit 重点管理)')
# kind 2 (and CIP mixing kinds 1+2)
r('NEW_SMIC_SHANGHAI_SITE',Q,'all (incl. buildings)','RMB value',16.2,69.0,69.0,'2022-12..2025-12','CIP Shanghai site group (SN+SH+Lingang)','Q3-I-087','A','kinds 1+2 mixed, includes buildings; RMB bn')
r('NEW_SMIC_SHANGHAI_SITE',Q,'all (incl. buildings)','months dwell',17,22,69,'2022..2025','avg CIP / transfers x 12: 17 / 33 / 69 / 22 months (2022-25)','Q3-I-087','A (inputs) / C (ratio)','upper bound')
r('NEW_SMIC_BEIJING_SITE',Q,'all (incl. buildings)','RMB value',14.9,19.7,28.4,'2022-12..2025-12','CIP Beijing site group','Q3-I-088','A','RMB bn; 2023 build-up released in 2024 (SMNC expansion)')
r('SMIC_TJ',Q,'all (incl. buildings)','months dwell',10,23,48,'2022..2025','CIP dwell 10.7/9.8/23.4/48.0 months','Q3-I-089','A (inputs) / C (ratio)','2025 transfers collapsed')
r('SMIC_SZ',Q,'all (incl. buildings)','months dwell',9,12,14,'2022..2025','CIP dwell 9.9/13.9/12.0/8.9 months','Q3-I-089','A (inputs) / C (ratio)','')
r('NEW_ALL_SMIC',Q,'all (incl. buildings)','share',0.24,0.24,0.24,'2025-12','CIP 13.19 / (machinery 40.81 + CIP) US$bn','Q3-I-037; VI_fleet_split.py F','A (inputs) / C (ratio)','upper bound on value in kinds 1+2')
r('NEW_CXMT_ALL',Q,'all (incl. buildings)','share',0.12,0.12,0.35,'2025-12','CIP 31.79 / (machinery 225.71 + CIP) = 0.12; 0.19 at 2024-12 (41.2/(174.4+41.2)); 0.35 at 2023-12 (51.5/(95.8+51.5))','Q3-I-034; Q3-I-032','A (inputs) / C (ratio)','tools leave CIP only after commissioning or trial production')
r('NEW_CXMT_ALL',Q,'all (incl. buildings)','months dwell',6.5,7.2,17.2,'2023..2025','avg CIP / transfers: 17.2 (2023), 6.5 (2024), 7.2 (2025)','Q3-I-049','C','')
r('CXMT_HF',Q,'all (incl. buildings)','RMB value',9.5,9.5,9.5,'2025-12','Hefei Ph1 3.99 + Ph2 5.56 RMB bn CIP','Q3-I-034','A','')
r('CXMT_BJ',Q,'all (incl. buildings)','RMB value',12.0,12.0,12.0,'2025-12','Beijing line CIP RMB 12.00bn, 88% complete','Q3-I-034','A','')
r('NEW_HH_FAB9',Q,'all (incl. buildings)','months dwell',9,20,20,'2024..2025','Fab 9 CIP dwell 9.1 (2024), 20.1 (2025); CIP RMB 13.3bn','Q3-I-091','A (inputs) / C (ratio)','')
r('NEW_HH_GROUP',Q,'all (incl. buildings)','share',0.18,0.18,0.18,'2025-12','CIP 2.08 / (P&M 9.63 + CIP) US$bn','Q3-I-042','A (inputs) / C (ratio)','')
r('NEXCHIP',Q,'equipment only','RMB value',1.39,11.69,11.69,'2022-12..2025-12','待安装设备 1.39 / 5.63 / 9.38 / 11.69 RMB bn','Q3-I-025; Q3-I-093','A','kinds 1+2 (awaiting installation or commissioning)')
r('NEXCHIP',Q,'equipment only','months dwell',2.5,23,28,'2020..2025','2.5-8 months (2020-22) -> 25 / 28 / 23 months (2023-25)','Q3-I-049; Q3-I-093','C','cleanest measure: equipment-only CIP')
r('CANSEMI',Q,'equipment','RMB value',0.51,1.34,5.01,'2023-12..2025-12','在安装设备 0.51 / 5.01 / 1.34 RMB bn','Q3-I-029','A','')
r('NEW_OEM_GLOBAL',Q,'domestic etch, dep, track, CMP, metrology, clean','count',1300,1549,1549,'2024-12..2025-12','year-end inventory units, mainly shipped awaiting acceptance (Piotech 391, Kingsemi 199, Hwatsing 324, Skyverse 324, Mattson 110, ACM 201) + AMEC 1,010 chambers','Q3-I-106','C','worldwide customers; not per fab')
r('NEW_OEM_GLOBAL',Q,'domestic tools','months dwell',3.9,9.8,20.7,'2024..2025','12 x inventory / accepted: Mattson 3.9-4.8 ... Piotech 13-21; stated cycles 2-24 months; ACM trial-run tools 16 months average','Q3-I-079; Q3-I-052; Q3-I-056; Q3-I-065','A (stated) / C (ratio)','upper bound on ship-to-acceptance')
r('NEW_OEM_GLOBAL',Q,'clean/plating (ACM)','count',19,19,19,'2024-09','19 tools shipped 2020-11..2022-09 still unaccepted; 8 process problems','Q3-I-056','A','customers withheld')
r('NEW_OEM_GLOBAL',Q,'deposition (Piotech)','RMB value',10.2,60.9,60.9,'2022-12..2025-09','发出商品 aged >2 years RMB 100m: 10.2 / 17.9 / 36.9 / 60.9 (13% of balance in 2025-09)','Q3-I-051','A','RMB 100m units')
# kind 3
r('NEW_ALL_SMIC',U3,'all (wafer capacity)','share',0.043,0.063,0.25,'2023..2026Q2','utilisation 75% (2023), 85.5% (4Q24), 95.7% (4Q25), 93.7% (2Q26)','Q3-I-038..040','A','~5% held for R&D (Team D)')
r('SMIC_SN',U3,'scanner_ArFi','share',0.47,0.6,0.76,'2024-12','scanners on hand could support 85k FinFET wpm vs ~20k (Dec 2024) to ~45k (end-2025) output','B14; B20 (CSIS)','C','scanner slack at an etch-bound line; not idle in the accounting sense')
r('NEW_CXMT_ALL',U3,'all','share',0.054,0.054,0.146,'2022..2025-06','utilisation 85.45 / 87.06 / 92.46 / 94.63%; "no significant temporarily idle fixed assets"; DDR4 capacity re-assigned','Q3-I-035; Q3-I-036','A','')
r('NEW_HH_GROUP',U3,'all','share',0,0,0,'2025','utilisation 103.8% (4Q25), 106.1% (2025); 8- and 12-inch both >100%','Q3-I-041; Q3-I-092','A','company definition allows >100%')
r('CANSEMI',U3,'all','share',0.036,0.036,0.448,'2023..2025','utilisation 55.23 / 84.79 / 96.38%','Q3-I-028','A','')
r('CRMICRO',U3,'all','share',0.17,0.17,0.17,'2023-10','25k output vs 30k design during acceptance (ramp)','Q3-I-017','A','ramp, not steady state')
r('HLMC_F5',U3,'all','share',0.25,0.25,0.25,'2014-12','75% load during acceptance monitoring','Q3-I-023','A','historic')
r('YMTC',U3,'all','count','','','','2023-06','chairman: legally bought tools cannot get parts (wording: 依法合规买回来的设备连零件也拿不到)','Q3-I-043; Team D D2-101','C','no count; not a statement that tools sit idle')
with open(f'{root}/idle_tools.csv','w',newline='',encoding='utf-8') as f:
    w=csv.DictWriter(f,fieldnames=cols); w.writeheader(); [w.writerow(x) for x in R]
print(len(R),'rows')
