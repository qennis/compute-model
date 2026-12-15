# WS2 R2 notes: what ASML (and Cymer) have said publicly about servicing, esp. China

Researcher R2, 2026-10-14. Candidates: `r2_candidates.jsonl` (62 rows, cand_id W2R2-001..062). Helper `_add_r2.py` is just the append script.

## Method and tool limits (read first)
- Shell `curl` to external hosts is refused by the agent proxy (403 CONNECT), and WebFetch returns summaries capped at about 125 characters per quote, so it is not usable for verbatim text. I therefore read pages in the **browser pane** (get_page_text, and JS `fetch` inside the page's own origin) and extracted PDFs with pdf.js (cdnjs) loaded in the page. Everything marked `opened: yes` was read in full text this way. No row rests on a search snippet.
- The shared **web-search budget ran out** after about 10 of my searches (limit 200 per turn, shared by all agents). After that I only navigated to URLs I already had. Chinese-language press searches (2024-26) and several transcript sources were therefore not done (see gaps).
- Not worked around: no third-party reader/archive services were used.

## Log: searches (WebSearch) and results
1. "ASML Q3 2024 earnings call transcript servicing China ..." -> Seeking Alpha (login/truncated: intro only), roic.ai (full transcript; used), Insider Monkey (login wall), Reuters reprints (AJOT, Yahoo; used).
2. "ASML statement Dutch ... 1970i 1980i servicing September 2024" -> asml.com press release (opened; says nothing on servicing), Reuters/AJOT (opened; Dutch ministry text on servicing).
3. "ASML press release export control servicing ... Dec 2024 / Jan 2025" -> asml.com Dec 2024 releases (opened).
4. "ASML earnings call transcript PDF ourbrand ..." -> ourbrand PDFs: Q4 2025 investor call (prepared remarks only, 5 pp.), Q4 2025 video; MarketBeat / bitcoinminingstock / AOL pages (AOL 404, others not opened).
5. Chinese "阿斯麦中国 沈波 ..." -> China Daily Sept/Nov 2023 interviews (opened), HUST recruitment page (opened), others unneeded.
6. "ASML China Shen Bo interview ..." -> Yicai Nov 2023 and Apr 2026 (opened), TechNews Mar 2025 (opened), Jiemian/ijiwei/laoyaoba (ijiwei returned an error; Jiemian and laoyaoba not opened: leads).
7. "The Register ASML Beijing facility" -> Register (opened), SCMP/TrendForce/DCD relays (not opened, same story).
8. "asml.com zh-cn ... " / "ASML in China ..." -> asml.com careers/China page (opened); zh-cn pages 404/inaccessible.
9. "asml.com NXT:2100i ... uptime remote ..." -> product pages (opened).
10. "ASML installed base products upgrades ..." -> asml.com customer-support page (opened).
11. Reuters 2024/2025 servicing -> AJOT Reuters (opened), Yahoo HK Reuters (opened); TrendForce/Bloomberg Aug 2024 (B13 had).
12. "ASML statement MATCH Act ..." -> IO+ (opened), Bits&Chips (opened). Others (Igor's Lab, Yahoo Finance, tikr) not opened.
13-14. Two Chinese searches (service statements; Shen Bo 2026) -> **not run, budget exhausted**.

## Log: documents opened (not via search)
- roic.ai full earnings-call transcripts (third-party host; ASML does not post Q&A transcripts that I could reach): 2022Q1 to 2026Q2 fetched and keyword-scanned (servic*, spare, maintenance, repair, licen*, China + service/installed base). 2025Q3 and 2026Q1 pages on roic.ai are truncated/video-script only; 2026Q3 (today, 14 Oct 2026) transcript not yet posted.
- investor.asml.com: all 97 press-release titles enumerated (10 archive pages); 8 export-control statements read in full (28 Jan 2023, 8 Mar 2023, 30 Jun 2023, 17 Oct 2023, 1 Jan 2024, 6 Sep 2024, 2 Dec 2024 x2). Q3 2026 results release read (no China/servicing text).
- ASML Annual Reports (20-F on sec.gov): FY2022, FY2023, FY2024, FY2025 full text scanned for servicing/US-person/repair-centre/installed-base language.
- asml.com product pages: NXT:1980Di, 1980Fi, 2000i, 2050i, 2100i, 2150i, DUV overview, Customer support, CustomerNet, Refurbished systems, Careers/China, a CS job posting (Qingdao).
- cymer.com: Services, Global support, OnPulse, XLR 900ix/1000ix, ArFi page, History, three press releases (2017, 2018, 2020).
- ASML Q2 2026 results video transcript PDF (ourbrand.asml.com) via pdf.js.
- Blocked/dead: investor.asml.com results pages (Access Denied to the browser pane for "quarterly-results" paths); asml.com/zh-cn "ASML in China" path (404); two ASML job URLs (expired); ijiwei (upstream error); AOL Q3 2025 transcript (404). SEC rate-limited the shared IP once (10 min) while I scanned 20-Fs; retried after it cleared.

## What ASML has actually said (summary by topic)

**1. Earnings calls: three real servicing statements, all hedged.**
- Oct 2022 (Q3 2022), prepared remarks: "we can ship most US origin spare parts to most customers in China that are working on mature nodes without the US export license" (W2R2-001). Q&A (Wennink): tools must be maintained, US-origin spare parts and US persons fall under the rules, "if you cannot maintain the installed base that of course also has an effect. That's for the installed base management, business but that's relatively small" (W2R2-002). So the 2022 servicing hit was framed as a small revenue item, with the larger effect indirect (5% of backlog).
- Apr 2024 (Q1 call): "there's nothing that stops us servicing the installed base in China today" (W2R2-003). One week later at the AGM (Reuters): "We can service them, but not with U.S. content, with spare parts that come out of the U.S. that are under export control", for "a limited number of systems" (W2R2-023).
- Jul 2024 (Q2 call), the best one: Dassen says "for some fabs, there are more limitations to others", ASML still has "eyes on the tools" and is "still in the fabs", with the limits "particularly related to parts being sent either from the United States or from Europe or when it comes to the use of technology. So manuals, et cetera"; Fouquet: "We ... adjusted our service ... according to that ... We have been doing that for many months already" (W2R2-004, -005). The restricted channels are parts and technology/manuals, not labour.
- From Q3 2024 onward ASML does not mention servicing in China on calls. Apr 2025 (Q1 2025): analyst premise "restriction on maintenance and services on the disposing fabs"; Dassen did not address China IBM at all (W2R2-009). ASML has never given a China installed-base or China service revenue figure on a call or in a filing that I could find.
- Disagreement/oddity: ASML's own "China business" guidance (~20% of 2025 and 2026 sales) includes service and field options by definition (Dec 2024 release, W2R2-025), so ASML's China service is already priced into that 20% and is not separately disclosed.

**2. Press releases are silent on servicing.** None of the seven export-control statements (2023-2024) uses the words servicing, spare parts, maintenance or software updates, except the Dec 2024 line listing "metrology and software" among newly restricted technologies. The Sept 2024 release is about shipments of NXT:1970i/1980i only. The servicing scope (parts, software, technology) comes from the Dutch Foreign Ministry via Reuters (10 Sep 2024): servicing "is vetted under the licensing requirement (and includes)...parts, software and technology developed specially for this equipment". There is no ASML statement on the "Jan 2025 / later changes" to servicing; the only later Dutch/EU item in ASML text is AR2025: in Nov 2025 the EU "incorporated certain Dutch national controls into the EU Control List".

**3. Annual report/20-F text (official, grade A).**
- Risk factor (FY2024, FY2025): installed base revenue may fall because "customers may perform more of these services themselves, find other third-party suppliers to provide them, or we may be limited by export control restrictions".
- FY2022 to FY2025: licence requirements on US-origin items and on "support by US persons on non-US origin items destined for certain fabs in China working on advanced node ICs"; FY2025 adds that these "have restricted ... our ability to supply specific products and services".
- Beijing: FY2024 AR "In 2025, we plan to open a new Reuse & Repair Center in Beijing"; ASML told The Register it is "an upgrade to our existing repair center"; FY2025 AR lists Beijing among current repair centres, operating with "local suppliers and specialized repair partners".
- Customer support ~10,000 staff worldwide (AR2025 and website).

**4. China presence (ASML-authored or ASML-attributed).**
- Staff: 1,400+ (Jun 2022, The Paper) -> 1,600+ and 800+ CSEs (Sep 2023) -> 1,900 (Mar 2025 recruiting text) -> 2,000+ (2026, B18) plus about 300 hires planned in 2026 (Yicai). Offices 14 -> 16; warehouse/logistics centres 11 -> 12; one training centre (DUV, Shanghai) and one repair centre throughout.
- "95% of customer problems resolved locally" (Shen Bo, Sep 2023; no definition). Job spec shows the escalation structure: local branches (1st line), China Regional Technical Support in Shanghai/Shenzhen for DUV (2nd line), then global 3rd line. ASML trains customer first-line engineers "in routine and non-routine maintenance" and runs a DUV training centre in Shanghai for "our engineers and those of our customers".
- ASML engineers resident inside SMIC and Huali fabs (June 2022, closed-loop volunteers during the Shanghai lockdown): shows embedded field staff.
- Installed base: Shen Bo said ">1,000" (Sep 2023, whole portfolio) and "close to 1,400" litho plus metrology (Nov 2023). The two statements six weeks apart disagree; probably definitional. Neither separates NXT immersion.

**5. Product pages: what is automatic and what is OEM-run.**
- Class (a), in-tool and automatic: lens manipulators and PARIS on-the-fly lens-heating correction; SpotLess 2 automatic wafer-table cleaning "without the intervention of an operator"; maintenance scheduler using idle time (NXT:1980Di).
- Implied class (c)/(b) drift: NXT:2150i's diamond wafer table "maintains the best possible overlay performance without the need for regular wafer-table maintenance actions or metrology control updates", i.e. earlier tables need both, at intervals ASML does not state. This is the closest ASML-authored statement that overlay drifts and needs periodic correction (W2R2-055).
- Upgrades: "System Node Enhancement Package upgrades ... any NXT system can be upgraded to the latest technology"; average +5% productivity over 12 months for latest NXT. Q2 2026 call/video: "a lot of the upgrade business is software led"; Q2 2026 installed-base sales EUR 2.8bn, EUR 300m above guidance on upgrades. The name "PEP" did not appear on any page read.
- Service structure: "deterministic diagnostics and other predictive methods" schedule maintenance; >99% of parts requests filled within 24 h globally; CustomerNet portal carries "release bulletins and spare parts lists" and "downloads of ASML-specific software tools"; performance monitoring software runs against customer fabs; refurbishment of XT/NXT restores "an agreed performance baseline" with ASML-validated parts.
- Uptime/reliability numbers (vendor, serviced state): NXT:1980Di ">97%" (B13); NXT:2000i "reliability of 150 hours in just 2 months (compared to 6 months in the previous generation)", undefined metric.

**6. Cymer (primary, cymer.com).**
- OnPulse banner: ">3900" ArFi/ArF dry/KrF sources covered, "100%" of ArF immersion systems covered, "94%" of all Cymer pulses covered, ">99%" uptime. Cymer says its fleet-health monitoring (CymerOnLine servers in the fab, an OnPulse Source Center at San Diego, regional TacOps centres) schedules maintenance; managed logistics reduces customer spares inventory.
- Service intervals (primary now): earlier ArFi 30 Bp (7-8 months at HVM fabs); 40 Bp after 2017/2018 upgrade ("exclusively available to OnPulse customers"); XLR 900ix +25%, XLR 1000ix +20%, "a single touch per year"; XLR 960ix "approximately one year between scheduled maintenance" with "fewer automated calibration and gas refresh events". So gas refresh and calibration are automated; the manual OEM event is the annual chamber/optics touch.
- China: only "Cymer China regional office opens" (2003) and a Korea refurbish centre (2003); the 20-F names Cymer's Pyeongtaek (Korea) manufacturing site. I found **no Cymer statement on a China service or refurbish centre**. ASML's March 2025 recruiting text says Cymer "also provides Chinese customers" with its DUV products.

## Leads not opened or not done (for the next round)
- Chinese-language press with ASML China executives in 2024-2026 (Yicai, Jiemian "Scratching the surface - ASML to be more than mere supplier" https://m.jiemian.com/article/8061527.html, laoyaoba https://www.laoyaoba.com/n/883975, https://m.laoyaoba.com/n/821422, ijiwei https://jw.ijiwei.com/n/882943 and /n/878936). ASML China WeChat account (ASML阿斯麦光刻) not reachable from this environment.
- Earnings-call Q&A for Q3 2025 (15 Oct 2025), Q1 2026 (15 Apr 2026, first call after the MATCH Act introduction on 2 Apr 2026) and Q3 2026 (14 Oct 2026): roic.ai truncated or not yet posted; try Seeking Alpha, Motley Fool, MarketBeat in a logged-in browser, or ASML's own call recording.
- ASML AGM 2025 and 2026 (Q&A on servicing); ASML Capital Markets Day June 2027 (future). Dutch parliamentary letters on servicing licences (not ASML statements).
- Original Reuters article of 24 Apr 2024 (read via Yahoo HK reprint) and Reuters of 10 Sep 2024 (via AJOT) are relays; Dutch ministry text not opened.
- ASML 2025 Annual Report "Q&A with the CEO" section for China/export-control remarks was not read separately (only keyword hits).
- Whether any ASML document mentions "PEP"/"productivity enhancement package" for NXT, or time-limited software options: nothing found; CustomerNet page says only "release bulletins".
- Cymer: any statement on Beijing/Shanghai light-source service. Not on cymer.com. Possibly in Cymer's pre-2013 SEC filings (10-K) which list service offices in China; not searched.

## Gaps against the brief
- No ASML statement gives uptime, MTBI or service-contract terms specific to China; no statement says how long a tool runs without service; no statement addresses time-limited licences or remote disable for DUV (consistent with B18).
- "Share of China installed base under service": not disclosed by ASML. Cymer's "100% of ArF immersion systems covered" is worldwide and a Cymer claim.
- The Sept 2024 "servicing licence change" is documented only through the Dutch ministry via Reuters, not by ASML.

## Useful for the model (qualitative, nothing measured)
1. The restricted inputs, per ASML, are parts (US/EU-origin) and technology/manuals, not field labour (Jul 2024). The labour tiers are local through the 2nd line; the 3rd line and the parts loop are not.
2. ASML's own product pages say earlier NXT wafer tables need "regular wafer-table maintenance actions" and "metrology control updates" to hold overlay (2150i page). That is the only ASML-authored indication of periodic corrections for the tools actually in China; interval and who performs it are not given.
3. Cymer: one scheduled OEM touch per year per source for current models (7-8 months for 30 Bp-era sources), calibrations and gas refreshes automated; Cymer supplies spares via its own logistics. This supports the existing light-source reasoning (B13/B13b) with primary sources.
4. Upgrades are mostly software-led (Q2 2026) and delivered by ASML; the unserviced China fleet would stop receiving them.
