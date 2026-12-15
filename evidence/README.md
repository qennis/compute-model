# evidence/

The evidence base: every number the model uses goes back to a row here.

| Path | What |
|---|---|
| `tables/` | **the source of truth (CSV):** `sources`, `evidence` (claims with quotes and grades), `derivations` (evidence -> parameter), `parameter_rows`, `parameter_grades`, `parameter_history`, `runs`, `run_roles`, `proposals`, `open_questions`, ... Edited only through the pipeline (`CONVENTIONS.md`) |
| `parquet/` | exports of the tables and results (rebuilt by `pipeline.evidence.build_db`) |
| `match.duckdb`, `dictionary.yaml` | the evidence database (built by `make db`; gitignored) and its data dictionary |
| `evkit/` | the evidence kit's store (capture payloads gitignored; the hash-chained `store/index.jsonl` tracked), campaigns, corrections |
| `provenance/` | records cited by parameters, the model, tests or evidence rows, moved out of `docs/` on 2026-11-16 (its README) |
| `proposals/`, `hillclimb/`, `phase8/`, `phase8b/`, `evkit3/` | claims files ingested into `tables/` by research block |

Build: `make db` (or `make reproduce`). Ingest: `python -m pipeline.evidence.ingest <claims.csv> --collection <name>`.
