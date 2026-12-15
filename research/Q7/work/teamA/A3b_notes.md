# A3b notes (round 2; Chrome tab 174387531)
Started 2026-10-15. Assignment: originals behind CXMT capacity/yield, stacking capacity, Shanghai plant, Tongfu reports, customs.
## Log
- Naver search blocked by Chrome safety ('site not allowed'); Bing works for Korean queries. find tool gives hrefs from Bing results.
- ChosunBiz original (biz.chosun.com .../RF6FCZLBNVDSBGAJKRDI72RBWE/) opened: A3-101/102.

- SemiAnalysis 2026-06-23 free section opened (Chrome get_page_text; paid part not read): A3-103..106 (original of 5/30/55/100 path; 35x70 yield definitions; back-end partners; total capacity).
- Tongfu 1H26 report (pdf.dfcfw.com H2_AN202608280006757877_1.pdf, 157pp via pdf.js): 0 'HBM' hits; CXMT Jidian/Xinqiao related-party sales ~RMB 0.5m/1.0m -> A3-107. FY2025 AR (H2_AN202604161821271759_1.pdf, 198pp): HBM only in industry text -> A3-108. eastmoney announcement API (np-anotice-stock.eastmoney.com/api/security/ann?...stock_list=CODE) works as a direct GET in the tab and lists art_codes; PDFs at pdf.dfcfw.com/pdf/H2_<art_code>_1.pdf.
- Naver search blocked by Chrome ('site not allowed'); Bing OK. cninfo hisAnnouncement POST returned null (dead end).
- Reuters 2026-06-29 (investing.com copy, opened): existing Shanghai HBM packaging facility + new Shanghai DRAM fab; ~300k now, 600k planned -> A3-109/110.
- China customs portal stats.customs.gov.cn: page loads (no CAPTCHA seen) but form uses native selects not operable through screenshot/keys, and the page blocks JS reads; abandoned after ~6 calls. Dead end for 84864029/84864039 by origin; Comtrade 2025 annual remains the only source.
- 深科技 1H26 report (pdf.dfcfw.com H2_AN202608250006749212_1.pdf, 145pp): Hefei Peyton +28.8m dies/month (A3-111); no CXMT/HBM tie.
- WebSearch budget is exhausted (shared 200/turn); using Bing in Chrome (get_page_text works after a short wait; find gives hrefs; JS output blocked when containing URLs/query strings).
- 芯浦天英 EIA registry entry (xypt.china-eia.com) opened: metadata only -> A3-114. hpbgb.com tag page showed a 'Verification' wall (not bypassed). gc-zb.com also blocked.

## End summary (A3 round 2)
14 candidates (A3-101..114). Grades: A = A3-107, 108, 111, 114; C = 101-106, 109, 110, 113; D = 112.
Found:
- Originals located and opened: SemiAnalysis (free section) for the 5/30/55/100 kwspm HBM wafer-start path and total capacity 265/350/420/500 kwspm; ChosunBiz for the ~21-25% yield and ~3,000 TSV/die.
- Yield definitions: SemiAnalysis front end = core-die wafer-sort, back end = stacking/bonding. Not a TSV-tool yield. Chosun splits ~30% front / ~70% back survivors with no definitions.
- Tongfu discloses no HBM capacity and no CXMT HBM tie; CXMT Hefei operating entity not in its related-party list.
- Shanghai: 芯浦天英 identity, project, RMB 17.141bn floor, 2026-07-02 production deadline, relayed 30 kwspm packaging claim, EIA registry entry.
Not found:
- Primary text of the Shanghai EIA or land notice (product and tools); any primary statement of CXMT stacking capacity by site and date; customs 84864029/84864039 by origin.
Conflicts (kept separate, not averaged):
- Reuters 'existing' Shanghai HBM facility vs CXMT prospectus silence (Q3) and the plot's June 2024 handover with a 2026-07-02 production deadline.
- Pudong plot as packaging plant (ledjia relay) vs. DRAM fab (Reuters new plant); unresolved.
- Total capacity 265/350/420 kwspm (SemiAnalysis) vs ~300k now / ~600k planned (Reuters, undated).
- HBM wafer path 30 kwspm end-2026 (SemiAnalysis) vs 60k wafers/month in 2026 plan (Tom's Hardware chain, D).
- Yield 21% vs 25% inside Chosun; SemiAnalysis ~25% with different definitions.
Unopened leads: Tom's Hardware original; Nomad Semi; Digitimes; Xueqiu 2026-05-29; Tianyancha 2026-09-13; Ajunews TC-bonder procurement and thebell Hanmi-CXMT (other agents had them open); MK/Chosun HBM3E 2026-09-01; bidcenter / xunbiaobao land-use notices.
