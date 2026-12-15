# R3 notes: structured judgement (read date 2026-10-15)

## Headline
- 42 candidates (Q5R3-001..042); 42 rows in r3_judgement.csv.
- No market or forecast on any platform prices MATCH passage or a US fold on SME/servicing controls directly. Nearest: Polymarket AI OVERWATCH Act becomes law 0.275, Chip Security Act becomes law 0.315 (both 15 Oct 2026, thin); Metaculus Q44880 export-control concessions in a 2026 US-China AI agreement 9.9% (12 forecasters); Q45414 Trump administration tightens controls before 1 Jan 2027 43.7% (14 forecasters).
- Calibration record (resolved): markets underpriced Chinese de-escalation after shocks (rare earths lift priced 0.21-0.41, happened within days of Busan), priced a post-escalation tariff deal at about 0.8 (came), recognised the H20 licence fold within hours, and overpriced chip relief at the May 2026 summit (peak 0.72, resolved NO). Blackwell relief and better-than-H200 both resolved NO. No SME or servicing fold has ever occurred in the record (consistent with B3/B18).

## Where each platform stood
- Polymarket: via gamma/CLOB API from a polymarket.com tab. 15+ query terms; no MATCH, affiliates-rule, H200/Blackwell-licence or truce-extension market live. Items: 001-004, 010, 011.
- Kalshi: crawled 3,800 open events (HTTP 429 then) and listed all 15,154 series titles by keyword. Only the EUV ladder (041) is relevant. No live licence, affiliates, truce or MATCH market.
- Manifold: 005, 007, 008, 009, 039, 042. All thin (1-29 bettors).
- Metaculus: API returned 403/429; read rendered pages. Items 012-016. Q39278 (79.5%, 4 forecasters) and Q38418 (5%, 149 forecasters) were seen but are not logged as candidates (topic fit not verified; re-open before use).
- Good Judgment Open: search is JS-rendered and returned nothing; active list showed no export-control question.
- INFER: appears defunct (RAND Forecasting Initiative shows only 2021 items). Not usable.

## State of play at 15 Oct 2026
- Truce extended 23 Sep 2026 to 10 Jan 2027 (006). Xi state visit 23-25 Sep. Greer (25 Sep): national-security export controls "off the table" in talks (030).
- Affiliates Rule suspension ends 9 Nov 2026; no Federal Register extension as of 15 Oct. KLA's FY26 10-K states the suspension runs one year until November 2026.
- MATCH: S.4281 (12 senators, 6 R and 6 D; Banking, no action); H.R. 8170 (HFAC 36-8 on 22 Apr 2026; 31 cosponsors; no floor action). Softened 2-16 Apr 2026. Senate NDAA route stalled 14 Jul; unresolved whether it is now in the Senate NDAA (see conflicts).
- Administration has not publicly stated a MATCH position (Banks clip, 15 Jul 2026).

## Signals that matter for fold probability and timing
1. Greer "off the table" (030) and BIS holding off new rules during the detente (018): the executive is already avoiding the trigger, which lowers the chance of a retaliation episode that could force a fold. For the model, fold.prob is conditional on MATCH or equivalent being enforced.
2. Triolo (031): China would treat MATCH as a Busan violation and retaliate through rare earths. Pairs with the 9 Oct 2025 to 10 Nov 2025 sequence (32 days from package to BIS suspension).
3. Lapse risk: Manifold 0.13-0.16 that China's suspension lapses by 30 Nov/31 Dec 2026 (007); Metaculus 30% that China tightens its post-10 Nov rare-earth regime (015).
4. Lobbying: 54 LD-2 filings naming MATCH, 2026 Q1-Q2 (027); Micron leads, TEL, Lam, AMAT, KLA also lobbying (017). Text already softened (019).
5. Revenue exposure (tables below): China is 28-34% of AMAT, Lam, KLA and 34% of TEL in the latest year, down from 2024 peaks (37-43%; TEL 44%).

## Toolmaker China revenue share, exact tables (from filings; derivations in cand 023-026)
AMAT (FYE Oct; China $m / total $m / share): FY21 7,535 / 23,063 = 32.7%; FY22 7,254 / 25,785 = 28.1%; FY23 7,247 / 26,517 = 27.3%; FY24 10,117 / 27,176 = 37.2%; FY25 8,529 / 28,368 = 30.1%; FY26 9M to 26 Jul 2026 6,688 = 28% (Q3 2,506, 28%, vs 35% a year earlier). USD 253m BIS settlement paid Feb 2026.

Lam (FYE June; $ thousands): FY22 5,411,502 / 17,227,039 = 31.4%; FY23 4,462,663 / 17,428,516 = 25.6%; FY24 6,293,990 / 14,905,386 = 42.2%; FY25 6,205,062 / 18,435,591 = 33.7%; FY26 7,859,811 / 23,232,690 = 33.8%.

KLA (FYE June): FY22 2,660,438 / 9,211,883 = 28.9%; FY23 2,867,443 / 10,496,056 = 27.3%; FY24 4,196,727 = 42.8%; FY25 4,042,567 = 33.3%; FY26 4,048,358 / 13,579,476 = 29.8%.

TEL (FYE March; billion yen): FY24 813.3 = 44.4% (company-wide); FY25 1,014.9 / 2,431.4 = 41.7%; FY26 832.4 / 2,443.3 = 34.1%; quarterly share 49.9% falling to 26.8% (FY26Q4 190.7 / 711.8). FY22 and FY23 are SPE-division-only figures (26.4% and 23.0%); company-wide not extracted.

ASML: not duplicated (B17). No "MATCH Act" string found in the AMAT 10-Q or Lam FY26 10-K text searched.

## Conflicts
- NDAA status: Bits&Chips (21 Aug 2026) says the NDAA failed to advance on 14 Jul after Senate Democrats blocked it; SCMP (27 Sep 2026) says MATCH was folded into the Senate NDAA. Not reconciled.
- HFAC vote: record shows 36-8; a "modeldiplomat" headline says 44-0. Unresolved; record (BILLSTATUS) preferred.
- Banks-Warren letter date 24 Mar 2026 comes from a search-result title; letter text was read but date not independently confirmed on the page.

## Gaps
- No public statement on MATCH from SIA, SEMI, Lam, TEL found (an SIA statement on the Chip Security Act exists). AMAT/KLA/ASML statements only via LD-2 listings and Reuters.
- Japan government: silent on MATCH. Dutch: Sjoerdsma statement only (040).
- No quantitative bank or consultancy probability of truce collapse found; Eurasia Group Top Risks is in a PDF, not opened.
- No expert survey on fold behaviour exists; hence the elicitation protocol.
- Metaculus fine print and close dates not captured for 012, 013, 015, 016.
- Kalshi: no relevant live market.

## Unopened leads (snippet-only; not sources)
- Capital Economics, "any G20 trade truce unlikely to last": search for title.
- SCMP, https://www.scmp.com/news/china/diplomacy/article/3369263 (truce fragile after Xi-Trump summit, analysts say).
- BNN Bloomberg, Goldman Sachs on stalemate (search "Goldman stalemate US China").
- AOL, Morgan Stanley three scenarios: https://www.aol.com/articles/morgan-stanley-lays-3-scenarios-204832279.html (navigated to at the end; not read).
- Warren/Schumer letter 12 Dec 2025 on H200: banking.senate.gov.
- Moolenaar letter to Trump (H200); Coons release 5 May 2026.
- EO 14409 "Promoting Advanced Artificial Intelligence Innovation and Security", signed 2 Jun 2026, FR 2026-11415.
- Greer CNBC remarks: TheNextWeb, Bloomberg Law, roic.ai (headlines only).
- Eurasia Group Top Risks 2026 (landing page only).
- TEL Q1 FY27 tanshin: https://www.tel.com/ir/library/report/i242su0000000goz-att/fy27q1tanshin-e.pdf
- Metaculus Q39278, Q38418.

## Search log (approx. 19 of 40 budgeted web searches; market work via direct API/page reads)
Productive: Polymarket gamma/CLOB, Kalshi series list, Manifold API, Metaculus rendered pages, LDA API (lda.gov/api/v1), data.sec.gov / EDGAR 10-Ks, TEL tanshin, govinfo BILLSTATUS, Federal Register API, Reuters via Idaho Business Review/MarketScreener/Korea Times.
Dead ends: Metaculus API (403/429), Kalshi event crawl (429), GJOpen search, INFER, Eurasia Group page, executive-waiver analyses (statute links only), bank truce-collapse probabilities (links only).
Tool notes: Chrome output truncates around 800-1,500 characters; strings containing ?, = or & are blocked in output.
