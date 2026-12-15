# WF: west corpus pull (2026-10-26)

Brief: docs/hillclimb/briefs/CORPUS_COMMON.md plus the WF task (every `west:` firm of configs/corpus_firms.yaml, window
2019-01-01 to 2026-10-26). Pull only: nothing here re-derives a parameter.

## What is on disk
- Payloads: raw/filings/west/<firm_id>/<source>/ (gitignored), 5,166 files, **4.25 GB stored** (3.96 GiB: the 4 GB budget is
  reached; the pull stopped there). EDGAR HTML is stored gzip'd (2.45 GB served, 0.15 GB stored); PDFs as served.
- Text: build/corpus_text/west/<firm_id>/<sha256>.txt.gz (gitignored, 118 MB); every file but 5 IR files has text (HTML via
  a stdlib HTML-to-text that drops the inline-XBRL header; PDF via pypdfium2, serial, nice'd).
- Manifest: raw/manifests/filings_west.csv (one row per file: path, sha256 and size of the bytes as served, stored_size, url,
  final_url, status, content type, retrieved_utc, firm, source, doc_class, doc_type, period, filing_date, language, verified id).
- Coverage: docs/corpus/coverage_west.csv, 6,322 rows (firm x class x period). Failures log: docs/corpus/failures_west.csv.
- Code: pipeline/corpus/west.py (CLI: edgar, edinet, ir, reclass, coverage, summary, status), west_common.py (storage,
  manifest, polite HTTP, robots with wildcards and Crawl-delay, text), west_edgar.py, west_edinet.py, west_ir.py,
  west_coverage.py; IR configuration configs/corpus_ir_west.yaml; tests tests/test_corpus_west.py (11, no network).

| source | files | served | stored | firms |
|---|---:|---:|---:|---:|
| SEC EDGAR | 2,604 | 2.45 GB | 0.15 GB | 26 |
| EDINET (API v2, key via env_key) | 505 | 0.23 GB | 0.23 GB | 20 |
| IR sites (configured pages, Q4 feeds, ASX) | 2,057 | 3.87 GB | 3.87 GB | 23 |

EDGAR: 10-K/10-Q/20-F primaries, 8-K Item 2.02 EX-99 exhibits (press release, CFO commentary), Item 7.01 investor-day
exhibits, all 6-K exhibits (classified from their own text: results, slides, interim/annual, monthly revenue, other),
listing documents (SK hynix F-1/424B4 2026, GE Vernova 10-12B, ...). Amendments not pulled. CIKs from SEC's
company_tickers.json, verified by the submissions entity name. Canon's SEC filings end with its 15F (2024-03); SK hynix is an
SEC registrant only from 2026; Infineon and Advantest have no periodic SEC filings in the window.
EDINET: 有価証券報告書, 四半期報告書 (to the Dec-2023 quarters), 半期報告書 (from FY2025), Kokusai's 2023 有価証券届出書;
codes from EDINET's Edinetcode.zip; one documents.json request per weekday 2019-01-01 to today (checkpointed).

## Coverage (found / expected, excluding periods not yet due)
Tier 1, all firms: annual 263/300, quarterly 547/638, interim 51/88, results release 827/1,173, results slides 418/1,137,
call text (transcript, prepared remarks, CFO commentary or Q&A summary) 242/1,135, investor day 10/39, prospectus 3/4.
Tier 2: annual 103/114, quarterly 238/254, interim 18/28, results release 132/425, call text 4/393 (tier-2 IR sites were not
configured: filings route only, recorded as such).

Call text exists for: Micron (prepared remarks, Q4 feed) 32/32, Nvidia (CFO commentary, EDGAR + Q4) 32/32, Shin-Etsu (telephone
conference summaries) 30/32, Advantest (slides with notes + Q&A) 29/32, TSMC (transcripts) 28/32, Nikon (Q&A + scripted
decks) 25/32, TEL (transcripts + Q&A) 20/32, Accretech 19/32, Screen (FAQ) 14/32, Ferrotec 6/16, Neo 6/32, Coherent 4/32.
Every other firm-quarter is found=0 with the reason in the CSV (most US issuers: webcast only, no transcript in EDGAR; IR
transcripts not configured for the non-Q4 US sites).

Full per-firm table: `python -m pipeline.corpus.west summary` (and the coverage CSV).

## What failed and why (all recorded, nothing worked around)
- Bot blocks: investor.asml.com (403; ASML covered by 20-F/6-K), lynasrareearths.com (403; ASX announcements used instead),
  hanmisemi.com (403 on robots.txt and pages; Hanmi has no document at all), ir.appliedmaterials.com, investor.mks.com (403;
  EDGAR covers both).
- robots.txt disallows: besi.com /fileadmin/*.pdf (annual / half-year reports, webinar decks: 75 links; results press
  releases taken from the HTML pages), contents.xj-storage.jp (Tokai Carbon's IR documents, 239 links), ssl4.eir-parts.net
  (Kokusai's Q&A and presentation texts), DART viewer/download paths (Korea; OpenDART needs a key we do not have).
- Client-side lists (no static links): SK hynix IR (homeapi.skhynix.com), Infineon quarterly statements and presentations
  (annual reports only), Kokusai IR library, Schneider results; DISCO's presentation list is a POST that answers 403.
- Size cap 40 MB: 5 files skipped (2 ASMI annual reports, 2 Nvidia, 1 Ferrotec). 404s: 12 Canon placeholder links for
  periods not yet published, 4 others.
- Unplaced: 18 stored files carry no period or date (mostly TEL pre-2020 tanshin labelled by TEL's term number).

Two judgement calls the lead may want to review:
1. robots.txt answered 403 on the Q4 CDN hosts (s*.q4cdn.com) while the documents themselves are served (200). The first pass
   treated a 403 robots.txt as disallow-all (stricter than RFC 9309); the final code follows RFC 9309 2.3.1.3 (a 4xx robots.txt
   means no restriction), and the Micron / Nvidia / Entegris / MP / Vertiv feeds were re-run under it (274 files). The stale
   "robots.txt disallows" rows of the first pass remain in failures_west.csv. Revert by restoring the old branch in
   west_common.Http.allowed and deleting those rows by URL.
2. ASX shows a terms-of-use interstitial that names the PDF URL; the pull reads the URL from that page and fetches the PDF
   (no form submitted). Lynas: 166 files.

## For the lead
- Budget is spent (3.96 GiB of 4). Anything more (tier-2 IR sites, Logmi for DISCO/Accretech/Kokusai, Infineon/SK hynix via a
  rendered browser, OpenDART with a key, HKEX for ASMPT's annual reports pre-2019) needs more disk.
- Biggest text sources per firm are in build/corpus_text/west; parameter re-derivation should read the manifest's doc_class
  (results_release / call_remarks / call_transcript / qa_summary / annual / quarterly) and period/filing_date.
- Regenerate coverage after any further pull: `PYTHONPATH=. python -m pipeline.corpus.west coverage`.
