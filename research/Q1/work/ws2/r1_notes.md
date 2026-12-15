# R1 notes (Workstream 2, filings): ASML annual reports / 20-F extraction

Researcher R1. Candidates in `r1_candidates.jsonl` (cand_id prefix W2R1-). Running log below; end summary at the bottom.

## Method and access
- curl/EDGAR direct from the sandbox: blocked (proxy 403 for sec.gov, data.sec.gov, asml.com, ourbrand.asml.com, patents.google.com). WebFetch worked but only returned a truncated, model-summarised window (FY2025 20-F: first ~162k of ~1.35M characters), so I did not use it for any quote.
- Used the Chrome browser (own tab) on sec.gov and read full 20-F main documents (iXBRL/HTML) from the DOM text: FY2025 (filed 2026-02-25), FY2024 (2025-03-05), FY2023 (2024-02-14), FY2022 (2023-02-15), FY2021 (2022-02-09), FY2020 (2021-02-10), FY2019 (2020-02-12, "Integrated Report 2019"), FY2018 (2019-02-06), FY2017 (2018-02-07). Quotes are copied from the DOM text (whitespace collapsed), so table cells run together (e.g. "Customer Support5,0515,6745,953").
- Page numbers = printed Annual Report page, taken from the running header/footer strings in the DOM text; +/-1 page possible. Where I could not get a page header (FY2022/2023 partly) I give section plus DOM offset.
- All 20-F documents are EDGAR URLs under https://www.sec.gov/Archives/edgar/data/937966/ (accession folder in each cand URL).

## Key finding so far (details in candidates)
- ASML 20-F series: China total net sales (by customer-facility location) 2017-2025: 919.5, 1,842.8, 1,377.7, 2,324.4, 2,740.8, 2,916.0, 7,251.8, 10,195.1, 9,519.7 EUR m = 10.3, 16.8, 11.7, 16.6, 14.7, 13.8, 26.3, 36.1, 29.1 % of total net sales. (The "33% in 2025" quoted by ASML is China's share of NET SYSTEM sales, not total.)
- Net service and field option sales (ASML's "installed base management") 2017-2025: 2,538.3; 2,684.9; 2,823.8; 3,661.9; 4,958.2; 5,743.1; 5,619.9; 6,494.2; 8,193.0 EUR m = 28.3, 24.5, 23.9, 26.2, 26.6, 27.1, 20.4, 23.0, 25.1 % of total. No service vs field-option split and no China split is disclosed anywhere in the 20-F.
- Customer Support FTEs (year-end, payroll + temp): 4,210 (2016); 5,051; 5,674; 5,953; 6,429; 7,485; 8,901; 9,851 (2023); then category recast to "Customer Support and Sales": 10,790 (2023); 10,344 (2024); 10,235 (2025). No regional split. Total FTEs 2025 44,209; total headcount 44,175, with only NL (23,707), Taiwan (4,548) and US (8,242) listed as >10% jurisdictions, so China < ~4,400 (bound only).
- Service-contract structure (Note 2): full-service, limited-manpower, other labour, parts-availability or parts-usage agreements; specified period, typically fixed price; variable consideration "based on the performance of the system" for non-fixed-price contracts. No duration in years, no uptime % and no number of tools under contract.
- Remote: BRES (Basic Remote Equipment Support) lets engineers "check error logs, diagnostic reports, and even 'see' a machine screen remotely in certain locations" (AR 2020). Software: "Time-based licenses ... sold for a period of time" with bundled support (Note 2) - not tied by the text to scanner control software.
- "approximately 95% of the systems we have sold in the last 30 years are still in use" (FY2025 p.19; FY2024 p.25 says "remarkably, 95%").

## Search/fetch log
| what | result |
|---|---|
| curl sec.gov / asml.com / ourbrand.asml.com | blocked (proxy 403) |
| WebFetch ASML 2025 AR financial-performance section PDF | hit (partial, summary only): service 8,193.0 / 25.1%; 6,494.2 / 23.0%; no region table |
| WebFetch FY2025 20-F htm (offset 0 and 100000) | partial: first ~46 AR pages only (summary); used only as a lead, then replaced by DOM reading |
| WebSearch "ASML 2025 annual report PDF installed base..." | gave 20-F URL (hit) |
| WebFetch asml.com annual-report page | hit: lists 2025 PDFs; older years only archive pages |
| Chrome: sec.gov EDGAR browse-edgar filing list | hit; 20-F list 2016-2026 |
| Chrome: FY2017-FY2025 20-F main docs (fetch in tab, DOM text) | hit, all nine loaded |

## Later findings (rows W2R1-061 to W2R1-068)
- FY2025 20-F circular-economy text (~p.192-193, 202-203): ASML "estimate[s] that of the machines no longer serviced by ASML, 33% are still active in the field" (assumption inside the 95%-active indicator; basis undisclosed). The 95% figure is therefore partly assumption-driven; ASML says it "will not report on this performance indicator going forward".
- 27 refurbished systems sold in 2025; >600 refurbished and resold to date.
- Service roadmap: "guaranteed until at least 2035" for PAS (was "at least 2030" in FY2021); for other platforms guarantees are "subject to export control limitations". More than 2,000 service parts managed for PAS/XT/NXT; supply via redesign, harvesting from decommissioned systems, equivalent parts, last-time buy.
- Per-family counts (2025): PAS 5500 ~1,800; XT 2,000; NXT:1950-1980 1,000; AT ~200. Comparators: PAS 5500 ~2,000 (FY2020), ~1,800 (FY2021). No NXT:2000i-2100i count.

## Leads not opened / uncertainties
- 2026 Q2/Q3 results PDFs: read only via WebFetch summaries; rows built from them are flagged "WebFetch summary; exact wording unverified". Q3 2026 HTML press-release slug 404.
- asml.com China page: the "year established" counter is ambiguous (not used as a count). B18 figures (1,600 staff / 800+ CSEs 2023; 1,900 Mar 2025; >2,000 2026; 16-17 offices) are NOT confirmed by any 20-F I opened.
- PDFs in Chrome could not be text-extracted (pdf.js blocked by CSP), so no verbatim PDF text from asml.com annual-report PDFs; all 20-F quotes come from the sec.gov HTML.
- WebSearch budget exhausted; no ASML investor-day installed-base slide, no refurbished-systems web page, no second Cymer 10-K year opened.

## Gaps (what ASML filings do not give)
1. Total installed base (units) and by technology family incl. immersion; by region (China).
2. Number or share of systems under service contract; contract length; uptime guarantees (only "based on the performance of the system" variable consideration).
3. China-specific service revenue, China customer-support headcount (only <10% jurisdiction bound), number of China support offices (properties list: no China service-office count).
4. Service vs field-option split of IBM revenue.
5. Any measured decay of unserviced tools (only the 33% assumption).

## End summary
Nine 20-Fs (FY2017-FY2025) read in full from sec.gov plus Cymer FY2012 10-K. 68 candidate rows. Complete series for China sales/share, IBM revenue/share and customer-support FTEs; service-contract, remote-support, licence, MPS and risk-factor wording; FY2025 33% unserviced-survival assumption and 2035 roadmap "subject to export control limitations". Gaps as above.
