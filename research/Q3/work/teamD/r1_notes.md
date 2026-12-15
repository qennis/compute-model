# D1 notes (Team D, round 1): product mix, priority, line qualification
Started 2026-10-15. Log of searches: query | engine | result.
Read: BRIEF, ASSIGN, B15, B20 s1/s3, B21 f5, realloc.mix/ai_use rows, THREAD.

## Log (tool/engine | query or URL | result)
- WebSearch | SMIC quarterly results revenue by application 2025Q4 | hit (leads only: kr-asia, TrendForce 2026/02/11 SMIC record $9.3B 2025 sales, poems)
- Chrome | smics.com/en/site/company_financialSummary (+ ?year=YYYY) | HIT. Earnings releases (HKEX announcements) 2019Q1-2026Q2 are on smic.cdn.shwebspace.com/uploads/<hash>/ER_EN.pdf. Read all 2019-2026 via pdf.js (same-origin fetch from the PDF tab). Cands D1-001..004.
  Note: javascript_tool output truncates ~1000 chars; I read tables in <=1000-char slices.
  Application taxonomy changed: 2019-20 Computer/Communications/Consumer/Auto-Industrial/Other; 2020-23 Smartphone/Smart-home(?)/Consumer/Other; from 4Q23 (restated in 2024 releases) Smartphone/Computer+Tablet/Consumer/Connectivity+IoT/Ind+Auto. Only 4Q23-2Q26 series is consistent (D1-004).
  Node split (FinFET/28nm revenue share) reported only through 4Q21 (e.g., 14/28nm: 1Q20 7.8, 2Q20 9.1, 3Q20 14.6, 4Q20 5.0, 1Q21 6.9, 2Q21 14.5, 3Q21 18.2, 4Q21 18.6 percent of revenue; label "14/28nm" then "FinFET/28nm"). 3Q20->4Q20 drop (14.6 -> 5.0) coincides with the Sept-Dec 2020 Huawei/Entity List restrictions: customer loss moves the advanced-node share by two-thirds in one quarter, but that is demand loss not reallocation. NOT logged as candidate yet (taxonomy/label caveat); consider if time.
  Also 2Q26 capacity +1.7% QoQ vs shipments +14.4%.
- WebSearch | SMIC 7nm Huawei share TD Cowen 15K | leads: semianalysis, 3dtested, heise (SMIC lacks 7nm capacity for Huawei), wccftech 750k, huaweicentral (SMIC to produce 30 Ascend 910B by end 2025 - rumour)
- WebSearch | SMIC Zhao Haijun call capacity allocation | leads: aiweekly.co/alerts/smic-weighs-new-capacity..., TrendForce p=62662, theedgemalaysia node/814508, thestandard 332092 (foreign clients shifting orders back)
- Chrome | itiger.com/news/1107066954 | HIT (SMIC 2Q26 call details). Cands D1-005..007.
- Chrome | semianalysis Huawei Ascend ramp (free part) | HIT. Cands D1-008, 009. Page greeted "Hi Quinn" (user's own Substack session); I did not log in or touch paywall.
- WebFetch/Chrome | tomshardware CXMT IPO 2026-07-27 | HIT (D1-010, 011)
- Chrome | static.sse.com.cn/.../002170_20251230_B8QS.pdf (CXMT draft prospectus 2025-12-30, 365 pp) via pdf.js | HIT: product mix by series, DDR4 stopped end-2024, utilisation 85.5-94.6%, zero HBM mentions (D1-012..014). Final July 2026 prospectus (eastmoney AN2026..., star.sse.com.cn, cninfo 2026-07-09) NOT opened: lead; check whether it adds HBM capacity text.
- Chrome | pausehardware 60k wpm HBM3 (D1-015); technews.tw HBM3 samples Huawei Oct 2025; JoongAng 2026-09-01 (D1-016, 017)
- Chrome | Micron FQ2'25 transcript (fool.com): 3x trade ratio, >4x HBM4E (D1-018)
- Chrome | TrendForce 2024-05-20 PR (D1-019), 2024-05-14 (D1-020), 2025-12-30 (D1-021)
- Chrome | guru3d Samsung 30% of DRAM wafer in 2027: Cloudflare bot check -> BLOCKED, skipped.
- Chrome | SMIC 2025 Annual Report (smic.cdn.shwebspace.com/uploads/AR_EN.pdf, 163pp) + Interim 2026 | customer concentration (D1-022). 'Huawei' not mentioned anywhere.
- Chrome | TrendForce 2025-12-15 Cambricon/SMIC (D1-023); heise 2024-10-23 (D1-024); asiafinancial/Reuters 2024-02-05 (D1-025)
- Leads not yet opened: 3dtested "China's chip champions ramp up... HBM and fab capacity bottlenecks"; thestandard 2026 "foreign clients shifting orders back"; TrendForce 2026/02/25 China 7/5nm fivefold (B20 has it); tmtpost 8051488; FT Aug 2025 'China aims to triple AI chip output' (aol.com copy: aol.com/news/china-aims-triple-ai-chip-111834009.html)
- Chrome | sdxcentral TSMC 2021 (D1-026); asiafinancial Reuters Nov 2024 (D1-027); TechInsights Mate 60 Pro (D1-028)
- SEC.gov: "Request Rate Threshold Exceeded" (shared rate limit across agents); UMC 6-K 2021 not read. guru3d: Cloudflare bot check - blocked. aol.com FT copy: 404.
- Chrome | itiger SMIC 4Q25 call (D1-029). Posted 2 items to shared/THREAD.md (D1->I, D1->D).
- Chrome | koreaherald 10821616 (CXMT final prospectus use of proceeds; no HBM project) -> D1-030. TrendForce 2025-03-18 (Samsung HBM3E Nvidia qualification) -> D1-031. WebSearch for UMC/GF 2021 shortage reallocation returned snippets only (eetasia, fusionww, TrendForce 20210831): not opened, no candidate.
- Re-read shared/THREAD.md before finishing (D3 failed-fab leads, I1 redaction flag, I2 Hua Hong Wuxi table, my two posts). D_posts.md and I_posts.md empty at that time.

## END SUMMARY (D1)
Candidates: 31 (D1-001..031). Grade A: 001-004, 012-014, 022 (SMIC and CXMT primary documents). B: 018, 026, 028. C: most others. D: 015 (CXMT 60k wpm HBM3, third-hand). Analogues (analogue:"y", C max): 018-021, 026, 031.
By channel:
- Mix inside AI fabs (SMIC): revenue share by application moves 5-7pp per quarter at most (smartphone 31.2% 1Q24 -> 16.9% 2Q26; largest one-quarter move -7.1pp 2Q24->3Q24) on capacity growth of about 3.4%/q; utilisation 80.8% -> 93.7%; 12-inch near full; 5% reserved for R&D; largest customer 8.0% of 2025 revenue. No node, customer or AI split since 4Q21. Revenue share is not wafer share (ASP confound).
- Huawei priority: Reuters 2024 (Ascend over Kirin, phone output cut) is C; SemiAnalysis 2025 says Ascend gets a "relatively low percentage" (at most 20k of 45k wspm). TD Cowen about 15k of about 20k (B20) is not reconciled with this. Both kept separate.
- Qualification/speed: SMIC install-to-customer mass production about 16 months (C); 910C samples -> targeted volume about 2 quarters (C); first 7nm product -> at-scale SoC 13-14 months (B); Samsung HBM3E Nvidia audit -> expected qualification 2-3 quarters (C, analogue).
- CXMT: product mix DDR+LPDDR only (no HBM line in draft or final prospectus per SemiAnalysis); utilisation 94.6% 1H25; HBM3 samples Oct 2025, small-scale HBM3E production reportedly Aug-Sep 2026; yield about 25%; HBM wafer trade ratio 3x (Micron) to above 4x (HBM4E); 60k wpm HBM claim is D-grade.
- HBM analogues: incumbents converted more than 20% of DRAM lines in about 5-6 quarters; Samsung HBM capacity +47% (170k -> 250k wpm) in about 12 months; HBM about 14% of total DRAM wafers end-2024; TSMC MCU +60% in about 2-3 quarters.
Could not find: SMIC wafer or share allocated to AI; CXMT HBM wafer volume with a real source; any China capacity-moved-per-quarter figure; UMC/GF 2021 reallocation primary data (SEC rate limited).
Conflicts (not averaged): SemiAnalysis "mobile better business sense" vs Reuters 2024 Ascend priority; CXMT 60k wpm HBM (D) vs no HBM in prospectus and Hana "few thousand wpm" (B21); Ascend share SemiAnalysis vs TD Cowen.
Unopened leads: 3dtested "China's chip champions ramp up..."; thestandard 332092; TrendForce 2026/02/25 (7/5nm fivefold); tmtpost 8051488; CXMT final prospectus (eastmoney, star.sse.com.cn, cninfo 2026-07-09); MK/TechPowerUp original on 60k wpm; Reuters originals for Huawei priority; SMIC 2020-21 14/28nm share series (in notes above, not a candidate).
