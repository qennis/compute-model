# Reproduction: smic6-71ad1f294c1e against 20261015-smic-p6

Files compared: 2 of the reference; 2 in the new run.

| Status | Files |
|---|---|
| differs | 2 |

## Files that differ

| File | Explained by | Detail | Columns | Largest numeric difference |
|---|---|---|---|---|
| smic_backtest6_draws.csv | **unexplained** | columns or rows differ ((8000, 9) vs reference (7000, 9)) |  |  |
| smic_backtest6_scores.csv | **unexplained** | columns or rows differ ((8, 13) vs reference (7, 13)) |  |  |

**2 files are missing or differ with no logged explanation.**

Report only (workflow/config.yaml, `compare_mode: report`): the model has changed since the reference run (phase 7: the adopted research, the deviations in analysis_plan/deviations.yaml and the fixes in docs/reorg/FIX_LOG.md), so differences are expected and do not stop the pipeline; the paired chain of effects (model.p7out) accounts for them.
