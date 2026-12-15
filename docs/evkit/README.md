# evkit in MATCH

The evidence kit (capture with archival provenance, mechanical gate, blind verification, range rule by code) was built as a
prototype in `~/Projects/MATCH_ingest` and brought in on 2026-10-22 (that kit's `docs/CLAUDE_CODE_PROMPT.md`, section 1). The
kit's own documents are copied here as they stood: `DESIGN.md` (architecture, trials, reviews), `TOOL_EVAL.md`,
`RESEARCHER.md` and `VERIFIER.md` (the two agents' protocols) and `templates/DEFINITION_CARD.md`. Where they say `evkit/...`
the code is now `pipeline/evkit/...`; its tests are `tests/evkit/` and run in `make check`.

The live smoke test ran on 2026-10-22 (`SMOKE.md`).

## Set-up
- `make setup` installs it (trafilatura, pymupdf, rapidfuzz, pydantic, playwright are in the pipeline group of `uv.lock`); the
  `evkit` command is a `[project.scripts]` entry (`uv run evkit --help`).
- The Playwright tier needs a browser: `uv run playwright install chromium` (a download from Playwright's servers; not yet done).
  Its test runs only with `EVKIT_BROWSER=1`.
- warcprox (GPL) is a separate uv tool, never imported: `make warcprox-install` once, then `make warcprox` starts it on
  127.0.0.1:8765 with its WARCs in `raw/crawl/<UTC date>/` (gitignored; import them with `evkit import-warc`) and its CA
  certificate and key in `~/.evkit/`, which is never committed. The browser tier goes through it (`warcprox` in `evkit.toml`).

## Configuration: `evkit.toml`
No keys (they come only from `.env`). Paths are relative to the repository root.
- `user_agent = "MATCH-research/0.1 (contact: penkey850@gmail.com)"`, as the prompt sets it (a placeholder makes evkit refuse every
  capture and connector search).
- `[unblock]`: the commercial unblocker, the last tier (Quinn's written permission, 2026-10-22; Bright Data, a cap of 3,000
  requests a month inside the free 5,000; the key only in `.env`). `[accept_encoding]`: hosts that refuse identity encoding (eCFR).
- `store = "evidence/evkit/store"`: the content-addressed capture store. Payloads stay local; its hash-chained `index.jsonl`
  is tracked: **commit it with every campaign.**
- `plan_registry = "evidence/evkit/plans.jsonl"` (exported as `EVKIT_PLAN_REGISTRY`): every campaign's plan is registered here
  before its first query, keyed by the campaign's path relative to the registry. Tracked: **commit it with every campaign.**
- `evidence_tables = "evidence/tables"`: `evkit propose` loads each parameter's existing evidence from here (below).
- `data_corpus = ["trade_data/out", "research"]`: the project's own data as a corpus (below).

## What changed in the project
- **Later captures in the raw layer (FIX-039).** `python -m pipeline.evidence.ingest claims.csv ... --capture-id C-...` (or a
  `capture_id` column, or the `evkit capture C-...` note in evkit's `claims.csv`) checks each such claim against that capture's
  bytes before writing anything: intact in the store, of the claim's URL, not an error page, the quote found by evkit's locator
  (a fuzzy match never changes a number). The capture is then copied to `raw/sources/<S-id>/captures/<C-id>/` (the source's first
  capture is never touched) and listed in `raw/manifests/captures.csv` with the SHA-256 of its payload and WARC; the evidence
  row's `legacy_fields` and notes carry the capture id; nothing is fetched. `pipeline.raw.verify` checks that manifest,
  `pipeline.raw.manifest` merges it, the backup bundles it, and `pipeline.evidence.quote_check` reads such a row against its
  capture.
- **Existing evidence in the range rule.** `evkit propose` passes the evidence rows a parameter's derivation names
  (`derivations.csv`, `evidence_ids`) to the range rule as `existing=`, each with its grade and document key, so a new claim
  cannot quietly overrule what justified the current range. A row is used only when its numbers lie inside the current range
  (another scale, or a row the derivation set aside, cannot be compared by code); the others are listed in the proposal's
  `existing_evidence_loaded` column for a person. With `--new-claims-only` the proposal says the rule saw the campaign's new
  claims only.
- **The project's data is searchable.** `evkit search <campaign> data "<regex>" --params <ids>` searches the csv, tsv, json
  and txt files under `data_corpus`, logged like any search; each hit carries the file's header line. `evkit show` reads a
  logged hit's matching lines under its header; `evkit preflight` counts data files per keyword. Cite a file through
  `evkit capture match:<path> --manual <path>`.
- Corpus search runs in Python (the prototype called ripgrep, which this machine does not have).

## Status
Sections 1-5 of the prompt are done or partly done: `docs/evkit/STATUS.md` lists every numbered item. The live smoke test is in
`SMOKE.md`, the repairs and cards in `readings/`, and the first three campaigns in `CAMPAIGNS.md`.
