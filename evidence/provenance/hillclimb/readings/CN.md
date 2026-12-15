# CN reading: China corpus pull (agent CN, 2026-10-26, resumed after the freeze)

Scope: every firm under `china:` in configs/corpus_firms.yaml (22 tier 1, 16 tier 2), window 2019-01-01 to 2026-10-26.
Code: pipeline/corpus/cn.py (fetchers), cn_net.py (polite HTTP, append-only store, manifest), cn_coverage.py, cn_text.py;
tests/test_corpus_cn.py (12 offline tests). Manifest raw/manifests/filings_cn.csv (2,656 rows, every field quoted),
failures docs/corpus/failures_cn.csv, coverage docs/corpus/coverage_cn.csv (1,892 rows, 994 found).

## After the restart
- The manifest parsed (17 columns on every row); every row's file existed with its recorded sha256; no payload lacked a row
  and no partial (.part) file was left. Nothing had to be dropped. The manifest and failure log were rewritten with every
  field quoted and line breaks inside titles (HKEX headlines) replaced by a space; the writer now does both.
- The lost run's timeout change (240 s hard deadline, a stalled transfer recorded and retried later) is kept; a `retry`
  subcommand re-fetches timed-out downloads (both such SSE files are now stored). httpx connect timeout set to 20 s after a
  connect sat in SYN_SENT for 14 min (the SIGALRM deadline did not fire while the watchdog had the process stopped).
- The puller's gate follows the brief as amended: 1-min load <= 7 and free memory >= 25% (swap logged, not gated).

## What was added in this session
1. **SSE 上证路演中心 (roadshow.sseinfo.com)**: SSE firms file no IR activity records to cninfo (SSE does not require
   them; the cninfo relation feed and title searches return nothing for AMEC etc.). Their results briefings are held on the
   SSE roadshow centre, whose public JSON API (`/base-service/api/pub/v1/...`, form-encoded POSTs, found in the site's own
   JS bundle; robots.txt allows all) gives each briefing's answers with the question each answers. Stored per briefing as
   JSON pages (doc_type results_briefing, source roadshow.sseinfo.com): 257 briefings for 20 SSE firms, 5,407 Q&A pairs,
   1.5 M characters of text. Example (AMEC FY2025 briefing): top-5 customer share 75.00%, related-party 15.95%.
2. Tier 1 finished (Kingsemi review site, Skyverse, SMEE, Fortune Precision, Yingjie, JL Mag, Northern Rare Earth) and the
   roadshow step run for every SSE tier 1 firm including CXMT (listed as 688825).
3. Tier 2 (16 firms): IR records, investor Q&A, roadshow briefings, prospectuses / inquiry replies first; then periodic
   reports in passes by class within the disk budget: annual reports all years, half-year reports 2024 on, Q1/Q3 not
   pulled (Nexchip pulled whole). Every gap left by the budget is a coverage row "not pulled: CN disk budget".
4. Huawei annual reports FY2018-FY2025, English and Chinese (the index page captions precede their links; the year
   pages and the www-file.huawei.com file-name pattern fill the rest).
5. Text (build/corpus_text/cn/, gzip, regenerable) for the number-rich small classes: IR records, briefing records and
   notices, investor Q&A (1,420 files; legacy .doc IR records converted with macOS textutil). Periodic reports and
   prospectuses are NOT extracted yet: `nice -n 15 <py> -m pipeline.corpus.cn extract` does it (serial, hours).

## Coverage by firm and class (found periods / expected periods; IR, briefing per year 2019-2026)
| firm | annual | H1 | Q1/Q3 | IR records | briefings | other |
|---|---|---|---|---|---|---|
| smic | 6/8 | 7/8 | 6+6/16 | 0 (SSE) | 2/8 (3 roadshow) | HK annual 8/8, interim 8/8, results 47; prospectus, inquiry |
| huahong | 3/8 | 4/8 | 3+3/16 | 0 (SSE) | 2/8 (4 roadshow) | HK annual 8/8, interim 8/8, results 47; prospectus, inquiry |
| cxmt (688825) | 0/8 | 1/8 | 0 | 0 | 1/8 | prospectus, inquiry replies (listed 2026) |
| ymtc | unlisted | | | | | prospectus 1 (review site); bond: not located |
| xmc | unlisted | | | | | prospectus 2, inquiry reply |
| cansemi (301660) | 0 (IPO Oct 2026) | | | | | prospectus 7, inquiry replies |
| cambricon | 6/8 | 7/8 | 6+7 | 0 (SSE) | 7/8 (17) | prospectus, inquiry |
| hygon | 4/8 | 4/8 | 4+5 | 0 (SSE) | 5/8 (17) | prospectus, inquiry |
| huawei | 8/8 (en+zh) | | | | | bond prospectus: not pulled (chinamoney) |
| tongfu | 8/8 | 8/8 | 8+7 | 8/8 (35 files) | via IR records | 互动易 Q&A |
| naura | 8/8 | 8/8 | 8+7 | 7/8 (8 yearly files) | via IR records | 互动易 Q&A |
| amec | 7/8 | 8/8 | 7+7 | 0 (SSE) | 8/8 (21) | prospectus, inquiry |
| piotech | 4/8 | 5/8 | 4+4 | 0 (SSE) | 5/8 (16) | prospectus, inquiry |
| acm_sh | 5/8 | 5/8 | 5+4 | 0 (SSE) | 6/8 (19) | prospectus, inquiry |
| hwatsing | 4/8 | 5/8 | 4+4 | 0 (SSE) | 5/8 (11) | prospectus, inquiry |
| kingsemi | 7/8 | 7/8 | 7+6 | 0 (SSE) | 8/8 (19) | prospectus, inquiry |
| skyverse | 3/8 | 4/8 | 3+3 | 0 (SSE) | 4/8 (12) | prospectus, inquiry |
| smee | unlisted | | | | | no filing found |
| fortune_precision | 4/8 | 4/8 | 4+4 | 0 (SSE) | 5/8 (13) | prospectus, inquiry |
| yingjie | 7/8 | 7/8 | 7+6 | 7/8 (86) | 3/8 | 互动易 Q&A |
| jlmag | 8/8 | 8/8 | 8+7 | 8/8 (84) | via IR records | HK annual 5/8, interim 5/8, results 19 |
| northern_re | 8/8 | 8/8 | 8+8 | 0 (SSE) | 6/8 (21) | |
| tier 2 (14 listed) | all years | 2024 on | not pulled (budget) | SZSE firms 2-96 files | SSE firms via roadshow | Biren HK (listed 2026), SiEn none |

Zeros before listing are coverage rows "before A-share listing (earliest periodic report: ...)"; the reasons column
explains every 0. IR records are an SZSE-only class (the relation feed); for SSE firms the roadshow Q&A is the substitute.

## Bytes
4.18 GB (3.90 GiB) in raw/filings/cn, 2,652 files: annual 1.11 GB, prospectuses 0.95, inquiry replies 0.94, half-year
0.44, HK reports/results 0.45, IR records 0.09, briefings 0.02. The 4 GB budget is used up; free disk 12 GB at the end.

## Failures and gaps (with reasons)
- 互动易 / e互动 investor Q&A: the public APIs return recent months only (e互动 about one month); the history needs a login.
- SMIC / Hua Hong quarterly earnings calls: only 3-4 briefings on the roadshow centre; their calls are webcasts on their own
  IR sites without published transcripts (HK results announcements stored instead).
- Huawei bond prospectuses (MTN/SCP on chinamoney.com.cn), YMTC and SMEE bonds: not pulled / not located (MANUAL rows).
- Tier 2 Q1/Q3 reports, tier 2 half-year reports before 2024: not pulled for disk budget (all on cninfo, retrievable).
- failures_cn.csv (13 rows) holds only superseded attempts: the ACM SH inquiry reply and Anji file that timed out are now
  stored (the ACM one under SSE's /stock path), and the Huawei year-page / file-pattern misses were filled from the index.

## For the lead
- The numbers are in: roadshow Q&A (SSE firms), IR activity records (SZSE firms), then annual/half-year reports.
  Text for the first two is ready under build/corpus_text/cn/<firm>/<sha256>.txt.gz (index: _extract_log.csv).
- If more disk is granted: `pull --tier 2 --periodic-types half_year_report --periodic-since 2019`, then q1/q3; and run
  `extract` for the periodic reports (serial; files over 30 MB in their own process).
