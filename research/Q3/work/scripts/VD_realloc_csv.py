#!/usr/bin/env python3
"""Team D verifier: writes research/Q3/reallocation.csv (one row per channel / sub-row). Values: sourced where a claim supports
them, otherwise the model's current value marked 'unsourced (model value kept)' in notes."""
import csv
K = "unsourced (model value kept)"
cols = ["channel","model_rows","reach_low","reach_central","reach_high","lag_q_low","lag_q_central","lag_q_high",
        "ramp_q_low","ramp_q_central","ramp_q_high","ceiling_low","ceiling_central","ceiling_high","derate_or_yield",
        "evidence_china","evidence_analogue","grade","binding_constraint","notes"]
R = []
def row(**k): R.append({c: k.get(c, "") for c in cols})
row(channel="mix_logic",
    model_rows="realloc.mix.reach; realloc.mix.lag_q; realloc.mix.ramp_q; realloc.mix.ceiling; fleet.logic.ai_use_share; fleet.logic.ai_use_growth_q",
    reach_low=0.3, reach_central=0.8, reach_high=1.0, lag_q_low=0, lag_q_central=0, lag_q_high=2,
    ramp_q_low=1, ramp_q_central=2, ramp_q_high=4, ceiling_low=0, ceiling_central=1, ceiling_high=1,
    derate_or_yield="none (same tools, same node); AI dies on N+2/N+3 carry their own yield (N+3/N+4 ~20%, Q3-D-029)",
    evidence_china="Q3-D-001; Q3-D-003; Q3-D-004; Q3-D-005; Q3-D-007; Q3-D-008; Q3-D-010; Q3-D-029; Q3-D-034; Q3-D-035; Q3-D-037; Q3-D-067; Q3-D-068; Q3-D-069; Q3-D-070",
    evidence_analogue="Q3-D-036; Q3-D-080; Q3-D-081; Q3-D-082",
    grade="C (lag, ramp); reach and ceiling unsourced",
    binding_constraint="SMIC's stated allocation rule (contracted and strategic customers first, not the highest bidder); N+2 shared by at least seven AI designers plus phone SoCs; AI not a reported line; no idle wafer capacity (utilisation 93.7-95.7%, 5% held for R&D)",
    notes=f"reach: {K} (0.3/0.8/1.0); ceiling: {K} (0/1/1). lag: was 0/1/4, now 0/0/2: Ascend already prioritised over Kirin in one facility by Feb 2024 (Q3-D-035), SMIC refilled lost advanced demand with other customers starting the next quarter (Q3-D-068); high end 2 = new-product qualification (910C samples to targeted volume ~2 q, Q3-D-037). ramp: was 0/2/6, now 1/2/4: SMIC FinFET/28nm revenue back above pre-shock level 2 q after the trough, new high after 4 (Q3-D-068, revenue not wafers); largest one-quarter application-mix move 7.1 pp of revenue (Q3-D-004); analogues TSMC MCU +60% in 2-3 q (Q3-D-036), UMC 22/28nm share +4 pp in 1 q, +6 pp in 3 q (Q3-D-080). fleet.logic.ai_use_share 0.05/0.1/0.33 kept: consistent with CTS 5/10/20% (B14) and SemiAnalysis <=20k of 45k wspm (Q3-D-010, C). fleet.logic.ai_use_growth_q 0/0.04/0.1: {K}. Pool definition: in model/china.py the mix pool is 'near' = ai_fab_share - s (the AI fabs' other products, 0.67-0.95 of their capacity); parts/consumables draw donors from (1 - s), i.e. near + far; whole tools draw on far only.")
row(channel="mix_hbm",
    model_rows="realloc.mix.* (HBM groups fall back to the common rows); fleet.hbm.ai_use_share; fleet.hbm.ai_use_growth_q",
    reach_low=0.3, reach_central=0.8, reach_high=1.0, lag_q_low=1, lag_q_central=2, lag_q_high=4,
    ramp_q_low=2, ramp_q_central=5, ramp_q_high=8, ceiling_low=0, ceiling_central=1, ceiling_high=1,
    derate_or_yield="HBM uses 3x the wafer area per bit of DDR5 (HBM3E), >4x for HBM4E (Q3-D-025); CXMT HBM3 8-high yield ~25% (Q3-D-013, C): one DRAM wafer moved to HBM gives about 1/3-1/4 of its commodity bits",
    evidence_china="Q3-D-011; Q3-D-013; Q3-D-017; Q3-D-022; Q3-D-023; Q3-D-071; Q3-D-072; Q3-D-074; Q3-D-075",
    evidence_analogue="Q3-D-025; Q3-D-026; Q3-D-027; Q3-D-028; Q3-D-030; Q3-D-077; Q3-D-078; Q3-D-079; Q3-D-083",
    grade="C (analogue for lag and ramp; China status A)",
    binding_constraint="CXMT has no HBM line in any filing through Sept 2026 (A); the back end (TSV, thinning, bonding) has almost no donor pool; HBM yield learning >= 2 quarters per generation at incumbents (Q3-D-077); customer qualification 2-3 quarters (Q3-D-030)",
    notes=f"reach: {K}; ceiling: {K}. lag: was 0/1/4 (shared mix row), now 1/2/4 for HBM: incumbent back-end line conversion ~1 q with partial tool replacement (SK hynix M10F, Q3-D-078), yield learning >= 2 q (Q3-D-077); CXMT went from rumoured HBM3 samples (Oct 2025) to small-scale HBM3E (Aug-Sep 2026) in about 4 q (Q3-D-023). ramp: 2/5/8: Samsung and SK hynix converted >20% of DRAM lines in ~5-6 q (Q3-D-027); Samsung TSV capacity +40% planned in 4 q (Q3-D-077); SK hynix doubled HBM capacity in 2024 (Q3-D-079). Model has no HBM-specific mix row; if added, use these. fleet.hbm.ai_use_share 0.05/0.95/1 and growth: {K}; Team D found no CXMT HBM wafer count (60k wpm is a rumour, D).")
row(channel="idle", model_rows="idle.logic.share", reach_low=0, reach_central=0.2, reach_high=0.55,
    derate_or_yield="none", evidence_china="Q3-I-037; Q3-I-038..040; Q3-I-034; Q3-I-035; Q3-I-041; Q3-D-016; Q3-D-072; Q3-D-053",
    evidence_analogue="Q3-D-082 (UMC 2021: no idle pool in a full fab)", grade="C",
    binding_constraint="wafer-level slack is 0-6% at SMIC and CXMT, 0 at Hua Hong (A); the 0.2 central is scanner slack behind SMIC's etch constraint (B14/B20), usable only with more etch",
    notes=f"value is the share of installed scanners/tracks idle (reach columns). {K} per Team I fleet_split.md section 4: keep, relabel as scanner slack behind an etch constraint. No lag row in the model (idle tools are used at once). Team D adds no evidence that raises it: the only documented strategic stockpile was absorbed by SMIC SN2 in 2025Q1 (Q3-D-053); failed fabs were reused in place (Dehuai, Q3-D-091) or are small (AMS, Q3-D-057).")
row(channel="idle", model_rows="idle.etch.share", reach_low=0, reach_central=0.05, reach_high=0.15,
    evidence_china="Q3-I-017; Q3-I-049; Q3-I-079; Q3-I-106; Q3-D-053; Q3-D-076", grade="C",
    binding_constraint="kind-3 etch slack near zero at every producer with a disclosure; the idle value that exists is a qualification pipeline that clears in months",
    notes="was 0/0.05/0.25; high end cut to 0.15 per Team I's suggestion (fleet_split.md s.4, C): no support beyond the pipeline. CXMT scrapped tools removed in its 2024 upgrade (Q3-D-076, A) rather than keeping them as a pool.")
row(channel="idle", model_rows="idle.hbm.share", reach_low=0, reach_central=0, reach_high=0.1, grade="unsourced",
    evidence_china="Q3-D-071 (no HBM line at CXMT)", notes=f"{K}")
row(channel="parts", model_rows="realloc.parts.reach; realloc.parts.lag_q; realloc.parts.ramp_q; realloc.parts.ceiling; realloc.parts.yield",
    reach_low=0.3, reach_central=0.7, reach_high=1, lag_q_low=0, lag_q_central=1, lag_q_high=2, ramp_q_low=0, ramp_q_central=2, ramp_q_high=4,
    ceiling_low=0.3, ceiling_central=1, ceiling_high=1, derate_or_yield="realloc.parts.yield 0.2/0.5/0.9 (unsourced; direction low: 'a large percentage' of secondary-market parts do not work or fit, Q3-D-049; harvesting at scale is hard even with donor pools, Q3-D-048)",
    evidence_china="Q3-D-018; Q3-D-019; Q3-D-045; Q3-D-046; Q3-D-084; Q3-D-039; Q3-D-040; Q3-D-043; Q3-D-044; Q3-D-051",
    evidence_analogue="Q3-D-031; Q3-D-048; Q3-D-049; B15 s.5 (Russia/Iran aviation, GAO)",
    grade="C (unchanged); compatibility facts A",
    binding_constraint="no documented stripping of running tools in China; NXT:2050i/2100i receivers have no donor pool (new stage, hood, sensors, Q3-D-040); spares are bought at scale (CXMT RMB 5.3bn in 2024, price index +57% while all other inputs fell, Q3-D-018)",
    notes=f"reach, lag, ramp, ceiling, yield: {K}. Searches in EN and ZH found no cannibalisation case; Russian primary filings were blocked (mikron.ru 403, e-disclosure bot check), so Russia is unverified, not negative. Compatibility supports high reach only for NXT:19x0 receivers (Q3-D-039, field upgrade 1970Ci->1980Di) and not for NXT:1470 as a stage donor (new-generation stage module, Q3-D-044).")
row(channel="parts_etch", model_rows="realloc.parts.reach.etch", reach_low=0.05, reach_central=0.3, reach_high=0.7,
    evidence_china="Q3-D-041; Q3-D-042; Q3-I-001..007 (Hua Hong Fab 7 donor shape: 66 etch for 17 scanners)", grade="unsourced",
    binding_constraint="no public part-fit data across Lam/TEL/AMAT/AMEC generations; OEM upgrades are kits, not swaps (Q3-D-041)",
    notes=f"{K}. Lam keeps Kiyo/Flex legacy lines supported for mature fabs (Q3-D-042), so a cut also closes that OEM parts channel.")
row(channel="parts_hbm", model_rows="realloc.parts.reach.hbm; realloc.parts.reach.b21.hbm_*", reach_low=0, reach_central=0.1, reach_high=0.4,
    evidence_china="Q3-D-071", grade="unsourced", binding_constraint="no HBM line at CXMT in filings; packaging-line tools differ",
    notes=f"{K} (common row 0/0.1/0.4; B21 per-group rows in params/china_phase6.csv unchanged)")
row(channel="consumables", model_rows="realloc.consumables.reach; realloc.consumables.lag_q; realloc.consumables.ramp_q; realloc.consumables.ceiling",
    reach_low=0.3, reach_central=0.8, reach_high=1.0, lag_q_low=0, lag_q_central=0, lag_q_high=1, ramp_q_low=0, ramp_q_central=1, ramp_q_high=2,
    ceiling_low=0, ceiling_central=1, ceiling_high=1, derate_or_yield="stockpile cover for high-end resist <= 1-2 q (shelf life 3-6 months, Q3-D-032)",
    evidence_china="Q3-D-032; Q3-D-085; Q3-D-086", evidence_analogue="", grade="C (lag, ramp: non-AI state precedent); reach and ceiling unsourced",
    binding_constraint="ArF resist mostly imported, localisation ~10% (2024); short shelf life; no evidence of AI-line priority for consumables",
    notes=f"reach: {K}; ceiling: {K}. lag 0/0/1 and ramp 0/1/2 kept but now supported: in the 2022 Shanghai lockdown MIIT set up a priority list in ~8 days that named fabs and materials suppliers (Merck electronic materials, Red Avenue resist) and reached 91% resumption of listed IC firms in 23 days (Q3-D-085, B; Q3-D-086, A). Precedent is logistics and staffing, not reallocation of a scarce input between users.")
row(channel="whole_tools_scanner", model_rows="realloc.tools.reach; realloc.tools.lag_q; realloc.tools.ramp_q; realloc.tools.ceiling; realloc.tools.derate",
    reach_low=0, reach_central=0.6, reach_high=0.86, lag_q_low=1, lag_q_central=3, lag_q_high=8, ramp_q_low=1, ramp_q_central=4, ramp_q_high=10,
    ceiling_low=0.3, ceiling_central=1, ceiling_high=1, derate_or_yield="realloc.tools.derate 0.1/0.9/1: unsourced (no measurement of a moved tool's output)",
    evidence_china="Q3-D-053; Q3-D-055; Q3-D-056; Q3-D-057; Q3-D-091; Q3-D-076; Q3-D-087; Q3-D-006; Q3-I-065; Q3-I-092",
    evidence_analogue="Q3-D-058; Q3-D-092; Q3-D-093; Q3-D-096; Q3-D-054; Q3-D-063",
    grade="C (lag bracketed); reach, ramp, ceiling, derate unsourced",
    binding_constraint="no scanner moved between operating Chinese fabs is documented; installation and relocation are OEM service under the bill; OEM software licence site-specific (SOURCING_LEADS); non-OEM install capability shown only for refurbished metrology",
    notes=f"reach: {K} (low 0 confirmed by the absence of any case); ramp, ceiling, derate: {K}. lag 1/3/8 kept and now bracketed: single tool, OEM install to acceptance 1-3 months by contract (Q3-D-058) and 4-6 months stated by a vendor (Q3-I-065); non-OEM refurbished metrology 3-6 months install-to-acceptance after 3-6 months delivery (Q3-D-087, A); first tool at a new customer or product 1-2 years (Q3-I-065); fab-scale reuse in place 4-5 q (Rongxin 14 months, Q3-D-091; TI Lehi ~12 months, Q3-D-093; TI-Qimonda tools moved cross-state 14-16 months, Q3-D-092). SMIC new capacity install to customer volume ~16 months (Q3-D-006).")
row(channel="whole_tools_etch", model_rows="realloc.tools.reach.etch; realloc.tools.lag_q.etch", reach_low=0.05, reach_central=0.3, reach_high=0.7,
    lag_q_low=1, lag_q_central=2, lag_q_high=8,
    evidence_china="Q3-D-053; Q3-D-090; Q3-I-052; Q3-I-056; Q3-I-065; Q3-I-079",
    evidence_analogue="Q3-D-096 (Renesas: 23 OEM replacement tools, restart ~1 month)",
    grade="C (lag); reach unsourced",
    binding_constraint="the one documented move was idle stock, not tools pulled from running lines; deposition clears acceptance about twice as slowly as etch (Q3-I-079)",
    notes=f"reach: {K}. lag was 1/2/4, now 1/2/8: low/central from the SN2 transfer (negotiated 2024Q4, done 2025Q1, 'installed or on-site awaiting installation', Q3-D-053) and domestic etch residence ~9-10 months (Q3-I-079); high end raised to 8 q because a first tool at a new customer or new product takes 1-2 years (Q3-I-065, A) and 19 ACM tools stayed unaccepted >2 years, 8 for process problems (Q3-I-056, A). Ramp uses realloc.tools.ramp_q.")
row(channel="whole_tools_hbm", model_rows="realloc.tools.reach.hbm; realloc.tools.reach.b21.hbm_*", reach_low=0, reach_central=0.1, reach_high=0.4,
    evidence_china="Q3-D-071", evidence_analogue="Q3-D-078", grade="unsourced",
    binding_constraint="no HBM back end at CXMT in filings; incumbents convert packaging lines by replacing part of the equipment",
    notes=f"{K}. SK hynix M10F converted DRAM packaging lines to HBM within about a quarter by replacing some equipment (Q3-D-078, analogue): conversion needs new tools, so a donor pool helps only partly.")
row(channel="servicers", model_rows="realloc.service.reach; realloc.service.lag_q; realloc.service.ramp_q",
    reach_low=0, reach_central=0.6, reach_high=1.0, lag_q_low=0, lag_q_central=1, lag_q_high=3, ramp_q_low=0, ramp_q_central=2, ramp_q_high=4,
    evidence_china="Q3-D-085; Q3-D-086; Q3-D-087; Q3-D-088; Q3-D-050; Q3-D-046", evidence_analogue="",
    grade="C (lag low end, precedent); reach and ramp unsourced",
    binding_constraint="the 2022 precedent prioritised OEM service subsidiaries (ASML Shanghai, Applied Materials China), which a cut removes; domestic non-OEM servicers are small (one metrology refurbisher sells ~45-58 tools a year and services 'many mainstream domestic fabs', Q3-D-088)",
    notes=f"reach: {K}; ramp: {K}; lag 0/1/3 kept, low end 0 supported by a state list naming servicers within ~8-18 days (Q3-D-085). No evidence that servicers are directed to AI lines today. No ceiling row exists in the model for this channel.")
row(channel="qualification", model_rows="fleet.logic.ai_divert_q (diversion in place); no model row for line qualification",
    lag_q_low=2, lag_q_central=5, lag_q_high=12,
    evidence_china="Q3-D-061; Q3-D-066; Q3-D-020; Q3-D-073; Q3-D-074; Q3-D-094; Q3-D-038; Q3-D-006; Q3-D-037; Q3-D-070; Q3-I-092",
    evidence_analogue="Q3-D-030; Q3-D-063; Q3-D-033",
    grade="C (lags); fleet.logic.ai_divert_q unsourced",
    binding_constraint="in-place upgrades are done with newly bought tools (CXMT etch/dep/clean; Hua Hong Fab 6 with domestic tools), not with tools moved from other fabs; removed tools are scrapped",
    notes=f"fleet.logic.ai_divert_q 0/0.6/2.5 scanners a quarter: {K}; no count of scanners diverted in place exists. Lag columns are informational (no model row): node variant on an existing platform ~2-3 q (SMIC 12nm on 14nm, Q3-D-061/066); new capacity install to customer volume ~5 q (Q3-D-006); a fab readying 7nm in place 4-8 q from R&D start to a few thousand wpm (Q3-D-094, plan); in-place platform upgrade with new tools 10-12 q (CXMT, Q3-D-073); new fab 6 q building-to-production (Hua Hong Fab 9, Q3-I-092).")
row(channel="wafer_routing", model_rows="none (B15 suggested realloc.wafer_routing.lag_q 0/2/6; not in params)", grade="unsourced",
    notes="No new evidence in Q3. CTS reports Huawei infrastructure for moving wafers between adjacent fabs (B15). Not modelled.")
row(channel="rest_floor", model_rows="realloc.rest_floor", reach_low=0.3, reach_central=0.6, reach_high=0.9,
    evidence_china="Q3-D-070; Q3-D-008; Q3-D-007; Q3-D-012; Q3-D-086", evidence_analogue="Q3-D-081; B15 s.5",
    grade="unsourced (direction C)",
    binding_constraint="contracted mature output (SMIC strategic customers first; CXMT server-DRAM contracts and output booked through 2027); mature lines also make AI-server power and interface chips",
    notes=f"value is the floor share of the rest's baseline output (reach columns). {K}. Direction: when SMIC lost advanced demand in 2020-21 it kept non-FinFET 'fully loaded' and spent most 2021 capex on more non-FinFET capacity (Q3-D-070, A); in the 2022 priority list IC firms (91%) were restored before autos (77%) (Q3-D-086): the state ranks sectors, but no source gives a floor.")
row(channel="intensity", model_rows="realloc.intensity", reach_low=0, reach_central=0.5, reach_high=1,
    evidence_china="Q3-D-035; Q3-D-034; Q3-D-037; Q3-D-010; Q3-D-008; Q3-D-085", grade="unsourced (direction C)",
    binding_constraint="revealed priority is partial: Ascend over Kirin inside Huawei's allocation, but a 'relatively low percentage' of SMIC capacity on Ascend",
    notes=f"{K}. A state mechanism for naming priority firms exists and works in weeks (Q3-D-085/086), so high intensity is feasible; today's revealed setting is low (B15: 0.05-0.3).")
with open("reallocation.csv", "w", newline="", encoding="utf-8") as f:
    w = csv.DictWriter(f, fieldnames=cols); w.writeheader(); w.writerows(R)
print(len(R), "rows")
