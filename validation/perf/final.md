# compare_runs: p6-b812b30201ea against p6-66109b1a0114

**PASS**: 130 of the reference's 130 files compared, every file equivalent; 131 files in the new run. 48 s on 4 processes.

Rules (pipeline/perf/compare_runs.py): integers, text, bools, shares, verdicts, counts, regimes and ranks exact; floats within 1e-09 absolute or 1e-09 relative, whichever is looser; rankings (narrow_next, p6_morris by mu_star) exact; PNG pixels exact; config.yaml by key (runs_dir, run_id excepted).

## Largest differences within tolerance

| File | Column | Largest abs. diff | Largest rel. diff |
|---|---|---|---|
| p6_robustness_draws.csv | M-full|TC|used_trend|24 | 2.13e-14 | 2.36e-15 |
| p6_robustness_draws.csv | M-full|TC|used_flat|24 | 2.13e-14 | 2.36e-15 |
| p6_robustness_draws.csv | M-full-fold|TCf|used_trend|24 | 2.13e-14 | 2.36e-15 |
| outputs/robustness_draws.parquet | M-full|TC|used_trend|24 | 2.13e-14 | 2.36e-15 |
| outputs/robustness_draws.parquet | M-full|TC|used_flat|24 | 2.13e-14 | 2.36e-15 |
| outputs/robustness_draws.parquet | M-full-fold|TCf|used_trend|24 | 2.13e-14 | 2.36e-15 |
| p6_morris.csv | sigma | 8.88e-16 | 3.13e-14 |
| p6_morris.csv | mu | 4.44e-16 | 3.31e-13 |
| p6_morris.csv | mu_star | 4.44e-16 | 1.03e-13 |

## Files only in the new run

- .p6.complete

## Slowest files to compare

| File | Rows | Seconds |
|---|---|---|
| p6_robustness_draws.csv | 294000 | 47.7 |
| outputs/robustness_draws.parquet | 294000 | 4.1 |
| slice_p-central_op-defect/p5_draws.csv | 1000 | 3.0 |
| outputs/draws.parquet | 3948000 | 0.6 |
| ROBUSTNESS.csv | 609168 | 0.4 |

