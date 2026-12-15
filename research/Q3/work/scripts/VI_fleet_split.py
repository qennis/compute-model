#!/usr/bin/env python3
"""VI (Team I verifier): fleet-split reconciliation for research/Q3/fleet_split.md.
All inputs are verified claim values (Q3-I-###), CTS Appendix E tables (via B14) or comtrade rows; every
assumption that is not sourced is marked ASSUMPTION and graded C in the .md. Run: python3 VI_fleet_split.py"""
import pandas as pd, os
root = os.path.expanduser('~/mnt/MATCH')
FX = 7.15  # RMB per USD, 2025 average (assumption for conversion only)
out = []
def P(*a): 
    s = ' '.join(str(x) for x in a); print(s); out.append(s)

P('== A. Scanners (DUVi), CTS Table 24/33 via B14; Chinese-owned total 312/343/383 ==')
tot = dict(low=383, central=343, high=312)   # denominators paired to give low/high shares
smic_sh = dict(low=25, central=31, high=36)  # CTS Table 30 (SMIC Shanghai, incl. SN), B
cxmt = dict(low=29, central=42, high=53)     # CTS Table 29 (Hefei+Beijing), B
gd = dict(low=3, central=6, high=22)         # CTS Guangdong advanced allocation (PXW, SwaySure), C
cts_adv = dict(low=93, central=122, high=165)  # CTS Table 33 totals (2100i 6 + 2050i 13/15/17 + 1980i 74/101/142), B/C
amb = dict(low=2+0+1, central=6+17+1+3, high=10+27+1+30)  # HLMC_F6 2/6/10, PST 10/17/27 (low 0: CTS calls it legacy), XMC 1, JHICC/other 1/3/30
for k in ('low','central','high'):
    floor = smic_sh[k] + cxmt[k]
    P(f'  {k:7s}: documented SMIC Shanghai+CXMT = {floor:3d} -> share {floor/tot[k]:.3f}; +Guangdong {floor+gd[k]:3d} -> {(floor+gd[k])/tot[k]:.3f}; '
      f'CTS advanced allocation {cts_adv[k]} -> {cts_adv[k]/tot[k]:.3f}; +ambiguous fabs {floor+gd[k]+amb[k]} -> {(floor+gd[k]+amb[k])/tot[k]:.3f}')
# working on AI: SMIC advanced AI share of wafers 0.05/0.10/0.33 (B14/CTS), CXMT HBM share 0.03/0.09/0.17 (B14), Huawei fabs 0.5/0.8/1 (ASSUMPTION)
use = dict(low=(0.05,0.03,0.5), central=(0.10,0.09,0.8), high=(0.33,0.17,1.0))
for k in ('low','central','high'):
    a,b,c = use[k]
    w = smic_sh[k]*a + cxmt[k]*b + gd[k]*c
    P(f'  working-on-AI {k}: {smic_sh[k]}x{a} + {cxmt[k]}x{b} + {gd[k]}x{c} = {w:.1f} scanners -> {w/tot[k]:.3f} of fleet')
P('  CXMT share of documented AI scanners (fleet.logic.ai_hbm_share):',
  ', '.join(f'{k} {cxmt[k]/(cxmt[k]+smic_sh[k]+gd[k]):.2f}' for k in ('low','central','high')),
  '| cross (low CXMT vs high others):', f'{cxmt["low"]/(cxmt["low"]+smic_sh["high"]+gd["high"]):.2f}', f'{cxmt["high"]/(cxmt["high"]+smic_sh["low"]+gd["low"]):.2f}')

P('\n== B. Dutch litho vintages vs CTS (A3, 2019-25) ==')
a3 = pd.read_csv(f'{root}/trade_data/out/A3_litho_from_NL.csv'); a3 = a3[pd.to_numeric(a3.year, errors='coerce').between(2019, 2025)]
for c in ['implied_immersion_Pi70_Pd10','implied_immersion_Pi75_Pd12','implied_immersion_Pi85_Pd20']:
    P(f'  A3 {c}: {a3[c].astype(float).sum():.0f}')
P('  CTS Table 25 Chinese-owned 2019-25 (sum of annual quantiles): 280/301/328; + foreign-fab share ~6% (B14) -> ~298/321/349 same universe')

P('\n== C. Hua Hong Wuxi Fab 7 whole-fab table (Q3-I-001..007), as built, 65k wpm 12-inch ==')
hh = {1:4,2:3,3:2,4:24,5:14,6:52,7:5,8:14,9:1,10:3,11:9,12:19,13:28,14:6,15:22,16:5,17:29,18:12,19:17,20:28,21:2,22:2,23:4,24:6,25:14,26:8,27:7,28:3,29:4,30:1,
      31:16,32:3,33:11,34:1,35:5,36:21,37:9,38:8,39:17,40:3,41:7,42:4,43:3,44:3,45:31,46:26,47:15,48:30,49:30,50:1,51:2,52:6,53:9,54:1,55:2,56:4,57:2,58:3,59:1,60:5,
      61:3,62:3,63:17,64:5,65:1,66:16,67:8,68:16,69:1,70:2,71:18,72:1}
backend = {1,2,3,41,42,43,48,49,61,66,72}   # thinning, backside metal, tape, dicing, probers, packing, manual visual, ENEPIG
fe = sum(v for k,v in hh.items() if k not in backend)
groups = {'scanner':[19],'track':[36],'dry_etch':[9,10,13,23,25,33,35],'dep_CVD':[11,12,29,46],'dep_furnace':[6],'dep_PVD':[2,7,24,26,27,34],'dep_EPI':[37],
          'implant':[15,16,39],'CMP':[20],'clean_wet_strip':[5,8,14,30,32,40,44,45,47],'thermal':[4,17,18,22,31,38],'metrology_inspection':[50,51,52,53,54,55,56,57,58,59,60,62,63,64,65,67,68,69,70,71]}
P(f'  all 72 rows {sum(hh.values())} units; front-end (excl. backside/probe/pack rows) {fe} units = {fe/65:.1f} per k wpm')
for g,rows in groups.items():
    n = sum(hh[r] for r in rows); P(f'  {g:22s} {n:4d}  per scanner {n/17:.2f}  per k wpm {n/65:.2f}')
P('  (rows 22 and 30 have a missing digit in the text layer; taken as 2 and 1)')

P('\n== D. Equipment value located at AI fabs (etch/deposition proxy; no tool counts exist) ==')
# Verified: CXMT gross machinery RMB 225.71bn 2025-12 (Q3-I-034); SMIC machinery cost US$40.81bn 2025-12 (Q3-I-037);
# Hua Hong plant&machinery US$9.63bn (Q3-I-042); Nexchip machinery net RMB 21.26bn 2022 (Q3-I-025) + transfers 2023-25 1.67+3.20+5.49 (Q3-I-093)
cx = 225.71/FX; smic = 40.81; hhg = 9.63; nx = (26.36 + 1.67 + 3.20 + 5.49)/FX
# ASSUMPTIONS (grade C): SMIC advanced (SN1/SN2) share of SMIC machinery; YMTC, HLMC (Fab5/6), others; Huawei-linked fabs
sn_share = dict(low=0.25, central=0.35, high=0.45)
ymtc = dict(low=25, central=20, high=15)       # US$bn; phase 1 RMB 81.58bn total investment (Q3-I-103) + phase 2; low/high paired to bound the share
hlmc = dict(low=12, central=9, high=6)
others = dict(low=40, central=30, high=20)      # CanSemi, GTA, CR Micro, Yandong, JHICC, SiEn, PST, XMC, Zengxin, Silan, Wingtech...
hw = dict(low=1, central=4, high=10)            # PXW, SwaySure, Huawei Dongguan (no document)
for k in ('low','central','high'):
    ai = cx + smic*sn_share[k] + hw[k]
    tot_ = cx + smic + hhg + nx + ymtc[k] + hlmc[k] + others[k] + hw[k]
    P(f'  {k:7s}: AI = CXMT {cx:.1f} + SN {smic*sn_share[k]:.1f} + Huawei-linked {hw[k]} = {ai:.1f} US$bn of {tot_:.1f} -> {ai/tot_:.3f}')

P('\n== E. Flow check, 2025: company capex vs China equipment imports (where the sum-of-fabs fails) ==')
d = pd.read_csv(f'{root}/trade_data/clean/comtrade_tl.csv', dtype={'hs_code':str})
c = d[(d.reporter=='CHN')&(d.flow=='M')&(d.freq=='A')&(d.hs_code.str.startswith('8486'))].copy(); c['year']=c.period.astype(str).str[:4]
imp = c.groupby('year').value_usd.sum()/1e9
fe_imp = c[c.hs_code.str.startswith('84862')].groupby('year').value_usd.sum()/1e9
P('  China 8486 imports US$bn:', ', '.join(f'{y} {v:.1f}' for y,v in imp.items()), '| front-end 84862x:', ', '.join(f'{y} {v:.1f}' for y,v in fe_imp.items()))
cip_add = {'SMIC (CIP additions, all sites)':8.10, 'CXMT (3 lines CIP additions RMB 32.89bn)':32.89/FX, 'Hua Hong (CIP additions)':1.46,
           'Nexchip (equipment awaiting install additions RMB 7.79bn)':7.79/FX}
s = sum(cip_add.values())
for k,v in cip_add.items(): P(f'  {k}: {v:.2f}')
P(f'  four listed producers 2025 capex-type additions {s:.1f} US$bn vs 2025 imports {imp["2025"]:.1f} (8486) / {fe_imp["2025"]:.1f} (front-end) -> {s/imp["2025"]:.2f} / {s/fe_imp["2025"]:.2f}')
ai_add = 40.97/FX + 32.89/FX
P(f'  AI-located additions upper bound (SMIC Shanghai site group RMB 40.97bn incl. Lingang + CXMT RMB 32.89bn) {ai_add:.1f} US$bn -> {ai_add/imp["2025"]:.2f} of 8486 imports')

P('\n== F. Idle pools (kinds 1+2 by value; kind 3 by utilisation) ==')
for name, cip, mach in [('SMIC 2025 (US$bn)',13.19,40.81),('CXMT 2025 (RMB bn)',31.79,225.71),('Hua Hong 2025 (US$bn)',2.08,9.63),('Nexchip 2025 equipment only (RMB bn)',11.69,26.36+1.67+3.20+5.49)]:
    P(f'  {name}: CIP {cip} / (machinery {mach:.2f} + CIP) = {cip/(cip+mach):.3f}')
P('  (SMIC/CXMT/Hua Hong CIP includes buildings -> upper bounds; Nexchip is equipment-only and machinery is approximated from 2022 gross + later transfers)')
pool = {'Piotech (2025, tools)':391,'Kingsemi (2025, tools)':199,'Hwatsing (2025, tools)':324,'Skyverse (2025, tools)':324,'Mattson (2025, tools)':110,'ACM (2024, tools)':201}
P('  Domestic-OEM year-end inventory (mainly shipped-awaiting-acceptance), all customers:', pool, 'sum', sum(pool.values()), '+ AMEC 1,010 chambers (2025)')
for name, u in [('SMIC 2Q26',0.937),('SMIC 4Q25',0.957),('SMIC 2023 annual',0.75),('CXMT 1H25',0.9463),('Hua Hong 2025',1.061),('CanSemi 2025',0.9638)]:
    P(f'  kind-3 slack {name}: {max(0,1-u):.3f}')
open(f'{root}/research/Q3/work/teamI/VI_fleet_split_out.txt','w').write('\n'.join(out)+'\n')
