# Reproduction: p6-4e18ee5ebcb5 against 20261015-162419

Files compared: 122 of the reference; 141 in the new run.

| Status | Files |
|---|---|
| differs | 122 |
| new (not in the reference) | 19 |

## Files that differ

| File | Explained by | Detail | Columns | Largest numeric difference |
|---|---|---|---|---|
| RANGE_AUDIT.csv | **unexplained** | columns or rows differ ((1203, 16) vs reference (1069, 16)) |  |  |
| ROBUSTNESS.csv | **unexplained** | columns or rows differ ((801864, 9) vs reference (273504, 9)) |  |  |
| chain6.csv | **unexplained** | 185799 cells in 49069 of 77810 rows | p05; p25; p50; p75; p95; mean | 44.6 |
| config.yaml | **unexplained** | keys differ: china.groups.hbm_bond.vendors_kr_sg, china.parts, china.same_process, china.uncut_today, depth_slices, grades_file, held_slices, model.ally_leak_scope, model.bill_text, model.bis_response, model.bond_head_vendors, model.ca_layer, model.cert_scenario, model.chip_growth_hbm, model.consumable_cover, model.cut_start_draw, model.dom_tool_parts, model.draws, model.drift_corr, model.drift_draws, model.dy_magnet_share, model.esc_follow_vendors, model.fade_floor, model.fold_ceiling, model.fold_cert, model.fold_timing, model.fu_threshold, model.gallium_share, model.growth_basis, model.hbm_backend_pre_cut, model.hbm_headroom, model.hbm_kr_sg, model.hbm_whole_tools, model.idle_kinds, model.idle_pool, model.import_backlog, model.import_qual, model.import_qual_scope, model.import_rate, model.integer_tools, model.kr_sg_imposed, model.kr_sg_scenarios, model.leak_runoff, model.leak_scope, model.licensed_cap, model.licensed_cap_rise, model.midpoint, model.nd_magnet_share, model.nd_magnet_supply, model.nl_joint, model.nonfab_growth, model.pre_cut_ai, model.process_node_x, model.realloc_hbm_yield, model.realloc_install, model.rented_rule, model.rented_termination, model.report_stock_all, model.retal_depth, model.retire_mode, model.service_reach, model.service_reach_base, model.share_tie_tol, model.stock_age, model.stock_def, model.stock_idc, model.stock_scope, model.subtier_shares, model.tc_cells, model.tc_depth, model.tc_depth_draw, model.west_perf, model.west_supply_growth, model.wide_scale, morris.design, phase2.allied.S4281+JPresist.label, phase4.allied.M.leak_window_q, phase4.allied.M+JPresist.label, phase4.allied.M-JPimposed.cert_fixed, phase4.allied.M-NLimposed.cert_fixed, phase4.allied.M-fold.cert_extra:JP, phase4.allied.M-fold.cert_extra:NL, phase4.allied.M-fold.lag:JP, phase4.allied.M-fold.lag:NL, phase5.allied.M.leak_window_q, phase5.allied.M+JPresist.label, phase5.allied.M-NLimposed-p2.cert_fixed, phase5.allied.M-fold.cert_extra:JP, phase5.allied.M-fold.cert_extra:NL, phase5.allied.M-fold.lag:JP, phase5.allied.M-fold.lag:NL, phase6.allied.M.KR, phase6.allied.M.SG, phase6.allied.M.deadline_q:KR, phase6.allied.M.deadline_q:SG, phase6.allied.M.hbm_kr_sg, phase6.allied.M.impose_q:KR, phase6.allied.M.impose_q:SG, phase6.allied.M.lag:KR, phase6.allied.M.lag:SG, phase6.allied.M.leak:KR, phase6.allied.M.leak:SG, phase6.allied.M.leak_window_q, phase6.allied.M+JPresist.label, phase6.allied.M-NLimposed-p2.cert_fixed, phase6.allied.M-fold.cert_extra:JP, phase6.allied.M-fold.cert_extra:KR, phase6.allied.M-fold.cert_extra:NL, phase6.allied.M-fold.cert_extra:SG, phase6.allied.M-fold.lag:JP, phase6.allied.M-fold.lag:NL, phase6.allied.M-fold-p4.relief_levers, phase6.allied.S4281.KR, phase6.allied.S4281.SG, phase6.allied.S4281.eff:KR, phase6.allied.S4281.eff:SG, phase6.allied.S4281.hbm_kr_sg, phase6.allied.S4281.lag:KR, phase6.allied.S4281.lag:SG, phase6.allied.S4281.service:KR, phase6.allied.S4281.service:SG, phase6.cert_report, phase6.specs, phase7, phase8, phase8b, stochastic.common.ally.up, stochastic.common.china_soften.down, stochastic.common.fold.down, stochastic.common.fold.up, stochastic.distribution, stochastic.triangular, stochastic.uniform, stress.removals.infinite stocks.suffixes, tc_depth_groups, variants.ally_leak_all, variants.ally_leak_class, variants.ally_leak_service, variants.bis_r_component, variants.bis_r_direct, variants.bis_r_modify, variants.bis_r_slow, variants.bond_head_kr_sg, variants.ca_mirror, variants.cert_CA, variants.cert_CA_mirror, variants.cert_CBfast, variants.cert_CBpartial, variants.cert_CBslow, variants.cert_legacy, variants.cert_none, variants.chain7_d6, variants.chain7_fix008, variants.chain7_last, variants.chain7_phase6, variants.chain7_q3, variants.chain7_q4q6, variants.chain7_q5, variants.chain7_q7, variants.chain8_phase7, variants.chain8_q100, variants.chain8_q13, variants.chain8_q16, variants.chain8_q19, variants.chain8_q20, variants.chain8_q21, variants.chain8_q5, variants.chain8b_cert, variants.chain8b_cs, variants.chain8b_dy, variants.chain8b_fix046, variants.chain8b_fix050, variants.chain8b_fix051, variants.chain8b_fix078, variants.chain8b_fixd, variants.chain8b_gr, variants.chain8b_hb, variants.chain8b_mg, variants.chain8b_mt2a, variants.chain8b_mt2d, variants.chain8b_mt2pre, variants.chain8b_mt2w, variants.chain8b_mtc, variants.chain8b_mtd, variants.chain8b_mte, variants.chain8b_mtl, variants.chain8b_phase8, variants.chain8b_rs, variants.chain8b_so, variants.chain8b_svc, variants.chain8b_ts, variants.chip_growth_hbm_logic, variants.chip_stock_p6, variants.consumable_cover_scaled, variants.cut_start_pert, variants.dom_tool_parts, variants.draws_log_wide, variants.draws_midpoint_pert, variants.draws_uniform, variants.drift_common, variants.drift_comonotone, variants.drift_independent, variants.dy_magnet_joint, variants.esc_follow_vendors, variants.esc_origin_lever, variants.fade_floor_row, variants.fix014_old, variants.fix046_old, variants.fold_cert_always, variants.fold_phase6, variants.fold_timing_single, variants.fold_uncapped, variants.fu_10k, variants.fu_1k, variants.gallium_split, variants.growth_per_tool, variants.hbm_backend_uncut, variants.hbm_headroom_common, variants.hbm_kr_sg_off, variants.hbm_whole_tools, variants.idle_one_pool, variants.idle_tools_gross, variants.idle_tools_net_ai, variants.import_qual_all, variants.import_qual_arrival, variants.import_rate_relative, variants.kr_sg_imposed_jp, variants.kr_sg_mirror_only, variants.leak_goods, variants.leak_runoff_exponential, variants.licensed_cap_fixed, variants.licensed_cap_off, variants.nd_magnet_joint, variants.nd_magnet_supply_common, variants.nl_joint_sensitivity, variants.nonfab_growth_single, variants.pre_cut_ai_row, variants.process_node_x_rows, variants.q3_old, variants.q7_old, variants.reach_increment_all, variants.realloc_hbm_yield_off, variants.realloc_unserviced, variants.rented_rule_none, variants.rented_termination_off, variants.retal_depth_increment, variants.retire_lifetime, variants.service_reach_broad, variants.share_tie_exact, variants.sta_old, variants.stb_old, variants.stock_all, variants.stock_all_unreported, variants.stock_even, variants.stock_idc_high, variants.stock_in_china, variants.subtier_additive, variants.svc_old, variants.tc_cells_own, variants.tc_cells_shared, variants.tc_depth_fold, variants.tc_depth_shared, variants.west_perf_embodied, variants.west_perf_fleet, variants.west_supply_absolute, variants.west_supply_demand, variants.whole_tools_logic, west.effective_shares, west.sites_p3.own_floor |  |  |
| fade_loss6.csv | **unexplained** | 25113 cells in 4368 of 4464 rows | p05; p25; p50; p75; p95; mean | 0.607 |
| fold_by_country6.csv | **unexplained** | 258429 cells in 54492 of 55986 rows | n; p05; p25; p50; p75; p95; mean | 134 |
| headline_grid6.csv | **unexplained** | columns or rows differ ((13440, 20) vs reference (1680, 17)) |  |  |
| mechanism_effects6.csv | **unexplained** | columns or rows differ ((11648, 10) vs reference (3913, 10)) |  |  |
| p6_morris.csv | **unexplained** | columns or rows differ ((6156, 6) vs reference (5382, 5)) |  |  |
| params_used.csv | **unexplained** | columns or rows differ ((1240, 9) vs reference (1106, 9)) |  |  |
| rest_cost6.csv | **unexplained** | 21093 cells in 2592 of 2976 rows | p05; p25; p50; p75; p95; mean; usd_bn_yr_p50; usd_bn_yr_p50_low_value; usd_bn_yr_p50_high_value | 36.3 |
| slice_p-central_op-defect/ally_lens5.csv | **unexplained** | 940 cells in 150 of 155 rows | p05; p25; p50; p75; p95; mean; share_over_3_months_either_way | 7.93 |
| slice_p-central_op-defect/ally_levers5.csv | **unexplained** | 1657 cells in 240 of 248 rows | p05; p25; p50; p75; p95; mean; share_at_least_the_other; share_over_3_months | 31.4 |
| slice_p-central_op-defect/ally_levers5.png | **unexplained** | bytes differ |  |  |
| slice_p-central_op-defect/concession5.csv | **unexplained** | 821 cells in 150 of 155 rows | p05; p25; p50; p75; p95; mean | 31 |
| slice_p-central_op-defect/donor_pool5.csv | **unexplained** | 1472 cells in 555 of 558 rows | short_p50; short_p95; share_draws_gap_unfilled_over_10pct | 1 |
| slice_p-central_op-defect/fade_conditional5.csv | **unexplained** | 3059 cells in 465 of 465 rows | n; p05; p25; p50; p75; p95; mean | 39.5 |
| slice_p-central_op-defect/fold_by_country.csv | **unexplained** | 42944 cells in 9082 of 9331 rows | n; p05; p25; p50; p75; p95; mean | 134 |
| slice_p-central_op-defect/headline_table5.csv | **unexplained** | columns or rows differ ((2240, 18) vs reference (280, 15)) |  |  |
| slice_p-central_op-defect/p5_bands.csv | **unexplained** | columns or rows differ ((93558, 15) vs reference (58435, 15)) |  |  |
| slice_p-central_op-defect/p5_china_delay.png | **unexplained** | bytes differ |  |  |
| slice_p-central_op-defect/p5_draw_info.csv | **unexplained** | 10123 cells in 1000 of 1000 rows | regime; mem_fitted_share; licensed_fill; brick_possible; fold; follow_NL; solo_NL; follow_JP; solo_JP; reimpose; solo... | 1.49 |
| slice_p-central_op-defect/p5_draws.csv | **unexplained** | columns or rows differ ((1000, 9281) vs reference (1000, 4567)) |  |  |
| slice_p-central_op-defect/p5_exceedance.csv | **unexplained** | columns or rows differ ((189441, 6) vs reference (126945, 6)) |  |  |
| slice_p-central_op-defect/p5_fold_by_country.png | **unexplained** | bytes differ |  |  |
| slice_p-central_op-defect/p5_headline_installed.png | **unexplained** | bytes differ |  |  |
| slice_p-central_op-defect/p5_headline_used_flat.png | **unexplained** | bytes differ |  |  |
| slice_p-central_op-defect/p5_headline_used_trend.png | **unexplained** | bytes differ |  |  |
| slice_p-central_op-defect/realloc_effect5.csv | **unexplained** | 1214 cells in 180 of 186 rows | p05; p25; p50; p75; p95; mean; share_shrinks_over_3_months | 15.7 |
| slice_p-central_op-defect/rest_cost5.csv | **unexplained** | 3517 cells in 432 of 496 rows | p05; p25; p50; p75; p95; mean; usd_bn_yr_p50; usd_bn_yr_p50_low_value; usd_bn_yr_p50_high_value | 34.8 |
| slice_p-central_op-defect/west_delay5.csv | **unexplained** | 1040 cells in 175 of 217 rows | p05; p25; p50; p75; p95; mean; p99; share_over_1_month; share_over_3_months | 4.89 |
| slice_p-central_op-defect/west_delay5.png | **unexplained** | bytes differ |  |  |
| slice_p-central_op-litho/ally_lens5.csv | **unexplained** | 941 cells in 150 of 155 rows | p05; p25; p50; p75; p95; mean; share_over_3_months_either_way | 8.04 |
| slice_p-central_op-litho/ally_levers5.csv | **unexplained** | 1662 cells in 240 of 248 rows | p05; p25; p50; p75; p95; mean; share_at_least_the_other; share_over_3_months | 33 |
| slice_p-central_op-litho/ally_levers5.png | **unexplained** | bytes differ |  |  |
| slice_p-central_op-litho/concession5.csv | **unexplained** | 822 cells in 150 of 155 rows | p05; p25; p50; p75; p95; mean | 31.8 |
| slice_p-central_op-litho/donor_pool5.csv | **unexplained** | 1472 cells in 555 of 558 rows | short_p50; short_p95; share_draws_gap_unfilled_over_10pct | 1 |
| slice_p-central_op-litho/fade_conditional5.csv | **unexplained** | 3064 cells in 465 of 465 rows | n; p05; p25; p50; p75; p95; mean | 41.2 |
| slice_p-central_op-litho/fold_by_country.csv | **unexplained** | 43243 cells in 9082 of 9331 rows | n; p05; p25; p50; p75; p95; mean | 134 |
| slice_p-central_op-litho/headline_table5.csv | **unexplained** | columns or rows differ ((2240, 18) vs reference (280, 15)) |  |  |
| slice_p-central_op-litho/p5_china_delay.png | **unexplained** | bytes differ |  |  |
| slice_p-central_op-litho/p5_draw_info.csv | **unexplained** | 10126 cells in 1000 of 1000 rows | regime; mem_fitted_share; licensed_fill; brick_possible; fold; follow_NL; solo_NL; follow_JP; solo_JP; reimpose; solo... | 1.49 |
| slice_p-central_op-litho/p5_fold_by_country.png | **unexplained** | bytes differ |  |  |
| slice_p-central_op-litho/p5_headline_installed.png | **unexplained** | bytes differ |  |  |
| slice_p-central_op-litho/p5_headline_used_flat.png | **unexplained** | bytes differ |  |  |
| slice_p-central_op-litho/p5_headline_used_trend.png | **unexplained** | bytes differ |  |  |
| slice_p-central_op-litho/realloc_effect5.csv | **unexplained** | 1216 cells in 180 of 186 rows | p05; p25; p50; p75; p95; mean; share_shrinks_over_3_months | 16.2 |
| slice_p-central_op-litho/rest_cost5.csv | **unexplained** | 3518 cells in 432 of 496 rows | p05; p25; p50; p75; p95; mean; usd_bn_yr_p50; usd_bn_yr_p50_low_value; usd_bn_yr_p50_high_value | 35.4 |
| slice_p-central_op-litho/west_delay5.csv | **unexplained** | 1040 cells in 175 of 217 rows | p05; p25; p50; p75; p95; mean; p99; share_over_1_month; share_over_3_months | 4.89 |
| slice_p-central_op-litho/west_delay5.png | **unexplained** | bytes differ |  |  |
| slice_p-high_op-defect/ally_lens5.csv | **unexplained** | 939 cells in 150 of 155 rows | p05; p25; p50; p75; p95; mean; share_over_3_months_either_way | 8.05 |
| slice_p-high_op-defect/ally_levers5.csv | **unexplained** | 1659 cells in 240 of 248 rows | p05; p25; p50; p75; p95; mean; share_at_least_the_other; share_over_3_months | 33.1 |
| slice_p-high_op-defect/ally_levers5.png | **unexplained** | bytes differ |  |  |
| slice_p-high_op-defect/concession5.csv | **unexplained** | 821 cells in 150 of 155 rows | p05; p25; p50; p75; p95; mean | 31.6 |
| slice_p-high_op-defect/donor_pool5.csv | **unexplained** | 1471 cells in 555 of 558 rows | short_p50; short_p95; share_draws_gap_unfilled_over_10pct | 1 |
| slice_p-high_op-defect/fade_conditional5.csv | **unexplained** | 3064 cells in 465 of 465 rows | n; p05; p25; p50; p75; p95; mean | 41.1 |
| slice_p-high_op-defect/fold_by_country.csv | **unexplained** | 43146 cells in 9082 of 9331 rows | n; p05; p25; p50; p75; p95; mean | 134 |
| slice_p-high_op-defect/headline_table5.csv | **unexplained** | columns or rows differ ((2240, 18) vs reference (280, 15)) |  |  |
| slice_p-high_op-defect/p5_china_delay.png | **unexplained** | bytes differ |  |  |
| slice_p-high_op-defect/p5_draw_info.csv | **unexplained** | 10129 cells in 1000 of 1000 rows | regime; mem_fitted_share; licensed_fill; brick_possible; fold; follow_NL; solo_NL; follow_JP; solo_JP; reimpose; solo... | 1.49 |
| slice_p-high_op-defect/p5_fold_by_country.png | **unexplained** | bytes differ |  |  |
| slice_p-high_op-defect/p5_headline_installed.png | **unexplained** | bytes differ |  |  |
| slice_p-high_op-defect/p5_headline_used_flat.png | **unexplained** | bytes differ |  |  |
| slice_p-high_op-defect/p5_headline_used_trend.png | **unexplained** | bytes differ |  |  |
| slice_p-high_op-defect/realloc_effect5.csv | **unexplained** | 1215 cells in 180 of 186 rows | p05; p25; p50; p75; p95; mean; share_shrinks_over_3_months | 16.8 |
| slice_p-high_op-defect/rest_cost5.csv | **unexplained** | 3520 cells in 432 of 496 rows | p05; p25; p50; p75; p95; mean; usd_bn_yr_p50; usd_bn_yr_p50_low_value; usd_bn_yr_p50_high_value | 35.7 |
| slice_p-high_op-defect/west_delay5.csv | **unexplained** | 1040 cells in 175 of 217 rows | p05; p25; p50; p75; p95; mean; p99; share_over_1_month; share_over_3_months | 4.89 |
| slice_p-high_op-defect/west_delay5.png | **unexplained** | bytes differ |  |  |
| slice_p-high_op-litho/ally_lens5.csv | **unexplained** | 943 cells in 150 of 155 rows | p05; p25; p50; p75; p95; mean; share_over_3_months_either_way | 8.21 |
| slice_p-high_op-litho/ally_levers5.csv | **unexplained** | 1658 cells in 240 of 248 rows | p05; p25; p50; p75; p95; mean; share_at_least_the_other; share_over_3_months | 34.4 |
| slice_p-high_op-litho/ally_levers5.png | **unexplained** | bytes differ |  |  |
| slice_p-high_op-litho/concession5.csv | **unexplained** | 822 cells in 150 of 155 rows | p05; p25; p50; p75; p95; mean | 31.8 |
| slice_p-high_op-litho/donor_pool5.csv | **unexplained** | 1471 cells in 555 of 558 rows | short_p50; short_p95; share_draws_gap_unfilled_over_10pct | 1 |
| slice_p-high_op-litho/fade_conditional5.csv | **unexplained** | 3070 cells in 465 of 465 rows | n; p05; p25; p50; p75; p95; mean | 42.5 |
| slice_p-high_op-litho/fold_by_country.csv | **unexplained** | 43397 cells in 9082 of 9331 rows | n; p05; p25; p50; p75; p95; mean | 134 |
| slice_p-high_op-litho/headline_table5.csv | **unexplained** | columns or rows differ ((2240, 18) vs reference (280, 15)) |  |  |
| slice_p-high_op-litho/p5_china_delay.png | **unexplained** | bytes differ |  |  |
| slice_p-high_op-litho/p5_draw_info.csv | **unexplained** | 10126 cells in 1000 of 1000 rows | regime; mem_fitted_share; licensed_fill; brick_possible; fold; follow_NL; solo_NL; follow_JP; solo_JP; reimpose; solo... | 1.49 |
| slice_p-high_op-litho/p5_fold_by_country.png | **unexplained** | bytes differ |  |  |
| slice_p-high_op-litho/p5_headline_installed.png | **unexplained** | bytes differ |  |  |
| slice_p-high_op-litho/p5_headline_used_flat.png | **unexplained** | bytes differ |  |  |
| slice_p-high_op-litho/p5_headline_used_trend.png | **unexplained** | bytes differ |  |  |
| slice_p-high_op-litho/realloc_effect5.csv | **unexplained** | 1216 cells in 180 of 186 rows | p05; p25; p50; p75; p95; mean; share_shrinks_over_3_months | 17.5 |
| slice_p-high_op-litho/rest_cost5.csv | **unexplained** | 3520 cells in 432 of 496 rows | p05; p25; p50; p75; p95; mean; usd_bn_yr_p50; usd_bn_yr_p50_low_value; usd_bn_yr_p50_high_value | 36.3 |
| slice_p-high_op-litho/west_delay5.csv | **unexplained** | 1040 cells in 175 of 217 rows | p05; p25; p50; p75; p95; mean; p99; share_over_1_month; share_over_3_months | 4.89 |
| slice_p-high_op-litho/west_delay5.png | **unexplained** | bytes differ |  |  |
| slice_p-low_op-defect/ally_lens5.csv | **unexplained** | 936 cells in 150 of 155 rows | p05; p25; p50; p75; p95; mean; share_over_3_months_either_way | 7.71 |
| slice_p-low_op-defect/ally_levers5.csv | **unexplained** | 1649 cells in 240 of 248 rows | p05; p25; p50; p75; p95; mean; share_at_least_the_other; share_over_3_months | 30.1 |
| slice_p-low_op-defect/ally_levers5.png | **unexplained** | bytes differ |  |  |
| slice_p-low_op-defect/concession5.csv | **unexplained** | 821 cells in 150 of 155 rows | p05; p25; p50; p75; p95; mean | 30.6 |
| slice_p-low_op-defect/donor_pool5.csv | **unexplained** | 1471 cells in 555 of 558 rows | short_p50; short_p95; share_draws_gap_unfilled_over_10pct | 1 |
| slice_p-low_op-defect/fade_conditional5.csv | **unexplained** | 3048 cells in 465 of 465 rows | n; p05; p25; p50; p75; p95; mean | 39.1 |
| slice_p-low_op-defect/fold_by_country.csv | **unexplained** | 42678 cells in 9082 of 9331 rows | n; p05; p25; p50; p75; p95; mean | 134 |
| slice_p-low_op-defect/headline_table5.csv | **unexplained** | columns or rows differ ((2240, 18) vs reference (280, 15)) |  |  |
| slice_p-low_op-defect/p5_china_delay.png | **unexplained** | bytes differ |  |  |
| slice_p-low_op-defect/p5_draw_info.csv | **unexplained** | 10126 cells in 1000 of 1000 rows | regime; mem_fitted_share; licensed_fill; brick_possible; fold; follow_NL; solo_NL; follow_JP; solo_JP; reimpose; solo... | 1.49 |
| slice_p-low_op-defect/p5_fold_by_country.png | **unexplained** | bytes differ |  |  |
| slice_p-low_op-defect/p5_headline_installed.png | **unexplained** | bytes differ |  |  |
| slice_p-low_op-defect/p5_headline_used_flat.png | **unexplained** | bytes differ |  |  |
| slice_p-low_op-defect/p5_headline_used_trend.png | **unexplained** | bytes differ |  |  |
| slice_p-low_op-defect/realloc_effect5.csv | **unexplained** | 1210 cells in 180 of 186 rows | p05; p25; p50; p75; p95; mean; share_shrinks_over_3_months | 14.3 |
| slice_p-low_op-defect/rest_cost5.csv | **unexplained** | 3508 cells in 432 of 496 rows | p05; p25; p50; p75; p95; mean; usd_bn_yr_p50; usd_bn_yr_p50_low_value; usd_bn_yr_p50_high_value | 33.9 |
| slice_p-low_op-defect/west_delay5.csv | **unexplained** | 1040 cells in 175 of 217 rows | p05; p25; p50; p75; p95; mean; p99; share_over_1_month; share_over_3_months | 4.89 |
| slice_p-low_op-defect/west_delay5.png | **unexplained** | bytes differ |  |  |
| slice_p-low_op-litho/ally_lens5.csv | **unexplained** | 939 cells in 150 of 155 rows | p05; p25; p50; p75; p95; mean; share_over_3_months_either_way | 7.82 |
| slice_p-low_op-litho/ally_levers5.csv | **unexplained** | 1657 cells in 240 of 248 rows | p05; p25; p50; p75; p95; mean; share_at_least_the_other; share_over_3_months | 31.4 |
| slice_p-low_op-litho/ally_levers5.png | **unexplained** | bytes differ |  |  |
| slice_p-low_op-litho/concession5.csv | **unexplained** | 822 cells in 150 of 155 rows | p05; p25; p50; p75; p95; mean | 31.1 |
| slice_p-low_op-litho/donor_pool5.csv | **unexplained** | 1471 cells in 555 of 558 rows | short_p50; short_p95; share_draws_gap_unfilled_over_10pct | 1 |
| slice_p-low_op-litho/fade_conditional5.csv | **unexplained** | 3055 cells in 465 of 465 rows | n; p05; p25; p50; p75; p95; mean | 40.1 |
| slice_p-low_op-litho/fold_by_country.csv | **unexplained** | 43021 cells in 9082 of 9331 rows | n; p05; p25; p50; p75; p95; mean | 134 |
| slice_p-low_op-litho/headline_table5.csv | **unexplained** | columns or rows differ ((2240, 18) vs reference (280, 15)) |  |  |
| slice_p-low_op-litho/p5_china_delay.png | **unexplained** | bytes differ |  |  |
| slice_p-low_op-litho/p5_draw_info.csv | **unexplained** | 10124 cells in 1000 of 1000 rows | regime; mem_fitted_share; licensed_fill; brick_possible; fold; follow_NL; solo_NL; follow_JP; solo_JP; reimpose; solo... | 1.49 |
| slice_p-low_op-litho/p5_fold_by_country.png | **unexplained** | bytes differ |  |  |
| slice_p-low_op-litho/p5_headline_installed.png | **unexplained** | bytes differ |  |  |
| slice_p-low_op-litho/p5_headline_used_flat.png | **unexplained** | bytes differ |  |  |
| slice_p-low_op-litho/p5_headline_used_trend.png | **unexplained** | bytes differ |  |  |
| slice_p-low_op-litho/realloc_effect5.csv | **unexplained** | 1211 cells in 180 of 186 rows | p05; p25; p50; p75; p95; mean; share_shrinks_over_3_months | 14.8 |
| slice_p-low_op-litho/rest_cost5.csv | **unexplained** | 3510 cells in 432 of 496 rows | p05; p25; p50; p75; p95; mean; usd_bn_yr_p50; usd_bn_yr_p50_low_value; usd_bn_yr_p50_high_value | 34.3 |
| slice_p-low_op-litho/west_delay5.csv | **unexplained** | 1040 cells in 175 of 217 rows | p05; p25; p50; p75; p95; mean; p99; share_over_1_month; share_over_3_months | 4.89 |
| slice_p-low_op-litho/west_delay5.png | **unexplained** | bytes differ |  |  |

**122 files are missing or differ with no logged explanation.**

Report only (workflow/config.yaml, `compare_mode: report`): the model has changed since the reference run (phase 7: the adopted research, the deviations in analysis_plan/deviations.yaml and the fixes in docs/reorg/FIX_LOG.md), so differences are expected and do not stop the pipeline; the paired chain of effects (model.p7out) accounts for them.
