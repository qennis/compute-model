# A1 notes (process flow, per-tool throughput, bottlenecks, consumables)
Started 2026-10-15. Chrome tab id 174387349 (own tab).

## Search log (query, engine, result)
- WebSearch "Hanmi TC Bonder Griffin Dragon UPH" -> links only; hanmisemi.com spec table not in page text (dead end). DKSH Hanmi page: specs collapsed (dead end).
- WebSearch ASMPT FIREBIRD -> semi.asmpt.com/en/products/ap/tcb/ opened: ">500 installation in mass production", no UPH (dead end for UPH; lead: ASMPT brochure PDF not opened).
- thelec.net idxno=4640 (TC bonder demand, vendors by maker) opened -> A1-004 corroboration. idxno=4746 (Samsung MUF, Namics) -> A1-008/009.
- TrendForce 2024-06-25/26 (Chosun/TheElec relays) opened -> A1-003/004.
- 3dincites EVG850 TB/DB XT >40 bonds/debonds/h -> A1-001. 3dincites Lam interview -> A1-002.
- ServeTheHome SK hynix Hot Chips 2026 -> A1-005/006/007.
- 36kr/ICViews (eu.36kr.com/zh/p/3595478501064706) -> A1-010 (process chain + 30% TSV cost + <5% localisation).
- asiae EN 2024-07-16 -> A1-011 (Hanmi 420/yr capacity).
- ACM Ultra ECP 3d OEM page -> A1-012 (up to 8 plating chambers). Lam SABRE 3D page: no numbers (dead end).
- siliconsemiconductor SPTS 2012 + semiconductor-digest 2014 Rapier XE -> A1-013; no absolute etch rates (vendors state only relative: 2x/3-4x competitors).
- Accretech PG3000RMII OEM page -> A1-014 (20 WPH @ 25 um).
- DISCO DFG8561 news (2025-12-12): productivity 1.6x conventional model; no absolute WPH (not logged as candidate).
- dead ends: newdaily.co.kr (get_page_text permission denied / body not in p tags), ddaily (no throughput), futurememorystorage PDF (navigate did not load; not retried), imapsource PDF (HTML wall).
- Browser quirk: navigate returns before load; add computer wait 3s then get_page_text. JS return truncates at ~1000 chars; to read long extracted text replace body with <article> and use get_page_text.
## Leads not yet opened
- Hanwha SFM5-Expert: https://magazine.hankyung.com/business/article/202505281398b ; ddaily 2025-03-14 Hanwha KRW21bn opened (no units)
- core.asiae.co.kr/article/2025070409391160897, 2025110514445167045 (Hanmi/TC bonder)
- Samsung HBM page semiconductor.samsung.com/dram/hbm/ ; Applied Materials HBM page appliedmaterials.com/us/en/semiconductor/markets-and-inflections/memory/hbm.html
- ECTC2023 SK hynix paper https://conferences.computer.org/ectc/pdfs/ECTC2023-1NkkviSxgDnmPjptC1ysqm/349800a878/349800a878.pdf
- SEMES TC bonder mass production https://view.asiae.co.kr/en/article/2024060313461781042
- heraldcorp hybrid bonding https://biz.heraldcorp.com/article/10878775
- Weihao/jiwei (api.laoyaoba.com/n/940923) -> A1-016/017. techinvestments.io (free preview only; rest paywalled) -> A1-020/021. nomadsemi deep dive -> A1-022/023/024. xenospectrum CXMT yield -> A1-025/026. CTS local text pp.80-86 -> A1-019 (CTS contains no back-end tool counts or throughputs: confirms B21).
- Brewer Science blog -> A1-018. AMAT HBM page -> A1-015.
- Leads (unopened): eeNews 'CXMT to invest US$2.35 billion in AI memory packaging fab' https://www.eenewseurope.com/en/cxmt-to-invest-us2-35-billion-in-ai-memory-packaging-fab/ (A2/A3); TechNews CXMT HBM3 yield 30% https://finance.technews.tw/2026/09/09/chinas-changxin-memory-technologies-co-ltd-has-the-best-hbm3-yield-rate-at-only-30/ ; statementdog bonder industry reports https://statementdog.com/industry_reports/27 and /39 ; thelec idxno=5236 (Hanmi TC bonders Micron yield vs Shinkawa) ; evertiq TC Bonder 4 ; ChinaTalk will-china-hit-the-hbm-wall (opened by others).
- evertiq Hanmi TC Bonder 4 (HBM4 spec only; 2048 TSV, 16 layers, 775 um; no throughput) -> no candidate. DDG search 'TC bonder UPH' -> Besi 9800 TC next page opened -> A1-027 (ceiling 2500 UPH @1 s). A1-028 derived tool-count sensitivity (UPH is the unsourced driver). DDG search NCF suppliers -> Resonac release opened -> A1-029. Search snippets only (unopened leads): IEEE 10195559 D2W Cu-Cu TCB >300 UPH potential 1100; LG Chem NCF page; semihub.io HBM4 bonding (SK MR-MUF ~80% yield claim); koreantechtexas.com bonder divergence (Micron pivot to Besi - low quality, unverified).

## END SUMMARY (A1)
Candidates: 29 (A1-001..029).
Found (quantified): grinder 20 WPH (A1-014); ACM ECP max 8 chambers (A1-012); EVG TB/DB >40/h (A1-001); Qinghe C2W 1000 UPH; Besi TCB ceiling 2500 UPH @1 s (A1-027); Hanmi 420 bonders/yr capacity (A1-011); SEMES ~100 bonders/yr (A1-003); SK hynix ~50 TCB sets in use + ~100 expected (A1-020); TCB USD 1-2m vs hybrid USD 3m or EUR 2m (A1-022, A1-017); CTS dies/wafer and yields (A1-019); CXMT HBM3 yield 25% two-source relay (A1-025/026).
Not found: absolute TSV etch WPH (vendors publish only relative gains), TC-NCF/MR-MUF HBM UPH per tool, CMP WPH, DISCO grinder WPH, hybrid bonder HBM throughput, plating chemistry / CMP slurry / grinding wheel origins, Chinese NCF supplier, SK hynix/Samsung/Micron tools-per-wafer ratios (only bonder counts, no wafer capacity pairing).
Conflicts kept: MR-MUF vs TC-NCF productivity (A1-009 vs A1-006); 8 vs 12 ECP cells (A1-012 vs B21); CXMT back-end yield 70/80/90 (CTS) vs ~70 (ChosunBiz/SemiAnalysis); hybrid bonder price EUR 2m vs USD 3m; 60k wpm TSV capacity (A1-021) vs B21's 60k (different origin).
