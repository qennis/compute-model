# Reproduction: docker-linux-aarch64-p6-2c20f5afd7eb against p6-2c20f5afd7eb

Files compared: 125 of the reference; 119 in the new run.

| Status | Files |
|---|---|
| differs | 115 |
| missing in the new run | 6 |
| identical | 4 |

## Files that differ

| File | Explained by | Detail | Columns | Largest numeric difference |
|---|---|---|---|---|
| chain6.csv | **unexplained** | 90649 cells in 33054 of 77810 rows | p05; p25; p50; p75; p95; mean | 1.42e-13 |
| fade_loss6.csv | **unexplained** | 4776 cells in 2910 of 4464 rows | p05; p25; p50; p75; p95; mean | 6.66e-16 |
| fold_by_country6.csv | **unexplained** | 155175 cells in 50949 of 55986 rows | p05; p25; p50; p75; p95; mean | 2.33e-13 |
| headline_grid6.csv | **unexplained** | 4025 cells in 1603 of 1680 rows | p05; p25; p50; p75; p95 | 9.33e-14 |
| rest_cost6.csv | **unexplained** | 6239 cells in 1983 of 2976 rows | p05; p25; p50; p75; p95; mean; usd_bn_yr_p50; usd_bn_yr_p50_low_value; usd_bn_yr_p50_high_value | 4.26e-14 |
| slice_p-central_op-defect/ally_lens5.csv | **unexplained** | 539 cells in 146 of 155 rows | p05; p25; p50; p75; p95; mean | 4.06e-14 |
| slice_p-central_op-defect/ally_levers5.csv | **unexplained** | 876 cells in 236 of 248 rows | p05; p25; p50; p75; p95; mean; share_at_least_the_other | 0.001 |
| slice_p-central_op-defect/ally_levers5.png | **unexplained** | bytes differ |  |  |
| slice_p-central_op-defect/concession5.csv | **unexplained** | 645 cells in 149 of 155 rows | p05; p25; p50; p75; p95; mean | 4e-14 |
| slice_p-central_op-defect/donor_pool5.csv | **unexplained** | 452 cells in 336 of 558 rows | short_p50; short_p95 | 7.36e-14 |
| slice_p-central_op-defect/fade_conditional5.csv | **unexplained** | 1493 cells in 446 of 465 rows | p05; p25; p50; p75; p95; mean | 9.24e-14 |
| slice_p-central_op-defect/fold_by_country.csv | **unexplained** | 25753 cells in 8502 of 9331 rows | p05; p25; p50; p75; p95; mean | 1.42e-13 |
| slice_p-central_op-defect/headline_table5.csv | **unexplained** | 665 cells in 266 of 280 rows | p05; p25; p50; p75; p95 | 5.15e-14 |
| slice_p-central_op-defect/p5_bands.csv | **unexplained** | 120981 cells in 36253 of 58435 rows | p05; p25; p50; p75; p95; mean; slope_p05; slope_p50; slope_p95 | 7.11e-13 |
| slice_p-central_op-defect/p5_china_delay.png | **unexplained** | bytes differ |  |  |
| slice_p-central_op-defect/p5_draw_info.csv | **unexplained** | 4162 cells in 961 of 1000 rows | mem_fitted_share; nonfab_licensed_2027; nonfab_licensed_2030; nonfab_smuggled_2027; nonfab_smuggled_2030; nonfab_stoc... | 1.19e-15 |
| slice_p-central_op-defect/p5_draws.csv | **unexplained** | 1106842 cells in 1000 of 1000 rows | M|TC|relative_installed|4; M|TC|relative_installed|8; M|TC|relative_installed|12; M|TC|relative_installed|16; M|TC|re... | 4.55e-13 |
| slice_p-central_op-defect/p5_fold_by_country.png | **unexplained** | bytes differ |  |  |
| slice_p-central_op-defect/p5_headline_installed.png | **unexplained** | bytes differ |  |  |
| slice_p-central_op-defect/p5_headline_used_flat.png | **unexplained** | bytes differ |  |  |
| slice_p-central_op-defect/p5_headline_used_trend.png | **unexplained** | bytes differ |  |  |
| slice_p-central_op-defect/realloc_effect5.csv | **unexplained** | 802 cells in 180 of 186 rows | p05; p25; p50; p75; p95; mean | 5.68e-14 |
| slice_p-central_op-defect/rest_cost5.csv | **unexplained** | 1095 cells in 340 of 496 rows | p05; p25; p50; p75; p95; mean; usd_bn_yr_p50; usd_bn_yr_p50_low_value; usd_bn_yr_p50_high_value | 4.26e-14 |
| slice_p-central_op-defect/west_delay5.csv | **unexplained** | 457 cells in 167 of 217 rows | p05; p25; p50; p75; p95; mean; p99 | 3.04e-14 |
| slice_p-central_op-defect/west_delay5.png | **unexplained** | bytes differ |  |  |
| slice_p-central_op-litho/ally_lens5.csv | **unexplained** | 558 cells in 146 of 155 rows | p05; p25; p50; p75; p95; mean | 5.07e-14 |
| slice_p-central_op-litho/ally_levers5.csv | **unexplained** | 848 cells in 236 of 248 rows | p05; p25; p50; p75; p95; mean; share_at_least_the_other | 0.001 |
| slice_p-central_op-litho/ally_levers5.png | **unexplained** | bytes differ |  |  |
| slice_p-central_op-litho/concession5.csv | **unexplained** | 666 cells in 149 of 155 rows | p05; p25; p50; p75; p95; mean | 4.04e-14 |
| slice_p-central_op-litho/donor_pool5.csv | **unexplained** | 466 cells in 341 of 558 rows | short_p50; short_p95 | 7.36e-14 |
| slice_p-central_op-litho/fade_conditional5.csv | **unexplained** | 1548 cells in 446 of 465 rows | p05; p25; p50; p75; p95; mean | 6.39e-14 |
| slice_p-central_op-litho/fold_by_country.csv | **unexplained** | 26014 cells in 8488 of 9331 rows | p05; p25; p50; p75; p95; mean | 1.07e-13 |
| slice_p-central_op-litho/headline_table5.csv | **unexplained** | 671 cells in 264 of 280 rows | p05; p25; p50; p75; p95 | 6.04e-14 |
| slice_p-central_op-litho/p5_china_delay.png | **unexplained** | bytes differ |  |  |
| slice_p-central_op-litho/p5_draw_info.csv | **unexplained** | 4162 cells in 961 of 1000 rows | mem_fitted_share; nonfab_licensed_2027; nonfab_licensed_2030; nonfab_smuggled_2027; nonfab_smuggled_2030; nonfab_stoc... | 1.19e-15 |
| slice_p-central_op-litho/p5_fold_by_country.png | **unexplained** | bytes differ |  |  |
| slice_p-central_op-litho/p5_headline_installed.png | **unexplained** | bytes differ |  |  |
| slice_p-central_op-litho/p5_headline_used_flat.png | **unexplained** | bytes differ |  |  |
| slice_p-central_op-litho/p5_headline_used_trend.png | **unexplained** | bytes differ |  |  |
| slice_p-central_op-litho/realloc_effect5.csv | **unexplained** | 774 cells in 180 of 186 rows | p05; p25; p50; p75; p95; mean | 7.11e-14 |
| slice_p-central_op-litho/rest_cost5.csv | **unexplained** | 1081 cells in 338 of 496 rows | p05; p25; p50; p75; p95; mean; usd_bn_yr_p50; usd_bn_yr_p50_low_value; usd_bn_yr_p50_high_value | 4.26e-14 |
| slice_p-central_op-litho/west_delay5.csv | **unexplained** | 457 cells in 167 of 217 rows | p05; p25; p50; p75; p95; mean; p99 | 3.04e-14 |
| slice_p-central_op-litho/west_delay5.png | **unexplained** | bytes differ |  |  |
| slice_p-high_op-defect/ally_lens5.csv | **unexplained** | 549 cells in 146 of 155 rows | p05; p25; p50; p75; p95; mean | 4.04e-14 |
| slice_p-high_op-defect/ally_levers5.csv | **unexplained** | 877 cells in 236 of 248 rows | p05; p25; p50; p75; p95; mean | 6.57e-14 |
| slice_p-high_op-defect/ally_levers5.png | **unexplained** | bytes differ |  |  |
| slice_p-high_op-defect/concession5.csv | **unexplained** | 652 cells in 149 of 155 rows | p05; p25; p50; p75; p95; mean | 3.46e-14 |
| slice_p-high_op-defect/donor_pool5.csv | **unexplained** | 444 cells in 329 of 558 rows | short_p50; short_p95 | 7.36e-14 |
| slice_p-high_op-defect/fade_conditional5.csv | **unexplained** | 1567 cells in 448 of 465 rows | p05; p25; p50; p75; p95; mean | 8.53e-14 |
| slice_p-high_op-defect/fold_by_country.csv | **unexplained** | 25855 cells in 8482 of 9331 rows | p05; p25; p50; p75; p95; mean | 1.03e-13 |
| slice_p-high_op-defect/headline_table5.csv | **unexplained** | 665 cells in 268 of 280 rows | p05; p25; p50; p75; p95 | 5.86e-14 |
| slice_p-high_op-defect/p5_china_delay.png | **unexplained** | bytes differ |  |  |
| slice_p-high_op-defect/p5_draw_info.csv | **unexplained** | 4162 cells in 961 of 1000 rows | mem_fitted_share; nonfab_licensed_2027; nonfab_licensed_2030; nonfab_smuggled_2027; nonfab_smuggled_2030; nonfab_stoc... | 1.19e-15 |
| slice_p-high_op-defect/p5_fold_by_country.png | **unexplained** | bytes differ |  |  |
| slice_p-high_op-defect/p5_headline_installed.png | **unexplained** | bytes differ |  |  |
| slice_p-high_op-defect/p5_headline_used_flat.png | **unexplained** | bytes differ |  |  |
| slice_p-high_op-defect/p5_headline_used_trend.png | **unexplained** | bytes differ |  |  |
| slice_p-high_op-defect/realloc_effect5.csv | **unexplained** | 790 cells in 180 of 186 rows | p05; p25; p50; p75; p95; mean | 4.97e-14 |
| slice_p-high_op-defect/rest_cost5.csv | **unexplained** | 1072 cells in 336 of 496 rows | p05; p25; p50; p75; p95; mean; usd_bn_yr_p50; usd_bn_yr_p50_low_value; usd_bn_yr_p50_high_value | 2.84e-14 |
| slice_p-high_op-defect/west_delay5.csv | **unexplained** | 457 cells in 167 of 217 rows | p05; p25; p50; p75; p95; mean; p99 | 3.04e-14 |
| slice_p-high_op-defect/west_delay5.png | **unexplained** | bytes differ |  |  |
| slice_p-high_op-litho/ally_lens5.csv | **unexplained** | 549 cells in 146 of 155 rows | p05; p25; p50; p75; p95; mean | 4.26e-14 |
| slice_p-high_op-litho/ally_levers5.csv | **unexplained** | 865 cells in 235 of 248 rows | p05; p25; p50; p75; p95; mean | 9.06e-14 |
| slice_p-high_op-litho/ally_levers5.png | **unexplained** | bytes differ |  |  |
| slice_p-high_op-litho/concession5.csv | **unexplained** | 653 cells in 149 of 155 rows | p05; p25; p50; p75; p95; mean | 3.91e-14 |
| slice_p-high_op-litho/donor_pool5.csv | **unexplained** | 460 cells in 339 of 558 rows | short_p50; short_p95 | 7.36e-14 |
| slice_p-high_op-litho/fade_conditional5.csv | **unexplained** | 1560 cells in 449 of 465 rows | p05; p25; p50; p75; p95; mean | 9.95e-14 |
| slice_p-high_op-litho/fold_by_country.csv | **unexplained** | 26446 cells in 8516 of 9331 rows | p05; p25; p50; p75; p95; mean | 2.33e-13 |
| slice_p-high_op-litho/headline_table5.csv | **unexplained** | 701 cells in 271 of 280 rows | p05; p25; p50; p75; p95 | 5.68e-14 |
| slice_p-high_op-litho/p5_china_delay.png | **unexplained** | bytes differ |  |  |
| slice_p-high_op-litho/p5_draw_info.csv | **unexplained** | 4162 cells in 961 of 1000 rows | mem_fitted_share; nonfab_licensed_2027; nonfab_licensed_2030; nonfab_smuggled_2027; nonfab_smuggled_2030; nonfab_stoc... | 1.19e-15 |
| slice_p-high_op-litho/p5_fold_by_country.png | **unexplained** | bytes differ |  |  |
| slice_p-high_op-litho/p5_headline_installed.png | **unexplained** | bytes differ |  |  |
| slice_p-high_op-litho/p5_headline_used_flat.png | **unexplained** | bytes differ |  |  |
| slice_p-high_op-litho/p5_headline_used_trend.png | **unexplained** | bytes differ |  |  |
| slice_p-high_op-litho/realloc_effect5.csv | **unexplained** | 768 cells in 180 of 186 rows | p05; p25; p50; p75; p95; mean | 5.33e-14 |
| slice_p-high_op-litho/rest_cost5.csv | **unexplained** | 990 cells in 328 of 496 rows | p05; p25; p50; p75; p95; mean; usd_bn_yr_p50; usd_bn_yr_p50_low_value; usd_bn_yr_p50_high_value | 4.26e-14 |
| slice_p-high_op-litho/west_delay5.csv | **unexplained** | 457 cells in 167 of 217 rows | p05; p25; p50; p75; p95; mean; p99 | 3.04e-14 |
| slice_p-high_op-litho/west_delay5.png | **unexplained** | bytes differ |  |  |
| slice_p-low_op-defect/ally_lens5.csv | **unexplained** | 535 cells in 146 of 155 rows | p05; p25; p50; p75; p95; mean | 5.06e-14 |
| slice_p-low_op-defect/ally_levers5.csv | **unexplained** | 838 cells in 236 of 248 rows | p05; p25; p50; p75; p95; mean; share_at_least_the_other | 0.001 |
| slice_p-low_op-defect/ally_levers5.png | **unexplained** | bytes differ |  |  |
| slice_p-low_op-defect/concession5.csv | **unexplained** | 663 cells in 149 of 155 rows | p05; p25; p50; p75; p95; mean | 3.91e-14 |
| slice_p-low_op-defect/donor_pool5.csv | **unexplained** | 446 cells in 323 of 558 rows | short_p50; short_p95 | 7.36e-14 |
| slice_p-low_op-defect/fade_conditional5.csv | **unexplained** | 1566 cells in 448 of 465 rows | p05; p25; p50; p75; p95; mean | 5.33e-14 |
| slice_p-low_op-defect/fold_by_country.csv | **unexplained** | 25422 cells in 8469 of 9331 rows | p05; p25; p50; p75; p95; mean | 1.19e-13 |
| slice_p-low_op-defect/headline_table5.csv | **unexplained** | 648 cells in 265 of 280 rows | p05; p25; p50; p75; p95 | 9.33e-14 |
| slice_p-low_op-defect/p5_china_delay.png | **unexplained** | bytes differ |  |  |
| slice_p-low_op-defect/p5_draw_info.csv | **unexplained** | 4162 cells in 961 of 1000 rows | mem_fitted_share; nonfab_licensed_2027; nonfab_licensed_2030; nonfab_smuggled_2027; nonfab_smuggled_2030; nonfab_stoc... | 1.19e-15 |
| slice_p-low_op-defect/p5_fold_by_country.png | **unexplained** | bytes differ |  |  |
| slice_p-low_op-defect/p5_headline_installed.png | **unexplained** | bytes differ |  |  |
| slice_p-low_op-defect/p5_headline_used_flat.png | **unexplained** | bytes differ |  |  |
| slice_p-low_op-defect/p5_headline_used_trend.png | **unexplained** | bytes differ |  |  |
| slice_p-low_op-defect/realloc_effect5.csv | **unexplained** | 793 cells in 179 of 186 rows | p05; p25; p50; p75; p95; mean | 5.68e-14 |
| slice_p-low_op-defect/rest_cost5.csv | **unexplained** | 1004 cells in 317 of 496 rows | p05; p25; p50; p75; p95; mean; usd_bn_yr_p50; usd_bn_yr_p50_low_value; usd_bn_yr_p50_high_value | 3.09e-14 |
| slice_p-low_op-defect/west_delay5.csv | **unexplained** | 457 cells in 167 of 217 rows | p05; p25; p50; p75; p95; mean; p99 | 3.04e-14 |
| slice_p-low_op-defect/west_delay5.png | **unexplained** | bytes differ |  |  |
| slice_p-low_op-litho/ally_lens5.csv | **unexplained** | 561 cells in 146 of 155 rows | p05; p25; p50; p75; p95; mean | 4.53e-14 |
| slice_p-low_op-litho/ally_levers5.csv | **unexplained** | 841 cells in 236 of 248 rows | p05; p25; p50; p75; p95; mean | 6.39e-14 |
| slice_p-low_op-litho/ally_levers5.png | **unexplained** | bytes differ |  |  |
| slice_p-low_op-litho/concession5.csv | **unexplained** | 640 cells in 149 of 155 rows | p05; p25; p50; p75; p95; mean | 5.4e-14 |
| slice_p-low_op-litho/donor_pool5.csv | **unexplained** | 442 cells in 336 of 558 rows | short_p50; short_p95 | 7.36e-14 |
| slice_p-low_op-litho/fade_conditional5.csv | **unexplained** | 1526 cells in 444 of 465 rows | p05; p25; p50; p75; p95; mean | 5.86e-14 |
| slice_p-low_op-litho/fold_by_country.csv | **unexplained** | 25685 cells in 8492 of 9331 rows | p05; p25; p50; p75; p95; mean | 9.24e-14 |
| slice_p-low_op-litho/headline_table5.csv | **unexplained** | 675 cells in 269 of 280 rows | p05; p25; p50; p75; p95 | 7.11e-14 |
| slice_p-low_op-litho/p5_china_delay.png | **unexplained** | bytes differ |  |  |
| slice_p-low_op-litho/p5_draw_info.csv | **unexplained** | 4162 cells in 961 of 1000 rows | mem_fitted_share; nonfab_licensed_2027; nonfab_licensed_2030; nonfab_smuggled_2027; nonfab_smuggled_2030; nonfab_stoc... | 1.19e-15 |
| slice_p-low_op-litho/p5_fold_by_country.png | **unexplained** | bytes differ |  |  |
| slice_p-low_op-litho/p5_headline_installed.png | **unexplained** | bytes differ |  |  |
| slice_p-low_op-litho/p5_headline_used_flat.png | **unexplained** | bytes differ |  |  |
| slice_p-low_op-litho/p5_headline_used_trend.png | **unexplained** | bytes differ |  |  |
| slice_p-low_op-litho/realloc_effect5.csv | **unexplained** | 768 cells in 180 of 186 rows | p05; p25; p50; p75; p95; mean | 5.86e-14 |
| slice_p-low_op-litho/rest_cost5.csv | **unexplained** | 997 cells in 324 of 496 rows | p05; p25; p50; p75; p95; mean; usd_bn_yr_p50; usd_bn_yr_p50_low_value; usd_bn_yr_p50_high_value | 4.26e-14 |
| slice_p-low_op-litho/west_delay5.csv | **unexplained** | 457 cells in 167 of 217 rows | p05; p25; p50; p75; p95; mean; p99 | 3.04e-14 |
| slice_p-low_op-litho/west_delay5.png | **unexplained** | bytes differ |  |  |

## Files missing in the new run

- ROBUSTNESS.csv
- mechanism_effects6.csv
- narrow_next.csv
- p6_morris.csv
- p6_robustness_draws.csv
- p6_sobol.csv

**121 files are missing or differ with no logged explanation.**

Report only (workflow/config.yaml, `compare_mode: report`): the model has changed since the reference run (phase 7: the adopted research, the deviations in analysis_plan/deviations.yaml and the fixes in docs/reorg/FIX_LOG.md), so differences are expected and do not stop the pipeline; the paired chain of effects (model.p7out) accounts for them.

**This run is partial (phase 7, E.1).** `make reproduce` on linux/arm64 (Docker under colima on the macOS machine that made the reference; container 8e637ba717cf, image match:arm64 23bb355f8ef2 built from a fresh clone of 4aee44c) was stopped by the VM's out-of-memory killer in the robustness step (p6robust), 2 h 49 min in, at 2026-10-17T07:15:56Z. The checks, the audit step and the whole headline step (p6) had finished. The 6 missing files are the robustness and sensitivity steps' files, which were never written: ROBUSTNESS.csv, p6_robustness_draws.csv, mechanism_effects6.csv, p6_morris.csv, p6_sobol.csv and narrow_next.csv. The 115 files that differ are 73 CSV files and 42 PNG figures; the PNGs differ in bytes. In the CSV files every numeric difference is at most 7.1e-13, with one exception: in ally_levers5.csv, 4 values of share_at_least_the_other in 3 slices move by 0.001, one draw in 1,000 on the other side of a near tie. Linux and macOS differ in the last digits: SciPy's beta.ppf, used for the PERT draws, differs by up to 12 ulps between them (FIX-017). The comparison ran on macOS with main's pipeline.runs.compare, on the run folder copied out of the stopped container.
