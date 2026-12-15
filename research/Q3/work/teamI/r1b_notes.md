# I1 round 2 (r1b) notes: OEM customer disclosures (Piotech, AMEC, NAURA, ACM, Kingsemi, Hwatsing, Skyverse, Mattson, LEADMICRO)
Started 2026-10-15. Candidates I1-101.. in work/teamI/r1b_candidates.jsonl; excerpts work/sources/I1-1##.txt.

## Search log (query | engine | result)
METHOD: cninfo JSON API from a www.cninfo.com.cn tab (POST /new/hisAnnouncement/query with stock=code,orgId from /new/information/topSearch/query) lists filings; PDFs read with pdf.js from static.cninfo.com.cn/finalpage/none.html tab; background indexer window.__bg then regex find. Works well; whole 358-page prospectus indexes in ~4 min.
1. cninfo list 688072 Piotech | cninfo API | HIT: 2025 向特定对象发行 募集说明书 (1224906283), 天健 财务事项 inquiry reply (1224906285, 76 pp), 2022 IPO prospectus (1212913465). Company's own non-financial reply not on cninfo (SSE only?).
2. Piotech 天健 reply pp.55-62 | pdf.js | HIT I1-101/102/103 (发出商品 RMB 1.31/1.93/4.16/4.68bn; 3-24 month cycle; aging; post-period conversion).
3. Piotech 2022 prospectus pp.132,138-142 | pdf.js | HIT I1-104/105/106 (platforms produced vs sold; PECVD tender share 16.65% at YMTC/Huali/Wuxi HH/GTA 2019-20; top-5 customers by name).
4. ACM (688082) 2025-01 reply (1222431278, 124 pp) | pdf.js | HIT I1-107 (19 tools >2yr unaccepted, itemised with reasons; customers masked), I1-108 (发出商品 by age 2021-2024Q3). Named customers SK hynix, Hua Hong, YMTC, SMIC, CXMT-Hefei (p.52, p.98, no volumes).
5. Skyverse (688361) 2025-04 reply (1223095759, 121 pp) | pdf.js | HIT I1-109 (155 units unaccepted at 2024-12-31, 30 >1yr), I1-110 (2-9 month cycle).
6. Hwatsing (688120) 2026-06 reply (1225388764, 75 pp) | pdf.js | scan for 发出商品/验收周期/前五大客户: only capacity-project text (CMP, ion implant, thinning; 150 units/yr planned); no customer or shipped-goods table. Customers masked likely. Not pursued further.
7. Leads: AMEC AR 2025 (1225062431), 2024 (1223127191), 2023 (1219329946); NAURA ARs 2022-2025 (1216690486, 1219908921, 1223309278, 1225122918); Mattson prospectus 2025-07 (1224068769); Leadmicro convertible reply 2024-12 (1222115344.pdf); Kingsemi 2021 replies (1211640865, 1212059960).
8. Piotech/ACM/Skyverse/LEADMICRO/Mattson/AMEC/NAURA documents opened (pdf.js): I1-101..118. Customers are anonymised in every post-2021 document except Piotech's 2022 prospectus (named top-5 incl. SMIC subsidiaries, YMTC, Hua Hong group, CXMT parent Ruili) and ACM/Piotech lists of "main customers". ACM, Skyverse, Mattson blank customer names under 豁免披露.
9. NAURA 2025 AR: no 发出商品 line (shipped goods inside 库存商品 RMB 12.6bn); I1-118. AMEC AR series 2023-25: CCP chambers cumulative >2,800 / >4,000 / >5,000; 发出商品 RMB 1.55/0.87/3.45/3.57bn (2022-25); I1-111/112/117.
10. Correction to I1-110: the 'post-period conversion' for Skyverse (88.28% / 75.06% / 1.85%) is stated by the source as measured to end-Feb 2025 for all three year-ends (not 'end of Feb of next year'). See I1-109 excerpt.
11. Annual-report 产销量情况分析表 (units produced/sold/inventory) found for AMEC (chambers 2023-25), Kingsemi (tools 2024-25): I1-122/123. Inventory in these tables excludes WIP, includes shipped-awaiting-acceptance (value cross-check RMB 4-5m per chamber/tool supports this). Queued Piotech/Hwatsing/Skyverse/Leadmicro/Mattson 2025 ARs and ACM 2024 AR for the same table.
12. Hwatsing 2026 募集说明书 + reply: 发出商品 RMB 1.13/1.65/1.95bn (2023-25 presumed), I1-121; no age table/units in the text opened. Piotech own reply to 2025 inquiry (SSE 688072_20251229_6EO7.pdf, 76 pp) read: stranded finished tools & geopolitical order failures (I1-120).
13. CXMT draft prospectus (SSE 002170_20251230_B8QS.pdf, 365 pp) loaded to look for named-supplier purchase amounts (AMEC/NAURA/Piotech) and domestic equipment share: results below.
14. WebSearch #1-2 (Piotech customers/units): snippet-only; no use.
15. IPO prospectus scan (Hwatsing 2022, ACM 2021, AMEC 2019): Hwatsing p.168 gives named-fab tender share (I1-135); ACM p.161 gives 2019 domestic share by tool type quoted from BOC International (I1-136); AMEC 2019 prospectus regex hits only on US-materials risk text, no domestic-share or tender statement found. ACM 2024 AR p.37 unit table (I1-137). Piotech cumulative chambers (I1-134).

## END SUMMARY (I1 round 2, 2026-10-15)
Candidates: I1-101..I1-137 (37). Grades: mostly A (annual reports, prospectuses, inquiry replies); C for I1-128, 130, 132, 133 (derived or news-relayed); B for I1-136.

### What exists, by channel
- Kind-2 idle pool (shipped, not yet accepted), tools: Piotech 391 (2025; 162/171/325 in 2022-24), AMEC ~1,010 chambers all-equipment (2025), Kingsemi 199 (2025), Hwatsing 324 (2025), Skyverse 324 (2025), Mattson 110 (2025), ACM 201 (2024; 155 implied 2023), LEADMICRO 34 sets (2024-09). These are global customers; only Mattson (66.67% mainland) and Piotech/AMEC (mainland-dominant, not stated) give any China weighting. Value of 发出商品 summed about RMB 14.96bn at mixed dates (see THREAD correction).
- Aging: Piotech >2 years RMB 6.09bn (13.0% of 发出商品, 2025-09); ACM >2 years RMB 177m (10.3%, 2024-09); Skyverse 30 of 155 units >1 year; Mattson 106 of 123 under one year.
- Residence time (12 x inventory / sold, upper bound on ship-to-acceptance): Mattson 3.9-4.8, Kingsemi 5.5-8.7, ACM 8.5-10.4, AMEC 9.2-9.8, Hwatsing 9.3-15.2, Skyverse 10.6, Piotech 13-21 months (I1-130/131/137). Stated cycles: Piotech 3-24, ACM 16 avg (10 contractual), LEADMICRO 6-14, Skyverse 2-9, Mattson 4-6 (12-24 first tool).
- Installed OEM base: AMEC CCP chambers >5,000 cumulative (2025); Piotech >3,400 chambers (2025), ~100 lines; NAURA 1,000th PVD, >1,000 furnaces. Global, not China-only (I1-111, 117, 118, 134).
- Domestic share at named fabs: none from OEM filings except Hwatsing CMP tender shares 21/40/44% (2019-21; YMTC, HH Wuxi, Huali, Jita, I1-135). News only: CXMT <20% prior-gen (>40% next gen expected), YMTC Phase 3 >50% (I1-132, C). By tool type: 2019 ACM table (I1-136, B) vs Bernstein 2025 (I1-133, C).

### Not found / negatives
- No per-fab counts of domestic etch/deposition/track/metrology tools in any OEM filing; 2022+ filings anonymise customers (ACM, Skyverse, Mattson, Hwatsing, CXMT prospectus I1-129). Only the Piotech 2022 prospectus names customers (I1-106).
- NAURA has no 发出商品 line. AMEC 2019 prospectus has no share statement.

### Conflicts (both kept)
- Bernstein (May 2026, relayed): etch ~31%, deposition ~27%, overall 21% (2025) vs SCMP 2026-01-09 lead (35% overall, etch/deposition >40%; WebFetch summary only, not opened). Definitions (value vs units, WFE vs all equipment) unknown.
- Mattson 2024 inventory: AR-implied 136 vs prospectus shipped 123 (inventory includes non-shipped finished goods).

### Unopened leads
- SCMP 2026-01-09 (domestic WFE share 35%): search "SCMP China chip equipment localization 35%" (not opened).
- AMEC 2020-21 inquiry replies (cninfo 1208812265, 1209154145) for aging/customers; Kingsemi 2021 replies (1211640865 loaded, 1212059960); Hwatsing/Skyverse 2024 ARs for unit series; ACM 2025 AR unit table (2026 filing, not checked).
- Mattson/LEADMICRO 发出商品 by customer not disclosed.

### Usage
About 8 WebSearch/WebFetch calls (snippets are leads only); remaining work done via cninfo and SSE PDFs through Chrome pdf.js; roughly 150+ tool calls. Chrome tabs 174387278/298/339 closed at the end.
