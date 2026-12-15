# docs/perf: the performance work on `make reproduce`

The task: docs/prompts/PERF_HILLCLIMB.md (the full canonical run from about 4.5 hours to 5 minutes, with outputs equivalent to the
phase 8 reference run).

## What is here
- `README.md`: this file.
- `PERF_LOG.md`: the attempt log of the hill climb (every attempt, kept or reverted; its header gives the format).
- `BASELINE.md`: where the time of the reference `make reproduce` goes, per step and down to the function (method, step 1).
- `REMAINING.md`: what is left and why, if the climb stops before 5 minutes (method, step 4).
- `SUMMARY.md`: the final report (time per step before and after, the kept changes ranked, the comparison result).
- `<name>.csv`: step and section timings written by `pipeline.perf.timing`.

The comparison reports are written to `validation/perf/<run>.csv` and `.md`.

## Comparing a run with the reference: `pipeline/perf/compare_runs.py`

```
python -m pipeline.perf.compare_runs runs/<new id> --reference runs/<reference id> [--out validation/perf/<name>] [--jobs 4] [--threads 2]
```

Every file of the reference run must exist in the new run (a reference `X.csv` may be `X.parquet` in the new run) and be equivalent:
tables value by value (integers, text, bools exact; shares, verdicts, counts, regimes and ranks exact; other floats within 1e-9
absolute or relative, whichever is looser; NaN equals NaN), the same rows and columns in the same order; rankings (narrow_next.csv,
p6_morris.csv by mu_star within each output) identical; PNG figures pixel for pixel; config.yaml key by key (runs_dir and run_id
excepted). The rules and the column families are a table at the top of the module. Output: `<out>.csv` (one row per failing file x
column) and `<out>.md` (PASS/FAIL, failures, the largest differences within tolerance). Exit status 1 on any failure.

Large CSVs are streamed in blocks and wide Parquet files read a group of columns at a time; files are compared in parallel on `--jobs`
processes (default 4; the largest file gets the remaining cores). The reference p6-2c20f5afd7eb against itself: PASS in 34-38 s
with other work loading the machine (load ~11; 70 s at load ~24); the 6.4 GB p6_robustness_draws.csv is nearly all of it. Peak memory
about 1.8 GB over the 4 processes.

## Timing a reproduction: `pipeline/perf/timing.py`

```
python -m pipeline.perf.timing --snakemake-log build/logs/<name>.log --run runs/<id> --out docs/perf/<name>.csv
```

A row per Snakemake job (start, end, seconds, on the critical path or not), the total, and a row per section of the model run (the
slices, the chain, robustness, the robustness draws, mechanism effects, Morris, Sobol, narrow_next): from timestamps the run prints
(`[YYYY-MM-DD HH:MM:SS] <section>` lines in its log, `--run-log`, default `build/logs/<id>.log`) if it has them, otherwise from the
modification times of the files it writes. Snakemake also keeps its own logs in `.snakemake/log/` (the same format).
