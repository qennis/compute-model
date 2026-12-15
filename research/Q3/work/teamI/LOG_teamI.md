# Team I log (Q3)

## Round 1 (2026-10-15)
- Researchers I1 (EIA/permits for AI fabs), I2 (donor fabs), I3 (filings, utilisation, customs). 46 candidates.
- Verifier re-opened all 46 in Chrome (pdf.js on the PDF origin or a same-host page; screenshots for image-only PDFs). 17 accepted, 29 corrected, 0 rejected; 3 verifier additions (VI-001 CR Micro 90% installed, VI-002 SN2 receiving status, VI-D-001 CIP dwell). Claim ids Q3-I-001..049.
- Key decisions: consolidated company data moved off single-fab ids (NEW_CXMT_ALL, NEW_ALL_SMIC, NEW_HH_GROUP, NEW_ALL_CN); CanSemi values corrected by a factor of 10; Hua Hong Fab 7 conductor/dielectric etch split marked as not stated.
- Re-ran I3_customs.py as a copy (identical output) and spot-checked comtrade_tl.csv (no World aggregate rows, so no double count).
- Blocked, not bypassed: Baidu CAPTCHA, Bing rate limit, customs portal slider CAPTCHA, hfsikang.com, bmilpc.com and szzxhb.com (certificate errors), jshbgz.cn, docin/book118 previews.
- Found that permit.mee.gov.cn public search works; the permit 副本 lists outlets, not tools.

## Round 2 (2026-10-15)
- Researchers: I1 OEM disclosures (37 candidates), I2 fab-level CIP and permits (10), I3 tenders, older EIAs and province customs (9). 56 candidates.
- Verifier re-opened the sources: 33 cninfo PDFs batch-loaded with pdf.js from `static.cninfo.com.cn/finalpage/none.html`; SSE PDFs via pdf.js on the PDF origin; jtcopper.com broker PDFs on the same origin; permit.mee.gov.cn (Rongxin Huai'an and AMS re-searched); wehdz.gov.cn image notice and docin p-2573398582 by screenshot; pedaily and TechInsights page text. Huali Fab 6 on jz.docin.com would not render (accepted on the excerpt, capped at C).
- Re-ran I2b_cip_sites.py and I2b_cip_fabs.py: output identical to the researcher's CSVs; roll-forward checks pass. Re-computed every derived ratio (residence months, implied prior-year values, sums).
- Verdicts: 13 accepted, 43 corrected (mostly scope: OEM data are worldwide and per vendor, now NEW_OEM_GLOBAL; SMIC CIP is per site group; Hua Hong Fab 9 given its own id NEW_HH_FAB9; CIP topics moved to idle_unqualified), 0 rejected. Verifier derivations VI-D-002 (OEM pool), VI-D-003 (equipment-value located share), VI-D-004 (2025 flow check). Claim ids Q3-I-050..108.
- Verifier additions inside notes: SMIC carries small CIP impairments on "some machinery" (Shanghai RMB 52m, Shenzhen RMB 1.8m); NAURA etch deliveries passed 1,000 before its PVD and furnaces did; Hua Hong 2025 utilisation above 100% on both 8- and 12-inch; YMTC phase-1 electricity 2.22 TWh/yr; AMS permit is 简化管理.
- Unverified pieces left as researcher's: Piotech 2022 implied values (2023 AR table page not located), Nexchip 2023 CIP flows, AMEC 2022-23 发出商品, 13 of 16 permit histories.
- Deliverables written: research/Q3/fabs.csv (50 rows), tools_by_fab.csv (104), idle_tools.csv (35), fleet_split.md. Scripts: work/scripts/VI_build_fabs.py (+ VI_fabs_rows_1..4.py), VI_build_tools.py, VI_build_idle.py, VI_fleet_split.py.
- Team D's shared/D_posts.md was still at its round-1 checkpoint when fabs.csv was finalised; membership uses that checkpoint plus THREAD entries to 2026-10-15 (D1 on CXMT filings, D3 on Rongxin).
- Cross-team: answered VD's three questions (CXMT removed tools, Rongxin reinstalled tools, SiEn/Pensun after the sale) in THREAD; posted scope flags on OEM, CIP and tender data.
