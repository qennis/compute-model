# Team A gaps after round 1 (verifier, 2026-10-15)

## Verified (claim_ids in verdicts_r1.jsonl)
- **Tool table, one line only:** Tongfu Nantong HBM-chiplet line, 100 units as built in trial production (Nov 2024): 5 TCB, 1 temp bonder, 1 laser debonder, 1 grinder, 1 CMP, 29 inspection/metrology. No vendor/origin column; no row for the dry-etch, PECVD or plating steps the process text describes (Q7-A-001..009, A).
- **XMC:** ~16-tool W2W multi-wafer-stacking retrofit for >=3k stacked wpm, planned 2024 (Q7-A-026, B).
- **CXMT:** packaging wholly outsourced through mid-2025; no HBM/TSV text; no Shanghai land or packaging entity (Q7-A-010, A). The Shanghai RMB 17.1bn HBM packaging plant exists only as a 2024 Bloomberg relay (Q7-A-011, C).
- **Wafer starts:** one SemiAnalysis path (5k/30k/55k/100k wpm, end-2025 to 2028), plus separate 50k (2026) and 60k-target (D) stories. All C or D (Q7-A-034..046).
- **Yields:** SemiAnalysis 35x70 = 24.5% vs ChosunBiz 30x70 = 21% stated as ~25% (14% on TechNews's reading). Unresolved (Q7-A-048..051, C).
- **Customs:** China tariff-line imports reproduced. Korean-origin 84864029 is US$136m in 2025 and is the bonder upper bound. Korean 848640 exports are mostly handling equipment (Q7-A-012..025, A for values).
- **Per-tool OEM specs:** grinder 20 WPH; Besi TCB 2,500 UPH ceiling; ECP 8 chambers; TB/DB >40/h (A/B). There is **no sourced HBM TC-NCF UPH**: the bonder counts (Q7-A-052/053/085) stay C/D because of it.

## Missing, by importance for the model
1. Vendor and origin of any back-end tool at a named Chinese HBM site (CXMT, XMC, Tongfu, JCET, SwaySure). Zero documents so far.
2. A sourced HBM die-bonder throughput (TC-NCF UPH, or mass-reflow placement rate). This one input drives `hbm_bond` counts by up to 10x.
3. CXMT's own stacking capacity and site (Shanghai plant status; Tongfu share; Hefei Peyton), plus the original sources for the wafer-start path and the 25% yield.
4. Where the dry-etch/PECVD/plating tools for the Tongfu line sit (another table or an omitted row).

## Round-2 assignments
**A1: HBM bonder and thinning throughput from primary or near-primary sources (fills gap 2; target numbers: TC-NCF UPH per bonder for 8-high HBM3/3E, and DISCO grinder WPH at 30-50 um).**
- ECTC/IEEE papers on HBM TC-NCF or MR-MUF throughput. Start with the unopened lead ECTC2023 349800a878 (conferences.computer.org PDF; use pdf.js in Chrome) and IEEE 10195559 (D2W TCB >300 UPH, potential 1,100). Search IEEE Xplore abstracts with 'thermocompression bonding HBM UPH' and 'gang bonding HBM throughput'.
- OEM brochures: ASMPT FIREBIRD TCB brochure PDF (semi.asmpt.com product page has the link); Hanmi IR presentation PDFs (hanmisemi.com IR section; DART business report II.2 product table); Shinkawa/Yamaha TCB pages; DISCO DFG8541/DGP8761 catalogue PDFs (disco.co.jp product pages); SUSS XBC300 and TEL Synapse temp bond/debond WPH.
- Korean press with UPH: thelec.net idxno=5236 (Hanmi vs Shinkawa at Micron); Naver search '본더 UPH' / 'TC본더 시간당'.
- Check whether the Tongfu line's 5 'TC bonders' are placement tools for mass reflow (the process text says flux + reflow + underfill).
- Sites: 3dincites, trendforce, thelec, besi.com, accretech.com, acmr.com and servethehome all opened fine in round 1. hanmisemi spec tables were not in the page text. newdaily.co.kr blocked text extraction.

**A2: second and third tool tables plus vendor identity (fills gaps 1 and 4; target: tool counts by step for a second HBM line, and any manufacturer/country column).**
- Tongfu Nantong HBM line **completion acceptance (竣工环境保护验收)**. It should exist after the Nov 2024 trial production. List tfme.com 环境公告 (news list pages next to /news/1380.html) and open any 验收 PDF through the site's viewer (PDFViewerApplication works). Acceptance tables often give actual tool counts.
- Tongfu 2024-09 'HBM chiplet upgrade and capacity expansion' 报告表 (tfme.com/news/1344.html). Try the preparer's site yuanhenghj.com (it hosted other Tongfu PDFs) and the china-eia.com registry entry z1qm26. **Do not use Baidu Pan or Baidu search** (CAPTCHA).
- 通富通科（南通）存储芯片封测产能提升项目 报告表 (崇数据批〔2026〕31号; bidcenter news-402212146-17 names 磨片机/激光切割机/键合机): get the counts.
- JCET 长电微电子(江阴) HBM-chiplet 报告表 (xypt.china-eia.com id=2749247083436320695): try the registry page in Chrome.
- Vendor side: Hanmi DART 단일판매·공급계약 disclosures 20250516000319, 2026-09-29 and 2026-10-06. Read the counterparty field inside the dsaf001 iframe; DART works in Chrome per B3, and the frame URL can be opened directly. Also China 机电产品国际招标 award notices (chinabidding.com.cn 中标结果) for 通富/长鑫/新芯 + 键合机/减薄机/临时键合.
- Sites: bidcenter, tfme.com and sse/cninfo PDFs work. Baidu and DuckDuckGo hit CAPTCHAs. zhaobiao.cn is member-only. jiangyin.gov.cn was unreachable.

**A3: originals behind the capacity and yield numbers, plus CXMT stacking capacity (fills gap 3; target: CXMT stacking capacity in wafers/month by site and date, the original wafer-start statement with its units, and the ChosunBiz stage yields).**
- Open the originals: ChosunBiz 2026-09-09 CXMT HBM3 yield article (biz.chosun.com; search Naver for '창신 HBM3 수율 25%'). Check whether '70%' is a share of front-end passes and how '25%' is derived. Then the SemiAnalysis 2026-06-23 CXMT piece (free section) for the 5k/30k/55k/100k path and its units.
- CXMT stacking capacity: Tongfu FY2025 annual report and 1H26 report (cninfo; HBM/高带宽 capacity, CXMT-related sales). Search for Shanghai plant status ('长鑫 上海 先进封装 环评', '闵行 长鑫 封测', '临港 存储 封装 项目' on sthj.sh.gov.cn 环评公示 lists). Also check CXMT's Sep 2026 'back-end test plant phase II' (Q3 D1-108) for any 封装 scope.
- Customs follow-up: if China's customs portal still gives country-level (not province) monthly tables to a browser query without a CAPTCHA (HS_MAPPING says nine files were exported this way), extract 84864029 and 84864039 by origin for 2025-01 to 2026-08. That would explain the July 2025 Korean spike. Stop at any CAPTCHA.
- Sites: TechNews, Epoch, alphasquare (Hana PDF via pdf.js), core.asiae.co.kr, TrendForce news and pausehardware all worked. view.asiae.co.kr article pages also worked for me. Morgan Stanley substack redirected.

## Where desk research looks saturated
Vendor/origin at Chinese HBM fabs is not in any public Chinese document opened so far: EIA tables carry no vendor column, prospectuses mask suppliers, and Q3 found the front-end tables redacted. Further gains have to come from the vendor side (DART, award notices) or from interviews. Wafer-start estimates trace back to essentially one analyst (SemiAnalysis). More relays add nothing; only originals or company filings would.
