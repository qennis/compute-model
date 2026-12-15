# Replication: docker-linux-aarch64-p6-2c20f5afd7eb against p6-2c20f5afd7eb

Platform: Darwin arm64, Python 3.12.12. Draws: **1000** (the canonical run's first 1000 of 1000), lead slice (p central, defect-limited), 4637 outputs (pair, series, claim quarter). Tolerance (TOY_MODEL_PHASE7.md, E.1): medians within 0.05 months; quantiles within bootstrap Monte Carlo error.

| Comparison | Result |
|---|---|
| Same draws: largest per-draw difference | 4.55e-13 months |
| Same draws: medians within 0.05 months | 4627 of 4627 |
| Same draws: 5th, 50th and 95th percentiles within 0.05 months | 13881 of 13881 |
| All draws: canonical percentiles within the replication's 95% Monte Carlo interval | 13881 of 13881 (100.0%; about 95% expected by chance) |
| Same draws: text columns (10) equal draw for draw | yes |

The replication reproduces the canonical run within the tolerance.

The run compared here was made on Linux aarch64: the full `make reproduce` of phase 7, E.1, in Docker (container 8e637ba717cf, image match:arm64 23bb355f8ef2, built from a fresh clone of 4aee44c). It was stopped in its robustness step, after its headline step had finished. The Platform line above is the comparison's: main's pipeline.runs.replication ran on macOS. All 1,000 draws are compared, so the Monte Carlo row holds trivially. 10,027 of the 13,881 percentiles are bit-identical, and the rest differ by at most 1.5e-13 months.
