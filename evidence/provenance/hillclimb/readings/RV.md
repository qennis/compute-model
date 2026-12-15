# Block RV: richer robustness verdicts (D-HC-11)

**What was done.** The plan's verdict (robust / in between / fragile over every spec, bottleneck rule and slice) is unchanged and
still comes first everywhere. Five readings now sit beside it. All five are computed from the robustness table alone (model.verdicts),
with no model run:
- robust false;
- verdicts per certification scenario;
- the binding specs of each fragile claim;
- the live-set column;
- the robust floor of each size cell.

The p6robust step writes them to `ROBUSTNESS_VERDICTS.csv` and `ROBUSTNESS_FLOORS.csv` beside `ROBUSTNESS.csv`, whose columns are
unchanged. The model card and the report show them after the full-set verdict. Every spec is classified in
`validation/robustness/spec_classes.csv` (pipeline.validation.spec_classes), and a test checks that every spec has a class. The
reporting change is deviation D209 (plan SHA 02415dc0…).

## What each reading is
- **Robust false.** The claim holds in at most 1 - robust_share (10%) of draws under every spec and bottleneck rule. A share exactly at
  0.1 (100 of 1,000 draws) counts. The column `reading` is the verdict with "robust false" in place of fragile where it applies; the
  column `verdict` is untouched.
- **Per certification scenario.** The plan's rule is applied to the specs run under each scenario. The scenario comes from the
  config: a cert_* variant's `cert_scenario`, else the model's default, C-B-fast.
  - The C-B-fast set has 99 specs: every spec except the cert ones, including the slices p_low, p_high and smic_op_litho.
  - Each other scenario has only its own spec, under the three bottleneck rules: cert_CA (with cert_CA_mirror from the next run on),
    cert_CBslow, cert_CBpartial, cert_none. These run at the default structure and the lead slice, because that is all the run has
    under them. Their verdicts therefore rest on far fewer specs, and the reports say so.
  - cert_legacy (phase 8's rule) is not a scenario, so it is in no condition.
- **Binding specs.** For each fragile claim, every spec under which it holds in under 70% of draws, using that spec's lowest
  bottleneck rule, lowest share first. `fragile_at_default` marks claims that are already fragile under the default spec.
- **Robust floor.** For each cell (measure, pair, quarter) and each set (full, each scenario, live):
  - the largest threshold X at which "relative delay > X months" is robust;
  - the smallest X at which it is robust false (the delay stays at or under X). The brief says "the largest it clears as
    robust-false". Robust false gets easier as X grows, so the informative bound is the smallest such X, and that is what is
    reported.
  - `binding_above`: the three specs with the lowest share at the first threshold above the floor (full set).

  Headline cells are the phase6.report.headline pairs on installed compute that have size claims: M TC, M-fold TCf, M-full TC and
  M-full-fold TCf.
- **Live set.** The plan's rule without the specs superseded on evidence. It is information, not the gate.

## Spec classification (mechanical; the rules are in pipeline/validation/spec_classes.py)
The rules read the spec's own clause in deviations.yaml and its own comment in configs/toy.yaml `variants`.
- **Superseded:** the clause or comment says the spec was "replaced", is the "rule before" or an "old rule", or is "<phase n / Qn>'s
  rule" (for comments, also "undone").
- **Not superseded:** the deviation that made the variant says the default did not change ("default, unchanged", "not a default", "the
  default and the rule before"). This overrides the line above.
- **On evidence:** the deviation that records the replacement cites a handoff (or a handoff question Qn), an evidence id or grade, a
  FIX entry or a D-HC decision, and was not settled by a debate.
- **On judgement:** any other replacement.

Result for the 106 specs of the plan:

| Class | Count | Specs |
|---|---|---|
| Live | 68 | the rest |
| Superseded on evidence | 24 | hbm_lever, import_qual_arrival, idle_one_pool, realloc_hbm_yield_off, import_qual_all, fold_timing_single, fold_uncapped, stock_all, fu_1k, fu_10k, retire_lifetime, stock_even, nonfab_growth_single, licensed_cap_off, rented_rule_none, rented_termination_off, hbm_kr_sg_off, process_node_x_rows, kr_sg_mirror_only, bond_head_kr_sg, cert_legacy, service_reach_broad, cert_CA_mirror, growth_per_tool |
| Superseded on judgement (stay live) | 14 | spec_v1, memory_hbm_only, eta_stock, fixed_life, west_no_soften_cap, west_gate_constant, nonfab_merged, west_no_nodes, leak_all, service_all_vendors, tool_vendors_lever, west_outbid_market, west_soften_line, draws_uniform |

The canonical run has 22 of the 24 superseded on evidence. It predates cert_CA_mirror and growth_per_tool.

Where the rules part from a plain reading of the group comments:
- **Rule 2 keeps four specs live** even though a robustness-set deviation lists them among "the rules ... replaced":
  - nl_joint_sensitivity: D146, "default, unchanged";
  - stock_idc_high: D156, "A variant (not a default)";
  - hbm_backend_uncut: D160, "chain (default, unchanged)";
  - stock_in_china: D180.
- **fu_1k and fu_10k are superseded on evidence.** D158 says so, but they are the other values of D149's new switch, whose default
  T2k is Q4's central.
- **hbm_lever is superseded on evidence** through D132 ("re-centred on B21 (grade C)").
- **draws_uniform is on judgement.** D136 is Quinn's decision 6 on a matter of method, and debate 1 makes the same concession.

Each row of the table gives the deviation, the clause read and the evidence markers.

## Counts on p6-8b51de7f305a (2,072 claims, 104 specs × 3 bottleneck rules), from its ROBUSTNESS.csv
| Set | Robust | Robust false | In between | Fragile (not robust false) |
|---|---|---|---|---|
| **Full set (the gate)** | **28** | **245** | **24** | **1,775** (2,020 fragile in all) |
| C-B-fast (99 specs, every slice) | 34 | 251 | 39 | 1,748 |
| C-A (cert_CA only) | 195 | 1,336 | 137 | 404 |
| C-B-slow (cert_CBslow only) | 173 | 1,427 | 111 | 361 |
| C-B-partial (cert_CBpartial only) | 132 | 1,437 | 97 | 406 |
| C-none (cert_none only) | 64 | 1,776 | 41 | 191 |
| Live set (82 specs) | 28 | 245 | 24 | 1,775 |

- **The full-set verdicts equal ROBUSTNESS.csv's**, claim by claim (tested).
- **273 robust statements** (28 + 245): debate 1's count.
- **The live set moves no verdict**, as both sides of debate 1 found.
- **All 28 robust claims are about the Japan question or the Japanese lever.** No size claim on the relative delay is robust in the
  full set, in the C-B-fast set or in the live set: 0 of 273 cells has a robust floor.

### Binding specs
Of the 2,020 fragile claims, 1,710 are fragile under the default spec itself. For the other 310, the lowest binding spec is:
- cert_none: 215 claims;
- mechanisms_all: 92;
- spec_v1: 3.

The sole binding spec of a claim is cert_none for 17 claims, mechanisms_all for 4 and spec_v1 for 1. The headline cells:

| Claim (installed compute, > 1 month) | Verdict | Smallest share | Binding specs, lowest first |
|---|---|---|---|
| 16q, M TC (hold, none) | fragile | 0.40 | mechanisms_all 0.40; cert_none 0.41; idle_tools 0.49; idle_one_pool 0.55 |
| 28q, M TC | in between | 0.74 | (not fragile); next threshold bound by cert_none 0.74, mechanisms_all 0.85, idle_tools 0.89 |
| 16q, M-fold TCf | fragile | 0.37 | cert_none 0.37; mechanisms_all 0.40; idle_tools 0.48; idle_one_pool 0.55 |
| 28q, M-fold TCf | fragile | 0.70 (0.696) | cert_none 0.70 |
| 16q, M-full TC | fragile | 0.00 | cert_none 0.00; cert_CBpartial 0.01; cert_CBslow 0.01; power_stock 0.03; mechanisms_all 0.03; … (fragile at the default) |
| 28q, M-full TC | fragile | 0.00 | cert_none 0.00; cert_CBpartial 0.05; mechanisms_all 0.12; … (fragile at the default) |

### Robust floors of the headline cells (16 and 28 quarters)
"> X": robust over X months. "not > Y": robust false at Y. "none": no threshold robust.

| Pair | q | Full set | C-B-fast | C-A | C-B-partial | C-B-slow | C-none | Live |
|---|---|---|---|---|---|---|---|---|
| M TC | 16 | none | none | > 1; not > 18 | none; not > 12 | > 1; not > 12 | none; not > 6 | none |
| M TC | 28 | none | none | > 12 | > 3; not > 36 | > 12; not > 36 | none; not > 12 | none |
| M-fold TCf | 16 | none | none | > 1; not > 18 | none; not > 12 | > 1; not > 12 | none; not > 3 | none |
| M-fold TCf | 28 | none | none | > 12 | > 3; not > 36 | > 12; not > 36 | none; not > 12 | none |
| M-full TC | 16 | none | none | none; not > 3 | none; not > 1 | none; not > 1 | none; not > 1 | none |
| M-full TC | 28 | none | none | none; not > 6 | none; not > 1 | none; not > 6 | none; not > 1 | none |
| M-full-fold TCf | 16 | none | none | none; not > 3 | none; not > 1 | none; not > 1 | none; not > 1 | none |
| M-full-fold TCf | 28 | none | none | none; not > 6 | none; not > 1 | none; not > 6 | none; not > 1 | none |

Over all 28 headline cells (every claim quarter):
- the full set has no robust floor and 9 robust-false ceilings. Examples: M TC at 4q "not > 24"; M-full TC at 8q "not > 12" and at
  12q "not > 36";
- C-A has 8 floors, C-B-slow 8, C-B-partial 6 and C-none 0.

The per-scenario floors are a reading from one spec at the lead slice. They are not the gate.

## Before and after
No value moved:
- ROBUSTNESS.csv, its columns and its verdicts are unchanged;
- the model's code paths change only in where the verdict rule lives: model.phase2.robustness now calls model.verdicts.rule, which
  computes the same expression;
- the spec set, the shares and the plan's definitions are unchanged.

What is new:
- two output files in the p6robust step;
- the database table `spec_classes` and the views `robustness_verdicts` and `robustness_floors`;
- a block in the model card and the report.

## What the lead must do at merge
- Renumber D209 if another block took it. The plan SHA in D209 is that of this branch's analysis_plan.yaml; recompute it if the
  plan merges with another change.
- After merging, run `python -m pipeline.validation.spec_classes`, which exits 1 if the table is out of date, and test_verdicts. Any
  block that adds a robustness spec or a deviation naming one must regenerate the table: `python -m pipeline.validation.spec_classes
  --write`.
- The next canonical run writes ROBUSTNESS_VERDICTS.csv and ROBUSTNESS_FLOORS.csv. Until then the card and the report compute the same
  tables from the canonical run's ROBUSTNESS.csv and config.yaml (model.verdicts.from_run). To put the files into the current run's
  folder, run `python -m model.verdicts runs/p6-8b51de7f305a`. I did not write into that folder.
- Rebuild the database and regenerate `evidence/dictionary.yaml` and `docs/DATA_DICTIONARY.md` (pipeline.evidence.dictionary needs the
  database for the columns, so I did not regenerate them). Then regenerate docs/MODEL_CARD.md and the report.
- pipeline.runs.compare now lists the two new files under the p6robust step. A reproduction against a run without them reports them as
  new files.
- Point 4 of D-HC-11 (the decision brief) and point 3 (exit tests) belong to other blocks. The binding specs and floors here are their
  inputs.
