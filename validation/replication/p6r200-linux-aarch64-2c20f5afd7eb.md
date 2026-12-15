# Replication: p6r200-linux-aarch64-2c20f5afd7eb against p6-2c20f5afd7eb

Platform: Linux aarch64, Python 3.12.12. Draws: **200** (the canonical run's first 200 of 1000), lead slice (p central, defect-limited), 4637 outputs (pair, series, claim quarter). Tolerance (TOY_MODEL_PHASE7.md, E.1): medians within 0.05 months; quantiles within bootstrap Monte Carlo error.

| Comparison | Result |
|---|---|
| Same draws: largest per-draw difference | 4.55e-13 months |
| Same draws: medians within 0.05 months | 4627 of 4627 |
| Same draws: 5th, 50th and 95th percentiles within 0.05 months | 13881 of 13881 |
| All draws: canonical percentiles within the replication's 95% Monte Carlo interval | 13531 of 13881 (97.5%; about 95% expected by chance) |

The replication reproduces the canonical run within the tolerance.

Compared with an out-of-tree workaround: at this commit the module's compare() stops on the table's text columns (ValueError: could not convert string to float: 'hbm'). The percentile comparisons above cover the 4627 numeric outputs; the 10 text columns (regime, west_stage|TC, west_stage|TCf, west_stage|R3NL, west_stage|R3, west_stage|R0, west_stage|R2w, west_stage|R2w6, west_stage|TC6, west_stage|R4) are equal draw by draw on the same draws in 10 of 10.
