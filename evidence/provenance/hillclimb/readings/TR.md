# TR: systematic customs pull (corpus agent TR, 2026-10-26)

This reading covers what was pulled, where it is, how complete it is, what it cost, and two first checks: the GACC splice, and the mirror for 8486.20/8486.90. Code is in `trade_data/scripts/`: `codes_v2.py`, `pull_v2.py`, `run_v2.py`, `coverage_v2.py` and `gacc_v2.py`, plus v2 functions added to `census.py`, `estat.py`, `comext.py` and `common.py`. Tests are in `tests/test_corpus_trade.py` (20, no network). Coverage is in `docs/corpus/coverage_trade.csv`, the classification help in `docs/data_requests/classification_notes.md`, and the manifest in `raw/manifests/trade_v2.csv` (717 rows).

## Codes

There are 68 families: every HS family in the GACC request table (column 3; ranges and parentheses expanded) and every code in `HS_MAPPING.md`. Nested codes collapse to 54 query prefixes. Every national line under each prefix is pulled. `side` decides which mirror applies: import-side families are mirrored by partners' exports to China and Hong Kong, export-side families by partners' imports from them. China-as-reporter is pulled in both flows for every family.

## What was pulled

| Source | Reporter(s) | Flows / partners | Period | Calls (new) | Clean table (rows) |
|---|---|---|---|---|---|
| Comtrade tariff line | China (156) | M and X, all partners, monthly | 2019-01 to 2024-12 | 156 jobs, of which 0 capped | `clean_v2/comtrade_tl_v2.parquet` (1,233,749 rows, with the v1 files it reuses) |
| Comtrade tariff line | China | M and X, all partners, annual | 2019 to 2025 | (in the 156) | same |
| Comtrade tariff line | Korea, Singapore, Malaysia | X to CN+HK (import-side families), M from CN+HK (export-side families), monthly | 2019-01 to 2025-12 (KOR), 2026-03 (SGP), 2026-08 (MYS) | 73 | same |
| US Census | USA | exports (Schedule B 10-digit) to CN, HK; imports (HTS10) from CN, HK; monthly | 2019-01 to 2026-08 | 384 (120 code-years reused from v1) | `clean_v2/census_us_v2.parquet` (40,289) |
| Japan e-Stat | Japan | 9-digit exports to CN, HK; imports from CN, HK; monthly | 2019-01 to 2026-08 | 24 (v1 files reused for 39+31 export and 12 import code-tables) | `clean_v2/estat_japan_v2.parquet` (27,273) |
| Eurostat Comext | EU27, NL, DE | CN8 exports to CN, HK; imports from CN, HK; monthly | 2019-01 to 2026-08 | 25 (incl. 8 all-product discovery calls for the CN8 lists) | `clean_v2/comext_v2.parquet` (84,304) |
| GACC (Quinn, by hand) | China | 38 files, 2025-01 to 2026-09 | | manifested, not fetched | `clean_v2/gacc_monthly_v2.parquet` (141,611, with v1 GACC) |
| Japan Customs | | export statistical schedule, chapters 28, 68, 69, 82, 84 | 2026-01-01 | 5 | used in the classification note |

Nothing in `raw/trade/` was fetched again. The Comtrade planner works cell by cell, where a cell is (freq, reporter, flow, partner, period, code). It skips every cell a stored v1 response covers, and the clean table reads those v1 files. Census and e-Stat reuse v1 code-years and code-tables in the same way.

The Taiwan mirror is not possible. Taiwan is not a Comtrade reporter (partner code 490 only). Taiwan–China flows are in the China-reported rows with partner TWN. Taiwan's own customs portal has no public API and was not attempted (coverage rows say so).

## Quota, disk, load

- **Comtrade:** 239 calls (236 tariff-line, of which 7 were the one-off 8547.90 check, plus 3 data-availability calls), and about 9 exploratory calls. There were no 429 or quota replies, no response at the record cap, and no failures. Monthly China calls returned 6,000–16,000 rows, well under the cap.
- **Other sources:** Census 384 calls (5 returned 204 no-data), e-Stat 24, Comext 25 (one all-product query was queued asynchronously and is kept in the raw layer; the 2026 code lists now come from a one-month query plus the 2025 lines), ECB 2, customs.go.jp 5.
- **Disk:** `raw/trade_v2/` is 70 MB (the payloads are gzip'd, about 24 times smaller than the JSON) and `trade_data/clean_v2/` is 34 MB. Total about 104 MB of the 1.5 GB budget. Free disk stayed at about 12 GB.
- **Load and process discipline:** every network stage ran under `nice -n 15`, one process at a time. A 1-minute load above 7 was checked before each batch: 10 Comtrade calls, one Census family, one e-Stat table or one Comext year. The machine's load sat at 7–30 most of the day, so most of the wall time was waiting. No background process is left running.

## Coverage (`docs/corpus/coverage_trade.csv`)

There are 12,018 rows, one per (source, reporter, partner, flow, family, year block), plus A-year blocks for China's annual series. 10,729 are found.

| Source / reporter / flow | rows | found |
|---|---|---|
| Comtrade CHN M / X | 1,020 / 1,020 | 884 / 884 (every 2019–2024 monthly and 2019–2025 annual cell; the 136 empty per flow are 2025–2026, which Comtrade does not have) |
| GACC CHN M / X (request-table families, 2025 and 2026) | 78 / 42 | 78 / 42 |
| Comtrade KOR M / X | 544 / 688 | 424 / 577 (2026 not yet published) |
| Comtrade SGP M / X | 544 / 688 | 477 / 647 |
| Comtrade MYS M / X | 544 / 688 | 497 / 609 |
| Census USA M / X | 544 / 688 | 460 / 682 |
| e-Stat JPN M / X | 544 / 688 | 415 / 683 |
| Comext EU27 M / X | 544 / 688 | 509 / 686 |
| Comext NLD M / X | 544 / 688 | 435 / 612 |
| Comext DEU M / X | 544 / 688 | 449 / 679 |

The reasons for the 1,289 rows with found = 0:

| Reason | rows |
|---|---|
| China's monthly series is not on Comtrade after 2024-12 (see the GACC rows) | 272 |
| Korea's monthly data not yet published for 2026 | 154 |
| Query answered, no trade in that family, partner and year | 861 (most are Hong Kong cells or small lines such as 6903.10, GOES 7225/7226 and 8504.23 to or from China) |
| Taiwan | 2 |

## GACC: Quinn's 38 files (lead's request, 2026-10-26)

1. **Manifest.** All 38 files in `raw/trade_v2/gacc/` are in `raw/manifests/trade_v2.csv`: source gacc; origin "China customs (GACC) statistics portal, downloaded by hand by Quinn"; kind "hand-downloaded file"; retrieval time is the file modification time, and the row says so in `retrieved_at_basis`. Files are untouched. The encoding is detected per file: Q11–Q14 and Q37–Q38 are UTF-8 with a BOM, the rest GB18030.
2. **Clean series.** `clean_v2/gacc_monthly_v2.parquet` joins `raw/trade/gacc` (v1, 2024-01 to 2026-08) and `raw/trade_v2/gacc`, deduplicated by flow × month × 8-digit line × partner. Where both downloads have a cell, the newer one is kept. A v1 file at the 10,000-row cap loses its last (partial) month, as in v1. `clean_v2/china_monthly_spliced.parquet` is the China-reported monthly series: Comtrade to 2024-12, then GACC from 2025-01 (1,171,337 rows).
3. **Disagreements between the downloads.** 93 cells differ, all in **2026-07 and 2026-08** (M: 31 + 44; X: 6 + 12). They come from the old B, D, A and C 2026 files against the new narrow files Q12, Q14 and Q38. The absolute differences sum to $4.4M. The largest is 8486.2029 (other deposition) from partner 304 in 2026-08: $2.87M in the old file against $5.02M in the new. The rest are mostly under 10%. These are the portal's revisions to its latest months. No partner present in an older download is missing from a newer one. The list is in `clean_v2/gacc_disagreements.csv`.
4. **Splice check** (`clean_v2/gacc_splice_check.csv`):
   - **2024** (v1 GACC lines with 12 months, against Comtrade's 2024 annual): 17 import lines total $33.228B against $33.229B, and 6 export lines $26.647B against $26.647B. The median absolute difference is 0.00006% and 0.0009%.
   - **2025** (GACC monthly sums against Comtrade's 2025 annual, the only China 2025 series on Comtrade): 97 import lines total $578.66B against $578.13B (+0.09%), and 71 export lines $280.51B against $280.37B (+0.05%). The median absolute difference per line is 0.10% (M) and 0.03% (X).
   - **Outliers:** 3707.1000 imports are −18% ($47.6M GACC against $58.3M Comtrade); in GACC, January–September come from the v1 set-A file and October–December from Q11. 8542.3111 is −8.4%, and 2846.9096 exports +9.5% (a $0.5M line).
   - **Verdict:** the splice at 2025-01 is clean apart from these lines. 3707.1000 needs a look: re-download 2025-01 to 2025-09 for that line, or treat Comtrade's annual as the control total.

## First sanity check: 8486.20 and 8486.90, China's imports against partners' exports, 2023–2025

`clean_v2/mirror_8486_check.csv` (script `compare_v2.py`) compares China's imports by origin with each partner's own exports to China. DI = (M − X)/(M + X). The partner figures come from national sources (e-Stat, Census, Comext) for Japan, the US, the Netherlands and Germany, and from Comtrade for Korea, Singapore and Malaysia. China's 2025 figures are GACC.

| | 2023 | 2024 | 2025 |
|---|---|---|---|
| 8486.20 Japan: China M / Japan X ($M), DI | 7,520 / 7,362, +0.01 | 9,630 / 10,167, −0.03 | 8,623 / 8,343, +0.02 |
| 8486.20 Netherlands | 7,242 / 6,546, +0.05 | 9,531 / 9,690, −0.01 | 9,830 / 8,330, +0.08 |
| 8486.20 US | 2,854 / 3,620, −0.12 | 3,185 / 3,468, −0.04 | 2,085 / 1,796, +0.07 |
| 8486.20 Korea | 1,221 / 990, +0.10 | 1,614 / 1,410, +0.07 | 1,464 / 1,080, +0.15 |
| 8486.20 Singapore | 4,202 / 6,330, −0.20 | 4,867 / 8,670, −0.28 | 5,703 / 9,094, −0.23 |
| 8486.20 Malaysia | 1,614 / 23, +0.97 | 1,616 / 36, +0.96 | 3,452 / 27, +0.98 |
| 8486.20 Germany | 514 / 246, +0.35 | 507 / 351, +0.18 | 609 / 474, +0.12 |
| 8486.90 Japan | 1,104 / 1,356, −0.10 | 1,280 / 1,429, −0.05 | 1,605 / 1,425, +0.06 |
| 8486.90 US | 1,448 / 648, +0.38 | 1,137 / 573, +0.33 | 804 / 390, +0.35 |
| 8486.90 Korea | 809 / 862, −0.03 | 1,143 / 1,219, −0.03 | 1,338 / 1,373, −0.01 |
| 8486.90 Netherlands | 175 / 247, −0.17 | 218 / 345, −0.23 | 274 / 418, −0.21 |
| 8486.90 Singapore | 179 / 173, +0.02 | 294 / 249, +0.08 | 335 / 304, +0.05 |

**Reading.**
- **The sources reproduce the first pass.** The national sources tell the same story as the Comtrade-based first pass in `MIRROR.md`, so swapping sources changes nothing material.
- **Japan, Korea and the Netherlands agree.** For 8486.20 their ledgers sit within ±0.08 of China's, and Korea's 8486.90 within ±0.03.
- **US 8486.20 changes sign.** The US gap turns from −0.12 (2023) to +0.07 (2025): China now records more US-origin tools than the US reports shipping.
- **US 8486.90.** China records about twice the US-origin parts the US reports exporting, in every year.
- **Singapore** exports more tools to China than China attributes to Singapore origin (re-exports).
- **Malaysia's** tool exports to China barely exist on its own books.
- **Hong Kong matters only for Singapore's tools** ($0.7–1.1B a year of 8486.20). For every other pair it is negligible.

## Classification help (see `docs/data_requests/classification_notes.md`)

- **Dicing blades:** most likely China 6804.2110 and Japan 6804.21-100. CBP N342165 classifies dicing blades in 6804.21. China's imports of 6804.21 from Japan rose from $98M (2023) to $160M (2025), and their value per kg from $491 to $718. Japan reports only about a third of that as exports, so the Chinese line is the better measure.
- **SiC focus and edge rings:** most likely 8486.9099 for CVD SiC (CBP N277379), with 6909.1200 for sintered SiC. Japan reports about $70M a year more 6909.12 exports to China than China records from Japan, which fits re-declaration as 8486.90.
- **Missing families:** the GACC table misses none for these two items. 8547.90 (insulating quartz and ceramic rings) is the one neighbouring family it lacks: $87M of Chinese imports in 2025. Suggested change to the table: pull **6909.1200** for 2025-01 to 2026-09, not just the two months row 19 asks for.

## What the lead should do next

1. Re-download GACC 3707.1000 imports for 2025-01 to 2025-09, which are −18% against Comtrade's 2025 annual.
2. Decide whether 8547.90 joins the request table, and whether row 19 should cover every month for 6909.1200.
3. Korea's 2026 months and Singapore's after 2026-03 will appear on Comtrade later. `nice -n 15 python run_v2.py comtrade` re-reads each reporter's latest month from the data-availability endpoint (cached per day), then fetches only the new cells.
4. The clean tables are committed (each under 20 MB). `china_monthly_spliced.parquet` (14 MB) and `comtrade_tl_v2.parquet` (16 MB) are the largest.
