# Phase 8, block STA: readings (Q100, Q5, Q16, Q13, Q8)

Where Quinn's answer (docs/prompts/TOY_MODEL_PHASE8.md, section 3) left a choice of form, the reading taken, what was done and why.

- **Q100, which comparisons.** Answer: a tolerance of 1e-9 months "wherever a comparison at a threshold decides a share (p4out.py, p5out.py
  and any other)". Read as every share of draws decided by comparing months (a delay, or a difference of delays, against a threshold or
  another delay): the output tables of model/phase2.py, p2out.py, p4out.py and p5out.py (exceedance, paired differences, the approximation
  gap, the trailing-year slope, the ally and Japan-Dutch comparisons, the robustness claims, mechanism effects), the database's
  `headline_summary` shares and the value-of-information step's claim probabilities. Left exact: shares decided by quantities that are not
  months (growth ratios in the SMIC backtest, the share of a gap unfilled, PIT values, event draws `u < prob`, the legacy Delta claims in
  model/scenarios.py, which already carry their own NOISE margin), where ties are not structural. Why: the answer names its tolerance in
  months, and the ties it is about (a lever carrying nothing, a delay at a whole number of quarters) are ties of months.
- **Q100, the direction of a tie.** A difference within the tolerance counts as equality: `a > b` becomes `a > b + tol` and `a >= b`
  becomes `a >= b - tol` (and likewise `<`, `<=`), so `share_at_least_the_other` counts a near-tie as "at least" and `share_over_X` does
  not count a value within 1e-9 of X as over it. Why: that is what each comparison means for an exact tie, so the macOS reading of a tie
  is kept and the platforms agree. The old exact comparison is `share_tie_tol: 0` (variant `share_tie_exact`); a config without the key
  (the backtests, the old runs' configs) compares exactly. Logged as FIX-025 (a fix, not a deviation), before any effect was looked at.
- **Q5, the AI subfleet's share of imports.** The model keeps one pool of tools per group (the AI subfleet is a share of it), so "the lag
  on the AI-subfleet share of imports only" is the arrivals mixture (1 - a) x imports now + a x imports lag quarters earlier. a is
  fleet.logic.ai_inflow_share for the logic chain's groups (etch included: it reads the logic chain's row, as fleet_shares does) under
  ai_inflow own, and for the HBM groups, which have no inflow row, the AI-fab share fleet.hbm.ai_fab_share, which is what the AI lines take
  of new imports under the model's own rule there (ai_inflow fleet). Under the variant ai_inflow_fleet the logic groups use their AI-fab
  share too. The same mixture carries into the vendors' shares of the working fleet (service_vendors share). Why: these are the answer's
  named rows, and the one-pool model has no separate AI inflow to delay.
- **Q5 under fleet_whole.** The share a is read whether or not the fleet is split (variant fleet_whole): it is a property of the imports
  (which of them go to the AI fabs), not of the split's bookkeeping. Why: the answer ties the lag to the imports, not to the split flag.
- **Q16, "drawn only in the fill state".** concession.cap_rise is a ranged row like any other, drawn on every draw (the sampler draws every
  ranged row jointly; a conditional draw would change every other column's random numbers), and read only where it can act: in the fill
  state, in a scenario with a licensing concession (`licensed_add`). The rise follows the concession's own ramp (concession.licensed_ramp_q
  from concession_q), as the licensed addition does. Why: the effect is the same as drawing it only in the fill state, without moving the
  other rows' draws.
- **Q16, the variant in the robustness set.** licensed_cap_fixed is not added to the robustness specs: no claim's pair has a concession, so
  it equals the default there (deviation D171). It is a step of the paired chain and shows in the concession tables. Q5's old rule,
  import_qual_all, is added (D170), as every phase-7 block's old rules were.
- **Q13, "every headline table".** The all-chips series (`delay_china_installed_all`, `relative_installed_all`) are computed for the texts of
  the block's report.headline pairs (the hold and fold cases by policy, the pairs of the headline tables), by a second China run on the
  same draw with stock_def all; `report_stock_all: all` extends it to every pair. They reach p5_draws.csv (so the database's `outputs` and
  `headline_summary`), headline_table5.csv and headline_grid6.csv. Only installed compute: the headline outcome is installed compute, and
  stock_all is the definition of its stock. Why: a second run per headline text is the smallest addition (the West runs are shared), and
  counting the all-chips stock inside the frontier-usable run would need a second copy of the stock loop (the economic life and compute in
  use read the stock). The robustness verdicts under stock_all are already in the robustness set (spec stock_all); the status generator
  can show that spec's share beside the verdict. PHASE8_STATUS's generator is the lead's; phase 7's (pipeline/reports/phase7_status.py)
  reads the `series` column of headline_grid6, where the new series now appear.
- **Q8, which flags apply to SMIC.** Of the phase-7 and phase-8 flags the qualification pipeline is the only one that acts on the SMIC
  backtest (its fleet: SMIC's advanced lines, logic only, no split, outcome `made`): Q3's idle_kinds is read only under idle_tools (off);
  realloc_hbm_yield, hbm_kr_sg, hbm_backend_pre_cut, process_node_x and hbm_whole_tools act on the HBM chain (none); the Q4/Q6 flags
  (stock_def, fu_threshold, retire_mode split, stock_age, nonfab_growth, licensed_cap, rented_rule, rented_termination, stock_idc) and
  Q16's licensed_cap_rise act on the chip stock and the non-fab flows, which do not change `made` (the YMTC config's own rule since
  2026-10-11); the Q5 block's flags (bill_text, fold_timing, fold_ceiling, nl_joint) and fold_cert act on the bill's fold (the replay has
  none); share_tie_tol on shares of months (the backtest's are growth ratios); report_stock_all on reporting. draws (PERT) is already
  set (stochastic.distribution pert). So configs/smic.yaml sets import_qual pipeline, with import_qual_scope all: Q5 lags the AI subfleet's
  imports, and SMIC's advanced lines are the AI subfleet, so every import in the backtest is one of them (the toy's national share
  fleet.logic.ai_inflow_share would wrongly leave most of SMIC's own imports unlagged). The rule before is the variant import_qual_arrival,
  scored beside the default.
- **Q8, YMTC.** None of the new flags applies: under Q5 the lag falls on the AI subfleet's imports only, and YMTC's NAND lines belong to the
  rest of China's fleet, whose imports are productive on arrival; the others act as above on things the YMTC backtest does not have. Its
  config now states `import_qual: arrival` with the reason. Why: the answer says "where the flags apply", and Q5 decides where the lag applies.
- **Q8, the ad-hoc check (scratchpad, not cited).** The SMIC backtest still computes; the variant import_qual_arrival reproduces the
  registered run smic6-5f139bb1c1c3 draw for draw (largest difference 0). With the pipeline the 2023Q4-2025Q4 growth median moves from
  1.99 to 1.76 and the share within the record (1.3-5) from 0.928 to 0.867 (below 1.3: 0.072 to 0.133). The lead's registered run is the
  one to cite.
