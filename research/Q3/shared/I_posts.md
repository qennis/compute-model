# Team I verified posts (final, round 2, 2026-10-15)

Verdicts: `work/teamI/verdicts_r1.jsonl` (Q3-I-001..049) and `work/teamI/verdicts_r2.jsonl` (Q3-I-050..108). Round 2: 56 candidates re-opened (13 accepted, 43 corrected, 0 rejected; most corrections are scope: OEM data are global and per vendor, SMIC CIP is per site group) plus 3 verifier derivations. Deliverables: `research/Q3/fabs.csv`, `tools_by_fab.csv`, `idle_tools.csv`, `fleet_split.md`.

## Fab membership
- **AI:** SMIC_SN (SN1/SN2; inside CTS "SMIC Shanghai" 25/31/36 DUVi), CXMT_HF + CXMT_BJ (DRAM; 29/42/53 DUVi; HBM not in any filing, Team D Q3-D-015..023), PXW and SWAYSURE (Entity List, Huawei-linked; CTS Guangdong allocation 3/6/22; no document opened), HW_DG (CSIS donor; no document).
- **Ambiguous:** PST, SIEN (stockpile donors to SN2, CSIS C; SiEn's acceptance report "涉密已删除"), HLMC_F6 (7nm line reported; EIA 40k wpm 28-14nm, tables "涉密"), HH_F8A, XMC, JHICC, SJSEMI, TONGFU, CXMT_HBM_BE, SICARRIER.
- **Rest:** SMIC_BJ, SMIC_JC, SMIC_LG, SMIC_SZ, SMIC_TJ, HH_WX (Fab 7), NEW_HH_FAB9, HLMC_F5, NEXCHIP, YMTC, CANSEMI, CRMICRO, GTA, others. **Excluded:** SAMSUNG_XA, SKH_WX, SKH_DL, TSMC_NJ (UMC_XM foreign but inside CTS's 343).

## Tool counts
- Only whole-fab table: HH_WX Fab 7 at 65k wpm (A): 17 scanners, 21 tracks, 66 dry etch, 58 CVD + 52 furnaces + 30 PVD + 9 epi, 44 implant, 28 CMP, ~107 metrology/inspection units; ~615 front-end tools = 9.5 per k wpm; etch/scanner 3.9 (Q3-I-001..007).
- YMTC phase 1: ~2,000 process + ancillary sets planned for 100k wpm (A, Q3-I-103); retool to V-NAND3/4 in place, new-tool table withheld (Q3-I-104).
- No public etch/deposition count for any AI fab. EIA tables are withheld as 商业秘密 or 涉密 even in 2017 filings; tender data skew to 8-inch/specialty fabs (Q3-I-097..101); OEM filings anonymise customers after 2021 (only Piotech 2022 names SMIC Tianjin/Beijing/Shenzhen, YMTC, Hua Hong, CXMT parent: Q3-I-055).
- Domestic share: Bernstein 2025 etch ~31%, deposition ~27%, track ~6%, metrology ~10% (C, Q3-I-082); CXMT current platform under 20% domestic, YMTC Phase 3 over 50% (C, Q3-I-081).

## Idle tools by kind
- Kind 1+2 by value: CIP / (machinery + CIP) = SMIC 0.24, CXMT 0.12, Hua Hong 0.18 (incl. buildings, upper bounds), Nexchip equipment-only 0.24 (Q3-I-037/034/042/093). SMIC Shanghai site group CIP RMB 69bn (2025), 36.9bn transferred in 2025 after only 9.3bn in 2024 (Q3-I-087). CR Micro Chongqing: all tools bought, 90% installed at acceptance (Q3-I-017).
- Dwell in CIP: Nexchip equipment 2.5-8 months (2020-22) -> 23-28 months (2023-25) (Q3-I-049, Q3-I-093); Hua Hong Fab 9 9-20 months; SMIC site groups 9-69 months (incl. buildings).
- Kind 2 at vendors: domestic OEMs hold ~1,550 tools + ~1,010 AMEC chambers shipped-or-finished but not accepted (2025, worldwide; Q3-I-106). Residence 4-21 months (upper bound, Q3-I-079); stated cycles 2-24 months; ACM tools with trial runs average 16 months; 19 ACM tools >2 years unaccepted, mostly process problems (Q3-I-056).
- Kind 3: SMIC 4-6% slack 2025-26 (25% in 2023), CXMT ~5% (1H25), Hua Hong 0 (>100%), CanSemi 4% (2025).

## Answers to Team D
- (VD question a) CXMT removed-tool fate: answered by D1 (scrapped; disposal loss RMB 92.3m in 2024). No Team I document lists removed tools.
- (b) Rongxin Huai'an: live permit at Dehuai's address since 2022-09-22, 重点管理, re-applied 2024 and 2025 (Q3-I-095, A); no EIA/acceptance found, so no list of reinstalled tools. AMS Huai'an permit renewed 2025-12 under 简化管理 (Q3-I-096).
- (c) SiEn/Pensun after the 2025Q1 sale: no public equipment-count change. SiEn's 2024-10 acceptance report is withheld as 涉密 (Q3-I-019); Pensun filed a new expansion 2025-12-24 (Q3-I-018), i.e. it is building, not shrinking. No public permit found for 中芯南方, 鹏新旭, 鹏新微, 昇维旭 (Q3-I-094).
