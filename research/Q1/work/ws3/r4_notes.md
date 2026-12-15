# R4 notes (WS3 round 2)
Run 2026-10-14. Own Chrome tab 174386709 (LinkedIn then others). Read-only.

## Item 1: LinkedIn school facets
Method: linkedin.com/company/asml/people/?facetGeoRegion=102890883 (China) or 102890719 (Netherlands) + facetSchool=<id>. IDs found via the 'Add any school' typeahead on the page (synthetic mouse events select the first option; URL then shows the id). Count = "N associated members" header (singular "1 associated member" form exists). Zero = "filters applied did not return any results".
China base 566; NL base 22,534 (22,564 shown earlier in the day on China page facet). No individual profile opened; no names recorded.
IDs: TU/e 4838 (10), Delft 166529 (8), Fontys 8694 (0), Twente 166686 (1), Imperial 5106 (5), NUS 5524 (9), NTU-SG 165091 (3), GaTech 3558 (3), UCL 4171 (2), Purdue 3846 (1), Berkeley 2517 (1), Cambridge 4522 (1), TUM 166283 (1), NTU-TW 554182 (1), NTHU 49573 (3), NCKU 44767 (1), HKU 675376 (6), HKUST 11966 (2); zeros: Stanford 1792, CMU 3147, Oxford 4477, UT Austin 3162, Michigan 2516, RWTH 9790, KIT 15093461, TUD 12236, Stuttgart 15141415, KAIST 15095344, SNU 15096106, POSTECH 307477, NYCU 78396033.
Chinese comparison (China filter): SJTU 27413 (23), USTC 268404 (21), HUST 81930 (19), ZJU 24531 (18), UCAS 15098525 (13), Fudan 22859 (10), UESTC 149370 (9), PKU 20289 (8), Tsinghua 14022 (2). Union 9 = 119.
Unions (China): 12 Western+SG+NL schools = 41 (7.2%); + 3 Taiwan = 43 (7.6%).
NL-located with the same 9 Chinese schools: 127 (0.56% of 22,534); kw customer support 6/715; kw field service 3/340. Singles NL: ZJU 32, Tsinghua 20, SJTU 19, Fudan 16, PKU 13.
Tooling notes: browser_batch times out beyond ~5 navigate+JS pairs. Helper stored in sessionStorage of linkedin.com origin (no files written).

## Item 2: headcount by function (Chinese originals)
- Sohu repost of 集微网 interview with Shen Bo (CIIE 2025, 2025-11-07, https://www.sohu.com/a/951843523_211762): >2000 staff vs 1800 last year; dev teams (computational litho + e-beam metrology) >400; of this year's 200 new, CSEs 'a large share'. [W3R4-005/006/010]
- 第一财经 via Toutiao (2024-05-23): 1700+ (from ~1000 in 2019); 'more than half are CSEs, ~400 developers'; 3 dev centres, 1 local parts supply centre. [W3R4-007/008]
- Sohu 职场Bonus (2024-06-19): HR director Q&A; front-line engineers need 6-12 months training + exam; 大专 grads do basic repair; social hiring > campus. [W3R4-009]
- IT之家 original (2023-11-06, https://www.ithome.com/0/730/430.htm): 'our 2023 hiring in China is over 200'. [W3R4-011]
- Not found: CIIE 2024 (Nov 2024) headcount statement; bing/ddg for 'ASML 进博 2024 员工' returned only 2023/2025 items; bilibili ASML videos (2024-11) are video only. No UIR/TSE/application engineer split in any statement. WeChat 阿斯麦光刻 posts not reachable (weixin sogou search blocked/not tried).
- 2025-11 nbd/qq pre-CIIE article (news.qq.com/rain/a/20251103A069DE00): opened; no staff numbers.
## Item 3: Wayback
- CDX works (slow, load 5-10 s) for web.archive.org/cdx/search/cdx?url=campus.51job.com/asml&matchType=prefix&collapse=urlkey. Archived: asml2018 (china.html 2017-09, post.html 2018-03, flow.html), asml2019, asml2020 (index/page1/page2), asml2021..2026 homepages; job.html for 2023 and 2025 archived but job list is JS-rendered (empty in snapshot). asml2022/ has a single capture (2021-10-08); live page differs (1,300/14 cities vs snapshot >1,000/12) so it was edited later.
- Dated staff series from snapshots [W3R4-012..017]; campus role-city slots 2018-2020 [W3R4-018..020].
- Liepin/51job company pages in Wayback: not tested (Liepin company page ID not known; Liepin throttling).
## Item 4 so far: Xinyidong site fetched (W3R4-021/022). Liepin detail pages now hit login wall (wow.liepin.com redirect) after a single fetch: throttled; search-result pages still load.

## Item 4 (cont.)
- Xinyidong site (neweastech.com, opened): 1000+ staff, 200+ customers, SMIC/San'an/CR Micro, contract value >RMB 1.1bn in 2023; catalogue is Nikon (g/i/KrF/ArF) + Canon (i/KrF) + TEL track; no ASML. Services: refurbish, retrofit (WL/RL, OF, Stage), lens service, relocation. W3R4-021/022. J10357 JD NOT opened (Liepin login wall).
- Dongwei (河南东微): Henan Daily feature via Sohu (2025): revenue 2024 >RMB900m, Jan-May 2025 >RMB600m; execs ex-ASML; makes linear motors 'used in ASML's equipment' and special lamps; customers SMIC, NAURA, CXMT. orientalmaterials.com/ccwl is JS shell (not read). W3R4-023.
- Tanyue (shtyron.com.cn): Nikon only. W3R4-025.
- 天盛方储 (tsfcsemi.com): generic site; Zhaopin says est. 2024-07-31, RMB 7.151bn capital, 10000+ staff; postings are in-fab TEL/KSM track on-duty + litho install coordination (captive/outsourced fab-ops). qcc/tianyancha blocked. Possible CXMT link unverified. W3R4-024.
- Fab-side Liepin: detail pages blocked from first fetch. Search with space-separated keys works ('华虹 光刻设备' -> 1 card), '+' does not. Sum of 招N人 not obtained for Hua Hong / YMTC / Jinhua / XMC.
- YMTC prospectus (长存控股 STAR IPO, 2026-08-21; eastmoney API np-cnotice-stock.eastmoney.com/api/content/ann?art_code=AN202608211828282178&page_index=N gives 5,000-char pages, 140 loaded, only the summary part): headcount 15,422 at 2026-03-31 (including XMC), production staff 8,690, R&D 4,796; no ASML/维保 text in the part retrieved. Not recorded as a candidate (not about litho maintenance). Full PDF at pdf.dfcfw.com blocked from sandbox (CONNECT 403).
## Item 5 Cymer
- Cymer LinkedIn page: 823 members; China 28 (kw field service 7, engineer 14, asml 3); global 'field service' 123; South Korea 58; US 572. W3R4-026.
- ASML China service postings: 25 of 26 never mention source/laser; the Cymer FSE posting is a separate role. W3R4-027.
## Not done
- 企查查/天眼查 参保人数 (qcc redirects non-mainland IPs; not retried). ASML China WeChat 阿斯麦光刻 posts (not reachable via browser search; weixin article search needs login). CIIE 2024 Chinese original with headcount (not found). Wayback snapshots of Liepin/51job ASML company pages (not tested; Liepin company id unknown). 
