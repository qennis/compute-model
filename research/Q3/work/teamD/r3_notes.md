# D3 notes (Team D, round 3 researcher D3): whole-tool moves, requalification, diversion in place
Started 2026-10-15. Log: query | engine | result.
Read: BRIEF, ASSIGN, B15 s1/s4, B20 diversion section, CTS pp.38-44 (fn 63 -> refs [126] Sina Finance 2020-05-18 SMIC 12nm, [127] CXMT prospectus https://pdf.dfcfw.com/pdf/H2_AN202512301811513791_1.pdf, [129] CSIS Allen PDF), realloc.tools rows, THREAD (only orchestrator line).

## Search log (D3)
- Chrome page text CSIS Allen 2025-03-07 | hit (D3-001). Verified quote opened; CSIS gives no counts. Anonymous industry sources.
- CXMT prospectus 2025-12-30 (pdf.dfcfw.com H2_AN202512301811513791_1.pdf, 365 pp, pdf.js) | hit (D3-002, D3-003): two upgrade projects (RMB 7.5bn and 18bn), etch/dep/clean only, 3-year cycle, tool-in 2026-27; 拆机费 2024. Prospectus has no 二手设备/搬迁/转产 text.
- Sina/科技美学 2020-05-18 (CTS fn 126) | opened, blogger relaying SMIC Q1-2020 call: 12nm 'trial production, customer validation'; saved excerpt D3-004.txt, no candidate yet (need SMIC primary).
- WebSearch 'SMIC SN2 equipment transferred SiEn Pensun' | dead end (only CSIS/CTS echoes). No second source for the SiEn/Pensun transfer found yet.
- Jiemian 2020-09-13 HSMC | opened: 300+ tool sets 'ordered and moving in' phase 1; Gartner quote; 1980Di also at Huali (2018).
- IThome 2025-07-08 AMS reorganisation failed | opened (cited in D3-009).
- The Standard/Reuters 2026-03-16 Hua Hong 7nm | opened: 'Reuters could not determine how Hua Hong achieved ... which equipment suppliers'. No tool-move information.
- Mortenson/Polar 2026-06-08 | opened (D3-005, analogue).
- Deloitte 'Tooling up the CHIPS Act' | opened, no numbers beyond 'several weeks, specialized OEM teams' for install; no candidate.
- TrendForce 2026-02-26 Samsung Hwaseong L12 | opened (D3-006, analogue).
- Moov blog 'why does it take so long' tw.moov.co | 404 dead.
- Zhihu repost of 集微 2021-08-02 HSMC | opened (D3-007).
- NBD 2021-08-09 Dehuai auction | opened (D3-008).
- ijiwei 874819 (JW Insights 2023-08-29 AMS) | opened (D3-009).
- b2bwiki.baidu.com 弘芯光刻机之谜 | opened; SEO page, grade D, unsourced; in D3-007 excerpt only.
- laoyaoba.com/n/874819 | same article as ijiwei.
- Bing zh: 武汉弘芯 光刻机 拍卖 ... | results = aggregator pages only.
## Unopened leads
- CCTV late-2020 report on 德淮 (57/154 tool sets): original not located.
- aiqicha/toutiao 弘芯 pages 2026: aggregator, low quality. 'Wuhan 新工现代 introduced other semiconductor producers' lines' (aiqicha, undated).
- TrendForce 2026-04-29 US 'is-informed' letters to Hua Hong Fab 6 / 8a: https://www.trendforce.com/news/2026/04/29/news-u-s-reportedly-moves-to-block-chip-tool-shipments-to-china-no-2-foundry-hua-hong-as-it-seeks-7nm-after-smic/
- aiweekly FT: 'Huawei backs Chinese lithography vendors and brokers deals with SMIC' https://aiweekly.co/alerts/ft-huawei-backs-chinese-lithography-vendors-and-brokers-their-deals-with-smic
- CXMT registration-draft prospectus (July 2026, pdf.dfcfw.com H2_AN202607231827294066/67/68_1.pdf) seen in other tabs; not read.
- Compound Semiconductor 2016 'Productively Managing Equipment Relocations' (NSTAR) | opened; qualitative only (70 tools Israel->Singapore; 100 tools Taiwan closed fab; no times) -> no candidate. Logged: de-install process = fingerprint, decontaminate, disconnect, crate; same engineers reinstall.
- silicon.co.uk 2026-04-29 Hua Hong is-informed | opened (D3-019).
- TSMC MCU Taipei Times 2021-05-22 | opened (D3-018, analogue, overlaps D1).
- WebSearch 'etch tool relocation requalification time' | no time numbers; MIT/MTL listserv relocation thread and USPTO hits not useful.
- WebSearch Russia Mikron/Angstrem tool relocation | results = spare-parts smuggling (Kyiv Post, emsnow), TrendForce 2024-10-04 (Russia plans USD 2.54bn to replace 70% foreign tools by 2030); no tool-move case opened.
- aiweekly FT summary 2026-09-08 (Huawei backs lithography vendors, brokers SMIC deals) | opened; aggregator summary only, no tool counts or moves -> no candidate.
- design-reuse SMIC Q1 2020 results | page redirected to a different quarter's release; no 12nm text -> SMIC 12nm primary still not found (D3-013 stays on Sina/Digitimes).

## End summary (D3)
Candidates: 18 (D3-001 to D3-019; D3-004 is an excerpt only, used by D3-013).
By channel:
- China tool transfers: only the 2025Q1 SiEn/Pensun/Huawei Dongguan -> SMIC SN2 case (D3-001), single-source (CSIS, echoed by CTS), grade C, no counts, donors not all used. Timing: negotiated Q4 2024, done Q1 2025 (about 1-2 quarters). No second source found.
- Failed-fab dispositions: HSMC (D3-007, scanner pledged, no take-over found), Dehuai (D3-008, whole-asset auction at 70% of appraisal, 57 sets in / 154 not yet in), AMS Huai'an (D3-009, 54 main tools plus ASML 1950-series scanner, defaulted reorganisation), GF Chengdu (D3-012, grade D). None gives a documented scanner moved to an operating Chinese fab.
- Diversion in place: CXMT prospectus (D3-002/003) etch, deposition, cleaning only, 3-year plan, batches 2026-2027, acceptance 1H2028; SMIC 14->12nm 2-3 quarters (D3-013); Hua Hong Fab 6/8a only the is-informed constraint (D3-019).
- Move/requalification times: only the OEM contract terms (30 days install, 90 days acceptance, D3-010), and Polar 300+ moves in about 3 years (D3-005, about 25 a quarter). No public source for non-OEM scanner or etch/deposition requalification time or yield derate.
- Analogues: D3-006, 014-018 (Samsung L12 conversion, used-market 5-10% of primary, 67% tool reuse in a node conversion, used price 20-80% of new, TSMC MCU +60% via capacity reallocation).
Not found: etch vs deposition vs scanner relocation times; derate after move; share of any donor fab moved; Russian fab tool-move cases; SMIC 12nm primary; CCTV original on Dehuai; Hua Hong tool-move evidence.
Conflicts: none between sources; D3-011 (90% of Japan's used tools to China) is grade C and unverified.
Suggested parameter use: reach/ceiling/derate cannot be sourced; lag of 1-2 quarters supported only for negotiation-to-completion in D3-001; ramp for line upgrades is 6-12 quarters (CXMT) or 2-3 (SMIC 12nm).
Thread re-read at close (2026-10-15): D1-005 gives SMIC about 16 months from new-tool install to customer mass production (secondary); I2 Hua Hong Fab 7 has about 3.9 etch tools per scanner (relevant to donor etch pools); D2 notes SMIC orders via older-fab names, so tool counts per fab may mislead. D_posts.md and I_posts.md are empty. Chrome tab 174387174 closed.
