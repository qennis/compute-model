# Baseline: where `make reproduce` spends its time (before the performance work)

The reference is phase 8's canonical run `runs/p6-66109b1a0114` (model code at commit 0ec0e6a, unchanged to 700971c). Its own
`make reproduce` (build/logs/phase8_reproduce.log, 21 October 18:49 to 22 October 00:42, 5 h 53 min) shared the machine from about
22:45 with other work (load average up to ~90), so its later sections are inflated; phase 7's canonical run (`p6-2c20f5afd7eb`,
16 October, `.snakemake/log/2026-10-16T181306.577731.snakemake.log`) ran the same pipeline and the same sections alone on the machine
and is the clean measurement. Machine: Apple M2 Pro, 10 cores, 16 GB, macOS; Python 3.12 (.venv-uv). Times from
`python -m pipeline.perf.timing` (Snakemake log; model sections from the run folder's file times) and, for the rules a warm
`make reproduce` skipped, from running each rule's command alone, cold (22 October, machine idle).

## 1. By Snakemake step

| Step | Phase 8 reference (s) | Phase 7, clean (s) | Cold, alone (s) | Critical path |
|---|---|---|---|---|
| secret_scan (`--history`) | (up to date) | (up to date) | 29 | |
| verify_raw | (up to date) | (up to date) | 2 | |
| derive_params | (up to date) | 1 | 1 | yes |
| plan_check | 0 | 0 | 0 | |
| forecasts_check | (up to date) | 12 | 12 | |
| parameters_table | 99 | 76 | 79 | |
| quote_check (8 workers) | (up to date) | 7 | 133 | |
| smic_backtest | 19 | 9 | 10 | |
| episodes | (up to date) | 20 | | |
| prior_predictive | 11 | 6 | 6 | |
| reconcile | 3 | 2 | | |
| **canonical_run** (the model) | **20,413** | **16,164** | | **yes** |
| reproduction (file-by-file against runs/20261015-162419) | 91 | 86 | | |
| run_outputs (Parquet exports) | 141 | 143 | 6 (without the robustness table) | yes |
| calibrate | 3 | 3 | | |
| variance_share | 133 | 140 | 8 | yes |
| voi | 287 | 226 | 296 | yes |
| elicitation_targets, build_db, documents, report | 23 | 11 | | yes |
| **total** | **21,193 (5 h 53 min)** | **16,798 (4 h 40 min)** | | |

The model run is 96% of the total. After it the critical path runs run_outputs -> variance_share -> voi -> build_db -> report
(about 9 minutes in phase 7's run). Before it, the rules that run beside each other (secret scan, quote check, parameters table,
backtests, episodes) take about 2-3 minutes on the cores the model is not yet using. The cold quote check is 133 s against 7 s in the
logged runs: its results are cached in build/ between runs (a cold start redoes them).

## 2. The model run by section (`python -m model.run --steps audit,p6,p6robust,p6sens`)

| Section | Phase 8 reference (min) | Phase 7, clean (min) | Prompt's estimate |
|---|---|---|---|
| range audit (`audit`) | 1.2 | 0.8 | |
| the six slices (`p6`, phase 5's tables per slice) | 28.2 | 21.0 (3.2-3.75 each) | 21 |
| the chain (`p6`, 7 steps) | 4.5 | 4.9 | 5 |
| robustness: 294 variants x 1,000 draws (`p6robust`) | 209 | 175 | 180 with the CSV |
| robustness: writing p6_robustness_draws.csv (6.7 GB) | 4.5 | 3.1 | (in the above) |
| Morris: 150 trajectories x 971 = 145,650 points (`p6sens`) | 67 | 50 | 50 |
| Sobol: 1,024 x (k + 2) points (`p6sens`) | 26 | 15 | 15 |
| **model total** | **340** | **269** | |

The prompt's figures are confirmed by the clean run (robustness 3 h with its CSV, Morris 50 min, slices 21 min, Sobol 15 min, chain
5 min).

## 3. Where the model's time goes, by function

Every section calls `phase2.series` on one draw at a time (`pmap` over draws; robustness: per draw, every variant); `series` runs the
China block once per allied text and the baseline, and the West block once per retaliation text and the baseline. cProfile of one
robustness draw (30 variants, 13 pairs each, the machine idle, per-draw code): **399 ms per variant per draw**, 930,000 Python
function calls per variant per draw; 294 x 1,000 x 0.399 s / 10 cores = 195 min, which is the robustness section.

| Function (model/) | Share of the time | What it is |
|---|---|---|
| china.simulate (all) | 86% | 13 calls per variant per draw, ~26 ms each |
| - its own body (the 36-step loop: slots, pools, bindings, stock) | 16% | dict and list work per step, per group, per part |
| - china._groups (per-group setup: cut paths, service fade) | 22% | ~200 small numpy ops per group; `years = sorted(k for k in p ...)` scans every parameter name per group (4.4 M `str.startswith`) |
| - china._step_cohort (age-bin pools, per part per step) | 15% | 259,000 calls per 30 variants |
| - china._parts (per-part setup, Weibull bins) | 11% | |
| - cut / bite / win / relief (cut paths) | 10% | rebuilt for every item |
| - china.allocate (reallocation, per group per step) | 8% | |
| west.simulate (`_sites`) | 12.5% | 3 calls per variant per draw, ~17 ms each |
| phase2 (lag, series bookkeeping) | 1% | |

numpy reductions on arrays of 36 or fewer elements (`.sum()`, `np.clip`, `min`/`max` builtins: 6 million calls) make up most of the
rest: the cost is Python and numpy call overhead per draw, not arithmetic. Morris, Sobol, the slices and the chain run the same
functions on other draws (scalars: 7 pairs per point; slices: 65 pairs per draw with the all-chips stock).

## 4. Outside the model

- **I/O.** `p6_robustness_draws.csv`: 294,000 rows x 1,248 columns, 6.7 GB of text, written in 3.1-4.5 min, then parsed again by
  run_outputs (2.4 min, DuckDB) and by the reproduction rule (1.5 min, as strings). Nothing else reads it.
- **voi** (226-296 s, single-threaded by design: OMP_NUM_THREADS=1 for byte-identical results) and **variance_share** (8 s alone,
  140 s in the logged runs) are on the critical path after the model.
- **parameters_table** (76-99 s) and the cold **quote_check** (133 s) run beside the model, off the critical path unless the model
  becomes shorter than they are.
