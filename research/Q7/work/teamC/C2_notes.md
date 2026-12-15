# C2 notes (thinning, temp bond/debond, dicing, die bonding, molding)
Started 2026-10-15. Log: query | engine | result.
- WebSearch x4 (PrecixioNext TC-NCF; Hwatsing thinning; Huafeng TCB; Chinese TC bonder Hanmi): only link lists, no text; leads only.
- Baidu 普莱信TCB (Chrome): hit. Baidu redirect links (baidu.com/link) do NOT load in my tab (error page) -> use DuckDuckGo html (html.duckduckgo.com/html/?q=) and read result links via JS (strip query strings from output or the tool blocks it).
- iccsz.com / semi-insights.com (http) pages don't load; Sohu reposts of the same PR work. Tianyancha news redirects (blocked). Toutiao article pages load via innerText (get_page_text sometimes denied).
- eastmoney data.eastmoney.com/notices/stock/<code>.html lists a company's announcements; detail pages show full text for short filings (IR records); long reports need pdf.dfcfw.com/pdf/H2_<ANid>_1.pdf (for IR record this URL is a .docx served as pdf: pdf.js fails; for long reports try pdf.js with async polling, 45s CDP timeout).
- Leads unopened: Zhihu zhuanlan 2055256708755223786 (国产键合设备竞速2026), zhuanlan 2053441054813295455 (盘点), gelonghui m.gelonghui.com/p/5382622 (HBM设备厂商梳理), eu.36kr.com/zh/p/3595478501064706 (国产半导体设备强势出击，大举进军HBM市场), caifuhao.eastmoney.com/news/20260528001800130267520 (AI-looking comparison; D).
- Hwatsing: IR record 2026-09-03 (eastmoney mirror) hit; H1-2026 report (dfcfw pdf, pdf.js, 196pp) hit; 2026 private placement prospectus 注册稿 (dfcfw H2_AN202609071829100080_1.pdf) hit (thinning share rank, CMP baseline on HBM lines, domestic thinning market RMB3bn->5bn). 2025 annual report (cninfo 1225156951.PDF, opened by another agent) not yet read by me: lead for thinning revenue/units.
- Piotech FY2025 AR (cninfo 1225222226.PDF, 278pp) hit. NOTE: Piotech has NO temporary bond tool (laser lift-off after permanent bonding only). Pleione D2W hybrid = in customer validation. Dione W2W in production with repeat orders.
- Piotech Oct-15-2026 filing: 发行股份及支付现金购买资产 (acquiring 无锡尚积半导体) — draft report AN202610151830529597 on eastmoney: not read (possible 3D integration disclosures).
- Korean press: Seoul Economic Daily 2025-06-23 (Hanmi multiple TCBs to China in 2024) hit via Nate; Chosun Biz 2026-01-20 (Naura/Maxwell/U-Precision) hit (paywall-truncated); Newspim 2026-08-26 (Naura H1: hybrid bonder W2W + D2W "mass production stage", relay of Securities Times) lead only.
- Naura (002371) H1-2026 report: pdf.dfcfw.com/pdf/H2_AN202608250006748930_1.pdf (loading).
- caifuhao.eastmoney 20260715233817970739970 (CXMT packaging partner shares, Tongfu ~100% HBM): AI/forum-like, D, not logged.
- tianyancha news, iccsz.com, semi-insights: not loadable.

## Late additions (C2-023 to C2-031), 2026-10-15
Mechanics: listed-company filings read via eastmoney list page -> detail page -> pdf.dfcfw.com mirror with pdf.js (cdnjs 4.0.379); IR records filed as docx raise InvalidPDFException, so the detail-page text was used instead.
- Maxwell IR 2026-08-25 (C2-023): leading domestic share in dicing/grinding/polishing/laser, bond/debond only "being advanced". No bonder claim.
- Han's Laser IR 2026-10-08: 0 hits for bonding/HBM/thinning. Dead end.
- Quick Intelligent H1 2026 (C2-024): TCB still customer sampling, no customer named; 0 hits for CXMT, Huawei, JCET, SJ Semi. Sohu listicle (C2-025, grade D) claims Huawei verification, JCET/SJ Semi small batches and CXMT tie: unsupported by the filing, kept as separate candidate.
- Nextec H1 2026 (C2-026): only domestic molding vendor found; wafer-level compression molder still in design; no HBM/MUF mention.
- KingSemi H1 2026 (C2-027): temp bonder/debonder passed multiple customers, "starting to ramp"; HBM named; no unit count. Best domestic temp-bond evidence.
- GL Tech H1 2026 (C2-028/029): dicers in volume sales for advanced packaging; grinder 3230 in customer validation; 3330 grinder-polisher in prototype testing.
- Xinyichang H1 2026 (C2-030): HAD8212advanced die bonder +/-3 um, HBM listed as application, no TCB or hybrid.
- Lianded H1 2026 (C2-031): no HBM/TCB/hybrid at all, contradicting the Sohu listicle.

## End summary
FOUND: primary-source (A) evidence of domestic supply for thinning (Hwatsing in units, GL Tech/Maxwell earlier-stage), temp bond/debond (KingSemi ramping, Naura batch), dicing (GL Tech volume, Hwatsing), W2W hybrid (Piotech Dione in production), molding (Nextec, pre-HBM).
NOT FOUND: any filing or primary page naming CXMT, XMC, Tongfu or the Huawei-linked consortium as a customer of a domestic back-end tool; unit counts for domestic TC/TC-NCF bonders; domestic MR-MUF-class molding/underfill; UPH, stack-height or yield numbers for any Chinese HBM bonder; OEM (Hanmi, ASMPT, Hanwha) HBM TC specs on their own sites (Hanmi spec is image-only; Hanwha SFM5 page is a die bonder, +/-5 um, UPH 15K, not a TC bonder).
CONFLICTS (kept separate): Quick TCB status C2-024 (A, sampling) vs C2-025 (D, shipping to JCET/SJ Semi/CXMT); Piotech D2W in validation vs Naura D2W "industrialised" (C2-013 vs C2-022); Hanmi China delivery "not large-scale" (C2-018) vs later Hana/Merrill exports claim (in B21).
Weakest link: HBM-grade TC bonders (no domestic volume evidence; only sampling claims). Strongest domestic position: thinning, CMP, dicing and temp bond/debond.
Unopened leads: Hwatsing FY2025 annual report thinning revenue; Piotech 1H26; Huafeng 华封 (private), Han's TCB, 艾科瑞思; Hanmi/ASMPT/Besi spec sheets for TC bonders.
