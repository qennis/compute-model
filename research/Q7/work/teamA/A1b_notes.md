# A1b notes (round 2): HBM bonder and thinning throughput from primary/near-primary sources
Started 2026-10-15. Chrome tab 174387525 (own; closed at end). WebSearch budget ran out mid-session (shared limit); then DuckDuckGo html in Chrome (works, hrefs must be stripped of query strings before returning JS output), Bing (returned zhihu junk), Naver (navigate refused: site not allowed).

## Search / open log
- ECTC2023 SK hynix 349800a878 (conferences.computer.org) -> "Page Not Found" (token URL expired). Dead end.
- IEEE 10195559 (UCLA two-stage D2W TCB) -> found open copy par.nsf.gov/servlets/purl/10546051; pdf.js text is font-shifted (+29), decoded -> A1-101 (300 to 1,100 UPH, Cu-Cu fine pitch, not HBM).
- ddaily 2024-06-07 (Hanmi dual TC bonder KRW 150bn order) -> values only, no units/UPH. magazine.hankyung 202602254012b (Hanwha hybrid bonder) -> no UPH. heraldk Hanmi 1000억 -> nothing.
- Hanmi DART FY2025 report II.2/II.3 (rcpNo 20260312001230, fetched via viewer.do eleId 11-13) -> capacity and price information omitted by company: A1-102. hanmisemi.com Griffin page (sub_view2.html): no spec text even in textContent (images). 
- Hanwha Aerospace FY2025 DART report: 0 hits for TC본더/UPH/SFM/HBM (Semitech not covered). Dead end.
- thelec idxno=5236 (Hanmi vs Shinkawa at Micron): yield only; Micron may order 20-30 more units. No UPH.
- asiae EN 2024-06-03 SEMES and 2024-05-29 Hanmi: no UPH ("improving productivity" only). TrendForce 2025-04-24 Hanmi: no UPH.
- ASMPT asmpt.com TCB and 250th-TCB (2021) pages: no UPH. semi.asmpt.com/en/products/ap/tcb: no spec text. Brochure PDF not opened (no downloads).
- SUSS XBC300 Gen2 page: no WPH in text. DISCO DFG8541 news, DGP8761 product page: no WPH (spec list dynamic/redirects to index). Dead ends for DISCO and SUSS WPH.
- Besi hybrid bonder page: spec table present in textContent (not innerText): "Up to 2,000 CPH (dry cycle)" -> A1-105.
- PrecixioNext Loong TCB (semi.org.cn): accuracy +-1 um, 300 N force; no UPH. Dead end.
- Sohu column 897376553 (relayed on Zhihu 1908565325148055471): TCB "1,000-3,000 chips/h per machine" -> A1-103 (D). Zhihu 708823578: TCB throughput ~1/5 of mass reflow (unsourced; not logged).
- IFTLE 370 (Garrou, 2018, K&S Strothmann at 3DASIP): UPH 1,700 -> 3,500 with tack + gang (4-die NCF); TC-CUF >1,000 dual head -> A1-106. IFTLE 235 (K&S 2015): no numbers.
- SK hynix IEDM 2023 paper (iedm23.mapyourshow.com .../15-6_Tue_14482.pdf, opened via pdf.js): thermal comparison TC-NCF vs MR-MUF; no throughput numbers. Not logged.
- Ajunews 2026-09-02 (CXMT HBM3E, where TC bonders came from): SemiAnalysis "confirmed" Hanmi supplied several TC bonders to CXMT in 2024 -> A1-104 (vendor identity, C). Out of my brief but a fresh lead.
- Tongfu Nantong EIA (PDF opened via PDFViewerApplication; 57 pages): process step 20 says flux-dip placement + flux tack + reflow; table: 5 热压键合机, 1 全自动回流机 -> A1-107 (answers the assigned lead).
- Derived: Korean TCB units into China bound from customs value and unit prices -> A1-108.

## Leads not opened (URLs)
- techinvestments.io/p/hbmdie-bonding-semicap-outlook (paywalled after preview), imapsource.org/article/67642.pdf (HTML wall; appears in 4 searches on TCB UPH, probably has UPH numbers), ieeexplore 6897396 "High throughput thermal compression NCF bonding" (Toray? 2014 abstract), researchgate 283128953, imapsource 56216 "High productivity thermo-compression flip chip bonding".
- semihub.io/en/blog/hbm-guide-4.html (HBM4 bonding split; snippet: SK MR-MUF 80%), iedm23 SK hynix paper (opened, no UPH).
- biz.sbs.co.kr/amp/article/20000175237 (Hanmi cumulative orders 358.7bn), dealsite.co.kr/articles/133474 and 125122, view.asiae.co.kr/en/article/2024070510060863039 (Hanmi 1.2tn target).
- thebell.co.kr newsview "[일부사실] 한미반도체, 중국 CXMT 'TC본더' 납품 여부" (another agent had it open; paywalled?).
- SemiAnalysis newsletter.semianalysis.com/p/chinas-cxmt-is-set-to-challenge-dram (tab open by another agent).

## END SUMMARY (A1b)
Candidates: 8 (A1-101..108).
Findings: (1) No OEM or filing publishes an HBM TC-NCF UPH: Hanmi's own DART report omits capacity and price (A1-102, A); ASMPT, SUSS, DISCO pages carry no WPH/UPH. (2) The only published per-machine rates are spec ceilings or older/other-process numbers: Besi hybrid bonder 2,000 CPH dry cycle (A1-105, A); Besi TCB 2,500 UPH at 1 s (A1-027, round 1); K&S 2018 talk: 1,700-3,500 UPH tack+gang NCF, >1,000 TC-CUF dual head (A1-106, C); UCLA D2W Cu-Cu 300-1,100 UPH (A1-101, C); Chinese column 1,000-3,000 (A1-103, D). Effective HBM3E per-die NCF TCB UPH is therefore still not sourced; the best-supported working range stays a design-implied 400-600 attaches/h at Tongfu (Q7-A-085, C) up to a ceiling of 1,000-3,500 for tack-type placement. (3) The Tongfu EIA's own process text describes the 5 TCB-named tools as flux-dip placement/tack heads followed by reflow (A1-107, A): the line is closer to tack + mass reflow, and 5 such bonders would not be the bottleneck of a ~16-18M die-attach/yr line if tack UPH is 1,700-3,500 (derivation in A1-107). Caveat: step 21 in the same EIA is flip-chip boilerplate and the chips are placed on an interposer, so the stack flow is not fully described. (4) Vendor identity: Ajunews relays SemiAnalysis that Hanmi delivered several TC bonders to CXMT in 2024 (A1-104, C). (5) Customs-value bracket: Korean TCB flow into China 2025 <= 40-190 bonder-equivalents by price (A1-108, C; customs unit count 251 on 84864029).
Not found: DISCO grinder WPH, SUSS/TEL temp-bond WPH, TSV etch/CMP WPH, any Samsung/SK hynix/Micron tools-per-wafer ratio.
Conflicts kept: MR-MUF vs TC-NCF throughput (A1-006 vs A1-009); TCB UPH ceilings 2,500 (Besi) vs 3,500 (K&S tack+gang) vs 3,000 (Sohu).
Tips: Besi/OEM spec accordions are in document.body.textContent not innerText; DART report sections fetch via /report/viewer.do with eleId/offset/length parsed from the page scripts; tfme viewer PDFs work via window.PDFViewerApplication.pdfDocument, not fetch(location.href).
