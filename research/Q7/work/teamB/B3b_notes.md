# B3b notes (round 2: US content of foreign back-end tools; remaining China shares)
Started 2026-10-15 22:25 UTC (device clock). Candidates B3-101 upward.

## Search log
- 22:25-22:50 Hanmi DART older yuho (FY2018, FY2021, FY2023, II.3 주요 원재료): purchases shown only as 'VP Engine / Sawing Module / Bonder Modules 外 제조장비용부속품' and 외주가공비 (FY2018 87,231 + 17,894 = 105,125 KRW m; FY2021 153,405 + 44,918 = 198,323); no supplier, no origin. DEAD END for US content (kept for notes; FY2025 is B3-007).
- DISCO yuho FY3/2026 via EDINET HTML viewer (S100YC6I; frames frame_mokuji/frame_honbun same-origin, click mokuji links) -> B3-101 (A). Risk section: no export-control text.
- Tokyo Seimitsu yuho 103rd term (accretech.com pdf via pdf.js) -> B3-102 (A). No export-control text.
- WebSearch budget exhausted for all agents (shared limit) -> use Chrome search engines only. Bing in Chrome returned empty/blocked page text once.
- DART: bulk-fetching all 146 sections of Hanmi FY2025 yuho in one loop froze the tab; afterwards fetch() to dart.fss.or.kr fails ("Failed to fetch", error page) -> possible rate block; retry later with small requests. LESSON: fetch only 2-3 sections per call.
- DART detailSearch 'textkeyword/tocSrch/contentWord/searchWord' params do NOT do full-text search (return all 8,673 yuho); DART full-text across companies not possible this way. Dead end for "other companies' reports naming Hanmi".
- Naver blocked in Chrome ("not allowed due to safety restrictions"); DuckDuckGo html works (use result__a text; JS output with hrefs gets blocked).
- DDG ko queries on Hanmi TC bonder component origin (미국산/일본산/국산화율): no source naming components. Leads only: Chosun 2026-10-13 SIA report on China-origin rare earths/graphite inside US/JP tools (biz.chosun.com/ ... AI2N645BVRFKHJT6PXVCFMKFKM) - not US content; Ajunews 2026-09-02 'CXMT HBM3E TC본더 조달' (other agent's tab).

## Search log (continued)
- Besi (annual report, opened in Chrome): no China revenue split. Only generic trade-restriction and revenue-effect text. Logged as B3-103.
- SUSS MicroTec (annual report, opened in Chrome): no China split, no US-content text. Logged as B3-104.
- Onto Innovation 10-K (EDGAR): China 7.0% of revenue and falling. Export controls hurt China domestic sales. Self-declared EAR exposure. Logged as B3-105 and B3-106.
- TEL yuho p.129 (EDINET): China 34.1% on an annual basis. Table order cross-checked against the US-portion notes (242,795 prior vs 166,235 current). Logged as B3-109.
- thebell / TrendForce / Money Today: China TCB demand claims only. Single secondary, logged as B3-108 (C).
- EFTS (EDGAR full-text): "Hanmi Semiconductor" gives 0 hits. "thermocompression" in 10-Ks gives only K&S (already B3-001).
- DuckDuckGo query for die/flip-chip bonder ECCN 3B991 classification: only reseller and lab-equipment pages (ATCO, Setna, C2MI). No CCATS or ECCN statement for TC bonders found.
- Korean-language component-origin queries (US ICs, FPGAs, motion controllers inside Hanmi/Hanwha tools): nothing public.
- DART: blocked from my IP (ERR_EMPTY_RESPONSE) after I looped over all 146 Hanmi FY2025 sections in one call (froze the tab). LESSON: fetch 2-3 sections per call. Do not retry from the same IP soon.
- Naver and Bing unusable in Chrome. DuckDuckGo html works. WebSearch budget exhausted.

## Unopened leads (for a later round)
- Hanmi Q1 2026 report, DART rcpNo 20260515001572, and the H1 2026 report. Needs a working DART session.
- Chosun SIA article on HBM equipment.
- EDINET docIDs for Okamoto, Towa, Shibaura, Ebara and Ulvac (China shares not yet pulled).
- Cohu / FormFactor / KLA 10-Ks (low priority).

## End summary
- 9 candidates, B3-101..B3-109. Grades: A for the vendor China shares (DISCO 30.9%, Accretech 26.9%, TEL 34.1%, Onto 7.0%), A for Besi and SUSS "no split" statements, C for Hanmi "CXMT not a customer" (B3-107) and for China TCB demand (B3-108).
- Gap 5 (classification of TC and mass-reflow bonders): no public ECCN or CCATS found.
- Gap 5/6 (US content in Korean and Japanese tools): no component-level public evidence. The only vendor self-declarations of EAR exposure are K&S (B3-001) and Onto (B3-106). TEL, DISCO, Accretech, Besi and SUSS contain no EAR or US-content claims.
- Gap 6 (vendor statement on suspending China shipments): none found from any of the five.
- Conflict kept separate: Hanmi says CXMT is not a customer (B3-107), while SemiAnalysis-relayed claims (A2-107, A1-104) and the halt notice (B2-108) say it delivered TCBs in 2024.
- ACM Research 10-K export-control content is already covered by B2-109, C1-101 and C1-102. Not duplicated.
