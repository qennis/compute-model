# Reproduction: p6-2c20f5afd7eb against 20261015-162419

Files compared: 123 of the reference; 125 in the new run.

| Status | Files |
|---|---|
| differs | 123 |
| new (not in the reference) | 2 |

## Files that differ

| File | Explained by | Detail | Columns | Largest numeric difference |
|---|---|---|---|---|
| RANGE_AUDIT.csv | **unexplained** | columns or rows differ ((1143, 16) vs reference (1069, 16)) |  |  |
| ROBUSTNESS.csv | **unexplained** | columns or rows differ ((584304, 9) vs reference (273504, 9)) |  |  |
| chain6.csv | **unexplained** | 191466 cells in 49433 of 77810 rows | p05; p25; p50; p75; p95; mean | 36.6 |
| config.yaml | **unexplained** | keys differ: china.groups.hbm_bond.vendors_kr_sg, china.parts, china.same_process, china.uncut_today, grades_file, model.bill_text, model.draws, model.fold_ceiling, model.fold_cert, model.fold_timing, model.fu_threshold, model.hbm_backend_pre_cut, model.hbm_kr_sg, model.hbm_whole_tools, model.idle_kinds, model.import_qual, model.licensed_cap, model.nl_joint, model.nonfab_growth, model.process_node_x, model.realloc_hbm_yield, model.rented_rule, model.rented_termination, model.retire_mode, model.stock_age, model.stock_def, model.stock_idc, phase4.allied.M-fold.cert_extra:JP, phase4.allied.M-fold.cert_extra:NL, phase4.allied.M-fold.lag:JP, phase4.allied.M-fold.lag:NL, phase5.allied.M-fold.cert_extra:JP, phase5.allied.M-fold.cert_extra:NL, phase5.allied.M-fold.lag:JP, phase5.allied.M-fold.lag:NL, phase6.allied.M.KR, phase6.allied.M.SG, phase6.allied.M.deadline_q:KR, phase6.allied.M.deadline_q:SG, phase6.allied.M.hbm_kr_sg, phase6.allied.M.impose_q:KR, phase6.allied.M.impose_q:SG, phase6.allied.M.lag:KR, phase6.allied.M.lag:SG, phase6.allied.M.leak:KR, phase6.allied.M.leak:SG, phase6.allied.M-fold.cert_extra:JP, phase6.allied.M-fold.cert_extra:NL, phase6.allied.M-fold.lag:JP, phase6.allied.M-fold.lag:NL, phase6.specs, phase7, stochastic.common.ally.up, stochastic.common.fold.down, stochastic.common.fold.up, stochastic.distribution, stochastic.triangular, variants.chain7_d6, variants.chain7_fix008, variants.chain7_phase6, variants.chain7_q3, variants.chain7_q4q6, variants.chain7_q5, variants.chain7_q7, variants.chip_stock_p6, variants.draws_uniform, variants.fix014_old, variants.fold_cert_always, variants.fold_phase6, variants.fold_timing_single, variants.fold_uncapped, variants.fu_10k, variants.fu_1k, variants.hbm_backend_uncut, variants.hbm_kr_sg_off, variants.hbm_whole_tools, variants.idle_one_pool, variants.import_qual_arrival, variants.licensed_cap_off, variants.nl_joint_sensitivity, variants.nonfab_growth_single, variants.process_node_x_rows, variants.q3_old, variants.q7_old, variants.realloc_hbm_yield_off, variants.rented_rule_none, variants.rented_termination_off, variants.retire_lifetime, variants.stock_all, variants.stock_even, variants.stock_idc_high |  |  |
| fade_loss6.csv | **unexplained** | 25747 cells in 4362 of 4464 rows | p05; p25; p50; p75; p95; mean | 0.284 |
| fold_by_country6.csv | **unexplained** | 268184 cells in 54636 of 55986 rows | n; p05; p25; p50; p75; p95; mean | 139 |
| headline_grid6.csv | **unexplained** | 12836 cells in 1680 of 1680 rows | p05; p25; p50; p75; p95; share_over_1; share_over_3; share_over_6; share_over_12 | 30.9 |
| mechanism_effects6.csv | **unexplained** | columns or rows differ ((8463, 10) vs reference (3913, 10)) |  |  |
| p6_morris.csv | **unexplained** | columns or rows differ ((5802, 5) vs reference (5382, 5)) |  |  |
| p6_robustness_draws.csv | **unexplained** | columns or rows differ ((282000, 1245) vs reference (132000, 1175)) |  |  |
| params_used.csv | **unexplained** | columns or rows differ ((1180, 9) vs reference (1106, 9)) |  |  |
| rest_cost6.csv | **unexplained** | 22124 cells in 2598 of 2976 rows | p05; p25; p50; p75; p95; mean; usd_bn_yr_p50; usd_bn_yr_p50_low_value; usd_bn_yr_p50_high_value | 20.5 |
| slice_p-central_op-defect/ally_lens5.csv | **unexplained** | 861 cells in 150 of 155 rows | p05; p25; p50; p75; p95; mean; share_over_3_months_either_way | 5.23 |
| slice_p-central_op-defect/ally_levers5.csv | **unexplained** | 1682 cells in 240 of 248 rows | p05; p25; p50; p75; p95; mean; share_at_least_the_other; share_over_3_months | 14.5 |
| slice_p-central_op-defect/ally_levers5.png | **unexplained** | bytes differ |  |  |
| slice_p-central_op-defect/concession5.csv | **unexplained** | 855 cells in 150 of 155 rows | p05; p25; p50; p75; p95; mean | 30.2 |
| slice_p-central_op-defect/donor_pool5.csv | **unexplained** | 1469 cells in 552 of 558 rows | short_p50; short_p95; share_draws_gap_unfilled_over_10pct | 0.901 |
| slice_p-central_op-defect/fade_conditional5.csv | **unexplained** | 2605 cells in 450 of 465 rows | p05; p25; p50; p75; p95; mean | 32.1 |
| slice_p-central_op-defect/fold_by_country.csv | **unexplained** | 44578 cells in 9106 of 9331 rows | n; p05; p25; p50; p75; p95; mean | 139 |
| slice_p-central_op-defect/headline_table5.csv | **unexplained** | 2131 cells in 280 of 280 rows | p05; p25; p50; p75; p95; share_over_1; share_over_3; share_over_6; share_over_12 | 29.6 |
| slice_p-central_op-defect/p5_bands.csv | **unexplained** | 236193 cells in 43634 of 58435 rows | p05; p25; p50; p75; p95; mean; slope_p05; slope_p50; slope_p95; share_unbounded; share_censored | 38.1 |
| slice_p-central_op-defect/p5_china_delay.png | **unexplained** | bytes differ |  |  |
| slice_p-central_op-defect/p5_draw_info.csv | **unexplained** | 9811 cells in 1000 of 1000 rows | regime; mem_fitted_share; licensed_fill; brick_possible; fold; follow_NL; solo_NL; follow_JP; solo_JP; reimpose; solo... | 1.35 |
| slice_p-central_op-defect/p5_draws.csv | **unexplained** | columns or rows differ ((1000, 4637) vs reference (1000, 4567)) |  |  |
| slice_p-central_op-defect/p5_exceedance.csv | **unexplained** | 76400 cells in 76400 of 126945 rows | share | 0.698 |
| slice_p-central_op-defect/p5_fold_by_country.png | **unexplained** | bytes differ |  |  |
| slice_p-central_op-defect/p5_headline_installed.png | **unexplained** | bytes differ |  |  |
| slice_p-central_op-defect/p5_headline_used_flat.png | **unexplained** | bytes differ |  |  |
| slice_p-central_op-defect/p5_headline_used_trend.png | **unexplained** | bytes differ |  |  |
| slice_p-central_op-defect/realloc_effect5.csv | **unexplained** | 1221 cells in 180 of 186 rows | p05; p25; p50; p75; p95; mean; share_shrinks_over_3_months | 20.4 |
| slice_p-central_op-defect/rest_cost5.csv | **unexplained** | 3685 cells in 433 of 496 rows | p05; p25; p50; p75; p95; mean; usd_bn_yr_p50; usd_bn_yr_p50_low_value; usd_bn_yr_p50_high_value | 20.1 |
| slice_p-central_op-defect/west_delay5.csv | **unexplained** | 1017 cells in 173 of 217 rows | p05; p25; p50; p75; p95; mean; p99; share_over_1_month; share_over_3_months | 10.5 |
| slice_p-central_op-defect/west_delay5.png | **unexplained** | bytes differ |  |  |
| slice_p-central_op-litho/ally_lens5.csv | **unexplained** | 863 cells in 150 of 155 rows | p05; p25; p50; p75; p95; mean; share_over_3_months_either_way | 5.42 |
| slice_p-central_op-litho/ally_levers5.csv | **unexplained** | 1681 cells in 240 of 248 rows | p05; p25; p50; p75; p95; mean; share_at_least_the_other; share_over_3_months | 14.8 |
| slice_p-central_op-litho/ally_levers5.png | **unexplained** | bytes differ |  |  |
| slice_p-central_op-litho/concession5.csv | **unexplained** | 855 cells in 150 of 155 rows | p05; p25; p50; p75; p95; mean | 30.9 |
| slice_p-central_op-litho/donor_pool5.csv | **unexplained** | 1469 cells in 552 of 558 rows | short_p50; short_p95; share_draws_gap_unfilled_over_10pct | 0.901 |
| slice_p-central_op-litho/fade_conditional5.csv | **unexplained** | 2611 cells in 450 of 465 rows | p05; p25; p50; p75; p95; mean | 32.7 |
| slice_p-central_op-litho/fold_by_country.csv | **unexplained** | 44847 cells in 9106 of 9331 rows | n; p05; p25; p50; p75; p95; mean | 139 |
| slice_p-central_op-litho/headline_table5.csv | **unexplained** | 2147 cells in 280 of 280 rows | p05; p25; p50; p75; p95; share_over_1; share_over_3; share_over_6; share_over_12 | 30.3 |
| slice_p-central_op-litho/p5_china_delay.png | **unexplained** | bytes differ |  |  |
| slice_p-central_op-litho/p5_draw_info.csv | **unexplained** | 9812 cells in 1000 of 1000 rows | regime; mem_fitted_share; licensed_fill; brick_possible; fold; follow_NL; solo_NL; follow_JP; solo_JP; reimpose; solo... | 1.35 |
| slice_p-central_op-litho/p5_fold_by_country.png | **unexplained** | bytes differ |  |  |
| slice_p-central_op-litho/p5_headline_installed.png | **unexplained** | bytes differ |  |  |
| slice_p-central_op-litho/p5_headline_used_flat.png | **unexplained** | bytes differ |  |  |
| slice_p-central_op-litho/p5_headline_used_trend.png | **unexplained** | bytes differ |  |  |
| slice_p-central_op-litho/realloc_effect5.csv | **unexplained** | 1222 cells in 180 of 186 rows | p05; p25; p50; p75; p95; mean; share_shrinks_over_3_months | 20.9 |
| slice_p-central_op-litho/rest_cost5.csv | **unexplained** | 3688 cells in 433 of 496 rows | p05; p25; p50; p75; p95; mean; usd_bn_yr_p50; usd_bn_yr_p50_low_value; usd_bn_yr_p50_high_value | 20.1 |
| slice_p-central_op-litho/west_delay5.csv | **unexplained** | 1017 cells in 173 of 217 rows | p05; p25; p50; p75; p95; mean; p99; share_over_1_month; share_over_3_months | 10.5 |
| slice_p-central_op-litho/west_delay5.png | **unexplained** | bytes differ |  |  |
| slice_p-high_op-defect/ally_lens5.csv | **unexplained** | 868 cells in 150 of 155 rows | p05; p25; p50; p75; p95; mean; share_over_3_months_either_way | 5.23 |
| slice_p-high_op-defect/ally_levers5.csv | **unexplained** | 1686 cells in 240 of 248 rows | p05; p25; p50; p75; p95; mean; share_at_least_the_other; share_over_3_months | 14.8 |
| slice_p-high_op-defect/ally_levers5.png | **unexplained** | bytes differ |  |  |
| slice_p-high_op-defect/concession5.csv | **unexplained** | 855 cells in 150 of 155 rows | p05; p25; p50; p75; p95; mean | 30.8 |
| slice_p-high_op-defect/donor_pool5.csv | **unexplained** | 1468 cells in 552 of 558 rows | short_p50; short_p95; share_draws_gap_unfilled_over_10pct | 0.901 |
| slice_p-high_op-defect/fade_conditional5.csv | **unexplained** | 2609 cells in 450 of 465 rows | p05; p25; p50; p75; p95; mean | 32.9 |
| slice_p-high_op-defect/fold_by_country.csv | **unexplained** | 44783 cells in 9106 of 9331 rows | n; p05; p25; p50; p75; p95; mean | 139 |
| slice_p-high_op-defect/headline_table5.csv | **unexplained** | 2139 cells in 280 of 280 rows | p05; p25; p50; p75; p95; share_over_1; share_over_3; share_over_6; share_over_12 | 30.2 |
| slice_p-high_op-defect/p5_china_delay.png | **unexplained** | bytes differ |  |  |
| slice_p-high_op-defect/p5_draw_info.csv | **unexplained** | 9815 cells in 1000 of 1000 rows | regime; mem_fitted_share; licensed_fill; brick_possible; fold; follow_NL; solo_NL; follow_JP; solo_JP; reimpose; solo... | 1.35 |
| slice_p-high_op-defect/p5_fold_by_country.png | **unexplained** | bytes differ |  |  |
| slice_p-high_op-defect/p5_headline_installed.png | **unexplained** | bytes differ |  |  |
| slice_p-high_op-defect/p5_headline_used_flat.png | **unexplained** | bytes differ |  |  |
| slice_p-high_op-defect/p5_headline_used_trend.png | **unexplained** | bytes differ |  |  |
| slice_p-high_op-defect/realloc_effect5.csv | **unexplained** | 1217 cells in 180 of 186 rows | p05; p25; p50; p75; p95; mean; share_shrinks_over_3_months | 20.7 |
| slice_p-high_op-defect/rest_cost5.csv | **unexplained** | 3693 cells in 433 of 496 rows | p05; p25; p50; p75; p95; mean; usd_bn_yr_p50; usd_bn_yr_p50_low_value; usd_bn_yr_p50_high_value | 20.2 |
| slice_p-high_op-defect/west_delay5.csv | **unexplained** | 1017 cells in 173 of 217 rows | p05; p25; p50; p75; p95; mean; p99; share_over_1_month; share_over_3_months | 10.5 |
| slice_p-high_op-defect/west_delay5.png | **unexplained** | bytes differ |  |  |
| slice_p-high_op-litho/ally_lens5.csv | **unexplained** | 859 cells in 150 of 155 rows | p05; p25; p50; p75; p95; mean; share_over_3_months_either_way | 5.3 |
| slice_p-high_op-litho/ally_levers5.csv | **unexplained** | 1690 cells in 240 of 248 rows | p05; p25; p50; p75; p95; mean; share_at_least_the_other; share_over_3_months | 15 |
| slice_p-high_op-litho/ally_levers5.png | **unexplained** | bytes differ |  |  |
| slice_p-high_op-litho/concession5.csv | **unexplained** | 855 cells in 150 of 155 rows | p05; p25; p50; p75; p95; mean | 30.9 |
| slice_p-high_op-litho/donor_pool5.csv | **unexplained** | 1467 cells in 552 of 558 rows | short_p50; short_p95; share_draws_gap_unfilled_over_10pct | 0.901 |
| slice_p-high_op-litho/fade_conditional5.csv | **unexplained** | 2615 cells in 450 of 465 rows | p05; p25; p50; p75; p95; mean | 33.5 |
| slice_p-high_op-litho/fold_by_country.csv | **unexplained** | 45022 cells in 9106 of 9331 rows | n; p05; p25; p50; p75; p95; mean | 139 |
| slice_p-high_op-litho/headline_table5.csv | **unexplained** | 2154 cells in 280 of 280 rows | p05; p25; p50; p75; p95; share_over_1; share_over_3; share_over_6; share_over_12 | 30.9 |
| slice_p-high_op-litho/p5_china_delay.png | **unexplained** | bytes differ |  |  |
| slice_p-high_op-litho/p5_draw_info.csv | **unexplained** | 9812 cells in 1000 of 1000 rows | regime; mem_fitted_share; licensed_fill; brick_possible; fold; follow_NL; solo_NL; follow_JP; solo_JP; reimpose; solo... | 1.35 |
| slice_p-high_op-litho/p5_fold_by_country.png | **unexplained** | bytes differ |  |  |
| slice_p-high_op-litho/p5_headline_installed.png | **unexplained** | bytes differ |  |  |
| slice_p-high_op-litho/p5_headline_used_flat.png | **unexplained** | bytes differ |  |  |
| slice_p-high_op-litho/p5_headline_used_trend.png | **unexplained** | bytes differ |  |  |
| slice_p-high_op-litho/realloc_effect5.csv | **unexplained** | 1220 cells in 180 of 186 rows | p05; p25; p50; p75; p95; mean; share_shrinks_over_3_months | 20.9 |
| slice_p-high_op-litho/rest_cost5.csv | **unexplained** | 3693 cells in 433 of 496 rows | p05; p25; p50; p75; p95; mean; usd_bn_yr_p50; usd_bn_yr_p50_low_value; usd_bn_yr_p50_high_value | 20.5 |
| slice_p-high_op-litho/west_delay5.csv | **unexplained** | 1017 cells in 173 of 217 rows | p05; p25; p50; p75; p95; mean; p99; share_over_1_month; share_over_3_months | 10.5 |
| slice_p-high_op-litho/west_delay5.png | **unexplained** | bytes differ |  |  |
| slice_p-low_op-defect/ally_lens5.csv | **unexplained** | 859 cells in 150 of 155 rows | p05; p25; p50; p75; p95; mean; share_over_3_months_either_way | 5.16 |
| slice_p-low_op-defect/ally_levers5.csv | **unexplained** | 1677 cells in 240 of 248 rows | p05; p25; p50; p75; p95; mean; share_at_least_the_other; share_over_3_months | 14.2 |
| slice_p-low_op-defect/ally_levers5.png | **unexplained** | bytes differ |  |  |
| slice_p-low_op-defect/concession5.csv | **unexplained** | 855 cells in 150 of 155 rows | p05; p25; p50; p75; p95; mean | 29.8 |
| slice_p-low_op-defect/donor_pool5.csv | **unexplained** | 1468 cells in 552 of 558 rows | short_p50; short_p95; share_draws_gap_unfilled_over_10pct | 0.901 |
| slice_p-low_op-defect/fade_conditional5.csv | **unexplained** | 2595 cells in 450 of 465 rows | p05; p25; p50; p75; p95; mean | 31.8 |
| slice_p-low_op-defect/fold_by_country.csv | **unexplained** | 44328 cells in 9106 of 9331 rows | n; p05; p25; p50; p75; p95; mean | 139 |
| slice_p-low_op-defect/headline_table5.csv | **unexplained** | 2123 cells in 280 of 280 rows | p05; p25; p50; p75; p95; share_over_1; share_over_3; share_over_6; share_over_12 | 28.5 |
| slice_p-low_op-defect/p5_china_delay.png | **unexplained** | bytes differ |  |  |
| slice_p-low_op-defect/p5_draw_info.csv | **unexplained** | 9812 cells in 1000 of 1000 rows | regime; mem_fitted_share; licensed_fill; brick_possible; fold; follow_NL; solo_NL; follow_JP; solo_JP; reimpose; solo... | 1.35 |
| slice_p-low_op-defect/p5_fold_by_country.png | **unexplained** | bytes differ |  |  |
| slice_p-low_op-defect/p5_headline_installed.png | **unexplained** | bytes differ |  |  |
| slice_p-low_op-defect/p5_headline_used_flat.png | **unexplained** | bytes differ |  |  |
| slice_p-low_op-defect/p5_headline_used_trend.png | **unexplained** | bytes differ |  |  |
| slice_p-low_op-defect/realloc_effect5.csv | **unexplained** | 1222 cells in 180 of 186 rows | p05; p25; p50; p75; p95; mean; share_shrinks_over_3_months | 21.2 |
| slice_p-low_op-defect/rest_cost5.csv | **unexplained** | 3680 cells in 433 of 496 rows | p05; p25; p50; p75; p95; mean; usd_bn_yr_p50; usd_bn_yr_p50_low_value; usd_bn_yr_p50_high_value | 20.5 |
| slice_p-low_op-defect/west_delay5.csv | **unexplained** | 1017 cells in 173 of 217 rows | p05; p25; p50; p75; p95; mean; p99; share_over_1_month; share_over_3_months | 10.5 |
| slice_p-low_op-defect/west_delay5.png | **unexplained** | bytes differ |  |  |
| slice_p-low_op-litho/ally_lens5.csv | **unexplained** | 863 cells in 150 of 155 rows | p05; p25; p50; p75; p95; mean; share_over_3_months_either_way | 5.52 |
| slice_p-low_op-litho/ally_levers5.csv | **unexplained** | 1675 cells in 240 of 248 rows | p05; p25; p50; p75; p95; mean; share_at_least_the_other; share_over_3_months | 14.7 |
| slice_p-low_op-litho/ally_levers5.png | **unexplained** | bytes differ |  |  |
| slice_p-low_op-litho/concession5.csv | **unexplained** | 855 cells in 150 of 155 rows | p05; p25; p50; p75; p95; mean | 30.3 |
| slice_p-low_op-litho/donor_pool5.csv | **unexplained** | 1468 cells in 552 of 558 rows | short_p50; short_p95; share_draws_gap_unfilled_over_10pct | 0.901 |
| slice_p-low_op-litho/fade_conditional5.csv | **unexplained** | 2603 cells in 450 of 465 rows | p05; p25; p50; p75; p95; mean | 32.1 |
| slice_p-low_op-litho/fold_by_country.csv | **unexplained** | 44626 cells in 9106 of 9331 rows | n; p05; p25; p50; p75; p95; mean | 139 |
| slice_p-low_op-litho/headline_table5.csv | **unexplained** | 2142 cells in 280 of 280 rows | p05; p25; p50; p75; p95; share_over_1; share_over_3; share_over_6; share_over_12 | 29.6 |
| slice_p-low_op-litho/p5_china_delay.png | **unexplained** | bytes differ |  |  |
| slice_p-low_op-litho/p5_draw_info.csv | **unexplained** | 9812 cells in 1000 of 1000 rows | regime; mem_fitted_share; licensed_fill; brick_possible; fold; follow_NL; solo_NL; follow_JP; solo_JP; reimpose; solo... | 1.35 |
| slice_p-low_op-litho/p5_fold_by_country.png | **unexplained** | bytes differ |  |  |
| slice_p-low_op-litho/p5_headline_installed.png | **unexplained** | bytes differ |  |  |
| slice_p-low_op-litho/p5_headline_used_flat.png | **unexplained** | bytes differ |  |  |
| slice_p-low_op-litho/p5_headline_used_trend.png | **unexplained** | bytes differ |  |  |
| slice_p-low_op-litho/realloc_effect5.csv | **unexplained** | 1219 cells in 180 of 186 rows | p05; p25; p50; p75; p95; mean; share_shrinks_over_3_months | 21 |
| slice_p-low_op-litho/rest_cost5.csv | **unexplained** | 3685 cells in 433 of 496 rows | p05; p25; p50; p75; p95; mean; usd_bn_yr_p50; usd_bn_yr_p50_low_value; usd_bn_yr_p50_high_value | 20.5 |
| slice_p-low_op-litho/west_delay5.csv | **unexplained** | 1017 cells in 173 of 217 rows | p05; p25; p50; p75; p95; mean; p99; share_over_1_month; share_over_3_months | 10.5 |
| slice_p-low_op-litho/west_delay5.png | **unexplained** | bytes differ |  |  |

**123 files are missing or differ with no logged explanation.**

Report only (workflow/config.yaml, `compare_mode: report`): the model has changed since the reference run (phase 7: the adopted research, the deviations in analysis_plan/deviations.yaml and the fixes in docs/reorg/FIX_LOG.md), so differences are expected and do not stop the pipeline; the paired chain of effects (model.p7out) accounts for them.
