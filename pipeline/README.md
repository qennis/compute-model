# pipeline/

Everything around the model, as Python modules (`python -m pipeline.<pkg>.<module>`). `make check` runs `pipeline.checks`;
`make reproduce` runs `workflow/Snakefile`, which calls these.

| Package | What |
|---|---|
| `checks.py` | `make check`: lint, types, secret scan, raw layer, params regenerate, plan hash, forecasts, tests |
| `plan.py` | the analysis plan's hash check (`analysis_plan/`) |
| `raw/` | the raw layer: fetch, archive, manifests, verify, backup/restore (`raw/README.md`) |
| `evidence/` | evidence tables: ingest claims, schemas, the DuckDB database (`build_db`), the data dictionary |
| `derivations/` | parameters from evidence: `generate --write/--check` writes `params*/`; `apply_rederive` applies a re-derivation block to existing rows; `register_new` adds new rows from a verified harvest (retaliation build) |
| `retal/` | the retaliation dollar step (plan section `retaliation_cost`, deviations D288-D297): reads only `params_retal/` and its hashed `spec/` files; `python -m pipeline.retal.dollar` (cases TCB, TCB-72, TAI, TAI-loc, TAI-own, TAI-n, TAI-n-narrow; methods registered and kint); `build_kint` builds the kint exposure table |
| `runs/` | run registry (`register`), roles, file-by-file comparison (`compare`), per-draw Parquet (`outputs`), replication |
| `validation/` | backtests (SMIC, episodes, YMTC years 2-4, imports), calibration, prior predictive, value of information, forecasts, census, audits, elicitation |
| `reports/` | generated documents: model card, decision brief, gap list, assumption register, reallocation report |
| `evkit/`, `corpus/` | the evidence kit (captures, claims ledger, verifier) and the document corpus (filings, theses, papers, trade) |
| `audit/` | secret scan, path mapping (`archive/PATH_MAPPING.csv`), inventories |
| `perf/` | run-output comparison for speed-ups (`compare_runs`), timing |

Keys come from `.env` (never committed). Nothing here is a run-hash input except `validation/smic_backtest.py` (the SMIC backtest id).
