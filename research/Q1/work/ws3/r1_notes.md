# W3 R1 notes: ASML's own China service hiring (official channels)

Date of work: 2026-10-14. Files: r1_candidates.jsonl (29 claims, W3R1-001..029), r1_postings.csv (63 rows, every live China posting), this file.

## Bottom line
- ASML's careers site had **63 live China "Jobs" postings** on 2026-10-14 (12 cities). I classed **26 as core field service** (15 FSE/CSE incl. 1 Cymer, 9 UIR install/upgrade/relocation, 2 technical support), 13 as application/field application engineers (litho/overlay and HMI/Brion), 4 repair-centre/manufacturing, 10 service-adjacent (managers, product/D&E, training), 10 non-service.
- **Core service postings by city**: Shanghai 6, Wuxi 4, Hefei 4, Dalian 3, Beijing 2, Shenzhen 2, Wuhan 2, Tianjin 1, Guangzhou 1, Qingdao 1 (W3R1-003). Wuxi/Hefei/Dalian = 11 of 26.
- **Headcount series from ASML's own campus microsite** (campus.51job.com/asml2021..2026): >1,000 (2021), >1,300 (2022), >1,500 (2023), >1,600 (2024), >1,900 (2025), >2,000 (2026); offices 12 -> 14 -> 15 -> 16 -> 16 -> 17 cities (W3R1-009..014). Net growth now about +100 a year.
- **Structure**: local CS branches do install/repair/maintenance; a country-level Regional Technical Support tier (Shanghai, Shenzhen; DUV-specific; Master+ preferred, 4-15 yrs) takes escalations and works remotely on data (W3R1-005, -017). One DUV training centre in Shanghai trains ASML and customer engineers (W3R1-022).
- **No nationality or citizenship requirement appears in any of the 63 postings.** English is stated in about a third (CSE campus notices: "good written and spoken English", "accept travel/shift work"). **9 postings carry a US-EAR clause** ("requires access to controlled technology ... must be legally authorized") (W3R1-004), including Wuxi UIR/FSE, Hefei FAE, Shenzhen CSE, Shanghai Cymer FSE and scanner associate engineer, Beijing repair development. Not uniform: absent from most FSE/UIR postings.
- **Planned hires 2026**: ~300 (Yicai 2026-04-27; W3R1-021). Postings are bunched in the last 10 weeks: 36 of 63 dated Aug-Sep 2026 (W3R1-029).

## What I could not do
- **China-only posting counts over 2021-2025 from Wayback: not possible.** The careers list is JS-rendered (archives empty); the sitemap slugs rarely carry a city; 2022-23 sitemaps have no job IDs. I got only ASML-wide sitemap totals (1580 -> 1326 -> 745 -> 475 -> 442 -> 681; W3R1-027) and a turnover check (60 of 63 live China postings have IDs above the max ID of the 2025-08-01 snapshot; W3R1-028). The substitute time series is the campus-microsite (staff, cities, role-city slots per year; W3R1-009..015).
- Hire counts per posting or per campaign: not published anywhere I could open. "Slots" in W3R1-015 are role-city application buttons, not hires.
- Local-hire share: not stated by ASML. Only "strong localisation capability" (W3R1-019) and 95% of problems solved locally by 800+ CSEs in 2023 (W3R1-020, already in B18).
- Training-centre capacity (seats): not published.
- WeChat (ASML阿斯麦光刻) campus announcements: not reachable. University career sites: HUST homepage had no visible ASML notice and its search form did not submit; Tsinghua/Fudan/SJTU/ZJU/XJTU/UESTC not tried individually (no stable search URL; JS), so the HUST copy of the 2025 notice (W3R1-016) is the only university-channel item.
- Internships (China): not counted.

## Search/fetch log (what I opened, hit or dead end)
Web search tool: budget exhausted by other agents before I could use it (two attempts refused). No search snippets are used anywhere.
1. WebFetch asml.com/en/careers/find-your-job?country=China -> returned "0 results" (CSR). **Dead end**; used Chrome.
2. Chrome tab (own tab, closed at end): asml.com find-your-job. Filter by URL param did not apply; clicking the Location dropdown gave URL `...?country=China&job_country=China&job_type=Fix` and "63 results, 3 pages". Page 3 would not load by URL; enumerated instead by `job_city_state=<City>` for all 12 cities (sum 63) -> **hit**.
3. Fetched all job pages in-browser (same-origin fetch) to read datePosted (JSON-LD), experience band, travel %, workplace, text. **Hit.** WebFetch summaries of 6 pages (UIR Beijing, CSE SZ, CS TSE Qingdao, Cymer FSE, Regional TSE, CSE-Scanner Shanghai) used for body text; wording from those is WebFetch-summary and flagged in the notes of each claim; verbatim quotes in claims were read from page text in Chrome.
4. WebFetch asml.com/en/careers/working-at-asml/china and /students-new-graduates/china -> **hit** (Shanghai DUV training centre; roadshows twice a year; no numbers). Stat counters are animated; read digits from data-value in DOM.
5. Wayback (Chrome only; WebFetch refuses web.archive.org; CDX API "Temporarily Offline"): careers China page 2021-06 and 2022-07 (no counters), 2023-12-17 / 2025-06-14 / 2025-12-30 / 2026-03-04 (Employees 1,000+, 12 offices), 2026-06-16 / 2026-09-08 (2,000+, 17) -> **hit but stale marketing counter** (W3R1-024). Job list page snapshot 2024-12-21: no content (JS) -> dead end. Sitemap snapshots -> W3R1-027/028.
6. WebFetch cn.chinadaily.com.cn (Shen Bo interview 2023-09-27) -> re-verified B18 quotes (W3R1-020). WebFetch Yicai 2026-04-27 -> 300 hires (W3R1-021).
7. HUST careers notice (job.hust.edu.cn/zpinfo1/2263442.htm, 2025-03-27; read in full via Chrome) -> **best source**: roles, cities, English, "接受出差/倒班", Cymer, 1,900 staff, 16 offices etc. (W3R1-016..019). It links the 51job campus site -> the six yearly pages -> W3R1-009..015.
8. campus.51job.com/asml2020 -> no page (null). asml2021..2026 job.html and base pages read via Chrome JS -> **hit**. trip.html (2025, 2026): "敬请期待" (spring fair, dates via WeChat) -> nothing.
9. asml.com/zh-cn/... -> 404. asml.com.cn -> not an ASML site (Vercel 404). Dead ends.
10. WebFetch asml.com/en/company/about-asml/locations -> 14 China cities (Beijing x2 incl. HMI, Chengdu, Dalian, Hefei, Jinjiang, Nanjing, Qingdao, Shanghai HQ, Shenzhen x2, Tianjin, Wuhan, Wuxi, Xiamen, Xi'an); training centres listed only in NL/TW/KR (conflicts with China pages). WebFetch asml.com/en/products/customer-support -> ~10,000 CS staff worldwide; training centres NL and Taiwan (W3R1-026).
11. xiaoyuanzhao.com and nowcoder.com search -> robots disallowed. Not used.

## Observations useful for the model (my reading, not claims)
- Fab-cluster mapping is my own: ASML names no customers. Postings sit in Wuxi (Hua Hong / SK hynix), Hefei (CXMT / Nexchip), Dalian (SK hynix NAND), Wuhan (YMTC), Shenzhen, Shanghai, Beijing, Tianjin. Campus pages also list Xi'an, Nanjing, Xiamen, Jinjiang offices (no live postings there).
- 2026 campus slots dropped CSE entries for Shenzhen, Wuhan, Wuxi, Dalian, Tianjin, Guangzhou (all present in 2025) and added Hangzhou, Chengdu, Shanghai Lingang, UiR, Cymer and Repair. Cause unknown; could be reorganisation, staffing sufficiency or licensing, so do not read it as a demand signal without more.
- UIR (install/upgrade/relocation) is a distinct hiring line (9 postings, 8 of 9 at 50-75% travel) and entered the 2026 campus list: it tracks new-tool delivery and upgrades, not break-fix.
- Experience bands are mostly 0-1 to 4-9 years: the local field force is junior. Senior (10-15+ yrs) posts are managers (Customer Technology Manager, Sr Operations Support Manager) and the DUV regional TSE band 4-15.
- The 2025 Regional TSE notice says TSEs build "the knowledge and experience database" with the local FSE team and work remotely on data: the escalation loop is the part that depends on ASML systems and back-office, not on local labour.

## Incidents
- The scratchpad directory is shared. Another researcher's `addc.py` overwrote mine mid-run, so my candidates 009-026 were appended to `ws2/r3_candidates.jsonl` (lines tagged W3R1-009..026 and one W3R1-TEST), and nine W2R3 lines (024-032) were appended to my file. I moved my lines back into r1_candidates.jsonl (renumbering six that had all received id 009) and moved the nine stray W2R3 lines to `ws3/_stray_W2R3_lines_found_in_W3R1_file.jsonl` (they differ slightly from the copies in ws2/r3_candidates.jsonl, which has all 32 W2R3 lines). **I did not edit ws2/r3_candidates.jsonl, so it still contains 18 W3R1 lines plus W3R1-TEST that should be removed by its owner.**
