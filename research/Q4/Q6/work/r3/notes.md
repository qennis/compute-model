# Q6-R3 notes (smuggling). Started 2026-10-15. Own Chrome tab 174387329.

## Repo checks (before pulling anything)
- trade_data/clean has NO China-import server lines: gacc.csv has only fab-tool/material codes (no 8471); comtrade_tl.csv has 8471/8473 only for reporter USA (imports, flow M, 2023-01..2026-07); census_us_imports has 847150/847180/847330 US IMPORTS. No exports from Malaysia/Singapore/Thailand/Taiwan in server lines. No Q6R3_*.py needed from the repo files. The mirror analysis was instead done from UN Comtrade public preview API in-page (no download to disk), results logged below and in Q6R3-0xx.
- grep of research/Q4/work/r1/candidates.jsonl for 'smuggl': 0 hits at start (15 rows, none smuggling).

## Searches / opens
- DOJ press releases opened in Chrome (justice.gov/opa/pr): Gatekeeper/Hao Global 8 Dec 2025 (Q6R3-001), Janford 20 Nov 2025 (002), Zheng/Kelly/English 25 Mar 2026 (003), ALX 5 Aug 2025 (004), Liaw/Supermicro 19 Mar 2026 (005), Lui 1 Oct 2026 (006). HIT.
- Reuters (via Yahoo) 30 Apr 2026 B300 price (007, 009); AP via PBS 24 Aug 2026 Taiwan (008). HIT. ABC News AP link 404.
- Epoch blog chip-smuggling (010-014), Epoch data insight Malaysia (015). HIT.
- UN Comtrade public preview API, China imports HS847150 by partner, annual 2022-2025: HIT (see below). Monthly not tried (repo notes say China monthly ends 2024-12).

## Later searches (added at close, 2026-10-15)
- DOJ keyword searches (graphics processing units export China; AI chips smuggling; H200/H100/B200): no releases beyond the six opened.
- Overlap with Q6-R1/R2: Q6R1-025 (BIS 31 May 2026 guidance) cited not re-pulled; Q6R1-019 duplicates my 018 (Nvidia whitelist); Q6R2-028 (IDC 34%, 678k accelerators H1 2026) vs Huang 'zero share' conflict kept side by side.
- WebSearch Taiwan 2026 server exports (only repeats the 24 Aug 2026 Taiwan indictment, already Q6R3-008/030); WebSearch Epoch 2026 update (no new Epoch estimate beyond the Apr 2026 post; Epoch changelog and substack 'diversion and resale' pieces surfaced, not opened).
- UAE/Gulf diversion search returned Al-Monitor, theprint, OECD.ai links; NOT opened (only allegation-level, no volume).

## Conflicts
1. Epoch 2025 smuggled 480k H100e (189k-1,289k) vs ChinaTalk 312k (176k-565k): carried both; param central matches Epoch's Q4 run-rate.
2. Huang 'China share dropped to zero' (30 Apr 2026) vs IDC 34% foreign accelerators H1 2026: definitional (legal Nvidia sales vs all foreign accelerators incl. AMD, smuggled and rented?). Not reconciled.
3. B9b dated the Lui case through Aug 2026; DOJ release says 2023-2024 conduct (Q6R3-006).
4. Taiwan B300 flow looked like 2026; prosecutors' timeline puts it in 2025H2 (Q6R3-030).
5. Taiwan-origin 847150 imports into China $10.7bn in 2025 (Q6R3-016/017) include legal H20 and non-AI servers; not attributable to smuggling.

## Not found
- Any 2026 smuggling volume estimate (Epoch's series ends 2025Q4).
- Location-verification uptake (opt-in software announced Dec 2025; no uptake numbers).
- Where the post-Malaysia flow went; monthly 2025-26 GACC data by origin (Comtrade China monthly stops 2024-12).
- BIS TDO/orders on GPU diversion (none found); FT/Bloomberg originals, Keelung prosecutors' statement, Hongjing filings, SMM H200 quote, IDC original: unopened leads.

## Close
32 candidates (Q6R3-001..032). Draft proposal: level 0.10/0.30/0.80 x domestic output per quarter at 2027Q1; near-term growth -0.10/-0.03/+0.04 per quarter; long-run -0.12/-0.02/+0.08; reach 0.15/0.30/0.55. Concessions: 8 entries appended. Chrome tab closed.
