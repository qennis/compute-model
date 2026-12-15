# R2 notes: WS4 China since 2022 (NXT:1980i third-party upgraders; Oct 2022 withdrawal; fab uptime/yield claims)

Started 2026-10-14. Candidates in `r2_candidates.jsonl` (W4R2-nnn). Convention: "WebFetch summary" = the fetch tool returned a model summary; exact wording unverified.

## Search / fetch log (append as I go)

### Task 1: FT 19 Dec 2025 and Chinese third-party servicers
- FT original https://www.ft.com/content/d10398db-b8b4-40f3-8c6d-b340470f5f3c : BLOCKED (SITE_BLOCKED). archive.org and archive.ph: blocked by egress proxy (403). Byline per CTS n.134: Eleanor Olcott, "China Boosts AI Chip Output by Upgrading Older ASML Machines", FT 2025-12-19.
- Relays opened (all WebFetch summaries): Chip Briefing (chipbriefing.substack.com) - says FT names no firms/fabs, "people familiar"; Cryptopolitan, MEXC - say SMIC/Huawei named (conflict); TEXXR - headline + "According to those familiar with the techniques, Chinese fabs have obtained components on the secondary market"; 3DNews (RU), RTP (PT) - SMIC/Huawei "rumoured", not confirmed as recipients; OODA Loop - link only. Result: W4R2-001..004. No overlay/yield/throughput NUMBER in any relay. No Chinese vendor named in any relay.
- Chinese-language searches (FT upgrade 1980i; 第三方 维护 光刻机; 二手 零部件; 前ASML工程师 创业 维保; 科益虹源 售后; 华卓精科 备件/维修; 零部件 翻新 拆机): NO named Chinese servicer of NXT immersion tools found; results were domestic-scanner (Yuliangsheng/Aishengna) news, ASML-China licence news, or legacy-tool pages. Dead end. (Consistent with B13/B13b.)
- ithome 0/576/190 (opened, WebFetch summary): U-Precision (华卓精科) IPO filing: DWS dual stage "same architecture as ASML dry DUV ... lags in performance", 4 units shipped cumulative, not passed SMEE acceptance, immersion DWSi "尚未完成研发" (not yet developed). Date not on page (c. 2022; the filing text refers to 29 July postponement). This is OLD (pre-2023) and says nothing about repair of ASML tools; use only as a floor on domestic stage status.
- Asia Times 2025-10 (Weichert X post on broken tool): opened; confirms single-source (X post by Brandon Weichert, 19 Oct 2025; "no other source that can verify"). Do not use the broken-tool story; the stage-calibration opinion is logged as W4R2-022 (grade D).
- Reuters Dec 2025 on reverse-engineering: already in B18 sec 2; not re-opened here.
- FT 2026-09-08 (via TNW) on Yuliangsheng using Zeiss lenses obtainable on the secondary market in China: opened, W4R2-018.

### Task 2: Oct 2022 withdrawal
- SCMP/Asia Financial 2022-10-14 (ASML, Lam pull US engineers): no number of engineers, no fab named, no outcome. Dead end for quantities.
- SupplyChainBrain (WSJ relay) 2022-10-13: "dozens" of KLA/Lam support staff from YMTC. W4R2-008.
- FMT/Nikkei 2023-02-10: W4R2-009. American Affairs Feb 2024: W4R2-010. Bloomberg 2023-06-29: W4R2-011. 36Kr on YMTC prospectus: W4R2-012.
- SCMP 2023-04-23 (YMTC local equipment): opened via NEU course mirror (text file of SCMP article): "KLA and Lam Research had to halt sales and service to YMTC"; YMTC share ~6% (Bernstein, Oct 2022); no tool counts.
- SCMP 2023 YMTC/domestic supplier (amp.scmp.com 3235074): opened; "finding non-US foreign companies to maintain its hardware"; "a lack of tool maintenance and replacement parts"; supplier unnamed ("a major Beijing-based company"). Forecast language, not outcome.
- Reuters-via-AOL 2024-04-24 (Wennink AGM quote): W4R2-015.

### Task 3: uptime / yield / ASML access limits
- SMIC 2025Q1 maintenance incident: W4R2-013 (Tom's Hardware/DigiTimes; Longport call summary).
- Ascend 910C yield 20%: W4R2-014 (TrendForce/Commercial Times/Reuters).
- TechInsights Kirin 9030 (2025-12-11): opened; public part gives NO yield, no overlay figure; yield section is paywalled.
- AEI "Lithography Loophole" (2026-04-21): opened via PDF; W4R2-005..007. Key: "approximately every six months" (unsourced).
- CXMT/SiCarrier engineers expelled from Hefei R&D cleanrooms (Reuters 2026-07-24 via AI Weekly): task not stated; no tools named. Not about scanners.
- ASML engineers' access limits at a specific fab: NOT FOUND in any opened source (see end summary).

## Budget note
The shared WebSearch budget ran out mid-session (tool message: 200-search limit per turn, shared across agents). I used about 27 searches before it did, then continued with WebFetch of known URLs only. I did not try to get around it. Remaining leads below were therefore not chased.

### Other fetches after the budget ran out
- Dutch government page on the 6 Sept 2024 measure: fetch error (guessed URL). AOL Reuters licence article: fetch error; the AJOT mirror worked (W4R2-016).
- Bits&Chips 2026-10-05 and TrendForce 2026-10-05 on the CTS report: opened; relay CTS (343 immersion DUV, ~270 NXT:1980i, $13bn) and add nothing independent.
- Tom's Hardware "Chinese chipmaking tool roadmap examined": opened. Repeats "third-party engineers and gray-market parts" and calls upgraded tools "Frankenstein older ASML machines". Names NO domestic servicer. Relay of FT.
- SemiAnalysis "The Gaps In The New China Lithography Restrictions": opened (partial). "DUV tools must be regularly serviced with replacement parts by ASML, Nikon, and Canon." No intervals, no third-party service, no yield figures.
- Motley Fool 2026-04-20: its text contained an embedded instruction aimed at the reader (asking the tool to quote passages and comment on legality). The fetch tool flagged and ignored it; I did not use the page for anything but the 33%/36% China share, which is already in prior passes.
- Not used: CXMT-SiCarrier Hefei story (Reuters 2026-07-24 via AI Weekly): engineers "working in the cleanrooms at CXMT's core research and development zone", told to "pack their tools and leave"; the task they performed, tool types and numbers are not stated. Not about scanners.

## What I found, by task

### 1. Chinese third-party servicers and upgraders of NXT:1980i
- The FT original could not be opened (blocked). Through eight relays the FT claim is: Chinese fabs obtained an upgraded wafer stage, lenses and alignment sensors on the secondary market and used third-party engineering teams to install them; the relays say upgrades improved overlay and throughput and lifted 7 nm output. No relay gives a number for overlay, throughput or yield. No relay names a Chinese servicer. Relays disagree on whether FT names SMIC and Huawei (Cryptopolitan, MEXC: yes; Chip Briefing: no firms or fabs named; RTP, 3DNews: mentioned separately and unconfirmed). Best reading: FT names no fab as recipient. W4R2-001..004, 007.
- Also from the FT (2026-09-08, via TNW): Yuliangsheng's projection lenses are Zeiss; "Industry insiders told the FT the lenses could be obtained on the secondary market in China" (W4R2-018). Zeiss says it sells lithography optics only to ASML.
- Dutch law caps OEM upgrades: ASML "barred from improving DUV overlay or throughput by more than 1%" (RTP relay; CTS p.42 cites 3B801.f.7). So any OEM-unavailable gain is by construction non-OEM.
- Named firms: none. 14 Chinese-language and English queries (see log) gave nothing. U-Precision (华卓精科) has a dual-stage business but its immersion DWSi was "not yet developed" in its 2021-22 filing (W4R2-021). Do not infer that U-Precision services ASML stages.
- Reading for the model (my reasoning, grade C): the only public evidence of non-OEM work on NXT subsystems is installation of bought-in stage, lens and sensor modules. That is module swap, not module repair. It says nothing about whether the swapped modules were recalibrated against ASML references, and no relay says so.

### 2. October 2022 withdrawal
- Count of US-vendor staff withdrawn: "dozens" at YMTC (KLA, Lam), WSJ via SupplyChainBrain (W4R2-008). Applied "maintains a large team" in China (Nikkei via FMT, W4R2-009). Non-Chinese staff offered return to home market. No count of tools idled in any opened source.
- Coping: Naura "has replaced many U.S. toolmakers at facilities subject to U.S. end-use controls, such as YMTC" (American Affairs, W4R2-010); YMTC sought "non-US foreign companies to maintain its hardware" (SCMP, W4R2-019); Dutch and Japanese vendors kept staff on site; spare parts via trading companies (YMTC prospectus, via 36Kr: spare parts 40.99% of raw-material purchases in 2023 to 58.99% in 2026Q1; largest supplier in 2026Q1 a trading company at 23.04%, W4R2-012).
- Chairman statement (Bloomberg 2023-06-29, W4R2-011).
- Timelines: layoffs "thousands" in January 2023 (American Affairs); tools "paralysed" mid-2023 (B13); no report found of how many weeks any specific tool sat idle.
- Gap: no hard number for downtime or yield effect from the withdrawal.

### 3. Uptime, overlay, yield since 2023
- No opened source reports scanner uptime or overlay for any Chinese fab. No source attributes any yield problem to scanner service, parts or ASML restrictions.
- SMIC 2025Q1 incident: ~one month of disruption (W4R2-013); tools unnamed; cause per SMIC "annual maintenance" plus new-tool validation; the sanctions link is Tom's Hardware's framing.
- Chip yields: Ascend 910C ~20% (Reuters via TrendForce, cause given as lithography acquisition limits, W4R2-014); SMIC 5 nm-class "as low as 20 percent" (AEI citing TechPowerUp, W4R2-006). Both are chip yields at multi-patterned nodes with ASML service still running.
- ASML access limits: only on-record item is Wennink (Apr 2024): US-content spare parts can't go to "a limited number of systems" (W4R2-015); Dutch licence for spares/software/servicing of 1970i/1980i from 2024-09-06 (W4R2-016); licence-expiry forecast (W4R2-017). No report of ASML refusing or unable to service a named fab. CTS p.38: current Dutch rules let ASML keep maintaining most of the licensed fleet (W4R2-020).
- Maintenance interval: AEI says DUVi "require specialized maintenance approximately every six months" with no footnote (W4R2-005). It is the first stated interval for whole-tool OEM maintenance in this project but grade D. Worth tracing to ASML documentation or the CNAS Insights piece (Nie et al.) AEI cites on the adjacent sentence.

## Leads not opened (snippets or unreachable)
- FT 2025-12-19 original: ft.com/content/d10398db-b8b4-40f3-8c6d-b340470f5f3c (blocked).
- Reuters 2024-11-21 on Ascend 910C yield (relay opened, original not).
- WSJ 2022-10-12/13 on US staff leaving YMTC; Bloomberg 2022-10 on KLA/Lam at YMTC (relay only).
- CNAS Insights, Nie et al. (cited by AEI n.37): not located.
- TechPowerUp 2025-03-28 (AEI n.10, source of SMIC 5 nm "20 percent").
- YMTC prospectus PDF (SSE, accepted 2026-08-21): not located; only press quotes of it. A direct read would give spare-part RMB amounts and any statement on foreign vendor service.
- Tom's Hardware, "ASML claims US ban on servicing China chipmaking tools will not hurt the company"; De Chinese Wouden (Substack, 2024-09-09) on the Dutch measure; Digitimes 2025-09-17 "SMIC DUV equipment testing ASML".
- Ascend / Kirin: TechInsights N+3 report, yield section paywalled.

## Interview leads (publicly identifiable; contact routes are public channels only, none verified by me)
- **Eleanor Olcott**, FT (Greater China technology correspondent; byline on the 19 Dec 2025 article per CTS n.134). Wrote the only report of third-party NXT:1980i upgrades; can say whether FT's sources named vendors or fabs, and what "improved overlay and throughput" was based on. Route: FT byline/staff page, her public social profile, or FT newsroom tips channel.
- **Fanny Potkin**, Reuters (SMIC 7 nm / Huali story, March 2026, via B13b; Reuters Huawei/SMIC yield reporting). Route: Reuters byline page.
- **Toby Sterling**, Reuters Amsterdam (ASML AGM 2024 servicing quotes; Dutch licence reporting). Route: Reuters byline page.
- **Paul van Gerven**, Bits&Chips (ASML and Dutch export-control coverage; author of the 2026-10-05 CTS piece). Route: Bits&Chips editorial contact.
- **Ryan Fedasiuk and Julia Torres**, American Enterprise Institute (authors of "The Lithography Loophole", April 2026). Ask where "specialized maintenance approximately every six months" comes from, and the basis for "operational indefinitely". Route: AEI scholar pages.
- **Brown and Khan**, Center for Technology & Statecraft (CTS report, Sept 2026). They estimate the uncertain "magnitude" of service degradation (p.53) and read the Dutch exception (p.38). Route: CTS website.
- **Paul Triolo**, quoted in Reuters's 2024-04-04 explainer as describing "a process of decline over weeks or months" (B13). Affiliation has changed over time; check current. Route: public LinkedIn or think-tank page.
- **Richard Gordon**, analyst quoted in The Register on ASML software updates (B18). Route: his firm's public analyst page.
- **Lucy Chen**, Isaiah Research (Nikkei/FMT, Feb 2023: China's advance "slowed in the next three to five years"). Route: Isaiah Research.
- **Bloomberg's Baazil / Koc** (ASML licence-expiry reporting, Aug 2024; kill-switch story May 2024). Route: Bloomberg bylines.
- Chinese servicer executives: none identified. YMTC's Chen Nanxiang is on record about vendor parts (Bloomberg 2023-06-29) but is a corporate executive, not an interview target for this question.
- Ex-ASML China staff on record: none found in sources opened this pass. B18 notes ASML's Beijing repair centre and Shen Bo (ASML China exec, Yicai 2026-04-27) as the on-record company contact route.

## Summary
Found: the FT claim, relayed eight ways, with no numbers and no named Chinese servicer; a "dozens of staff" count for the October 2022 withdrawal; YMTC spare-parts shares from its prospectus (40.99% to 58.99%); ASML's own "limited number of systems" statement; the Dutch licence regime; and one unsourced six-month maintenance interval (AEI). Not found: any named Chinese servicer of NXT immersion tools, any scanner uptime or overlay figure at a Chinese fab, any yield problem attributed to scanner servicing, or any fab where ASML has been denied access. Search budget ended early; see the unopened leads.
