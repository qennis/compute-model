# Performance work: summary (docs/prompts/PERF_HILLCLIMB.md)

**Result.** A cold `make reproduce` went from **4 h 40 min** (16,798 s, phase 7's clean run; phase 8's reference run took 5 h 53 min
on a shared machine) to **586 s (9.8 min)** in the best clean cold run (c8, after attempt 19), with every output equivalent to phase 8's
canonical run. The 5-minute target was not reached (docs/perf/REMAINING.md: the run is now bound by its CPU work, ~4,300 CPU-seconds);
Quinn closed the work at ~9-10 minutes.

The final run, **p6-b812b30201ea**, is registered in evidence/tables/runs.csv with the role `canonical (performance)`:
`python -m pipeline.perf.compare_runs` against phase 8's p6-66109b1a0114 **PASS**, 130 of 130 files equivalent (validation/perf/final.md;
largest difference 2.1e-14 months, every share, verdict and ranking identical), and every table under validation/results byte for byte
the reference's. Its two cold runs in the main checkout took 1,067 s and 1,013 s: the first spent 736 s in the secret scan reading
~17 GB of superseded robustness CSVs (since deleted: their Parquet copies hold the same tables; the scan now takes ~100 s), and both
ran with macOS Low Power Mode on (a single robustness task 10.9 s against 7.9 s earlier the same day), which roughly doubles every
step: see the table. The clean figure is c8's.

## Time per step, before and after

| Step | Before (phase 7 clean run, s) | After (c8, clean, s) | Final run in main, Low Power Mode (s) |
|---|---|---|---|
| checks before the model (secret scan, raw, params, plan, forecasts) | ~45 (off the path) | beside the model | beside the model (secret scan 100) |
| parameters_table | 76 | 1.5 (beside the model) | beside the model |
| quote_check (cold) | 133 | 7 (dependency cache) | 23 |
| smic_backtest, episodes, prior_predictive | 35 | beside the model | beside the model |
| **the model** (canonical_run) | **16,164** | **486** (slices 47 + the rest 439) | 942 (70 + 872) |
| - range audit | 49 | 13 | |
| - six slices and the chain | 1,553 | 47 | 70 |
| - robustness (294 variants, with its draws table) | 10,690 | ~200 | |
| - Morris | 2,994 | ~67 | |
| - Sobol | 912 | ~26 | |
| run_outputs (Parquet export) | 143 | 24 | 9 |
| variance_share | 140 | 120 (beside the model) | 153 (beside the model) |
| voi | 226 | 410 (beside the model; its tail ~85 s after it) | 835 |
| build_db, documents, report | 11 | 12 | 17 |
| **total (cold, every rule forced)** | **16,798** | **586** | 1,013 |

Timing files: docs/perf/timing/ (each cold run's per-rule table, from `python -m pipeline.perf.timing`); the baseline: BASELINE.md.

## Kept changes, ranked by time saved

| # | Change | Saved (s, on the cold total) |
|---|---|---|
| 1 | The batch engine: the China and West blocks and the delay layer run every draw at once (model/bchina.py, bwest.py, bseries.py, batch.py), bit for bit the per-draw code | ~15,200 (model 16,164 -> 987) |
| 2 | The robustness draws written as Parquet, not a 6.7 GB CSV | ~270 |
| 12, 16 | Compiled kernels (numba) for the China block: the per-step pieces, then the whole step loop | ~200 |
| 10 | The six slices and the chain's seven steps in parallel processes | ~150 |
| 9 | Scheduling: the model starts at once, the checks and backtests run beside it | ~140 (106 s of waiting before the model, 37 after) |
| 5 | variance_share's floor and group fits in its process pool | ~97 |
| 8 | The quote check's extracted source texts as a content-keyed dependency cache | ~90 (and ~1,500 CPU-seconds) |
| 3 | Robustness tasks of one spec x 1,000 draws (fewer, larger batch calls) | ~83 |
| 7 | parameters_table reads the table's ranges once (it was quadratic) | ~78 |
| 13 | The model as two jobs: what reads only the slices runs beside the rest | ~42 |
| 11 | The range audit's points in batch blocks | ~25 |
| 19 | The range audit moved to the model's second job | ~15 |
| 6, 15 | voi on every core, costliest fits first; its computation does not wait for the variance shares | within the noise; kept (no output changes) |

Reverted: 4 (sharing block runs across variants: exact, but slower for memory), 14 (robustness blocks of 250 draws: 2%), 17 (Morris blocks
of 1,000: slower), 18 (nice on the model's second job: slower), 20 (a free slot and priority for the slices' readers: slower). Every
attempt is in PERF_LOG.md with its hypothesis, change, time and comparison.

## The comparison

pipeline/perf/compare_runs.py checks every file of a run against the reference, column by column: integers, text, shares, verdicts,
counts and ranks exactly; floats within 1e-9 absolute or relative; rankings (narrow_next, Morris by mu_star) in identical order; figures
pixel for pixel; a reference CSV may be the same table in Parquet. Every kept attempt and every cold run passed it; the batch modules also
have equivalence tests in `make check` (tests/test_batch_*.py; the full China sweep, 288 configurations x every scenario, with
`MATCH_BATCH_SWEEP=1`).

## What changed for the project

- **Two implementations of the model's blocks.** The per-draw modules (china.py, west.py, phase2.series) are untouched and remain the
  reference; the batch twins (bchina.py with its numba kernels in bchina_jit.py, bwest.py, bseries.py) are what the runs use
  (`MATCH_BATCH=0` and `MATCH_NUMBA=0` switch back). **A future change to the model must be made in both**, and the equivalence tests will
  fail until it is. This is the price of the speed; Quinn may prefer, later, to make the batch code the only implementation.
- **numba 0.61.2** is a new dependency (uv.lock: numba and llvmlite only; numpy stays 2.1.3); compiled code is cached in model/__pycache__.
- **Caches that survive a cold run** (allowed by the prompt as dependency and compiled-code caches): .cache/source_text/ (attempt 8;
  emptying it costs ~1,500 CPU-seconds, ~2 minutes) and numba's cache (~15 s to compile on first use).
- **The model run is two Snakemake jobs** (canonical_slices, canonical_run) into one folder (`model.run --continue`); voi is two
  (voi, worth_learning); run_outputs is two (run_outputs, robustness_outputs).
- **Bugs found, logged, not fixed** (rule 6): FIX-037 (the surge taken off before the domestic response, variants surge and
  mechanisms_all, draws with the cut at step 0) and FIX-038 (the tie order of the binding part slot depends on the hash seed; a label only).
- The superseded 6-7 GB robustness CSVs of the phase 6-8 canonical runs and the phase 6 reference were deleted (gitignored; their
  Parquet copies in outputs/ hold the same tables, row counts checked).
