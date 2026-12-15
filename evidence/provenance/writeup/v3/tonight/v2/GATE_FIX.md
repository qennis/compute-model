# Gate fix, 13 Nov 2026 (night): the ten failing model tests of build_night/check1.log

Agent: gate fixer. No evidence table, params file, DECISIONS or deviations file was edited. No git add or commit. No make check or
make reproduce run. Evidence-table failures (CM1-020, build_db, test_evidence, test_database) are left to the ingester.

## Method

- HEAD copy: `git archive HEAD model params configs tests pipeline analysis_plan` into /tmp/gf_head (runs/, evidence/ symlinked).
  All six model-side tests pass there, so **none is class C** (pre-existing).
- Split by cause with two hybrids: (i) tonight's code and config with HEAD's params/west.csv; (ii) tonight's everything with
  `west_v4: []`. Power-row failures: battery monotonicity, debate_23, q5 mixture. v4-default failures: supply_own gate, ratios
  test, test_reads. The registry tests fail on 162 unattributed rows (tonight's new and changed rows).
- Single-row bisects (/tmp/gf_bis/bisect.sh: HEAD west.csv plus one of tonight's rows; bisect2.sh: tonight's west.csv minus one
  row) to find the rows behind the power-row failures.
- Verified in a temp copy of the tree (/tmp/gf_fix) with `model.west_v4: [optics, yttrium]`, the state this task was given. That
  copy ran the ten tests plus every test that pins the phase-8b chain or its variants: 258 passed, 1 failed (battery, below).

## Per test

| test | class | cause | change |
|---|---|---|---|
| test_dy_magnet_split::test_earlier_chain_steps_keep_origin_shares_old_values | A | 162 rows unattributed in the phase-8b chain (D-HC-66 rows, deal.q) | registry (below) |
| test_model::test_phase7_chain_starts_from_the_canonical_run | A | same rows, read through phase8b_changes.yaml | registry |
| test_phase8_chain::test_every_changed_row_belongs_to_a_step | A | same | registry |
| test_phase8b_chain::test_every_changed_row_belongs_to_a_step | A | same, plus STEPS | registry; STEPS and the step/variant list in test_each_step_turns_on_one_change extended |
| test_reads::test_rows_no_decision_depends_on_are_found | A | D-HC-66 (2): channel yttrium turns west_gas_inputs on, so yttrium is an input and `west.yttrium.alpha` is read in every pair (multiplying a zero cut: yttrium is cut in R4 only, and no decision pair is R4) | sentinel for "never read" is now `west.gallium.stock_months.derisk` (read only under west_derisk*, so it does not depend on which channels west_v4 lists); added `"west.yttrium.alpha" in seen` and `west.yttrium.alpha` to the inert check (it must come back inert). Stronger than before. |
| test_model::test_west_supply_own_gate_never_lets_an_in_gate_input_bind_the_baseline | A | the test took in_gate from `cfg["west"]["sites"]`. D-HC-66 (1) adds optics_module and optics_parts to in_gate inside the block (core.v4_cfg), and optics_module reads supply_own from its .v4 twin. Draw 11's "free" run left optics short, so optics bound there. Under own_gate the base run bound only `gate`, so the property holds | in_gate from `v4_cfg(cfg)`; "ample" also sets the `.v4` twin where it exists. The property is now checked on the larger in-gate set |
| test_model::test_west_supply_own_ratios_gate_reading_and_source_inputs | A | yttrium block. D-HC-66 (2): channel yttrium forces west_gas_inputs on (v4_cfg overrides the flag) and reads yttrium's outbid/pre_cut from .v4 twins (0.5/0.45), which replaced the test's hard 0/0 | the no-gas-inputs case uses `west_v4=[]` (the rule before); the hard case sets the outbid/pre_cut twins to the same hard values |
| test_model::test_west_debate_23_defaults_do_what_they_say | A | pinned `stock_own: 3.0` as "stock_months' central". D-HC-66 (6) moved west.transformer.stock_months 1\|3\|12 -> 0.5\|2\|12 (single-row bisect: this row alone) | the test reads the central from the table |
| test_phase7_q5::test_mixture_takes_the_mode_the_draw_picks_and_both_blocks_read_it | A | built case: the batteries must bind under TCf to show the mode. D-HC-66 (6) moved west.battery.stock_months 1\|2\|12 -> 1\|2.5\|12 (bisect: this row alone). With the other power rows moved, the old central 2 no longer binds either | holds `west.battery.stock_months` at its range low, 1 (same pattern as the D-HC-48 hold of retal.TC.depth.cells) |
| test_model::test_raising_retaliation_never_raises_west_compute[1.0-battery] | **B (row), not fixed** | segments-mode West block at central values, all other inputs cut at 1. Moving the battery cut 0.5 -> 0.75 -> 1 raises compute at 2035Q4 by 0.10% / 0.16% (RESIDUAL 0.1%). This is west.py's documented "Known limit": a short input waits in stock while another cut holds building up, then compute passes. Reverting either `west.goes.supply_ratio0` (1.2 -> 1) or `west.goes.supply_growth` (0.03 -> 0.025) alone makes it pass (bisect2). No code bug; both ranges were already below 1 / at 0.02, so no note or CONVENTIONS rule says the new centrals cannot hold | **lead: revert `west.goes.supply_ratio0` to HEAD 0.6\|1.2\|1.8** (see below) |

### The proposed revert: west.goes.supply_ratio0

Under the default West block (sites, west_supply own_gate) GOES reads `west.goes.supply_own`, and `supply_ratio0` is replaced.
Check: 30 draws, no cut and the sweeping cut, row at 0.6 and at 1.8 → max relative difference in C = **0** (/tmp/gf_bis/inert.py).
Reverting it therefore moves no default number. It only moves the legacy segments and common modes, where it creates the
known-limit catch-up above the test's tolerance. `west.goes.supply_growth` is live in the default (up to 0.9% in C across its
range), so reverting that row instead would move results. The audit KEPT supply_ratio0 (grade D, central moved by the handoff
clause). The rule set before the audit is to revert audit-failed or invariant-violating rows. This row fails a monotonicity test
the model ships with, so the lead decides. The test's tolerance was not changed.
Line for params/west.csv (HEAD): `west.goes.supply_ratio0,west,0.6,1.2,1.8,ratio,...` (note: drop the "Before 0.6|1.2|1.8 (D-HC-66
power rows...)" clause). If reverted, also take it out of `v4 power values` in configs/phase8b_changes.yaml. A listed row equal to the
reference is harmless, but the list is cleaner without it.

## Chain registry for D-HC-66 / D-HC-67 (the pattern for ROWS2's D-HC-68 and MOD-W2's ai_board)

How it is done (precedent: v3's rented run-off, D-HC-61):
1. **Rule before in every earlier step.** `west_v4: []` was added to the `pre_hc49` anchor (`&hc49_old`, which every chain7_*,
   chain8_* and chain8b_* variant merges) and to each explicit chain8b_* dict (h49c ... hbc; 25 lines in configs/toy.yaml). New
   variant `chain8b_v3: {west_v4: []}` for v3's own step, which used to be `default`.
2. **New steps at the end of `phase8b.chain`** (configs/toy.yaml):
   - `{step: v4 west channels, variant: default, changes: [v4 west channels, v4 power2 rows, D-HC-67 deal row]}`
   - `{step: v4 power values, variant: default, changes: [v4 power values]}`
3. **Rows** appended to configs/phase8b_changes.yaml under those change names: v4 west channels (28: the .v4 twins and
   optics_parts), v4 power2 rows (85), D-HC-67 deal row (deal.q), v4 power values (48: the 47 power rows plus P3's
   west.yttrium.pre_cut). Generated by /tmp/gf_bis/part.py from `p7out.step_tables(table, cfg, "phase8b")[1]`.
4. **Tests that pin the chain tail or the variants**, updated mechanically (the chain is two steps longer, and each variant dict
   gains `"west_v4": []`): test_phase8b_chain (HC49_OLD, STEPS, tail list), test_fx16, test_hip, test_rfp, test_hbc,
   test_v3_runoff, test_v3_compliance, test_fx13, test_front_end_split, test_mem_value, test_near_split, test_drift_combine.
   Negative indices moved by 2.

**For D-HC-68 (ROWS2's values, MOD-W2's ai_board):**
- **Values only** (rows that already exist, default rule unchanged): append a new change, e.g. `D-HC-68 values:` with its rows, to
  configs/phase8b_changes.yaml. Add it to the last step's `changes` list (`v4 power values`, variant default). Then no step is
  added and no index moves. Only test_phase8b_chain's tail list (`("default", ["v4 power values"])`) needs the change name added.
  A row already listed under an earlier change stays there (first in chain order). Regenerate the list with
  `p7out.step_tables(table, cfg, "phase8b")[1]`, which must come back `[]`.
- **New rows of a channel that is in the default** (ai_board and its `west.electronics.*.v4` twins): the cheapest correct option is
  to add them as a change on the `v4 west channels` step. That step already runs with `west_v4` at the default, so whatever channels
  the default lists, the rule before is `west_v4: []` in every earlier step. No variant edits are needed. If the lead wants
  ai_board's effect as its own step, add a variant `chain8b_v4: {west_v4: [optics, yttrium, power2]}` for the `v4 west channels`
  step and then a new step on `default`. That also moves negative indices in the tests listed in point 4.
- Check with: `tests/test_phase8b_chain.py tests/test_phase8_chain.py tests/test_dy_magnet_split.py
  tests/test_model.py::test_phase7_chain_starts_from_the_canonical_run`.

## State of the live tree at 02:35

Since about 02:30 the live configs/toy.yaml has `west_v4: [optics, yttrium, power2, ai_board]` (MOD-W2). Rows `west.ai_board.*`
and `west.electronics.china_share.v4` / `.dc_share.v4` are not in params yet. Until MOD-W2 adds them, every West test in the live
tree fails with "the rows of input ai_board ... are not in the parameter tables". That is not from these fixes. When the rows land,
they must be registered as above, or the four registry tests fail again. My test fixes do not depend on which channels the default
lists: the gate test uses v4_cfg, the reads sentinel is a .derisk row, and the ratios test pins west_v4 [] for its off-case. The q5
and debate_23 fixes are row holds. With power2 now on by default the power2 rows are read; the registry comments say "read where
west_v4 lists power2".

Not checked here: the slow test_the_first_step_reproduces_phase_8s_canonical_run (needs the reference run's draws). The
`west_v4: []` in every earlier step is what keeps it true: the v4 rule moves TC in about 1% of draws.

DONE (gate fix, 02:40): 9 of 10 fixed (class A, tests or registry); 1 class B, waiting on the lead (revert west.goes.supply_ratio0 to 0.6|1.2|1.8); live tree blocked on MOD-W2's ai_board rows.

## Round 2 (03:00-03:06): test_model under the default west_v4 [optics, yttrium, power2, ai_board] and D-HC-68's rows

Eight non-slow test_model failures. The lead had already fixed supply_own_ratios_gate. All eight are class A; none is class B.

- **7 ai_board failures**: replacement_shortage, outbid_spare, debate_23, soften_path_typed, sub_budget, soften_cap,
  nothing_chinese[west_upkeep_darken]. Cause: the tests set `west.electronics.china_share` and `dc_share`, but under ai_board the
  default reads them from `.v4` twins (core.v4_rows), so the test's values were ignored. Fix, one place in tests/test_model.py:
  `_twins(over, rows)` carries every override to its `.v4` twin when that twin exists and the test does not set it itself.
  test_model's `values` is now `core.values` with overrides passed through `_twins`. nothing_chinese builds `p | case` on drawn
  dicts and now uses `p | _twins(case, p)`. This is the round-1 yttrium pattern applied generally: the row a test sets is the row
  the model reads. Drawn dicts are untouched, because they carry their own sampled twins and a twin set explicitly always wins.
  No assertion changed.
- **1 power2 failure**, test_west_supply_own_gate_cut_takes_the_chinese_share_of_what_the_baseline_orders. The case "electronics
  alone short" set only transformers and GOES ample. power2's in-gate inputs (switchgear, hvcable, genset, chiller, gtpart),
  optics and ai_board now have supply_own rows below 3 and changed own_net's spare reading. Fix, following the lead's ratios-test
  change: every other in-gate input of `v4_cfg(gate)` gets `supply_own` (and its `.v4` twin where one exists) set to 3.0, like
  transformers and GOES. No assertion changed.
- `west.goes.supply_ratio0` is back at 0.6|1.2|1.8 in params (lead's revert), and the battery monotonicity test passes.

Run: `pytest tests/test_model.py tests/test_west_v4.py tests/test_west_v4b.py tests/test_phase8b_chain.py tests/test_reads.py
-m "not slow" -n 4` → **240 passed, 1 skipped, 0 failed** (03:05, live tree).

DONE2 (gate fix round 2, 03:06): 8 of 8 class A, fixed in tests/test_model.py only (_twins helper; v4 in-gate inputs ample in the gate-cut case); requested set 240 passed / 0 failed.
