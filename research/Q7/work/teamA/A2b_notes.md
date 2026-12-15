# A2b notes (round 2): second/third tool tables and vendor identity

## Search log
- tfme.com 环境公告 list (news/19/, 7 pages): HBM project appears TWICE: 2025-01-24 (news/1380.html, 2.1MB, = A2-002..008) and 2025-06-09 (news_detail/3.html, 3.7MB, 57 pp, same cover date 2024-11). Opened the second via the site's PDF viewer + pdf.js: it has an extra 'original EIA vs as-built' column. HIT -> A2-101 (original EIA 100 units = as built; +1 DHF cleaner = 101; no vendor/origin; no dry-etch, PECVD or plating tool row in either posting; plating chemistry is described incl. '一体化电镀机', Cu pillar growth 1-3 um/min, ~7.2 min).
- tfme.com news_detail/16 (2025-11-28 高性能计算及通信 项目 全本公示): only a Baidu-pan link -> dead end. 通富通科 存储芯片封测 (bidcenter news-402212146-17, 2026-01-22): approval notice lists 磨片机/激光切割机/扩片机/键合机/外观机/机械手/测试机, numbers redacted ('84.(略)片') -> no counts, dead end.
- Tongfu 2026 private placement (RMB 4.22bn, four projects incl. 存储芯片封测 RMB 88.8m... see A2-011): 募集说明书(注册稿) dfcfw H2_AN202607031826702614_1.pdf and 问询函回复 H2_AN202606011823126700_1.pdf -> BEST FIND: equipment by country of brand with named suppliers (A2-102/103/104/105). WebFetch/WebSearch not needed.
- Tongfu IR record 2026-07-17 (dfcfw H2_AN202607171827057994_1.pdf): nothing on HBM/CXMT/equipment. Dead end.
- SJ Semi 审核问询函回复 (sse 002104_20260107_KCNQ.pdf, 372 pp): says it has NOT entered 3D homogeneous (HBM-type) integration -> A2-106. Equipment-origin section not found in the first ~260 pages searched.
- ajunews 2026-09-02 column (CXMT HBM3E, where TCBs came from): Hanmi delivered several TCBs to CXMT in 2024 per SemiAnalysis (relay) -> A2-107 (C).
- DART dsaf001 for Hanmi 20250516000319 in my tab: 'Frame showing error page' (twice). BLOCKED/unread; counterparty not seen.
- Brave Search (search.brave.com/search?q=...) WORKS in Chrome with get_page_text, no CAPTCHA seen; WebSearch budget exhausted (shared 200/turn limit hit).
- JCET Jiangyin registry (xypt.china-eia.com) not reached; zhaobiao/jiangyin earlier dead ends (see A2_notes).
- eastmoney announcement API (np-anotice-stock.eastmoney.com/api/security/ann?...stock_list=<code>) opens in Chrome as JSON and lists announcements with art_code; PDFs at https://pdf.dfcfw.com/pdf/H2_<art_code>_1.pdf. Useful for any listed company.
- CXMT registration-draft prospectus (sse 002170_20260527_23QQ.pdf, 372 pp, all pages text-searched in Chrome): 0 pages with HBM/TSV/硅通孔/高带宽存储; packaging outsourced (p.27); use of proceeds = 3 DRAM projects, no packaging line -> A2-108, A2-109. (Another agent had the same PDF open; no overlap in candidate files checked.)
- Not done: Chinese tender awards (chinabidding.mofcom.gov.cn needs a form query; Brave returned only generic index pages); JCET Jiangyin registry page; Hanmi DART counterparty (frame error page both times).

## End summary (A2 round 2)
FOUND (9 candidates, A2-101..109)
- A2-103/102/104/105 (A,A,A,C): Tongfu's 2026 placement documents give, for the first time, planned equipment by brand country with named suppliers: China 17.98%, Japan 42.41% (Advantest, DISCO, TOWA, fasford), US 11.63% (Lam, K&S, Teradyne, KLA), Singapore 11.60% (Besi, ASM, STI), Taiwan 6.22%, Korea 4.09% (Hanmi, Vision Semicon); foreign 75.95% = RMB 2.397bn of about RMB 3.16bn; four projects incl. memory packaging (grinder, die attach, laser dicing, bonder). Plus a function table of foreign vs domestic suppliers (grinder: DISCO/TSK vs Hwatsing, Maxwell, Jingsheng, Heyan). Planned, not installed; not HBM-specific; no TSV etch/CVD entries.
- A2-101 (A): second posting of the Tongfu Nantong HBM EIA with original-EIA column: approved plan 100 units = as-built, +1 DHF cleaner = 101; 5 TCBs were planned from the start; still no vendor and no dry-etch/CVD/plating tool rows.
- A2-108/109 (A): CXMT's May 2026 registration prospectus still says packaging is outsourced; zero HBM/TSV pages in 372; proceeds list names no packaging.
- A2-106 (A): SJ Semi says it has not entered 3D homogeneous (HBM-type) stacking: closes SJ Semi as a CXMT-HBM site.
- A2-107 (C): Hanmi 'several' TCBs to CXMT in 2024 (SemiAnalysis via Ajunews); The Information 31 Aug 2026: CXMT small-volume HBM3E, T-Head and Cambricon qualifying.
NOT FOUND
- Tool counts (even redacted) for 通富通科 memory project; XMC, JCET Jiangyin HBM EIAs; any 中标 notice naming a foreign HBM-tool vendor; DART Hanmi counterparty; CXMT own stacking site or Shanghai plant tool list.
CONFLICTS
- CXMT prospectus (no packaging line, no HBM) vs press that CXMT is making HBM3E in small volume and owns a Shanghai packaging plan; the two fit only if stacking is at a contract house or in a line outside the reporting entity (A2-016, A2-107, A2-108).
- 75.95% foreign share (A2-102) vs 17.98% domestic (A2-103) leaves 6.08% unallocated: not reconciled.
