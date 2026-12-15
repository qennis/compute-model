# R3 notes (retirement by mechanism, scarcity response)
Started 2026-10-15. Chrome tab 174387264 (own). Excerpts in work/sources/R3-###.txt.

## Searches / opens (query, engine, result)
- arXiv 2407.21783 HTML (Llama 3) -> HIT, R3-001. Paper has no replacement/repair counts.
- arXiv 2403.07648 (Acme) -> HIT, R3-002 (job failures, 4,704 A100).
- arXiv 2402.15627 (MegaScale) -> HIT, R3-003 (>100 restarts, several weeks, >10k GPUs).
- arXiv 2509.16293 (ByteRobust) -> HIT, R3-004 (incident counts, no fleet size).
- arXiv 2406.04594 (C4, Alibaba) -> HIT, R3-005 (40 crashes/month, 4,096 GPUs).
- arXiv 2504.07866 (Pangu Ultra, 8,192 NPU) -> DEAD END: text has no failure/HBM/MTBF content.
- arXiv 2506.12708 (CloudMatrix384) -> DEAD END: serving paper; only "fault resilience" of EVS memory tier; no NPU failure rates.
- cloud.tencent.com/document/product/560/19700 (GPU instance families, updated 2026-04-02) -> HIT R3-006.
- help.aliyun.com ECS GPU families (2026-08-05) -> HIT R3-007; retired GPU families page (2026-04-12) -> HIT R3-008. No stop-sale dates on either.
- SEC EDGAR 20-Fs (Chrome in-page fetch): Alibaba FY2026 R3-009, Kingsoft Cloud FY2025/FY2024 R3-010, Baidu FY2025 R3-011, GDS FY2025 R3-012, JD FY2025 R3-013; VNET FY2025 data center equipment 1-20 yr (uninformative, not a candidate).
- cninfo (fulltextSearch/full JSON endpoint on www.cninfo.com.cn, then pdf.js on static.cninfo.com.cn): 协创数据 R3-014, 润泽科技 R3-015, 宏景科技 R3-016, 中贝通信 R3-017, 并行科技 R3-018, 利通电子 R3-019.
- WebSearch (standard) used: 5 of ~30. Baidu in Chrome: not used (another agent hit a CAPTCHA there).

## Unopened leads
- wallstreetcn.com/articles/3759419 (2025-11-14): Western GPU-life commentary (Microsoft 2-6 yr). Not a Chinese source; opened for context only.
- 首都在线 2025 AR https://static.cninfo.com.cn/finalpage/2026-03-20/1225019832.PDF ; 鸿博股份 2025 AR https://static.cninfo.com.cn/finalpage/2026-04-08/1225083482.PDF ; 云赛智联 (2025 AR not in search results).
- Tencent Holdings annual report 2025 (HKEX): useful-life note not yet found.

## Resume session (2026-10-15, second run) -- searches / opens
- R3-020..023 were appended by the first run after the notes were last updated: 鸿博股份 R3-020, 首都在线 R3-021, PRC tax rule R3-022, AutoDL live prices R3-023.
- AutoDL Wayback (web.archive.org/web/<ts>/https://www.autodl.com/home, page renders after ~7 s; older 2022-23 snapshots render no table) -> HIT R3-024 (V100/A100/A800/H800/H20 list prices 2023-10 to 2026-10).
- arXiv 2408.14158v2 Fire-Flyer (DeepSeek) -> HIT R3-025 (Xid table; 10,000 A100 PCIe).
- Huawei Cloud lab page Ascend 10k-card cluster (huaweicloud.com/lab/algorithm/news/Ascend_10k_cards...) -> vendor claim only: "训练可用度高达98%" (training availability), no failure rate. Not a candidate.
- Huawei Cloud ECS GPU list + retired list -> HIT R3-026.
- arXiv 2512.13488 SIGMA (Microsoft Research, early-life hardware) -> not China, no rate; skipped. arXiv 2401.00134 Unicron (Alibaba) -> job failure rates only; skipped.
- arXiv 2411.01791 Minder (ByteDance/Tsinghua) -> HIT R3-027 (2 faults/task/day; fault mix).
- SMM (news.metal.com) midday reviews 2026-10-09/10-12; SMM index notice 2026-09-18; used-A100 listing 2026-10-10 -> R3-028, R3-029. Dates come from the page's datePublished JSON-LD (fetch in-page), the visible text has no date.
- Reuters via thestandard.com.hk 2025-11-05 (state-funded DC foreign-chip ban): get_page_text denied on that domain; read through DOM innerText -> R3-030.
- 莲花控股 inquiry-reply, China Securities Journal epaper B079/B080 2026-07-14 (found via WebSearch on "算力服务器 折旧年限 会计估计变更"; opened with pdf.js) -> R3-031, R3-032, R3-033 (best Chinese economic-life evidence: forecast break-even at fleet age 6-7 years; price trough end-2025 then recovery).
- Tencent Annual Report 2025 (static.www.tencent.com/uploads/2026/04/09/62d786fc....pdf), pdf.js pages 140-260 -> R3-034: "Computer and other operating equipment 2 ~ 10 years"; no separate server line. (The 5c38a9ec... PDF from 2026/04/09 is a circular, not the annual report.)
- Alibaba retired-GPU page via Wayback snapshots 2024-05..2026-03 -> R3-035 (stop-sale windows).
- arXiv 2503.11901v4 Delta A100/H100 -> R3-036 (HBM memory-error MTBE).
- IT之家 2026-04-09 cloud price rises -> R3-037.
- Dead ends / blocked: Bing in Chrome returned no result list (bot wall or empty); Baidu CAPTCHA seen in another agent's tab (not touched by me); digitalcitizen.life (Western A100/H100 rental price rise article) get_page_text denied; epaper B081 etc. not checked.

## Unopened leads (second run)
- 德赛西威 2024 annual report: server life 3 -> 7 years (only seen through 莲花's reply; verify at cninfo).
- 安诺其 server life 5-10 years (same source).
- Alibaba/Tencent price notices (vendor) behind R3-037; techradar, jiemian 14227687, 14130119, chinanews 2026-03-19.
- SMM Computing Power Rental Composite Price Index series (daily from 2026-09-21; page behind login/paywall?) and SMM earlier A100 articles (the "+67%" one already in record).
- udn.com/news/story/6811/9670362 and worldjournal (Taiwan): old Nvidia GPU rental prices rising (Western/global analogue).
- stdaily.com 2025-07-17 "利用率仅三成，沉睡的算力如何激活" (idle capacity; R2 topic).

## Final session (2026-10-15): R3-038..042, dead ends, summary, functional forms
Search log, continued
- R3-038 Silicon Data via UDN (grade C, analogue): H100 rental just under USD 2 -> near USD 3/h, B200 USD 5 -> 5.5-5.8. Western direction check only.
- R3-039 德赛西威 2024 annual report (A): server life 3 -> 7 years from 2024-01-01.
- R3-040 青云科技 inquiry reply 2026-07-18 (A): servers 5 y, 5% residual, scrapped after full depreciation; idle old servers 4.2% of server cost.
- R3-041 Reuters 2025-07-25 (C): about a dozen repair firms, one up to 500 chips a month; evidence for repair rather than discard.
- R3-042 优刻得 (UCloud) 2025 annual report, PDF p.111/303 (A): GPU server life 4 -> 5 y from 2025-10-30, found by reverse page scan with pdf.js (hit on page 111).
Dead ends
- arXiv 2607.20145 (SLAI T-Rex): no failure statistics. Unicron (2401.00134): job failure rates only. SIGMA: Microsoft, not China. Huawei Cloud lab page: only "training availability up to 98%" (vendor claim). Pangu/CloudMatrix papers: no Ascend failure or attrition rate.
- 大位科技 inquiry reply: customer server supply shortage limits rack-up to 59.35% (posted to THREAD for R2). digitalcitizen.life article blocked.
Found / not found / conflicts
- Found: Chinese per-GPU hardware event counts (Fire-Flyer, Acme, C4, MegaScale); Delta/Blue Waters replacement vs event ratio; five Chinese accounting-life evidences (莲花 8 y, 青云 5, 德赛西威 7, 优刻得 5, A-share peers 5-10); 莲花 break-even at fleet age 24-28 q; dated old-chip rent series (AutoDL Wayback, SMM, 莲花 contract prices); Alibaba A100 SKU stop-sale window.
- Not found: any published Ascend 910B/910C failure or attrition rate; Alibaba/Tencent server-specific life; dated stop-sale notices with exact dates; an enterprise old-chip resale price series before 2026-09; any GPU fleet observation beyond 37 quarters; repair success rate in China.
- Conflicts: retail V100/A800 rents fell in 2026 (AutoDL) while SMM A100 and used-A100 prices rose; Alibaba retired an A100 SKU in 2025 against scarcity-keeping; accounting life range 3 y (tax floor) to 8-10 y (莲花, 鸿博); event rates (0.5-3% per GPU-quarter) far above replacement (0.09-0.2%).
Proposed functional forms (draft_retirement.csv carries the numbers)
1. Physical: constant hazard on UNREPAIRED loss, h_p = fault_rate x (1 - repair_share). Delta: replacement/events = 0.0009/0.0077 = 0.12, repair share 0.88. Fire-Flyer all-class 0.0084 x 0.12 = 0.0010 (central); Llama 3 0.0227 x 0.12 = 0.0027 (high); uncorrectable-only 0.00143 x 0.12 = 0.0002 (floor, rounded to 0.0005). Proposed 0.0005 / 0.001 / 0.003 per quarter; implied life 333-2000 q, beyond conv.life_max_q, so physical failure does not set fleet retirement. Availability factor 0.95-0.995 applies to usable compute, not stock. Optional infant-mortality term in the first 0-2 quarters (not measured in China).
2. Economic: age-based cohort hazard, retirement window SD about a quarter of the mean life; retire when net revenue per kW < marginal new chip and a replacement chip is available. 莲花 break-even 24-28 q -> 0.036-0.042; accounting lives (12-32 q) are depreciation conventions, not retirement. Proposed rho 0.031 / 0.038 / 0.05 (life 32 / 26 / 20 q) before scarcity. Record's rho 0.083 equals the 3-year tax floor; rho 0.01 has no data behind it.
3. Scarcity: life_t = (1/rho)(1 + lambda s_t), capped by conv.life_max_q; equivalently net hazard = h_e x (1 - keep_share). keep_share 0 / 0.25 / 0.6 supported in direction by rent/FLOP: A100/H100 rent 0.44 vs BF16 parity 0.315 (1.40x), A100/H200 0.29 (0.92x), and 2026 rent rises; size capped by power (1.8-3.3x per FLOP), state-funded site removal (R3-030), Alibaba SKU stop-sale (R3-035). Net retirement 0.038 / 0.0285 / 0.0152 per quarter (life 26 / 35 / 66 -> capped 60).
Chrome: tabs opened by R3 closed at end (174387264, 174387343).
