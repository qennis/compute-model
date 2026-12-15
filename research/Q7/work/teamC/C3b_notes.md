# C3b notes (round 2: localisation base and ramp curves)
Researcher C3, round 2, started 2026-10-15. Own Chrome tab 174387547 (close at end).
WebSearch budget exhausted at start of round 2 (shared limit); used cninfo full-text API (POST /new/fulltextSearch/full from a www.cninfo.com.cn tab) to find filings, then pdf.js on static.cninfo PDFs.

## Search log
- cninfo fulltext 华海清科 招股说明书 2022 -> hit: finalpage/2022-06-01/1213572777.PDF (433 pp). Opened with pdf.js.
- cninfo fulltext 拓荆科技 招股说明书 2021 -> hit: finalpage/2022-04-14/1212913465.PDF (358 pp), opened. Verbatim 6-24 / 3-24 month acceptance cycle (C3-105): CORRECTS B21's 15-24 vs 3-6 month figures.
- cninfo fulltext 华海清科 审核问询函: only 2026 private-placement replies (1225388764, 1225383057; C2's domain). 2022 IPO inquiry replies not found on cninfo (STAR IPO replies live on sse.com.cn); the prospectus itself held the series.
- cninfo fulltext 华卓精科 / 普莱信 (2024-26): 0 hits (not listed on cninfo; U-Precision filings are on sse.com.cn).
- WebSearch: budget exhausted (shared 200/turn). Bing English query for Reuters YMTC 45% = useless (generic Reuters pages).
- Stray empty file work/scripts/C3b_notes_hint.txt created by mistake; cannot delete; ignore.
- Hwatsing 2026-06 inquiry reply (cninfo 1225388764), opened pdf.js: CMP 90%+ at some fabs naming CXMT/YMTC/XMC (C3-108); thinning backlog 39 + >60 intent vs 72/yr capacity (C3-107; overlaps C2); ion implant localisation <20% mature (TrendForce) = off-scope.
- Advantest FY2025 slides (advantest.com .../JE_BIZ_260427_slide.pdf, slide 18) opened: memory tester CY25 $2.1B, 61% (C3-109). URL pattern guessed from the Jul-2026 file name; worked.
- Skyverse 2023 STAR prospectus (cninfo 1216821050): share 0.35%->1.74% 2018-20 (C3-110), Tongfu/JCET/Huatian named as customers (C3-111).
- Reuters YMTC 45%: Tom's Hardware relay read (C3-112). Reuters original on whbl.com syndication: page-text permission denied; investing.com copy not located. DuckDuckGo HTML (html.duckduckgo.com/html/?q=) works for finding URLs; Bing result DOM reads are blocked by the tool's query-string filter.
- AMEC 2019 STAR prospectus (cninfo 1206447929, 429 pp) opened pdf.js: Primo TSV launch 2010; TSV-series advance receipts RMB 1.63m at 2016-12-31 (C3-113).

## Unopened / not done (leads)
- Bernstein 2026-05-28 China WFE report relays with back-end/packaging split: not searched (WebSearch exhausted; Bing result DOM blocked). Lead only.
- 中国电子专用设备工业协会 / SEMI China packaging-equipment localisation: no primary found; Bing/Baidu search not usable for reading result lists in this tool. DuckDuckGo HTML works (html.duckduckgo.com/html/?q=...): suggest a retry with Chinese queries.
- Reuters original on YMTC 45%: whbl.com syndication (https://whbl.com/2026/04/14/exclusive-chinese-chipmaker-ymtc-plans-new-factories-amid-heightened-us-sino-trade-tensions-sources-say/) read-denied; Tom's Hardware relay read (C3-112).
- U-Precision (华卓精科) STAR prospectus: not on cninfo; sse.com.cn listing not tried. Skyverse's 2023 prospectus lists 华卓精科 as a supplier (stage/linear motors), not a competitor in bonders.
- Hwatsing 2022 IPO inquiry replies: not on cninfo; the prospectus supplied the series.
- Piotech 2022 prospectus: no customer-by-year unit table found in passages searched (only revenue); customers unnamed in my searches.
- Not in prospectus: B21's '15-24 months first tool vs 3-6 months repeat tool' (C3-105 gives 6-24+ and 3-24).

## End summary (C3b, round 2)
13 candidates (C3-101..113), 11 A / 2 C-grade proposals (C3-112 C; the derived lag inside C3-113 is C but the facts are A).
Found: (1) CMP is the one fully documented ramp curve: Hwatsing 1.05% / 6.12% / 12.64% of China CMP market 2018 / 19 / 20 (C3-101), validation entry 2015 -> first sale 2017 -> batch orders 2018 -> 12 / 19 / 36 units 2019-21 (C3-102), YMTC 5 / 5 / 23 units and CXMT's parent 2 units in 2020 (C3-103/104); by June 2026 up to 90%+ of purchases at some fabs and CXMT named among high-share customers (C3-108). (2) Piotech's own validation lag is 6-24+ months first/new-process and 3-24 months repeat (shipment to acceptance), not B21's 15-24 / 3-6 (C3-105). (3) Metrology: Skyverse 0.35% -> 1.74% of China inspection/metrology 2018-20, foreign top-3 >70% (C3-110); names Tongfu, JCET, Huatian, SMIC, YMTC as customers (C3-111). (4) Thinning supply ceiling: Hwatsing backlog 39 + >60 intent orders at May 2026 vs max ~72 units/yr output, +30/yr planned (C3-107). (5) TSV etch lag: Primo TSV launched 2010, 3D-chip use only 'verified' in FY2025 (C3-113). (6) Memory tester incumbent: Advantest 61% of a ~$2.1B global market CY25 (C3-109). (7) YMTC ~45% / Phase 3 >50% domestic: relay text only (C3-112).
Conflicts kept separate: CMP share of whole China market (12.64%, 2020, value) vs 'up to 90%+ of purchases at some fabs' (2026, units, selected fabs): different bases and years. Piotech 6-24/3-24 months vs B21 15-24/3-6.
Gaps: no defined-base back-end localisation figure found; no named HBM-line qualification; no TC bonder data (C2's area).
