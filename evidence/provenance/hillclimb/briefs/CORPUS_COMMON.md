# Corpus pull: common brief (2026-10-26). Every corpus agent reads this first.

Quinn's instruction (2026-10-26): no expert questionnaire. Instead, pull systematically every financial document, earnings call and
investor-relations record of the firms the model touches (configs/corpus_firms.yaml), and the customs data for every relevant code, so
that the model's ranges can be re-derived from documents. This brief covers the PULL only: getting the material onto disk, hashed
and indexed, with an honest coverage record. Re-deriving parameters is a later step (the lead's), through the usual evidence route.

## Where you work (binding: the disk has about 16 GB free)
- Work in the MAIN checkout /Users/q/Projects/MATCH. Do NOT create a git worktree (each is 10 GB; the disk cannot hold one).
  Other agents work in the same checkout at the same time, on different paths: touch only the paths your brief gives you.
- Python: /Users/q/Projects/MATCH/.venv-uv/bin/python with PYTHONPATH=. If you need pdfplumber/httpx and they are missing there,
  /Users/q/Projects/OpticalTransceivers/.venv/bin/python has them (pdfplumber, httpx, polars, yaml); use it for your pull scripts.
- Disk: check `df -g /` before each firm (or each batch of downloads). STOP pulling and report if free space falls below 6 GB. Your
  budget is given in your brief; record bytes used in your reading.
- Payloads go under the gitignored folders (raw/filings/, raw/trade_v2/); extracted text under build/corpus_text/ (gitignored,
  gzip'd .txt.gz, regenerable). Manifests (CSV, one row per file: path, sha256, size, url, final_url, http_status, content_type,
  retrieved_utc, firm_id / reporter, doc_type, period, language, verified id) are committed. The raw layer is append-only: never
  overwrite or edit a stored payload; a re-fetch with different bytes is a new file with its own row.

## Machine load (binding: the Mac froze once; Quinn is also using it now and asked for CPU headroom)
- Run every script under `nice -n 15`. One Python process at a time per agent, no worker pools, no parallel PDF parsing. Keep each
  process under about 1.5 GB of memory (stream large files; never load a whole corpus into memory).
- Before starting each batch, check `uptime`: if the 1-minute load average is above 7, wait (poll with a short loop, not a busy one).
- Never run make reproduce, the model, pytest without `-n 2`, OCR, audio transcription (whisper etc.) or any GPU/ML job.
- No background process may be left running when you finish.
- **After the second freeze (2026-10-26 ~16:00), binding:** before every batch run
  `sysctl -n vm.swapusage` and `memory_pressure | tail -1`; if the free-memory percentage is below
  25%, wait (poll every 60 s) until it recovers. Do not gate on the swap LEVEL: macOS keeps swap high for hours after memory frees (10.8 GB with 78% free, 2026-10-26). Headless browser (`evkit capture --browser`) and text extraction from large files are allowed again (Quinn, 2026-10-26: the freeze
  was not ours), one at a time: close each browser after its page, and extract files over 30 MB in a process of their own.
  The lead runs a watchdog that pauses every corpus process when free memory falls below 20% and resumes at 30%; a pause
  is normal: carry on when it lifts.

## Web rules (binding)
- Polite crawling: identify with the User-Agent in evkit.toml (repo root) (read that one field; nothing else from keys or .env).
  SEC: at most 5 requests/s with that User-Agent. cninfo / SSE / SZSE / HKEX: at most 1 request every 3-4 s per host. EDINET, DART,
  company IR sites: at most 1 request/s per host. Respect robots.txt; a robots disallow or a bot-block is recorded as a coverage
  row with the reason, never worked around.
- Never sign in, never solve a CAPTCHA, never use a paid or unblocking proxy (Bright Data / evkit unblock tier is off-limits to you),
  never send anything to the Wayback Machine (reading its CDX and id_ captures is fine for a dead link).
- Never open, print or copy .env, any *apikey* file or the scratchpad's keys/ folder. API keys (Comtrade, Census, e-Stat) are read at
  runtime by trade_data/scripts/common.py (env_key / comtrade_key): call those, never print a key, never put one in a URL you log,
  a manifest, a cache key or a commit.
- Paywalled transcripts (Seeking Alpha, FactSet, Bloomberg, Refinitiv) are not pulled. Free sources only: the company's own IR site,
  SEC/EDINET/DART/exchange filings (8-K/6-K exhibits often carry prepared remarks), Q4/Notified IR feeds, Logmi (Japan), the Chinese
  exchanges' investor-interaction platforms and IR activity records. Record what exists but could not be fetched (and why) in the
  coverage file, so a gap is visible, not silent.

## Reuse
/Users/q/Projects/OpticalTransceivers has working, tested fetchers: src/optics/sources/{sec,cninfo,edinet,foreign_6k}.py,
src/optics/transcripts/{f_cninfo,f_irm,f_q4,f_ir,f_logmi,f_jp,f_edgar}.py, src/optics/ratelimit.py, src/optics/extract/pdf.py and
its RUNBOOK.md (lessons: cninfo needs the firm's orgId, never guessed; a company with no IR config gets a found=0 coverage row with
a reason; pdfplumber must be present or the extractor silently degrades; dates from the feed, never a caption). Read them and COPY
what is useful into MATCH (pipeline/corpus/...), adapted; do not import from that project at runtime and do not write into it.
Its data/ is read-only to you (do not copy its 8.7 GB of payloads; you may reuse a document already there only by re-fetching it
from its URL, so the hash and retrieval record are MATCH's own).

## Coverage record (the main deliverable besides the files)
A committed CSV per brief (path in your brief), one row per (firm or reporter, document class, period) that SHOULD exist in the
window 2019-01-01 to today, with: found (1/0), n_files, the reason when 0 (not published / not yet published / robots / 403 /
paywalled / not located), and the source tried. Expected classes per firm: annual report (and 20-F/10-K or yuho), interim/half-year,
quarterly (where the market requires them), earnings-call transcript or Q&A per quarter where the firm holds calls, IR activity
records / investor Q&A, prospectus and inquiry replies (where listed in or after 2019). A missing row is a failure; an honest 0 is fine.

## Checks and commits
- Code under pipeline/corpus/ (your sub-module), with a few small tests in tests/test_corpus_<tag>.py that need no network (parse a
  saved fixture). ruff on changed Python. `python -m pipeline.checks --only lint secrets` before each commit.
- Commit only your own files, by name (`git add <paths>`; never `git add -A`, never evidence/parquet, never build logs). If
  .git/index.lock exists, another agent is committing: wait a few seconds and retry. Messages start with your tag and end with:
Co-Authored-By: Claude Opus 5.5 (1M context) <noreply@anthropic.com>
Claude-Session: https://claude.ai/code/session_01CsbqWXHCKbo99FWuDwDVhj
- Before each commit, check the staged diff has no line matching (api[_-]?key|subscription-key|appId)= with a value, and no
  long hex or base64 token you did not write. The lead also checks every commit for the project's key.
- Reading in docs/hillclimb/readings/<TAG>.md: what you pulled, coverage counts by firm and class, bytes used, what failed and why,
  what the lead should do next. Report at the end: commits, coverage summary, disk used, anything left undone with the reason.
