# C1 notes (TSV front-of-wafer steps: etch, liner, barrier/seed, Cu fill, CMP, bump)
Tab: own Chrome tab 174387360. Method: cninfo hisAnnouncement query (POST from cninfo origin, searchkey works; stock+orgId filter did not) -> static.cninfo PDFs -> pdf.js in page (large PDFs: run async, poll window.__st).

## Search log
- WebSearch AMEC Primo TSV 300E AR -> hit; opened AMEC 2025 AR (cninfo 1225062431) -> C1-001. AMEC 2026 H1 report (1225482884) opened: no TSV-specific statement beyond Twin-Star generic (dead end for new facts).
- ChinaTalk 2025-12-05 "How Far Can Chinese HBM Go?" opened in Chrome -> C1-002/003.
- ICViews via 36kr (zh) opened -> C1-004..007 (company statements relayed; <5% localisation).
- 2024 broker "almost all imported" note: NOT located. wallstreetcn 3720555 "HBM的意外赢家" (opened) is about TC bonders / equipment demand; it contains no 'almost all imported' sentence (only "HBM需要通过TSV...带动刻蚀、PECVD、PVD、ECD和减薄抛光等前道设备增量需求，但相对有限"). Lead still open.
- gelonghui 5382622 (retail "trading notes" blogger, mobile page truncated): lists vendors by TSV step (AMEC deep etch; NAURA TSV all-flow; 微导纳米 ALD; Hwatsing CMP/thinning). Grade D, not logged.
- cninfo ACM Research 2025 AR not yet found (search returned only H1 2025 report).

## Leads not yet opened
- Reuters/Yahoo "China mandates 50% domestic equipment rule for chipmakers" https://finance.yahoo.com/news/exclusive-china-mandates-50-domestic-090850539.html (seen in another agent's tab; relevant to C3)
- HK01 "韩国半导体设备商在华营收跌逾40% 中企设备自给率升破五成" (C3)
- dfcfw broker PDFs: https://pdf.dfcfw.com/pdf/H3_AP202608231828345566_1.pdf ; https://pdf.dfcfw.com/pdf/H3_AP202605311823106893_1.pdf (surfaced by search for Piotech TSV)
- cninfo https://static.cninfo.com.cn/finalpage/2025-09-13/1224658182.PDF (surfaced by Piotech/TSV search; unknown)
- Hwatsing IR record 2026-09-03: https://data.eastmoney.com/notices/detail/688120/AN202609031828965037.html

## Later search log (C1-023..028)
- CSET "Inside Beijing's Chipmaking Offensive" (2025-07-14) opened -> C1-023 (deposition share 2%->7%, NAURA PVD 1%->10%, CMP China +8pp, US CMP still 60%).
- KingSemi 芯源微 AR2025 (cninfo 1225120170, via pdf.js) -> C1-024 (back-end coater/developer: batch use at mainstream domestic packaging plants; temp-bond/debond is C2 scope).
- Tongfu AR2025 (1225112762) -> C1-025 (NAURA equipment/spares RMB 30.13m 2025 vs 13.83m 2024; CXMT entities tiny Tongfu customers; no HBM/TSV keyword).
- Advantools 芯碁微装 AR2025 (1225007990) -> C1-026 (WLP 2000 direct-write litho for RDL/bump/TSV layers; repeat order, volume at multiple top-tier customers).
- Leadmicro 微导纳米 AR2025 (1225246676) -> C1-027 (low-temp ALD/PECVD for packaging: only validation / "development" stage; the least-ready of the liner vendors).
- TrendForce 2025-12-10 (ACM, relaying ijiwei/eastmoney) -> C1-028 (Ultra ECP 3d at Samsung; SAPS at SK hynix/Micron; >RMB 200m HBM order).
- Broker "almost all imported" note: two more searches (zh) returned only TrendForce/TechNews pieces; still NOT located. Do not cite as found.
- SJ Semi (盛合晶微) prospectus and CXMT domestic-share leads (govt-atts.chinadaily, Digitimes, Tom's Hardware): surfaced by search, not opened; no named-fab tool list expected (Q3 I1-129: CXMT prospectus anonymises suppliers).
- Technique: cninfo query works from https://www.cninfo.com.cn origin (relative POST /new/hisAnnouncement/query, searchkey); pdf.js 4.0.379 import only works with the tab ON the static.cninfo PDF URL (cninfo page CSP blocks cdnjs).

## End summary
FOUND: Chinese vendors with annual-report statements for every TSV step: etch (AMEC Primo TSV, NAURA deep-silicon), liner (NAURA D-ALD, Piotech PE-ALD; Leadmicro only validating), barrier/seed (NAURA PVD), Cu fill (ACM Ultra ECP 3d, NAURA ECP), CMP (Hwatsing, HBM line "baseline"), bump coat/litho (KingSemi, Advantools). All customers unnamed. Only named-fab link: Tongfu buys NAURA tools (C1-025). ACM sells TSV Cu-fill abroad (Samsung/SK hynix/Micron, grade C).
NOT FOUND: unit counts; named CXMT/XMC installs; TSV-specific performance gap data (only vendor "international advanced level" claims and ChinaTalk caveat); the June 2024 "almost all imported" broker note; SMEE packaging stepper filing.
CONFLICTS (kept separate, unaveraged): ChinaTalk "likely self-sufficient" (C1-002/003) vs Nikkei/TrendForce "ordered from US and Japan" (C1-018) vs Chosun Biz "etch and packaging need technical supplementation" (C1-021) vs ICViews <5% localisation (C1-004..007). CSET aggregate shares (C1-023) show low share in deposition overall, which is not TSV-specific.
WHY BACK-END MAY LEAD FRONT-END: the TSV/bump/RDL steps are looser (TSV CD ~3-5 um, depth <100 um per ChinaTalk; RDL 2 um) than front-end DRAM patterning; the tools are older-generation packaging products (PVD, plating, deep etch, CMP, coater/developer) already sold in volume to OSATs for years; plus a smaller number of required tools per wafer. This is a derivation (grade C), not a sourced statement.
