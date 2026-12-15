# Q1 research log

Compiled 2026-10-14 from `work/BRIEF.md` and all researcher and verifier notes (WS1 to WS4, rounds 1 and 2). No web access used.

## 1. Team decisions and process

**Orchestrator facts**
- 2026-10-14. Four workstreams (1 technical literature, 2 filings/regulation, 3 job postings/staffing, 4 past cases/third parties), each with three Sonnet researchers and one Opus verifier. Researchers wrote candidate claims (JSONL); verifiers re-opened every source and accepted, corrected or rejected.
- Round 1: 12 researchers, 495 candidates; verified 339 accepted, 142 corrected, 14 rejected.
- Incident: helper scripts shared a scratchpad file name and some lines were appended to other researchers' files (W4R1 rows in ws1/r2, W3R1 rows in ws2/r3, W2R3 rows in ws3/r1). The orchestrator re-sorted every line to its owner by cand_id (owner-file version kept where versions differed; one W3R1-TEST row dropped) before verification; originals in work/_orig. Later agents keep scripts in their own folder with a unique prefix.
- WebSearch budget ran out during round 1. WebFetch returns summaries, so verifiers re-opened sources in Chrome (own tab each). Round-2 agents searched via Bing, DuckDuckGo and Google Scholar in Chrome.
- Round 2 (targeted at verifier gap lists): 7 researchers (WS1 x3, WS2, WS3, WS4, interview targets), 157 candidates + 40 interview targets; three Opus verifiers; 654 claims in total (23 rejected). All verifiers judged desk research saturated.
- Four IEEE rows read through the user's institutional browser access; only short quotes used.
- Synthesis: one Opus agent (subsystems, dependencies, drift_estimates, bracket); one Sonnet agent (asml_china_service, interview_targets); independent Sonnet check (work/CHECK.md).

**Verifier decisions, round 1**
- WS1: OEM patent mechanism = A; "e.g." or illustrative numbers = C. No B grades (no two independent sources with the same number; relays of one OEM release count once). Derived bounds capped at C; D if an input is assumed or belongs to another maintenance task. 110 accepted, 56 corrected, 2 rejected.
- WS2: A = OEM or regulator text opened on its own host. ASML executive remarks on third-party hosts = C (provenance "official"); B only when two independent outlets carry the same figure. 21 rows relabelled from "China service"/"whole tool" to worldwide scope. 127 accepted, 28 corrected, 7 rejected as duplicates.
- WS3: LinkedIn keyword box does not search education; education share redone from the school facet (18/566 = 3.2%); local share downgraded to D. Export-control clause in 10 of 63 postings, not 9. J-00337544 is HMI, not scanner service. Xinyidong "200" is a campus hiring target, not headcount. Gross hires are not net growth. 57 accepted, 36 corrected.
- WS4: relays of one story count once (FT Dec 2025; Trouw Sept 2024; Ekonomichna Pravda Jan 2024; CNAS/AEI six-month claim). Every PAS 5500 row flagged as a poor NXT proxy. BNE hiring = intent only (C). 45 accepted, 22 corrected, 5 rejected. W4-055 (Bloomberg "pulled out within days") rejected here; overturned in round 2.

**Verifier decisions, round 2**
- WS1 (82 candidates): no B grades; 7 rejected (6 duplicates, 1 hypothetical). NXT class-(c) tolerance/interval pair and uncorrected drift series judged absent from public literature. IEEE papers cited for short quotes only.
- WS2 (27 claims): China installed-base-management series, EUR m central: 756 (2022), 890 (2023), 1,270 (2024), 1,443 (2025); grade C; about +/-0.3bn for ship-to vs customer-facility basis mismatch. 2023 inputs (14%, 29%) from the Q4 2023 deck p.10. YMTC 备品备件 is system-level product materials, not tool spares. Speakers corrected (AGM 2025: Nils Andersen; AGM 2026: CFO Dassen).
- WS3 (28 claims): dated Wayback snapshots supersede live campus pages (edited later). CSE 800+ (Sep 2023) and development >400 graded B. China service headcount 1,000-1,500 (D; the round-2 notes cite a 1,400 ceiling, the claim row W3-093 keeps 1,500). Dongwei makes parts used by ASML, which is not servicing; TSFC is a fab operator.
- WS4 (22 claims): W4-055 overturned on verbatim Bloomberg text (C), against ASML's 2019 denial (also C). KLA/Lam "recalled their engineers" restored. EOTS acquisition now grade A (ASML 20-F FY2024). UCSB SPC sheet recomputed: trend nominally significant but step-driven; outage at most 12 days, not 45. Interview target R5-07 (Lin Nan) rejected: identity rests on snippets.

**Checks on the record (against files, 2026-10-14)**
- Counts reconcile. Round 1: 168+162+93+72 = 495 candidates; 339 accepted; 142 corrected; 14 rejected. Round 2: 157 candidates, 159 claims; 654 total; 14+9 = 23 rejected.
- Incident fix incomplete: `ws1/r2_candidates.jsonl` lines 1-6 (W1R2-001 to 006) hold WS4 R1's Akoustis exhibit rows, which also appear as W4R1-005 to 010. Both sets are in the claims files (W1-061 to 066; W4-005 to 010). They were not moved because their cand_ids are W1R2. Needs a dedupe decision.
- `ws2/r3` and `ws3/r1` are clean (no stray lines). W3R1-TEST appears only in `_orig`.
- `work/CHECK.md` (independent Sonnet check) does not exist in `work/` or anywhere under `outputs/Q1/`.
- Four round-2 verifier notes exist (WS1 to WS4); the brief says three verifiers. Reconcile against models used.

## 2. Searches by workstream

**WS1 technical literature**
- R1 (light source, dose, handling): Google Patents searches on Cymer wavemeter, gas, LNM, bandwidth (about 15 patents opened, hit); OnPulse and Gigaphoton pages (hit); SPIE via OpenAlex DOI abstracts (abstract only; rate-limited); SPIE pages blocked; wafer-handler patents generic only (dead end).
- R2 (lens, hood, software): about 20 WebSearch queries (hit on lens heating, hood cleaning, last element, Zeiss exchange); full patent text by same-origin fetch in Chrome (15 hits); licence-key search (one hit, no scanner licence patent); BaseLiner product search (dead end); SPIE blocked; TU Delft repository (dead end).
- R3 (stage, metrology, sensors): about 15 WebSearch queries; Google Patents citation chains (about 30 patents, grid-calibration numbers); SPIE blocked (Crossref metadata only); bits-chips paywalled; fab drift time series and stage-drift theses (dead end).
- R4 (round 2; measured drift): Google Scholar in Chrome (hit: Twente and TU/e open PDFs, Mulkens 2014, Adaloudis 2024, Cai 2021); IEEE ASMC/IWAPS via institutional stamp (four hit); SPIE full text blocked; Gabriels 2005 not indexed.
- R5 (round 2; OEM-free correction, PM): about 15 EDGAR full-text queries (dead end; only Akoustis contains an ASML quotation); ASML 20-F FY2025 (hit; no licence-key or remote-disable text); CNAS Insights (hit; unsourced); NIST SOW and UCSB wiki (hit); university SOPs not reached.
- R6 (round 2; Chinese, light source, lens, handlers): Google Patents full text and enumeration (about 12 CN/US/WO patents, hit); JSGMT and 新毅东 company pages (hit); CNKI, Wanfang, Baidu Xueshu (paywalled); Corning datasheet (no numbers); YMTC (no scanner patent); hanasity.com and qdjiading.com (TLS errors, not bypassed).

**WS2 filings and regulation**
- R1 (20-F extraction): nine 20-Fs FY2017-FY2025 read in full from sec.gov via Chrome (hit); WebFetch summaries used for leads only; curl to sec.gov blocked.
- R2 (ASML and Cymer on servicing): about 10 WebSearch queries; roic.ai transcripts 2022Q1-2026Q2 (hit; 2025Q3 and 2026Q1 truncated); investor.asml.com export-control releases (hit); cymer.com and asml.com product pages (hit); Reuters via AJOT and Yahoo HK (relays); Seeking Alpha and Insider Monkey (login); Jiemian, laoyaoba, ijiwei (not opened or error).
- R3 (regulatory texts): Dutch Staatscourant 2023 to 2025 and Kamervragen Aanhangsel 176, eCFR, Federal Register, S.4281, SA 6691, METI Q&A (all hit in Chrome); regulator hosts blocked to curl; Federal Register API (null for 2025-26); guessed wetten.overheid.nl ID (wrong document); AJOT blocked by Chrome permission.
- R4 (round 2): Tweede Kamer OData API (hit: 2026D21750, 2026D29627; ah-tk 1903 and 2251); transcripts Q2 2025-Q3 2026 via roic.ai and stockanalysis.com (hit; negative grep for MATCH); AGM 2025 and 2026 (hit); YMTC prospectus via Eastmoney API (hit); SMIC interim (negative); Chinese tenders (login, not searched).

**WS3 job postings and staffing**
- R1 (ASML official channels): asml.com find-your-job via WebFetch returned 0 results (dead end); Chrome enumeration by city gave 63 live China postings (hit); campus.51job.com asml2021-2026 (hit); HUST notice (hit; best source); Wayback counters stale, job lists JS-rendered (partial).
- R2 (Chinese job boards): Liepin cards (hit: 88 ASML cards); Zhaopin, Boss Zhipin, 51job, Kanzhun (login or empty); Tianyancha and Aiqicha (geo-blocked); qcc cards only; 光刻机维修 search (0 results).
- R3 (headcount, local share, ex-ASML): WebFetch of China Daily, The Paper, ifeng, Yicai, Global Times, ithome (hit; summaries); LinkedIn People counts (hit: 566 China profiles); Reuters relays (hit); Kanzhun and maimai (blocked).
- R4 (round 2): LinkedIn school facets (hit); Chinese originals (Sohu/集微, 第一财经, Sohu 职场Bonus, IT之家; hit); Wayback CDX (hit, slow); neweastech.com, Dongwei, Tanyue, TSFC (hit); Liepin detail pages throttled after about 25 fetches; 企查查 mainland-only; WeChat unreachable.

**WS4 past cases and third parties**
- R1 (refurbishers): 4 WebSearch queries, then budget out. Opened (hit): asml.com refurbished and support pages, EOTS site, MIT labnetwork, Akoustis EX-10.39 (first 50k chars), NIST notices on SAM.gov, Stanford SNF and UCSB wiki, Liepin BNE postings. Dead ends: ASML revitalization story (404), expired job pages, Moov (sold).
- R2 (China since 2022): FT original blocked for this researcher (verifier later opened it via syndication link); eight FT relays (no numbers); 14 queries for a named Chinese servicer (none); SCMP, WSJ relay, Nikkei, Bloomberg 2023 (hit); SMIC 2025Q1 (hit); Dutch government page and AOL (fetch errors).
- R3 (fleets cut off): about 28 WebSearch queries and 45 fetches. Mikron, Trouw relays (hit); Habr 703458 and 655203 (429); Jinhua via SCMP, Bloomberg, Huxiu, 36Kr (hit); Iran, East Germany, Nikon/Canon Russia (dead end).
- R4 (round 2): about 30 DuckDuckGo queries (rate-limited after about six; relays only); Trouw consent gate (blocked); Bloomberg 2018 original (hit); MIT TR China 2019 (hit); YMTC prospectus (hit); UCSB Google Sheet (hit; 168 runs); USAspending (hit); ASML 20-F FY2024 (hit: EOTS).
- R5 (interview targets): OpenAlex, Google Patents inventors, DuckDuckGo (hit); negative for named ex-ASML or ex-Cymer field engineers; Lin Nan (snippet only; rejected); SDI NXT:1980Di listing (hit).

## 3. Dead ends and blocked sources

- **Paywalled or bot-blocked:** SPIE Digital Library (Incapsula; abstracts only); FT (blocked for the researcher; WS4 verifier opened it via CTS n.134 syndication link); Bits&Chips, Bloomberg (banner; text in DOM), SCMP 2018, TechInsights yield section; Wanfang, CNKI, Baidu Xueshu; Trouw original (consent gate); techpulse.be (Cloudflare); archive.org (blocked); businesswire GT66A (not bypassed).
- **Login, geo or mainland-only:** Zhaopin, Boss Zhipin, 51job, Kanzhun, Seeking Alpha, Insider Monkey, Chinese tenders; Liepin detail pages after about 25 fetches; Tianyancha, Aiqicha (geo-blocked); qcc (registry needs mainland access).
- **Robots or policy:** researching.cn, rslaser.com, bjneweastech.com, xiaoyuanzhao, nowcoder, maimai, hh.ru.
- **Network, TLS, rate limits:** curl blocked for sec.gov, asml.com, patents.google.com, regulator hosts, roic.ai, arxiv, web.archive.org (Chrome used); Kommersant and .ru domains DNS-blocked in Chrome; qdjiading.com and hanasity.com (TLS errors); Qingdao Jiading site (invalid certificate); OpenAlex (429 after about 12 calls); Crossref (429); SEC (shared IP limited once); DuckDuckGo (pause after about six queries).
- **Substantive dead ends:** ASML product pages (no subsystem service data); EDGAR (no XT/NXT quotation beyond Akoustis); Federal Register (no 2025-26 SME servicing rule); Dutch licence counts and end-2024 lapse (none published); compaction rates and manipulator ranges (none found); Gabriels 2005 (record only); TU Delft repository (generic); a named Chinese servicer of NXT immersion tools (none); public fab-side drift series (none); hires per year (none); the Trouw "breaks down after a year" source (unreachable); CTS 97%-to-90% availability (unsourced assumption).

## 4. Unopened leads

**Academic and conference**
- SPIE DOIs: 10.1117/12.879055 (Huang, TSMC/ASML, SPIE 7971); 10.1117/12.879291 (Yasuda, Nikon, SPIE 7973); 10.1117/12.2259792 (Kim/Paarhuis, RHC2, SPIE 10147); 10.1117/12.2220589 (de Graaf, NXT:1980Di, SPIE 9780); 10.1117/12.2220587 (Lee/Kok, SPIE 9780); 10.1117/12.846552 (Iessi 2010); 10.1117/1.2964297 (De Bisschop, JM3 2008); SPIE 7640-10, 11327, 6924, 9778, 7273, 8683, 6154, 10147-1C; JM3 6(1) 010501.
- Laser & Optoelectronics Progress 59(9) 0922020, refs [15], [40], [56], [60], [61].
- IEEE 5898173 (Wiltshire 2011); Chang and Brown, IEEE TSM (fault detection).
- Mikroniek 2008-3 (dspe.nl/wp-content/uploads/2020/09/2008-3-ASML.pdf); Mikroniek 2011 Fig. 8 (XT:1900 weekly CDU).
- research.tue.nl/en/studentTheses/inline-lens-heating-calibration/ (Gabriels 2005); Veldman and Bolk 2020 (TU/e); Kou et al. SPIE 2009; STMicro SPIE 2020; IMEC 2025 wafer-table abstract; Liang (TSMC) water-leakage paper; PKU 2013 thesis (Wanfang).
- Cornell CNF PAS 5500/300C page; Harvard CNS, KTH, DTU, imec SOPs (not searched).

**Patents (not opened)**
- Cymer and Gigaphoton: US6853653, US6671294, US20050094698A1, US20050286598A1, US12579217, US12166329, US12244117, US7233384, US10082424, EP1452851A1, US10268123B2, US9989866, TWI679403B, CN122439128A, CN117769795A, CN113261166B.
- Lens, hood, Zeiss: US10042265, US8817226, US8269946, US9658536, US8648997, US20140168620A1, EP2904453B1.
- Chinese fabs: CN204807909U, CN106773555A, CN121463751A, CN112612178A, CN118818885A, CN108628103A, CN106325001B, CN106483770B, WO2022160677A1, CN115963710B, WO2023184627A1, CN116339145B, CN113488414B, CN120065633A, CN118859634A, CN122110614A, CN120722671A, CN105988299B, CN107329371A.
- ASML handling: US12265337B2, CN120344907A, EP4439177A1, WO2019129456A1, KR20220142444A.

**Government and filings**
- Dutch Dassen answers: open.overheid.nl/documenten/4704f2d5-0021-4d5f-9227-5173aee37e04/file (undecoded) and the linked rijksoverheid page; Dutch Jaarverslag Strategische Goederen; a Woo request.
- Legal: Wet strategische diensten art. 2(5); Besluit strategische goederen art. 4; EU dual-use FAQ; Japan 2023 SME ordinance and 役務通達.
- BIS: 2025-19001; 2026-16078; General Prohibition 10 guidance (CTS fn 152-153); Reuters 28 Apr 2026 (Hua Hong letters); NDAA Sec. 6040 outcome.
- NIST: 2021 and 2024 notice responses; NIST-SS25-01 award; Gaithersburg PAS 5500/275D maintenance (GovTribe, HigherGov).
- CNAS "MATCHing Policy to Strategy" (21 Apr 2026); the CNAS anonymous expert; AEI n.10 (TechPowerUp, 2025-03-28).
- ASML PAS 5500 spec sheets (media.asml.com/.../refurbished-products/pas-5500-*.pdf; image-only); manualslib.com/manual/1254724; Boom "DUV Products and Business Opportunity" (CTS n.217; URL not found).
- ASML Nov 2024 Capital Markets Day slides (service vs upgrade split); ASML 2025 CEO Q&A; Q3 2025 and Q1 2026 call Q&A (logged-in sources); 20-F FY2025 Item 5 export risk text.
- YMTC SSE inquiry replies (sse.com.cn, 审核问询函); SMIC 2025 annual report; Hua Hong and CXMT filings; CIIE 2024 Chinese original.

**Chinese firms and press**
- Xinyidong: Liepin J10357 JD; qcc and CNIPA (24 bids, patents); neweastech.com service pages (partly read). Dongwei 特种光源 roles; 天盛方储 profile. Liepin JDs for Hua Hong, YMTC, Jinhua, XMC (hrefs found); Liepin "Field Service Engineer – Excimer", Beijing.
- Press: FT Chinese edition (ftchinese.com/story/001108489); Jiemian (m.jiemian.com/article/8061527.html); laoyaoba n/883975; ijiwei n/882943; 36Kr p/1722936066049 (Jinhua); Digitimes 2025-09-17; De Chinese Wouden Substack (2024-09-09); SemiWiki 338218; CSIS report on Huawei hiring veterans; Reuters Dec 2025 on ex-ASML staff (relay only).
- Not opened: Dongguan i-micro; Shanghai Xinkuang.

**Russia, other fleets, market data**
- Habr 703458 and 655203; Trouw original; Kommersant 6267068 and cnews 539309/660628 (NM-Tech); currenttime.tv/a/33291753 (Belarus); exovera Baikal_Chipmaker.pdf; Mikron and Angstrem hh.ru ads (blocked).
- SEMI and SEAJ secondary-market reports (not searched); chinabidding.com.cn and ccgp.gov.cn (login); Indian SCL and CDAC tenders; Korean and Taiwanese procurement notices; Dutch court filings for XT/NXT quotations.
