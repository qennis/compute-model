# Q6-R2 notes (licensed imports going forward). Chrome tab 174387321 (own). Date 2026-10-15.

## Search / open log
1. SEC EDGAR Nvidia 8-K list (Chrome, sec.gov) - HIT. 8-K 2026-08-26 (acc 0001045810-26-000073) has q2fy27cfocommentary.htm (EX-99.2) and q2fy27pr.htm. Opened CFO commentary via get_page_text -> Q6R2-001/002. 8-K 2026-09-03 (acc -000078, item 8.01, nvda-20260902.htm): NOT yet opened. 8-K 2026-08-17 (items 1.01,2.03,7.01) not opened (debt/financing probably).
2. WebSearch "Nvidia H200 China shipments October 2026" - snippets only (cybernews, spheron, tomshardware PO story are Jan 2026). Dead end for Oct news.
3. ceointerviews.ai call-quote pages (Aug 2026 call) - BLOCKED by bot verification ("Just a moment"). Not attempted to bypass. Transcript of Aug 26 2026 call not obtained -> LEAD.
4. TNW 2026-08-19 article (Chrome text) - HIT -> Q6R2-003..006.
5. House Foreign Affairs hearing 14 Jul 2026 (foreignaffairs.house.gov page; docs.house.gov EventID=119444). Opened written statement PDF HHRG-119-FA00-Wstate-KesslerJ-20260714.pdf with pdf.js: 3 pages, budget/enforcement/Section 232 only; NO H200 or chip numbers. "very few" quote was oral; hearing transcript/record not posted yet ("Hearing Record" link empty). So Kessler 'very few' stays secondary (TNW). DEAD END for primary.
6. AMD: EDGAR full-text search (efts.sec.gov/LATEST/search-index in Chrome - works) -> AMD 8-K Q4 2025 (acc 0000002488-26-000014) states MI308 China revenue ~$390M (Q4'25) and ~$100M guided Q1'26 -> Q6R2-007/008. AMD 10-Q Jun 2026 (acc -000123): MI325 import still unknown -> Q6R2-009. AMD Q2'26 release (acc -000121): no MI308 China figure/guide. FILLS B9b gap.
7. Nvidia 10-Q Q2 FY27 (acc 0001045810-26-000075, filed 2026-08-26) opened: PRC restricted H200; $0.4bn charge; "fraction"; foreclosed; HQ-basis table -> Q6R2-010/011/012. EX-99.2 CFO commentary: Q3 FY27 guide assumes NO China DC compute -> Q6R2-001/002. Call transcript not obtained (ceointerviews.ai bot-check, not bypassed). Nvidia Q3 FY27 results ~late Nov 2026: NOT out.
8. TechTimes 2026-08-20 (FT rewrite) -> Q6R2-013..016 (NDRC gate; 500k inventory D; TrendForce 90% D; HK limit).
9. IDC H1 2026 via Benzinga (Reuters original not opened) -> Q6R2-017 (Nvidia 678k units H1; Huawei 572k). Bloomberg/Gulf News Sep 2025 Huawei plan -> Q6R2-018.
10. Summit 24 Sep 2026: Korea Times/SCMP (opened) -> 019-021; TNW 19 Sep -> 022 (stale/conflict). fool.com and CSIS: Chrome permission denied. CNBC 24 Sep / Asia Society / MTN substack: unopened leads.
11. investingLive 27 Sep 2026 (RTX Pro 5500, MIIT) -> 023. Bloomberg original paywalled.
12. TheTechCapital 'China considers easing limits' - paywalled. TNW 'china-alibaba-bytedance-nvidia-rtx-pro-5500' - Chrome permission denied intermittently.
LEADS unopened: Reuters IDC H1 2026 (investing.com), TrendForce 10 Aug 2026 domestic share, Tom's Hardware 'H200 too late', Yahoo 'most licensed chips must stay in HK', CNBC 24 Sep 'AI chip blitz arms Xi', Sinocism 'Xi Trump meeting', Reuters Nov 2025 state-funded DC foreign chip ban (The Standard 316018), Jensen 'zero market share' (yahoo/bgr).
13. Reuters Nov 2025 state-funded DC ban (The Standard HK, opened) -> 024. CAC H20 summons 31 Jul 2025 (IT之家 relaying 网信中国, opened) -> 025; cac.gov.cn original not found via Bing site: search.
14. Introl blog (secondary, opened; not a candidate): AI OVERWATCH Act H.R. 6875 advanced HFAC 42-2 on 21 Jan 2026 with licence-revocation + 30-day congressional review; BIS rule 15 Jan 2026 (FR 2026-00789); State Dept review stalled shipments Feb 2026 (CNBC 4 Feb via Introl). TechTimes 20 Aug says bill still pending.
15. Huawei Connect 17 Sep 2026 (C114 keynote text, opened) -> 026/027. IDC H1 2026 (C114 Chinese relay of Reuters, opened) -> 028 (published 13 Oct 2026).
16. Q6R2 dead ends: ceointerviews.ai (bot check), fool.com / csis.org (Chrome permission denied), thetechcapital (paywall), Bing site:cac.gov.cn (no results), thepaper (no text).

17. Nvidia 8-K 3 Sep 2026 (opened): Hugging Face acquisition ($11.9bn); only China content is a risk factor on Chinese open models. No chip data. Dead end for licensed flows.
18. Yahoo Finance 4 May 2026 (opened) -> 034. Introl 22 Feb 2026 (opened) -> 035-037 (secondary; Federal Register 2026-00789 and CNAS primary not opened; congress.gov blocked by bot check).
19. Derived: 038 (observed ration rate), 039 (cap arithmetic), 040 (fill probability + long run). draft_flows.csv written (12 rows). concessions_for_Q5.md: 7 entries appended; THREAD.md: 4 posts.

END SUMMARY
Found: Nvidia guide zero China DC compute (A); Hopper <1% DC revenue (A); AMD MI308 $390M Q4 2025 / ~$100M Q1 2026 guide (A); ~20k H200 delivered by Aug 2026 (C); Beijing orders (CAC 31 Jul and 17 Sep 2025, NDRC per-order gate); Huawei roadmap dates (A); Epoch HBM limit (B); IDC share data (C).
Not found: any Nvidia/AMD China figure after the Jul 2026 10-Q (Q3 FY27 results due late Nov 2026); transcript of Aug 2026 Nvidia call (ceointerviews bot check); Federal Register primary and Kessler chip numbers; any primary Chinese-government text on H200 purchases; AMD MI325 China shipments; clean decomposition of $7.88bn (only a bound).
Conflicts: IDC 678k Nvidia units H1 2026 vs Nvidia <1% Hopper; TrendForce domestic ~90% (D) vs ~80%; H200 inventory 500k (D) vs 700k; per-company cap 75k vs 100k; TNW 19 Sep 'customs blocking' vs 20k delivered; Beijing 'approved 400k' vs 20k landed; placeholder ration 0.07 vs observed ~0.033; placeholder fill_prob 0.3 vs derived ~0.10.
