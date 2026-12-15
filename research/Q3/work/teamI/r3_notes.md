# I3 notes (researcher I3, Team I, Q3). Started 2026-10-15.

## Log (query, engine, result)
- Read BRIEF, ASSIGN, B14, B20, B18, THREAD (only orchestrator start post), HS_MAPPING. Not re-pulled: B14 CTS counts, B20 inflow, B18 utilisation table.
- Customs script written: scripts/I3_customs.py -> teamI/I3_etch_dep_imports.csv (Comtrade tariff-line, China imports 2019-2025, annual rows; 2019-2024 annual cross-checked vs monthly sum). DONE locally.
  - Dry etch 84862041 units/value: 2019 1097/$1.84bn; 2020 1276/$2.45bn; 2021 1945/$4.29bn; 2022 1599/$3.74bn; 2023 1476/$4.40bn; 2024 1551/$5.21bn; 2025 1627/$6.42bn.
  - Deposition 21+22+29 (ex NLD-2019 qty anomaly of 29,234 'units' at $113): 2019 1873/$2.65bn; 2020 2024/$3.20bn; 2021 2957/$5.50bn; 2022 2638/$5.09bn; 2023 2602/$6.81bn; 2024 2625/$7.72bn; 2025 2491/$8.34bn.
  - Caveat: Comtrade 'units' for these lines are customs statistical units; unit values range $0.16M-$9M by origin (e.g. DEU etch $0.16-0.47M, MYS $7-9M) so 'units' mix whole tools, chambers/modules and probably refurbished/sub-assemblies; not a fleet count.
- CUSTOMS PORTAL (Chrome, stats.customs.gov.cn, English interactive tables): form loads fine (flow, USD, 2025 1-12, dimensions commodity x 收发货人所在地 "locations of importers and exporters", code 84862041). On Enquiry the portal shows a "non-recent data, continue?" dialog, then a slide-to-fill-puzzle CAPTCHA. **BLOCKED (CAPTCHA); not solved per rules.** No province-level customs table obtained. Province split for 84862041/21/22/29 remains unavailable from this session; countrywide-by-origin from Comtrade done instead. (Note for orchestrator: a human could run the query in 2 minutes: Interactive tables > commodity 84862041 x 收发货人注册地, by year.)
- CXMT prospectus (申报稿, SSE static B8QS.pdf, 365 pp): opened. Wafer capacity (片/月) is NOT disclosed (only utilisation 85.45/87.06/92.46/94.63%). Got 在建工程 by line, 预付设备工程类款项, 机器设备 gross, 备件 purchases (I3-001..005). Listing 上市公告书 (dfcfw 294068) has no CIP table; final prospectus with 2025-12-31 balances not located (SSE API/page dynamic; static.sse.com.cn times out at times). LEAD: final 招股说明书 posted ~Jul 2026 on sse.com.cn (688825).
- SMIC: 2025 annual results (HKEX 0326/2026032601294.pdf) CIP + machinery, 2Q26/4Q25/2Q23/4Q23 releases (I3-006..009).
- Hua Hong: 4Q25 release; 2025 annual results (HKEX 0326/2026032602730.pdf) CIP (I3-010, 011). I2 already covers Hua Hong prospectus tables and Nexchip CIP (I2-001/004/005), not repeated.
- YMTC CEO 'equipment becomes scrap' (Yahoo TW 2023-07-20): I3-012. CSIS verbatim 'never used operationally': I3-013.
- CXMT audited 2025 financial statements (dfcfw H2_AN202605201822499156_1.pdf, 203pp) FOUND: CIP 31.79bn at 2025-12 by line, project progress %, budgets, prepayments 1.19bn, gross machinery 225.7bn, no significant idle fixed assets (I3-017, I3-018). Closes the 'final 2025-12 balances not located' gap for CXMT. Listing announcement (dfcfw 294068/ AN202607231827294066) has no balance tables.

## Conflicts and flags
- Hua Hong utilisation: I3-010 (company release, 103.8% 4Q25, 106.1% 2025) vs B18's cells; kept as separate candidates, not averaged. Hua Hong's own definition allows >100%.
- CTS Table 25 (280/301/328 for 2019-25) vs A3 Dutch-vintage implied immersion (406/348/197 under 70/10, 75/12, 85/20): both kept (I3-014); sums of annual quantiles are not quantiles of sums.
- CXMT CIP: 2025-06 (I3-001, 申报稿, 32.30bn) and 2025-12 (I3-017, audited, 31.79bn) are different dates, not a conflict. 'Other' CIP line jumps 0.73bn -> 10.25bn between them, unexplained.
- Fab ids: ALL_SMIC and ALL_CN used for consolidated/countrywide candidates. The brief says new ids should be NEW_<name>; the orchestrator should map or rename.
- Comtrade unit caveat: customs 'units' mix whole tools, chambers and parts. NLD 2019 84862021 quantity (29,234 at ~US$113 each) is a unit error, excluded in the 'ex_anomaly' group.

## Unopened leads / dead ends
- Customs portal (Chrome): province-level 84862041/21/22/29/39 blocked by a slide-to-fill CAPTCHA after Enquiry. Not solved, per rules.
- YMTC prospectus / filings: not searched (YMTC not listed; nothing opened). Nexchip and Hua Hong equipment tables belong to I2.
- SMIC pre-2023 CIP, 2022 annual report: not opened.
- DIGITIMES 2023-12-07 body paywalled (I3-019 teaser only). techovedas copy 404.
- CXMT: wafer capacity (wpm) not disclosed anywhere I opened; 'other' CIP line 10.25bn unexplained; narrative on Hefei Ph2 pace not read. Final July 2026 prospectus not found (listing announcement is a 14-page summary without balance tables).
- SMIC SN2 / SiEn / Pensun sale: no counts; CSIS is the only source I opened, CTS repeats it.
- Scanner reconciliation: no new fab-level scanner counts from filings (none disclose); only HH_WX 17 scanners (I2). Allocation not changed.

## End summary (I3)
19 candidates (A 13, B 3, C 3). Key numbers:
- CXMT CIP RMB 26.6bn (2022), 51.5bn (2023), 41.2bn (2024), 31.8bn (2025-12); equipment prepayments 5.0 -> 1.2bn; gross machinery 225.7bn (2025-12); 'no significant temporarily idle fixed assets'; utilisation 85.5 -> 94.6%.
- SMIC CIP US$13.2bn (32% of machinery gross cost), utilisation 93-96% in 2025-26 after 68-79% in 2023; 'accelerate qualification of newly added capacity'.
- Hua Hong utilisation >100%, CIP US$2.1bn.
- China imports 2019-25: 10,571 dry-etch and 17,210 deposition customs units (US$28.4bn / US$39.3bn).
- CTS Chinese-owned DUVi 2019-25 280/301/328 consistent with the middle Dutch-vintage scenario.
Biggest gaps: no public count of idle tools by fab or by kind; no province-level customs (CAPTCHA); CXMT wafer capacity; whole-fab tool tables only for HH_WX (I2). Only documented idle-to-reallocated pool is the SiEn/Pensun stockpile sold to SMIC SN2 (CSIS, grade C).
Note for memory (main session): SSE/HKEX/dfcfw PDFs open via pdf.js on the PDF origin (fetch(location.href)); audited CXMT financial statements are at dfcfw H2_AN202605201822499156_1.pdf.
