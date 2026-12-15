# Hill-climb round 1, block HG: FIX-050 (hbm.growth_q counts the HBM fleet's growth twice)

Decision D-HC-04 (docs/hillclimb/DECISIONS.md). FIX-050 was logged in docs/reorg/FIX_LOG.md, and committed on its own (054344d),
before any code changed or any run showed the effect. The fix is commit 7438bc6. Deviations: D205 (the new default) and D206 (the
variant joins the robustness set).

## 1. The fault: confirmed

- **What the row measures.** `hbm.growth_q` is 0 | 0.16 | 0.22 a quarter (derivation adopt_claim on Q7-P27; research/Q7/model_handoff.md
  section 4). It comes from SemiAnalysis's path of CXMT's DRAM wafer starts allocated to HBM (Q7-A-094): about 5k, 30k, 55k and 100k a
  month at end-2025, 2026, 2027 and 2028, so (55/30)^(1/4) - 1 = 0.164 and (100/55)^(1/4) - 1 = 0.161. That path is the chain's
  **total** volume, whatever mix of new lines, wafers moved to HBM and yield produces it. The parameter's own note listed "new lines"
  among its sources, and new lines are fleet growth.
- **How the model used it.** `china._groups` (and `bchina._group_static`) builds `gain = _grown(p, cfg, grid, hbm.growth_q, quarters)` for
  each of the five HBM groups (`growth: hbm` in configs/toy.yaml). The gain multiplies the throughput of every working tool at every
  step: in `china._raw` it is (U_W tau_W fade + U_D tau_D) x gain, and in `allocate` and the kernels it is the same. Under fleet_split
  the AI subfleet at its even share is the whole fleet's throughput scaled ("bookkeeping only"), so the multiplier still applies to
  the whole fleet. It applies to the baseline fleet as much as to the tools added later.
- **How the baseline fleet grows.** Each HBM group's fleet grows separately:
  - Western imports m0 = M0_rel x litho.M0 / litho.N_W0 x N_W0 a quarter, about 4% of N_W0 a quarter at the centrals (16 / 390), added
    linearly. They pass through the qualification pipeline (`_pipeline`, FIX-046's backlog taken out of n0).
  - Domestic deliveries a0 = m0 x ramp(A_rel_start -> A_rel_end), counted after qual_lag_q. Each delivered tool has tau_D_rel of a
    Western tool's throughput.
  - The model retires no tools. A tool is down only while a part is missing, and the policy baseline orders parts to need.
- **Conclusion.** Baseline HBM capacity was fleet growth x the total path, so the fleet's growth was counted twice. At the central
  draw the fleet alone grows 1.2x in 4 quarters, 1.4-1.5x in 8, 1.9-2.2x in 16 and 2.9-3.9x by the horizon (35 quarters). The old
  capacity therefore overshot the path by those factors.

## 2. The fix

- **Flag.** `model.growth_basis`:
  - `total` is the new default.
  - `per_tool` is the rule before. It is the variant `growth_per_tool`, with anchor `&fix050_old`.
- **New basis.** The per-tool gain is G(t) / F(t):
  - G(t) is the row's path (`_grown`, including growth_phase two's break).
  - F(t) is the baseline fleet's own capacity relative to t=0, built the way the run builds it with no cut (`china.fleet_growth`): the
    working fleet n0, plus the imports through the pipeline (`_pipeline(m0, fill, qual, q_share)`), plus tau_D_rel x the domestic
    deliveries after their qualification lag (`lagged(a0, qual_lag_q)`). Each is summed up to the step before, because the loop adds
    step t's arrivals after step t's output.
  - Nothing is retired, because the model retires nothing.
  - The gain does not depend on the scenario. The cut's lost imports and the domestic response are left out of F, as before.
- **The floor.** The gain is floored at 1 (`china.per_tool_gain`), for two reasons:
  - Nothing in the evidence says a back-end tool's throughput falls.
  - A gain below 1 would make every tool a cut removes cost less than its t=0 throughput.

  Where the fleet alone outgrows the path, the chain's capacity follows the fleet and sits above the path. At hbm.growth_q 0 the gain
  is 1 everywhere, as before.
- **Code.**
  - The per-draw code is in `model/china.py`: `fleet_growth`, `per_tool_gain`, and the gain block in `_groups`, now after a0.
  - The batch code is in `model/bchina.py` (`_group_static`): the same arithmetic on (N, T) arrays.
  - The kernels take the gain as an input and are unchanged.
- **Chip chain.** `conv.chip_growth_q` does not have the fault, so it is unchanged. Its row is compute per chip made: yield
  (Goldman 0.05, Morgan Stanley 0.11 a quarter) plus Ascend's per-die design rate (Q4-P18). Census correction B9-001-c1 set Goldman's
  unit counts aside precisely because they are units, not per-chip growth. Chips made = chip_rate (from the fleet) x chip_gain, so the
  fleet's growth is not inside the row. Its derivation flags a different risk: "the high end double-counts if the fab block already
  grows yield". That is a yield overlap, not fleet growth, and is outside this FIX.
- **The note.** `hbm.growth_q`'s note (evidence/tables/parameter_rows.csv, regenerated into params/china_hbm.csv) now says the row is
  the chain's total growth under growth_basis total. No value moves.
- **Parameter-table version.** The note change moves the parameter-table version to 133e2b5129a5. The note change is attributed to
  phase 8b's chain step FIX-050 in configs/phase8b_changes.yaml, so tests/test_phase8b_chain.py's "last step is the current table"
  holds.

## 3. Configuration, plan, chains

- configs/toy.yaml:
  - `model.growth_basis: total`.
  - The variant `growth_per_tool: &fix050_old {growth_basis: per_tool}`.
  - `growth_per_tool` added to phase6.specs.
  - `*fix050_old` added to all 19 earlier chain variants (chain7_* x 8, chain8_* x 8, chain8b_* x 3), so each keeps reproducing its run.
- Phase 8b's chain:
  - The FIX-046 step now runs on the new variant `chain8b_fix046` ({growth_basis: per_tool}).
  - A last step, `{step: FIX-050, variant: default, changes: [FIX-050]}`, is appended.
  - configs/phase8b_changes.yaml gains `FIX-050: [hbm.growth_q]` (the note only).
- analysis_plan.yaml: `growth_per_tool` joins robustness_rule.specs. The new SHA-256 is b2e968633dc1..., recorded on D205 and D206 (renumbered at the merge).
  `pipeline.plan check` reports 0 problems.

## 4. Before and after (looked at after the fix was made; nothing was changed after)

**Central draw** (all parameters at central, lead settings, baseline), at quarters 0 / 4 / 8 / 16 / 28 / 35:

| | q0 | q4 | q8 | q16 | q28 | q35 |
|---|---|---|---|---|---|---|
| total path G (old per-tool gain) | 1 | 1.811 | 3.278 | 10.748 | 19.929 | 28.569 |
| fleet F, hbm_tsv | 1 | 1.209 | 1.484 | 2.081 | 2.975 | 3.497 |
| fleet F, hbm_depo | 1 | 1.199 | 1.492 | 2.207 | 3.281 | 3.907 |
| fleet F, hbm_bond / thin / metro | 1 | 1.199 | 1.40 | 1.85-1.87 | 2.54-2.59 | 2.94-3.01 |
| new gain, hbm_tsv | 1 | 1.498 | 2.208 | 5.165 | 6.698 | 8.17 |
| new gain, hbm_depo | 1 | 1.51 | 2.197 | 4.869 | 6.074 | 7.313 |
| new gain, hbm_bond | 1 | 1.51 | 2.341 | 5.803 | 7.852 | 9.724 |
| HBM chain, chips' worth, old | 0.6 | 1.302 | 2.754 | 11.944 | 30.346 | 50.36 |
| HBM chain, chips' worth, new | 0.6 | 1.086 | 1.967 | 6.449 | 11.957 | 17.142 |
| logic chain (unchanged) | 0.75 | 0.890 | 1.076 | 1.497 | 2.154 | 2.538 |
| chip rate, old = new | 0.720 | 0.890 | 1.076 | 1.497 | 2.154 | 2.538 |

At the central draw the HBM chain binds only at t=0 under either rule, so the baseline chip rate does not move. The new HBM path is
exactly 0.6 x G (1.086 / 0.6 = 1.81).

**400 draws** (the run's sampler, seed 2027, batch block, baseline, lead settings):

| | q0 | q4 | q8 | q16 | q28 | q35 |
|---|---|---|---|---|---|---|
| share of draws where the HBM chain binds, old | 0.825 | 0.395 | 0.135 | 0.030 | 0.008 | 0.008 |
| share of draws where the HBM chain binds, new | 0.825 | 0.522 | 0.305 | 0.128 | 0.105 | 0.088 |
| median HBM / logic chips' worth, old | 0.672 | 1.179 | 2.028 | 4.703 | 9.785 | 13.951 |
| median HBM / logic chips' worth, new | 0.672 | 0.962 | 1.407 | 2.524 | 4.073 | 4.871 |
| baseline chip rate, new / old, median | 1 | 0.998 | 1 | 1 | 1 | 1 |
| baseline chip rate, new / old, 5th percentile | 1 | 0.889 | 0.864 | 0.878 | 0.915 | 0.942 |

**Against FIX-050's expectation:**
- The direction is as logged: baseline HBM capacity is lower, and the chain binds earlier and more often.
- The size is larger than logged. The fleet factor is 2.9-3.9 at the horizon at the centrals, not "toward 2".
- The relative delays of the policy pairs were not computed here. The lead's canonical run measures them.

## 5. Tests

- **tests/test_fix050.py** (new, 10 cases):
  - The switch, the variant, the robustness set (config and plan), every chain variant at per_tool, the phase-8b FIX-050 step, and no
    growth chain in the backtests.
  - Under `total`, the fleet the gain divides by equals the run's own baseline fleet `out["N"]`, step by step (rtol 1e-12). Four specs:
    default, growth_constant, import_qual_all and pullforward, 4 draws each.
  - On the fleet, capacity equals the path exactly wherever the path is ahead. On the working fleet it is within 5% (the tools down for
    parts).
  - The floor: a fleet that outgrows the path gives gain 1. At hbm.growth_q 0 the gain is 1. `fleet_growth` and `per_tool_gain` are
    checked on hand values.
  - `per_tool` gives exactly the old gain (`_grown`). The logic groups' gain is 1 under both rules. n0, M and A_qualified are
    unchanged.
  - Batch equals per-draw bit for bit (U by group and vintage, H) under default, growth_per_tool and pullforward.
- **tests/test_batch_china.py:** "robustness growth_per_tool min" is added to the fast batch-vs-per-draw list. The default covers
  `total`.
- **tests/test_phase8b_chain.py:**
  - The FIX-050 step is added to STEPS.
  - chain8b_svc now asserts `{import_backlog: twice, growth_basis: per_tool}`, and chain8b_fix046 asserts `{growth_basis: per_tool}`.
- **tests/test_model.py::test_cohort_efficiency_removes_the_power_bound_a3_above_a2_cases** compares retirement rules on one fixed
  draw. Under `total` the constant-retirement case came within 2% of the lifetime rule on that draw, so the comparison is now written
  on `growth_per_tool`. Phase 8b did the same with `svc_old`.
- **tests/test_phase8_sta.py::test_old_settings_reproduce_the_phase7_code** now runs FIX-050's old rule (`growth_basis: per_tool`)
  beside FIX-046's (`import_backlog: twice`). The phase-7 run predates both fixes.
- **Full fast suite** (`-m "not snapshot and not slow"`, -n 4): 652 passed, 9 skipped, and three failures. Two were
  tests/test_database.py, which hit a DuckDB lock held by another process; they pass on a re-run. The third was the phase-7
  reproduction test above, fixed in 93ff3c0 and passing on its re-run. The test runs rewrite evidence/parquet/*.parquet; those
  changes were reverted (they are the lead's run outputs).

## 6. What the lead must do at merge

- **Ids.** FIX-050 is the next after FIX-049. Deviations renumbered D205 and D206 at the merge (BR and CA took D202-D204).
  D205 and D206 carry the plan SHA recomputed at the merge: recompute it if another block also edits analysis_plan.yaml's robustness specs.
- **Config merges.** configs/toy.yaml adds `*fix050_old` to every `chain7_*`, `chain8_*` and `chain8b_*` line. A block that adds another
  anchor to the same lines will conflict textually; keep both.
- **Canonical run.** Re-run the canonical run and the chain. The phase-8b chain now ends with a FIX-050 step, which gives FIX-050's
  effect on the relative delays on the same draws. Fill in FIX-050's "Observed" from that chain step.
- **Snapshots.** A snapshot test that pins the default model's HBM path or chip output is expected to change because of this fix alone.
  Snapshot tests were not run here.
