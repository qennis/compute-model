# Reproduction: smic6-5f139bb1c1c3 against 20261015-smic-p6

Files compared: 2 of the reference; 2 in the new run.

| Status | Files |
|---|---|
| differs | 2 |

## Files that differ

| File | Explained by | Detail | Columns | Largest numeric difference |
|---|---|---|---|---|
| smic_backtest6_draws.csv | **unexplained** | 35054 cells in 7000 of 7000 rows | growth_2325; stall; litho.N_W0; litho.M0; etch.M0_rel; etch.headroom | 2.39 |
| smic_backtest6_scores.csv | **unexplained** | 75 cells in 7 of 7 rows | no_stall; below_low_1_3; low_to_central_1_3_2_7; central_to_high_2_7_5; above_high_5; within_record_1_3_5; at_central... | 0.313 |

**2 files are missing or differ with no logged explanation.**

Report only (workflow/config.yaml, `compare_mode: report`): the model has changed since the reference run (phase 7: the adopted research, the deviations in analysis_plan/deviations.yaml and the fixes in docs/reorg/FIX_LOG.md), so differences are expected and do not stop the pipeline; the paired chain of effects (model.p7out) accounts for them.
