# Hill-climb block GR: each process group's own import rate (CU.md section 7)

Branch `worktree-agent-a7dd19eadc1343b1b`, from main at 91bbf48. Deviations D212 (the new default) and D213 (the variant joins the
robustness set). No FIX entry: this is a decided restructure on new evidence (the lead's brief, on CU.md section 7 and D-HC-07), not
a repaired error. The expected effect is written in D212, which was committed with the change, before the before/after below was computed.

## 1. The fault in the parameterisation

`china._groups` and `bchina._group_static` gave every group without an absolute `<group>.M0` the import pace
`m0 = M0_rel x litho.M0 / litho.N_W0 x <group>.N_W0`. Etch's drawn pace was therefore lithography's rate times a ratio:
- it carried lithography's uncertainty (two rows) on top of its own;
- it was correlated with lithography's rate (Pearson 0.57 on 400 draws, below);
- a change to `litho.M0` moved etch's imports with it.

China's customs counts (CU1-002, grade A) show the two paces are not coupled. Dry etch held at about 386 machines a quarter in 2023-2026,
0.150-0.199 of its cumulative imports a year. Over the same period lithography fell: its 2025 quarters stood 32-51% below 2024Q4, and
the year about a fifth below 2024 (958 to 743). [FIX-052 (block FX1): this read "fell by two thirds from 2024Q4", on 2024 quarters
counted twice. The case rests on etch's steady pace, which stands; the fall it sets against is smaller.]

## 2. The change

- **Flag** `model.import_rate` (configs/toy.yaml):
  - `own` is the new default. A group with a `<group>.rate_q` row imports `rate_q x <group>.N_W0` a quarter.
  - `relative` is the rule before. It is the variant `import_rate_relative`, with anchor `&gr_old`.
- **Code.** `china.import_pace` makes the choice. Both `china._groups` and `bchina._group_static` call it, so the per-draw and batch
  layers share the one rule. An absolute `<group>.M0` still wins (litho).
- **Which groups.** Only etch has a rate row, so the other groups keep their rules:
  - track has no customs line of its own (84862090 is every unnamed 8486.20 machine);
  - the HBM groups sit inside broader lines that cannot reach them (CU.md section 6);
  - litho keeps its absolute M0.
  - The counts' other lines with a pace of their own (CVD, PVD, thermal, implant, other etch and strip) have no model group. None is
    given a row.
- **Code default.** A config without the key reads `relative`. This keeps every backtest (smic, ymtc, lightsrc) and every registered
  run's config at the old rule, and none of them carries the key. The SMIC backtest's `etch.M0_rel` override (0.8 | 2 | 5) is B20's
  relative reading on SMIC's own lines, which the relative rule is written for. A test checks that the backtests carry no key.
- **`etch.M0_rel` stays.** It is read only under `relative`, and its note now says so. Its values are unchanged.
- **A coupling left in place, for the lead.** `china.fleet_shares` (`ai_inflow own`) still grows the AI fabs' share of every logic
  group, etch included, at lithography's rate `litho.M0 / litho.N_W0`.
  - That share comes from B20's scanner statistics: the AI fabs' share of immersion imports, and scanners diverted.
  - Etch's AI-fab share has no counterpart in the customs counts, so I left it as it was.
  - At the centrals the two rates are close: etch 0.033 a quarter, lithography 0.041.
  - The share's path depends on the rate only weakly, through `(fab + share x r x t) / (1 + r x t)`.

## 3. The new row: etch.rate_q = 0.024 | 0.033 | 0.05 a quarter (grade C)

The row is derived in evidence/tables/derivations.csv with method `computed`. The formula is checked against CU1-002's own numbers. The
row file is params/china_hillclimb_gr.csv.

- **Which line.** Plasma dry etch, 84862041. The model's etch group is plasma chambers and RF (china.subsystems etch). Other etch and
  strip (84862049) is wet etch and strip, which is not the group, so it is left out. Counting it would lower the rate: its own rate is
  0.09-0.14 a year.
- **Central, 0.033.** The model's t=0 is 2027Q1, and `<group>.N_W0` is the fleet acquired by then, built the way litho.N_W0 is (2026
  carried at its pace).
  - The 2026 pace is 1,052 x 12/8 = 1,578 a year.
  - The fleet acquired by 2027Q1 is 10,536 + 1,578 = 12,114.
  - The rate is 0.130 a year, which is 0.0326 a quarter, written 0.033.
- **High, 0.05.** The greatest window CU1-011 reads is 2023: 1,471 over the 7,376 imported in 2019-2023. That is 0.199 a year, 0.0499
  a quarter.
- **Low, 0.024.** This end holds the one judgement in the row. It is the central's pace over a fleet larger by four years at 2019's
  pace (4 x 1,094 = 4,376 tools). That gives 0.096 a year, 0.0239 a quarter. The four years stand for what the counts do not see:
  imports before 2019 that are still working, and the domestic etch tools in the t=0 fleet, on which etch.N_W0's capacity is
  calibrated. No evidence row bounds either.
- **Which way each caveat biases the rate** (written in the derivation's reason):

| Caveat | Effect on the fleet | Effect on the rate | Covered by |
|---|---|---|---|
| Imports before 2019 not counted | understated | overstated | low end |
| Domestic tools in the t=0 fleet not counted | understated | overstated | low end |
| Retirements not observed | overstated | understated | high end (small: 7 years of long-lived tools) |
| China-wide (every fab and node), not the ArFi fleet at Chinese-owned fabs | — | either way: foreign-owned fabs grow less, mature lines differ | both ends |
| New and used tools counted alike | both sides | about neutral | — |

- **Grade C.** The row computes from CU1-002 (A) and CU1-011 (C: a fleet proxy on China-wide counts). The generator gives the weakest,
  C.
- **Range rule.** This is a new row, so it has no prior range to narrow. Read as the old rule's ratio over the model's lithography
  rate (0.041 a quarter at the centrals), the range is 0.59 | 0.80 | 1.22. That lies inside etch.M0_rel's 0.3 | 1 | 2.

## 4. Before and after (400 draws, the run's sampler, seed 2027, baseline only; computed after the change)

These numbers are an ad hoc reading from the scratchpad, not a registered run. The canonical run is the lead's.

**Etch's baseline import pace, m0 / N_W0 a quarter:**

| | p05 | p25 | median | p75 | p95 | mean | sd | Pearson with litho's rate | Spearman |
|---|---|---|---|---|---|---|---|---|---|
| lithography's rate (litho.M0 / litho.N_W0) | 0.0282 | 0.0366 | 0.0441 | 0.0523 | 0.0641 | 0.0448 | | | |
| before (relative) | 0.0221 | 0.0326 | 0.0441 | 0.0598 | 0.0839 | 0.0481 | 0.0196 | 0.574 | 0.546 |
| after (own) | 0.0267 | 0.0303 | 0.0338 | 0.0377 | 0.0423 | 0.0342 | 0.0047 | 0.046 | 0.058 |

- **Size.** The median pace falls from 0.176 a year to 0.135.
- **Spread.** The spread is a quarter of what it was (sd 0.0196 to 0.0047).
- **Coupling.** The coupling to lithography is gone. What is left is sampling noise, since the two rows are drawn independently.

**The baseline, after / before, by quarter (q0 / q4 / q8 / q16 / q28 / q35):**

| | q0 | q4 | q8 | q16 | q28 | q35 |
|---|---|---|---|---|---|---|
| etch tools working / t=0, median, before | 1 | 1.201 | 1.501 | 2.222 | 3.395 | 4.043 |
| etch tools working / t=0, median, after | 1 | 1.154 | 1.380 | 1.928 | 2.832 | 3.364 |
| chip rate after / before, median | 1 | 0.987 | 0.978 | 0.990 | 0.993 | 1 |
| chip rate after / before, p05 | 1 | 0.851 | 0.741 | 0.655 | 0.622 | 0.616 |
| chip rate after / before, p95 | 1 | 1.040 | 1.080 | 1.146 | 1.187 | 1.204 |
| compute C after / before, median | 1 | 0.999 | 0.995 | 0.987 | 0.990 | 0.991 |

- **Median draw.** The baseline barely moves. Etch's fleet grows more slowly, but at the median etch rarely binds the logic chain.
- **Tails.** The tails move both ways:
  - the draws where the old rule drew etch's pace high (a high M0_rel times a high lithography rate) lose up to 38% of chip rate by
    the horizon;
  - the draws where it drew low gain up to 20%.
- **Central draw.** A2-sweeping's loss is smaller under the new default: d_china at q16 is -0.197, against -0.240 under relative, and at q20 -0.244 against -0.313. These are on test_model's
  pre-phase-2 settings, not the lead's.
  tests/test_model.py's used-compute mechanism test is now written on the relative rule (section 5).

## 5. Tests

- **tests/test_import_rate.py** (new, 7 cases):
  - the switch, the variant, the robustness set (config and plan), every chain variant at `relative`, the last chain step, the
    backtests without the key, and `etch.rate_q` as the only rate row with its values;
  - `relative` gives exactly the old formula for every group, on draws. Without the key it is relative too. `own` without a rate row
    equals `relative` through the whole of `_groups` (n0, M, A0, A_qualified);
  - `own` gives `rate_q x N_W0` for etch, and etch's imports scale by own/relative at every step. Every other group is unchanged bit for
    bit;
  - doubling litho.M0 leaves etch's imports unchanged under `own` and moves them under `relative`. Track's and hbm_tsv's imports still
    move under `own`;
  - batch equals per-draw bit for bit (U of every group and vintage, and H) under default, import_rate_relative and pullforward.
- **tests/test_batch_china.py:** "robustness import_rate_relative min" is added to the fast list.
- **tests/test_phase8b_chain.py:** the STEPS list gains "import rate". chain8b_svc and chain8b_fix046 now carry `import_rate:
  relative`, and the new chain8b_fix050 is `{import_rate: relative}`.
- **tests/test_fix050.py:**
  - FIX-050's chain step is now on chain8b_fix050 (GR's step is last). The test checks that step and that it runs `growth_basis total`.
  - chain8b_fix050 is excluded from the "every chain step at per_tool" loop, because it is FIX-050's own step.
- **tests/test_phase8_stb.py:** `import_rate_relative` joins OLD_VARIANTS, as HG added growth_per_tool.
- **tests/test_model.py::test_used_compute_is_an_extra_outcome_and_equals_installed_at_full_use** is now written on
  `import_rate_relative`.
  - It checks a mechanism (used compute absorbs part of the loss) on the central draw.
  - Under the new default, idle compute absorbs nearly all of the central draw's smaller A2-sweeping loss.
  - HG and phase 8b did the same for their draw-specific tests.
- **Not changed:** tests/test_phase8_sta.py's phase-7 reproduction. The run's config has no key, so it reads `relative`, and its
  params_used has no `etch.rate_q`.
- **Full fast suite** (`-m "not snapshot and not slow"`, -n 4): 711 passed, 9 skipped, 1 failed.
  - The failure is tests/test_phase8_voi.py::test_every_elicitation_target_has_a_question_and_every_question_asks_a_target. Four
    elicitation targets (west.nd_magnet.china_share, west.tungsten.alpha, ally.leakage.NL, west.gallium.supply_ratio0) have no
    question.
  - It reads only validation/results/elicitation_targets.csv and validation/elicitation/questionnaire.yaml, which this block does not
    touch, so the failure was already there.
  - The test run rewrote evidence/parquet/*, evidence/dictionary.yaml and docs/DATA_DICTIONARY.md. Those changes were reverted, as
    they are the lead's run outputs.
- **Snapshot tests** were not run. Snapshots of default-model outputs will move, and that is expected from this change only.

## 6. What the lead must do at merge

- **Ids.** I used D212 and D213; renumber on conflict. Both carry plan SHA eaa22064686c... (robustness_rule.specs gains
  `import_rate_relative` after `growth_per_tool`). Recompute it if another block also edits the plan's specs.
- **validation/robustness/spec_classes.csv:** regenerated (`python -m pipeline.validation.spec_classes --write`).
  `import_rate_relative` is superseded on evidence (D212 cites D-HC-07 and CU1 rows), which gives 68 live, 25 on evidence and 14 on
  judgement. Regenerate after merging the deviations.
- **Config merges.** configs/toy.yaml:
  - `*gr_old` is added to the 20 `chain7_*`, `chain8_*` and `chain8b_*` lines, after `*fix050_old`. A block that adds another anchor
    to the same lines will conflict textually; keep both.
  - New variant `chain8b_fix050`.
  - Phase 8b's chain: the FIX-050 step runs on chain8b_fix050, and the last step is `{step: import rate, variant: default, changes:
    [import rate]}`.
  - configs/phase8b_changes.yaml gains `import rate: [etch.rate_q, etch.M0_rel]`.
- **Parameter-table version:** 41af2c1b1aa3 (the new row and etch.M0_rel's note). Regenerate after merging other blocks' rows.
- **Canonical run and chain.** The chain's last step gives GR's effect on the relative delays on the same draws. Snapshot tests that pin
  default-model outputs will move: that is expected from this change only.
- **Rebuild the database** after merging (`python -m pipeline.evidence.build_db`).
- **Left for a later block:**
  - `china.fleet_shares` still uses lithography's rate for etch's AI-fab share (section 2).
  - The low end's four years before 2019 is a judgement. China's tool imports for 2015-2018 (Comtrade's HS6 848620 at least) would
    bound it. Those years are not in the raw layer, and the tariff lines for them need the premium key.
