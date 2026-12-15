# D2 notes (parts cannibalisation, compatibility, servicers/consumables)
Started 2026-10-15. Log format: query | engine | result.
Already in repo (not re-pulled): B15 sec.1/3/5/6; Q1 index W4-055..058,084..087 (Jinhua), W4-059..062 (Russia PAS5500), W4-038/041/042/049/054/071/076..080 (YMTC), W4-031/069/048 (FT secondary-market parts), W3-031/033/048/116/118/121, W4-015/016, W2-187 (Chinese servicers).

## Search log (running)
1. WebSearch "YMTC cannibalized equipment spare parts Lam chucks WSJ" | hit/dead end: SCMP 2023-09-20 (3235074) opened: YMTC working with Chinese suppliers (a major Beijing-based tool maker) to replace Lam parts; ESC named; no cannibalisation text (paywall after para 5). WSJ "cannibalised" claim still NOT found at any opened source. (B15 same.)
2. WebSearch (ZH) 长江存储 拆机 备件 ... | dead end (SCMP, Taipei Times, Yahoo TW). Yahoo TW 2023-07-20 opened -> D2-012.
3. WebSearch Chinese cannibalizing/stripped for parts | dead end; leads only: kr-asia "China's SMIC stockpiles chip equipment" (not opened), communicationstoday.co.in/?p=250905 (the unverified "prioritize AI chip production" item in B15; not opened).
4. WebSearch Jinhua fate of tools | leads: Wikipedia, bit-tech "end of the road" 2019, computerbase 2019-01. Q1 already has Jinhua (W4-055..058, 084..087). Not re-pulled.
5. Baidu 半导体 备件 拆东墙补西墙 | content-farm only. Hits are AI-generated/self-media (e.g. "报废光刻机拼出28nm芯片", "2026年荷兰断供ASML售后..."). Not usable; D at best. Note: Sina BigNews 2026-02-10 (detail-inhmitaf8376510) is stamped "以上内容均由AI生成" and contains unsupported claims (domestic spares meet "80% of basic maintenance", repair cycle 21->7 days, YMTC "buyback of 700 tools worth $50bn") - DO NOT USE; flagged because such numbers circulate.
6. SEC EDGAR (ASML 10-K 2025, Lam 10-K FY2013) | BLOCKED: "Request Rate Threshold Exceeded" (shared IP, other agents hitting SEC). Did not retry. Q1 already mined the ASML 10-K (W1-217, W1-220).
7. ASML 2015 NXT:1980Di press release via EEJournal reprint | HIT -> D2-001. asml.com press-release URLs redirect to investor page.
8. ASML product pages NXT:2050i / 1980Di / 2100i (asml.com/en/products/duv-lithography-systems/...) | HIT -> D2-002.
9. Lam Kiyo3x press release 2008 + Reliant etch products page | HIT -> D2-003, D2-004. Web search results with no snippets for Lam/TEL/AMAT cross-generation parts; Moov listings (cookie wall, sold) useless.
10. Russia: TrendForce 2024-10-04 (opened) -> D2-005; Kyiv Post opinion (opened; D-grade assertions; one 2018 press quote). RU-language search for Mikron cannibalisation: no hit. No report of Mikron/Angstrem stripping tools.
11. Wire China "YMTC, the Company that Would Not Die" (2026-10-04): paywalled; newsletter summary says 2023 Dutch equipment exports to Hubei rose 4x vs 2022 and YMTC bought Dutch/Japanese tools (supports tool-purchase substitution, not cannibalisation). Cover story not opened. Lead: https://www.thewirechina.com/2026/10/04/the-survivor/
12. Bing ZH ASML前员工 第三方维保 | only self-media (sohu, zhihu, sina AI). Not usable.
13. Cymer XLR 860ix press release 2018 | HIT -> D2-006.
14. CXMT prospectus (SSE 002170_20251230_B8QS.pdf; 365 pp; pdf.js) | HIT -> D2-007/008. No servicing/cannibalisation text (searched 备品备件 0 hits, 备件, 售后, 维保, 原厂, 维修, 出口管制 only a generic risk factor).
15. Hua Hong STAR prospectus (cninfo 1217423536.PDF; 337 pp) | HIT -> D2-009.
16. PRC Leader / Fuller CLM Nov 2023 | HIT -> D2-010.
17. TrendForce photoresist 2025-12-03 | HIT -> D2-011.
18. Wallstreetcn AMEC 2025 results | dead end (no 备件 text).
19. ASML Beijing repair/reuse centre (DCD, 38 refurbished systems 2024) + Select Committee report p.31 | HIT -> D2-016 (B). Select Committee p.9 also says fabs rely on toolmakers to maintain/service tools (context only, not logged).
20. SPIE 7640 NXT:1950i abstract | HIT -> D2-017.
21. ASML XT:1460K / NXT:1470 product pages | HIT -> D2-015.
22. Surplus/harvest parts articles (SurplusGLOBAL PR; Semiconductor Engineering 2014) | D2-013, D2-014 (analogue, C). No measured usable fraction of harvested parts anywhere.
23. Reuters 2026-03-16 via The Standard: Hua Hong F6 7 nm, initial capacity a few thousand wpm by end-2026, SiCarrier tools tested; Fab 6 now 22/28 nm | not logged as candidate (Team I/D3 material); noted for THREAD.
24. AMAT Feb 2025 ($400M loss, about half services) via TrendForce | already in SOURCING_LEADS; not re-logged.
25. Lam/TEL/AMAT/AMEC cross-generation part commonality (EN and ZH) | DEAD END beyond D2-003/004. No public parts-compatibility matrix. Moov-type listings are cookie-walled.
26. ZH search: named third-party etch refurbishers/servicers | DEAD END (generic/content-farm pages only).
27. Huawei/SiCarrier shared-staff, FT "share staff" claim | DEAD END, not opened.
28. SiEn/Pensun second-source search | no usable source.
29. BelGaN equipment auction to Chinese buyers (eeNews 2025-01-20) | lead only, unopened.
30. CSIS DeepSeek/Huawei page | navigated at wrap-up, not read or used.

## END SUMMARY (D2)
17 candidates (D2-001..017): 9 grade A, 1 B, 7 C; none D (counts checked against the jsonl). D2-005/013/014 are analogues (C).

Parts cannibalisation: NO documented case of stripping installed tools for parts at YMTC, SMIC, Jinhua, Mikron or Angstrem. The WSJ "cannibalised" claim has no opened source. Speed/share/ceiling: not publicly measurable. Indirect scale: CXMT spares RMB 2.72/4.11/5.34bn (2022-24), 34.9-48.8% of raw-material spend (D2-007); deflated volume roughly 100/102/125/148 (D2-008, C, my derivation); Hua Hong spares RMB 443m->1,016m, 456k->799k pieces, 2020-22 (D2-009). Any cannibalisation channel must replace a flow of this size. Price premium evidence is conflicting and kept separate: CXMT spare price index +48% to +57% (D2-007) vs Russia 40-50% premium on smuggled tools (D2-005, analogue). Harvested-parts supply: one dealer ~60 tools harvested, 200-300 planned 2026 (D2-013, analogue). Usable fraction: no number found; D2-014 notes failure-to-fit.

Compatibility: primary OEM evidence only. Scanners: NXT:1970Ci field-upgradable to 1980Di (D2-001); the stage/hood/sensor generation break is at 2050i (NXT4) (D2-002); dry NXT:1470 shares NXT body/stage (D2-015); XT is a separate older platform (D2-015); Cymer laser upgrades done in the field, >400 in a year (D2-006). Etch: Lam Kiyo3x features are field-upgradeable options on 2300 (D2-003); Reliant legacy line spans Kiyo/Flex generations (D2-004). TEL, AMAT, AMEC part-level compatibility: nothing public found.

Servicers/consumables: ASML Beijing repair centre (D2-016, B); SMIC routed spares for the advanced fab via older-fab names and third-party vendors (D2-010, C); YMTC tools idle for want of parts (D2-012, C); photoresist shelf life 3-6 months, localisation ~10% (2024), 2021 SMIC hit ~20% (D2-011, C). No directive or evidence found that servicers or consumables are prioritised to AI lines.

Biggest gaps: any measured cannibalisation speed/share; usable fraction of harvested parts; etch part-level compatibility (Lam/TEL/AMAT/AMEC); servicer engineer allocation; consumable priority. Conflicts: none between sources on the same quantity except the price premia above (different goods).
Unopened leads: Wire China "The Survivor" (paywalled); kr-asia SMIC stockpiles; communicationstoday.co.in/?p=250905; BelGaN auction (eeNews 2025-01-20); FT "share staff" claim.
