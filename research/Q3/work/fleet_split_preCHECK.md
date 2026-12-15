# Fleet split: AI subfleet vs rest, by tool group (Team I, Q3)

Prepared by the Team I verifier, 2026-10-15. Numbers come from verified claims (`Q3-I-###`, verdicts in `work/teamI/verdicts_r1.jsonl` and `verdicts_r2.jsonl`), Team D claims (`Q3-D-###`), and CTS Appendix E as relayed in `sourcing/B14*`. B14, B20 and B21 rows are priors (grades B/C), not new evidence. Arithmetic: `work/scripts/VI_fleet_split.py`, output `work/teamI/VI_fleet_split_out.txt`. Team D had not updated `shared/D_posts.md` after its round-1 checkpoint when this was written; membership uses that checkpoint. (Orchestrator, after Team D's final post: VD confirmed in `shared/THREAD.md` that no membership call changes.)

**AI subfleet** (as the model defines it): SMIC_SN (SMIC's advanced Shanghai lines), CXMT_HF + CXMT_BJ (+ CXMT_SH, CXMT_HBM_BE when they exist), and the Huawei-linked fabs PXW and SWAYSURE. **Ambiguous** (shown separately): PST, SIEN, HW_DG (donors of stockpiled tools to SN2), HLMC_F6 / HH_F8A (7nm line reported, US deliveries halted), XMC, JHICC, SJSEMI, TONGFU. **Rest:** everything else Chinese-owned. **Excluded:** Samsung Xi'an, SK hynix Wuxi and Dalian, TSMC Nanjing.

## 1. Results by tool group

"Located" = share of China's Chinese-owned installed tools sitting at AI fabs. "Working on AI" = share of the fleet actually producing AI chips or HBM.

| Tool group | Located share (low / central / high) | Basis and grade | Working-on-AI share | Model row today | Suggested |
|---|---|---|---|---|---|
| Immersion scanners | 0.21 floor (documented SMIC Shanghai 31 + CXMT 42 of 343); 0.23 with Guangdong allocation; 0.36 with CTS's full advanced allocation (122 of 343); range 0.14-0.53 | CTS Tables 24, 29-33 (B for the method; the Guangdong and "other advanced" pieces are allocations, C) | 0.009 / 0.034 / 0.14 | `fleet.logic.ai_fab_share` 0.18 / 0.33 / 0.53 | 0.20 / 0.33 / 0.53 (B central). The current row is consistent; only the low end moves up to the documented floor. |
| Tracks | Same as scanners | No AI-fab count. At Hua Hong Wuxi Fab 7, 21 tracks for 17 scanners (1.24 per scanner, A, Q3-I-002) | as scanners | in `fleet.logic.ai_fab_share` | Keep tied to scanners (C). |
| Etch | 0.26 / 0.33 / 0.43 of equipment value at AI fabs (proxy) | No tool count exists for any AI fab (EIA tables withheld, OEM customers anonymised). Value proxy: CXMT machinery RMB 225.7bn (A) + 25-45% of SMIC's US$40.8bn (assumption) + Huawei-linked US$1-10bn (assumption), over all Chinese-owned producers' machinery (part verified, part assumed): Q3-I-107, C | Not measurable; AI wafers are 5-33% of SMIC advanced output and 3-17% of CXMT's (B14) | `fleet.etch.ai_fab_share` 0.12 / 0.25 / 0.40 | 0.20 / 0.30 / 0.43 (C). See section 3 for why etch may sit below the value share at SMIC and above it at CXMT. |
| Deposition | as etch | Same proxy. Hua Hong Fab 7 carries 58 CVD + 30 PVD + 9 epi (+52 furnaces) for 17 scanners (A) | as etch | inside `fleet.etch.ai_fab_share` | as etch (C) |
| Metrology / inspection | as etch | No AI-fab count. Fab 7: about 107 metrology/inspection units for 17 scanners (A). Domestic share ~10% (Bernstein via press, C) | as etch | none | as etch (C) |
| HBM back end | Not observable | No filing shows an HBM line at CXMT through Sept 2026 (Q3-D-015..017, A); small-scale HBM3E reported (Q3-D-023, C). B21 implied counts at CXMT: bonders 20-100, TSV etch 2-10 (C) | unknown | `fleet.hbm.ai_fab_share` 0.15 / 0.85 / 1 | Keep (no new evidence). |
| CXMT share of AI scanners | 0.33 / 0.53 / 0.65 | CXMT 29/42/53 vs SMIC Shanghai 25/31/36 + Guangdong 3/6/22 (CTS) | | `fleet.logic.ai_hbm_share` 0.30 / 0.45 / 0.65 | 0.33 / 0.50 / 0.65 (B/C). The documented counts put CXMT at about half. |

### Flow vs stock
The AI fabs' share of the *stock* (0.21-0.36 for scanners) is above their share of recent *inflows*. B20: AI-subfleet immersion imports were about 30%, 22% and 11% of Chinese-owned imports in 2023, 2024 and 2025. Verifier cross-check by value for 2025 (Q3-I-108, C): SMIC's Shanghai site group plus CXMT added about US$10.3bn to construction in progress, about 0.21 of China's 2025 imports under HS 8486 (US$50.3bn). This is an upper bound because the Shanghai group includes the Lingang 28nm fab. The located share is therefore falling over time. `fleet.logic.ai_inflow_share` (0.11 / 0.22 / 0.35) brackets the evidence.

## 2. Reconciliation to countrywide totals

| Check | Sum of fab rows | Countrywide total | Gap | Grade |
|---|---|---|---|---|
| Immersion scanners, Chinese-owned | 179 attributed (SMIC Shanghai 31, SMIC Beijing 9, CXMT 42, YMTC cluster 45, PST 17, other Jiufu fabs 15, HLMC_F6 6, Guangdong advanced 6, UMC Xiamen 4, JHICC 3, XMC 1) | 343 (CTS; 312-383) | **164 unattributed (48%)**: Shanghai, Beijing and "other province" residuals; CTS calls the Beijing residual "possible that these systems all went to legacy fabs" | B (total) / C (residual) |
| Immersion scanners vs Dutch vintages 2019-25 | CTS Chinese-owned 280 / 301 / 328, about 321 with foreign fabs | A3 implied immersion 197 / 348 / 406 by price scenario | +8% at the middle scenario. It agrees in total, not by fab | B |
| Hua Hong Wuxi Fab 7 scanners | 17 (all types, A) | CTS Jiangsu Chinese-owned share about 5 immersion (0 / 15 / 30% of 25 / 31 / 42) | Consistent if most of the 17 are dry/KrF (the table does not split them) | A / C |
| Dry etch | One fab counted: Hua Hong Fab 7, 66 tools | 10,571 customs units imported 2019-25 (84862041), all fabs incl. foreign | **Cannot reconcile**: unit values run US$0.01m to US$9m by origin, so units mix tools, modules and parts. No province split (customs portal CAPTCHA) | B (customs) |
| Deposition | One fab counted (Fab 7: 58 CVD, 30 PVD, 9 epi, 52 furnaces) | 17,210 customs units 2019-25 (84862021/22/29) | **Cannot reconcile** (same reason) | B |
| Equipment flow 2025 | Listed producers' CIP-type additions: SMIC US$8.1bn, CXMT US$4.6bn, Hua Hong US$1.5bn, Nexchip US$1.1bn = US$15.2bn | China 8486 imports US$50.3bn (front-end 84862x US$34.7bn) | **About 70% of 2025 equipment inflow cannot be placed at a named fab** from public filings. It goes to YMTC (unlisted), Huawei-linked fabs, smaller fabs and foreign fabs | A (inputs) / C (comparison) |
| Domestic tools awaiting acceptance | Not per fab | About 1,550 tools + 1,010 AMEC chambers in vendors' year-end inventories (2024-25), worldwide customers | Cannot be split by fab or by country | A (inputs) / C (sum) |

## 3. Where the reconciliation fails and why

1. **Etch, deposition and metrology have no fab-level counts for any AI fab, and the countrywide customs counts are not tool counts.** Every post-2017 EIA or acceptance document opened withholds the equipment table: CXMT Beijing (blank), Nexchip (商业秘密), XMC ("**"), SiEn and Huali Fab 6 ("涉密已删除"), YMTC's 2020 change report (表4 missing). Pensun files under a regional list with no report. PXW and SwaySure have no findable document or public permit. OEM filings after 2021 anonymise customers. The only full table, Hua Hong Wuxi Fab 7, is a mature-node donor. The etch and deposition split therefore rests on an equipment-value proxy (C) with three assumed inputs: SMIC SN's share of SMIC machinery, YMTC's machinery, and "other" fabs.
2. **The value proxy and the tool share diverge in opposite directions at the two AI producers.** B14 and B20 say SMIC's advanced lines are etch-short relative to scanners: scanners could run 85k FinFET wpm against 20-45k output, so etch tools per scanner are below the mature-fab 3.9 seen at Hua Hong Fab 7. CXMT's DRAM lines are etch- and deposition-heavy (industry source: etch + deposition about 50% of DRAM line capex, C). Value share is a fair central for the group, but the SMIC part of the etch count could be lower and the CXMT part higher.
3. **About half of China's immersion scanners have no fab.** CTS attributes about 179 of 343 to named fabs. The rest (Shanghai, Beijing and "other provinces" customs residuals) could sit at legacy fabs (SMIC Jingcheng and Lingang, Hua Hong Fab 5) or at unknown advanced fabs. This drives the 0.21-0.53 range. CTS's own "Beijing other advanced" (1 / 2 / 22) and "other provinces" (1 / 3 / 30) allocations are judgement, not observation.
4. **SMIC's construction in progress is reported by site group, not by fab.** The Shanghai group (SN + SMIC Shanghai + Lingang) cannot be split, so kind-1/2 tools at SN cannot be separated from Lingang's 28nm build-out.
5. **Inflow cannot be placed.** About 70% of 2025 equipment imports by value is not visible in any named fab's filings. YMTC, the Huawei-linked fabs and the "other advanced" allocations sit inside that gap.
6. **What does reconcile:** the scanner total (CTS 343 vs Dutch vintages, within 8%); CXMT's 42 scanners against its 250-300k wpm (B14); and Hua Hong Fab 7's internal consistency (as-built equal to design, 615 front-end tools, 9.5 per k wpm).

## 4. Idle tools: what the evidence supports (for `idle.*.share`)

| Kind | Evidence | Size |
|---|---|---|
| 1 Warehoused / not installed | CR Micro Chongqing: all tools bought, 90% installed at acceptance (Q3-I-017, A). Hua Hong Fab 7: 0 front-end tools uninstalled at acceptance (Q3-I-008, A). SiEn/Pensun/Huawei Dongguan stockpile "some never used", absorbed by SN2 in 2025Q1 (C). AMS Huai'an tools idle after bankruptcy, count unknown (C). | 0-10% at a ramping fab; documented strategic stockpile already absorbed |
| 1+2 by value (CIP) | CIP / (machinery + CIP): SMIC 0.24, Hua Hong 0.18, CXMT 0.12 (0.35 in 2023), all including buildings; Nexchip equipment-only 0.24 (Q3-I-037/042/034/093) | 12-24% of equipment value in the pipeline at year-end |
| 2 Installed, not qualified | Domestic-vendor tools awaiting acceptance: about 1,550 tools + 1,010 AMEC chambers worldwide (Q3-I-106). Residence 4-21 months (upper bound, Q3-I-079). Stated cycles 2-24 months; first tool at a new customer 1-2 years (Q3-I-065). ACM: 19 tools over 2 years, 8 for process problems (Q3-I-056). | Transient pipeline; dwell in CIP lengthened at Nexchip from 2.5-8 months to 23-28 months (Q3-I-093) |
| 3 Running below capacity | SMIC 4-6% slack (2025-26) vs 25% (2023); CXMT 5% (1H25) and "no significant temporarily idle fixed assets" (A); Hua Hong 0% (>100%); CanSemi 4% (2025) | 0-6% at the big producers today |

Implications for the model rows:
- `idle.logic.share` (0 / 0.2 / 0.55): the wafer-level slack (kind 3) is 0-6%. The 0.2 central rests on scanner over-provisioning at SMIC's etch-bound advanced line and on B14's exposure arithmetic, not on idle wafer capacity. No new count supports or refutes it. Keep, but label it scanner slack behind an etch constraint, not tools usable without etch.
- `idle.etch.share` (0 / 0.05 / 0.25): kind 3 is near zero at every producer with a disclosure. The one documented idle etch pool was absorbed in 2025Q1. The rest of the idle value is a qualification pipeline that clears in months. Suggested 0 / 0.05 / 0.15 (C). The high end of 0.25 has no support beyond the pipeline.
- `idle.hbm.share` (0 / 0 / 0.1): no evidence either way; keep.
- `etch.headroom` (0.45 / 1.1 / 1.6): no AI-fab etch count exists. Hua Hong Fab 7's 3.9 etch tools per scanner is a mature-node donor shape, not SMIC's. B14's 0.45 / 0.75 / 1.15 remains the best estimate (C).

## 5. Grades in one line
Scanners located: B (CTS method). Etch/deposition/metrology located: C (value proxy, three assumed inputs). Working-on-AI shares: C. Idle kinds: A for each company's balances and utilisation, C for any fleet share built from them. HBM back end: C (implied only). Nothing public gives a count of tools by kind at any AI fab.
