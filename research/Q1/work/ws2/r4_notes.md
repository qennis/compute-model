# R4 notes (WS2 round 2): China IBM series, post-Q2-2025 statements, Dutch practice, customer filings, Cymer China

Candidates: `r4_candidates.jsonl`, 25 rows W2R4-001..025. Tab used: my own Chrome tab only (closed at end). No apikey files touched. Helper: `r4_add.py`.

## 1. Derived China installed-base-management (IBM) series (gap item 1)

Method: China IBM = China total net sales (20-F, customer-facility basis) minus China share x net system sales (ship-to basis). China shares come from ASML's own investor presentation Q4 2025, p.9 (yearly chart, read from a rendered image): 2025 = 33%, 2024 = 41% of system sales (W2R4-001). Totals from verifier notes (W2-001/002).

| Year | China total sales (EURm) | Net system sales | China share of system sales | Derived China IBM, central | Range (share +-0.5 pt) | % of ASML IBM |
|---|---|---|---|---|---|---|
| 2023 | 7,251.8 | 21,938.6 | not found | not computable | n/a | n/a |
| 2024 | 10,195.1 | 21,768.7 | 41% | 1,270 | 1,161-1,379 | 19.6% (17.9-21.2) of 6,494.2 |
| 2025 | 9,519.7 | 24,474.3 | 33% | 1,443 | 1,321-1,566 | 17.6% (16.1-19.1) of 8,193.0 |

- CTS note 80 (p.56) reproduced exactly: 9.52 - 0.33 x 24.47 = 1.44bn. CTS's own caveat applies: the 33% is rounded, and the difference mixes service, upgrades and field options (ASML does not split them) and any basis mismatch between ship-to (systems) and customer-facility (total) geography.
- Important caveat: this is the *residual* of two different geographic bases. A scanner shipped to a China-HQ customer's non-China fab (or the reverse) shifts revenue between the two. Treat the range as +-rounding only; true uncertainty is wider (I would say +-300m).
- The AGM 2026 transcript (W2R4-004) has the CFO restating "41%, 33% ... 20% at the midpoint" for 2026, which confirms the system-sales framing used above.
- Implication: derived China IBM rose from 12.5% of China total sales in 2024 to 15.2% in 2025 (+14% in EUR, central) while total China sales fell 6.6%, so China service revenue kept growing as China system sales fell.
- Service vs field-option split: ASML does not disclose one. Not found in Q4 2025 deck, 20-F, or any call opened. The Nov 2024 Capital Markets Day slides were NOT opened (see leads).
- 2023 gap: Q4 2023 investor presentation URL not found (DDG returned nothing useful; ASML static URL guess not tried further).

## 2. Earnings calls and AGMs after Q2 2025 (gap item 2)

Transcripts read at stockanalysis.com (ASML words, third-party host: grade C, provenance official). Full-text greps:
- Q3 2025 call (Oct 2025): China demand lower in 2026 (W2R4-012). No servicing statement. (The Motley Fool page held only the video script.)
- Q4 2025 call (28 Jan 2026): China ~20% of 2026 revenue, DUV mix, immersion (W2R4-011). No servicing statement.
- Q1 2026 call (Apr 2026, first after MATCH introduction): export-control bandwidth comment only (W2R4-010). MATCH/S.4281 not named by management in my reading.
- Q2 2026 call (Jul 2026): service component grows with installed base (W2R4-009). No MATCH hit.
- Q3 2026 call (14 Oct 2026): greps for MATCH, Congress, legislat, licen, export, servicing, Washington, restriction, regulation, sanction, Dutch returned zero hits (W2R4-006: negative finding). IBM revenue EUR 3.3bn drivers (W2R4-008); Chinese customer comment (W2R4-007).
- AGM 2025: CEO on what happens to EUV tools if ASML cannot service them; "high probability that those tools will not function anymore" (W2R4-013; EUV, not DUV); service contracts (W2R4-014).
- AGM 2026: first management reference to the MATCH Act (W2R4-004, Dassen: cannot say whether export controls will cover servicing; "we don't write the rules"); AI diagnostics cut wafer-stage failure root-cause time (W2R4-005).
- Not scanned: Q2 2025, Q1 2025, Q4 2024 transcripts (already in round 1 per verifier notes, which found nothing on servicing after Q3 2024).
- Net: management has volunteered nothing on China DUV service coverage, spare-parts licences or installed-base size in China in any call after Q2 2025.

## 3. Dutch practice 2025-2026 (gap item 3)

Source: Tweede Kamer OData API (Document filter on MATCH / ASML / exportcontrole; PDFs fetched cross-origin and parsed with pdf.js).
- Kamervragen 2026D21750 answers: government reads MATCH as possibly requiring a licence for maintenance at certain end users; objects to extraterritoriality; proposal not final (W2R4-015, 016, 017, all A). MP premise on China 33% (W2R4-018).
- 2026D29627 (Bühler/Lohman answers, 15 Jun 2026): W2R4-019.
- NOT FOUND in any opened Dutch document: counts of service licences granted/denied; any statement that service licences lapsed end-2024. The Dutch measures (Regeling 3B801, Sept 2024; Jan 2025 expansion) are already in the verifier notes. A search of Government.nl news pages (Sept 2024, Jan 2025) only reaffirmed measure text, not counts. Likely only obtainable via a Wob/Woo request or the annual export-control report (Jaarverslag), which I did not open.

## 4. Customer-side filings (gap item 8)

- YMTC (长存控股) STAR Market IPO prospectus, declaration draft, 303 pages, PDF `pdf.dfcfw.com/pdf/H2_AN202608211828282178_1.pdf`. Full-text search: ASML 0, 阿斯麦 0, 维保 0, 售后服务 0, 光刻机 1 (generic process step, p.84). Spare parts (备品备件) purchases RMB 3.69bn (2023) -> 5.95bn (2024) -> 8.41bn (2025) -> 3.17bn (Q1 2026), 41-59% of raw-material purchases; top spares suppliers are traders, names redacted (W2R4-020, 021). Equipment suppliers are anonymised (供应商 S, E, H, U, V). Risk text only says export controls constrain equipment/materials procurement (printed p.1-1-109). No ASML service fee disclosed.
- SMIC 2026 interim report (smics.com, 75 pp): ASML 0 hits, "spare part" 0, "maintenance" 0; p.15 generic geopolitics risk text. Dead end. SMIC 2025 annual report and the Hua Hong and CXMT filings not opened (SMIC AR link on company_financialSummary pointed to the interim report only).
- Chinese tenders (chinabidding.com.cn, ccgp.gov.cn): not searched in this session; the search tools returned no usable tender hits and the sites generally need login. Treat as not done.

## 5. Cymer in China (gap item 9)

- OnPulse (cymer.com/onpulse): >3,900 ArFi/ArF dry/KrF sources, 100% coverage of ArFi systems, 94% of all Cymer pulses, >99% uptime (W2R4-022). Services page: fleet "up to 20 years old", offices "throughout the United States, Europe and Asia" (W2R4-023).
- Cymer China office: one, Shanghai Pudong, Jinke Road 2889 (W2R4-024). No Beijing or Wuxi office listed. No staff count anywhere on cymer.com.
- Chinese third party: 江苏丰岳 (jsgmtlaser.com) refurbishes/repairs older Cymer lasers (5000/6000/7000, XLA, XLR) and says its aim is to fix the "Cymer OEM chokehold" (W2R4-025, grade C, self-promotional).
- Liepin job listing "Field Service Engineer- Excimer, Beijing, 2026" surfaced in Bing but the page was empty/JS-rendered when opened: a lead only (suggests Cymer FSE hiring in Beijing).

## Blocks and technique notes
- Bash/curl blocked for fool.com, roic.ai (proxy 403): used Chrome. Chrome JS return ~1,000-1,300 chars; query strings in returned URLs are blocked.
- pdf.js injection works on smics.com (same-origin fetch of the cdn PDF) and on ASML origin tabs.

## Leads not opened
- ASML Capital Markets Day Nov 2024 slides (service vs upgrade split, IBM growth targets) - ASML investor site.
- ASML Q4 2023 investor presentation (2023 China share of system sales).
- ASML 20-F 2025 "Item 5"/export-control risk factor text on service licences.
- Liepin "Field Service Engineer- Excimer" Beijing listing.
- Dutch annual export-control report (Jaarverslag Strategische Goederen) for licence counts.
- Hua Hong, CXMT filings; SMIC 2025 annual report; chinabidding.com.cn tenders; 新毅东 (neweastech.com).

## End summary
Found: ASML's own China system-sales shares (41% 2024, 33% 2025) and a rebuilt China IBM series (about EUR 1.27bn in 2024, 1.44bn in 2025, +-0.12bn rounding, wider true error); first management and Dutch government statements on MATCH servicing (AGM 2026, Kamervragen); a zero-MATCH Q3 2026 call; Cymer OnPulse statistics and a single Shanghai office; YMTC spares purchases of RMB 8.4bn in 2025 with no ASML naming.
Not found: 2023 China share, service vs field-option split, Dutch licence counts or end-2024 lapse statement, any customer-filing mention of ASML service fees, tenders.
