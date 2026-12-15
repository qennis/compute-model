# Replication: p6r200-darwin-arm64-be5ef902dc85 against p6-be5ef902dc85

Platform: Darwin arm64, Python 3.12.12. Draws: **200** (the canonical run's first 200 of 1000), lead slice (p central, defect-limited), 7920 outputs (pair, series, claim quarter). Tolerance (TOY_MODEL_PHASE7.md, E.1): medians within 0.05 months; quantiles within bootstrap Monte Carlo error.

| Comparison | Result |
|---|---|
| Same draws: largest per-draw difference | 0 months |
| Same draws: medians within 0.05 months | 7910 of 7910 |
| Same draws: 5th, 50th and 95th percentiles within 0.05 months | 23730 of 23730 |
| All draws: canonical percentiles within the replication's 95% Monte Carlo interval | 23280 of 23730 (98.1%; about 95% expected by chance) |
| Same draws: text columns (10) equal draw for draw | yes |

The replication reproduces the canonical run within the tolerance.
