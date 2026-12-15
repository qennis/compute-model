# QV9: the elicitation questionnaire re-selected on the round-7 canonical run (version 9)

`make reproduce` on the round-7 canonical run `runs/p6-430f212b9155` rebuilt `validation/results/worth_learning.csv` (now with
`tied_to`: a row tied to another scores 0 and is never a target) and, from it, `validation/results/elicitation_targets.csv`. The
rule selected seven targets with no question (`hbm_thin.wheel_blade.cover_months`, `hbm_thin.wheel_blade.dom_share_end`,
`etch.sic_ring.dom_share_end`, `west.nd_magnet.supply_own`, `west.gallium.supply_growth`, `west.nd_magnet.supply_growth`,
`track.A_rel_start`) and dropped seven of version 8's (T45, T46, T47, T51, T54, T55, T56), so
`tests/test_phase8_voi.py::test_every_elicitation_target_has_a_question_and_every_question_asks_a_target` failed on main. Done as
QV5 to QV8 did (`docs/evkit/readings/QV5.md`, `docs/hillclimb/readings/QV6.md`, `QV7.md`, `QV8.md`). No parameter, derivation,
evidence row, model code or value-of-information code changed.

## Observability judgement (`selection.not_observable`)

Each candidate read from its parameter note (`params/`), its derivation (`evidence/tables/derivations.csv`) and the model code that
reads it, with QV5 to QV8's rule: a row the model multiplies by, or normalises against, another ranged row has no scale of its own.
**No new call of not observable**: all seven new candidates are observable, so the selection stops at rank 23, as the CSV the
canonical run wrote already had it. `elicitation_targets.csv` was regenerated with `python -m pipeline.validation.elicitation_targets`
(not by hand); only its `question_id` column changed.

| rank | parameter | voi_score | call | reason |
|---|---|---|---|---|
| 1 | `hbm_thin.wheel_blade.cover_months` | 0.147 | observable (new, T57) | Block CS's own row (D226, `model.consumable_cover: own`, the default): `model.core.cover_months` reads it in place of `stock.cover_months x cover_scale`, and `_parts` sets the part's pool to it / 12 x the use per slot a year at full use; the baseline refills the pool to that target. The months of stock the HBM back end keeps, a quantity with its own scale. Asked just before the controls (cut start central 2027Q3). |
| 2 | `west.nd_magnet.exposure` | 0.132 | observable (kept, T53) | |
| 3 | `hbm.headroom` | 0.107 | not observable (stays) | Version 7's call; D-HC-20. |
| 5 | `etch.headroom` | 0.075 | observable (kept, T26) | |
| 6 | `hbm_thin.wheel_blade.dom_share_end` | 0.070 | observable (new, T58) | `_parts`: `dom_share = ramp(year, dom_start_yr, dom_end_yr, dom_share0, dom_share_end)`; in the baseline Chinese makers supply `dom_share` of the wheels and blades bought (`a = dom_share x (use - repairs)`), imports the rest. A share of a flow; `dom_share0` is fixed at 0, so nothing ranged multiplies it. The ramp's years are separate rows, so the question asks the level once growth stops, without new controls (as T56 asked its ramp). |
| 7 | `etch.sic_ring.dom_share_end` | 0.064 | observable (new, T59) | As rank 6, for the SiC focus and edge rings of the AI fabs' etch tools. Under `japan_items` (default) the part covers the `etch.sic_ring.jp_share` of tools whose rings come from Japan; the Chinese share applies alike within that slice, so the question asks the share of all the rings these tools use. |
| 10 | `litho.gen_spares.cover_scale` | 0.053 | not observable (stays) | Version 8's call (no `cover_months` row for this part, so it is still a multiplier on `stock.cover_months`). |
| 12 | `hbm_thin.tau_D_rel` | 0.051 | observable (kept, T50) | |
| 13 | `west.nd_magnet.supply_own` | 0.050 | observable (new, T60) | Block SO's own row (D224, `model.nd_magnet_supply: own`): `_sites` sets `ratio = west.nd_magnet.supply_own` alone (the default `west_gate_spare: own` does no netting against other inputs), capacity = ratio x baseline demand x growth. The whole supply, all origins, over demand, as every `supply_own` row (battery: world cell capacity over demand); the Chinese part is `china_share`'s. Asked as the world's sintered NdFeB capacity over demand at the start of 2027. Under `west_floor: unsourced` a value below 1 means no spare, which the question's "1 means no spare" matches at its low end. |
| 14 | `west.gallium.supply_growth` | 0.046 | observable (new, T61) | `_sites`: capacity = ratio x demand0 x (1 + supply_growth)^t, t in quarters. The level (`west.supply_slack x west.gallium.supply_ratio0`) stays not observable, but both its factors are constant in time, so the growth of the product is this row alone: a rate with its own scale. All origins, so asked as the world's gallium supply capacity's growth, 2027 to 2035 (the horizon), without controls beyond today's (China's are in the baseline: `west.gallium.pre_cut`). Asked per quarter, as the row is, with the yearly equivalent in the text. |
| 20 | `west.nd_magnet.supply_growth` | 0.040 | observable (new, T62) | As rank 14, on T60's level; the question says nothing of the level. |
| 23 | `track.A_rel_start` | 0.038 | observable (new, T63) | `_groups`: `a0 = m0 x ramp(quarters, 0, A_ramp_q, A_rel_start, A_rel_end) x A_scale` (`A_scale` 1, fixed): Chinese-made track deliveries over the baseline import pace at 2027Q1, a ratio with its own scale (as T56 asked hbm_bond's ramp). The model's tracks are one per immersion scanner line (`track.N_W0` = `litho.N_W0`), so the question asks about the ArF immersion lines of Chinese-owned fabs, before the controls, and says so. |

Ranks 4, 8, 9, 11, 15 to 19, 21 and 22 are not judgements (transformation or bounding) and are not eligible. The two rows replaced by
own rows, `hbm_thin.wheel_blade.cover_scale` and `west.nd_magnet.supply_ratio0`, are unread under the defaults, tied to their own
rows and score 0 (not in the first 23); they stay on `not_observable` (still true under the variants that read them), each with a
sentence added naming the row that now replaces it (T57, T60).

## Targets (version 9)

| rank | voi_score | parameter | id | module | current_range |
|---|---|---|---|---|---|
| 1 | 0.1466 | `hbm_thin.wheel_blade.cover_months` | T57 (new) | equipment | 2.4, 9.8, 51 (log) |
| 2 | 0.1323 | `west.nd_magnet.exposure` | T53 (kept, version 8) | west | 0.05, 0.41, 0.95 |
| 5 | 0.0750 | `etch.headroom` | T26 (kept, version 3) | equipment | 0.45, 0.75, 1.6 |
| 6 | 0.0705 | `hbm_thin.wheel_blade.dom_share_end` | T58 (new) | equipment | 0, 0, 1 |
| 7 | 0.0643 | `etch.sic_ring.dom_share_end` | T59 (new) | equipment | 0, 0.5, 1 |
| 12 | 0.0509 | `hbm_thin.tau_D_rel` | T50 (kept, version 7) | equipment | 0.2, 0.5, 1 |
| 13 | 0.0498 | `west.nd_magnet.supply_own` | T60 (new) | west | 0.62, 1.5, 4.2 |
| 14 | 0.0458 | `west.gallium.supply_growth` | T61 (new) | west | 0.02, 0.03, 0.06 |
| 20 | 0.0404 | `west.nd_magnet.supply_growth` | T62 (new) | west | 0.02, 0.03, 0.06 |
| 23 | 0.0375 | `track.A_rel_start` | T63 (new) | equipment | 0.03, 0.09, 0.2 |

Before/after: version 8's targets were T53, T26, T46, T45, T47, T50, T51, T54, T55, T56; version 9's are T57, T53, T26, T58, T59,
T50, T60, T61, T62, T63. Retired: T45, T46, T47, T51, T54, T55, T56 (ids not reused). On this run their parameters rank 28
(`hbm_thin.wheel_blade.delta_q`, T45), 29 (`alpha`, T46) and 27 (`hbm_bond.bond_head.pi`, T51); the other four (T47, T54, T55,
T56) score 0 (ranks 532, 426, 397, 277). Kept questions are identical
in the YAML (checked by loading old and new: id, module, parameter, text, unit, scale, current_range); T53's comment now cites
D-HC-24. Every `current_range` matches `params/` (T57 and T60 at the D-HC-27 values). Seeds (S1-S20), modules and the scenario are
unchanged. Status stays "draft, not sent"; version 9.

## Panel fit per module

**Equipment module (6 targets, 12 seeds S1-S12; 18 questions).** T26 (etch over litho capacity), T50 (Chinese HBM grinder/saw
throughput), T57 (months of HBM wheels and blades in stock), T58 (Chinese share of HBM wheels and blades without a cut), T59 (Chinese
share of SiC etch rings without a cut), T63 (Chinese-made over imported tracks on immersion lines, early 2027). All six are about
China's tools, their consumables and their makers: the pool's field. Version 8's legal question (T47) is gone, so no export-control
practitioner is needed and D-HC-20's rule lapses. T50, T57 and T58 want HBM thinning/dicing knowledge (DISCO, Accretech, their
distributors, Chinese wheel and blade makers); T59 an etch-consumables person (Lam/TEL field service, CoorsTek, Tokai Carbon, Chinese
ring makers); T63 someone who knows lithography tracks in China (TEL, Kingsemi). The protocol now asks for these in place of the
bonding and light-source people version 8 wanted. Calibration: seeds S9-S12 (China's etch and CVD tool imports; Camtek's and Nova's
China shares) are the nearest; no seed is about consumables, so T57-T59 calibrate on tool seeds only. Fit: six of six in the seeds'
field broadly, as good as version 8's best.

**West module (4 targets, 8 seeds S13-S20; 12 questions).** T53 (share of cooling on NdFeB), T60 (world sintered NdFeB capacity over
demand), T62 (its growth to 2035), T61 (world gallium supply capacity's growth to 2035). T60 and T62 are magnet-market questions that
the magnet supply-chain experts and the four magnet seeds (S13-S16: China's magnet exports, US NdFeB imports, NdPr price, MP's NdPr
output) fit closely, better than T53 does. T53 stays a cooling-equipment question, scored with equal weights (D-HC-24). **T61 is
outside both of the module's fields** (magnets, power): gallium is a minor metal refined almost wholly in China. No West seed is about
gallium (S8, China's 2024 gallium exports, is an equipment seed). Applied the rule D-HC-14 set for tungsten's T43: T61 is scored with
the equal-weight decision maker until a gallium seed is written in the West module (recorded in T61's comment and in the protocol).
The four power seeds (S17-S20) are still not needed by any target.

## For the lead

1. **T61's equal-weight rule.** I applied D-HC-14's tungsten rule to gallium by analogy (and wrote D-HC-24's rule for T53 into its
   comment and the protocol). If the lead wants it recorded as a decision, it is a one-line addition to `docs/hillclimb/DECISIONS.md`
   (not edited here). The cheaper fix is a West gallium seed (e.g. US 2025 gallium imports from the USGS MCS 2026, captured with
   evkit) or one minor-metals expert; both are panel decisions.
2. **T63 against its derivation.** `track.A_rel_start`'s derivation reads Kingsemi's 7.9% share of all Chinese track purchases
   (B12-041, as s / (1 - s) = 0.086), but the model's track group is one track per immersion scanner line, and `track.A_rel_end`'s
   note says Kingsemi's immersion track was still in verification. The question asks the model's quantity (immersion lines), so an
   expert's answer may well sit below the derivation's central. A derivation question for the parameter's owner, not this block's
   (no parameter changed).
3. **T58's range** is 0 | 0 | 1 (central at the low end; the overnight cycle reverted a 0.25 central). An elicitation centred above 0
   would move it far; nothing to do now.
4. **Policy-share-only targets.** As in QV8, nearly all the new targets' value is policy share (claims share above 0.01 only for
   T26 and T59). QV5's point 4 (small compound-decision EVPI, so the policy share may be partly regression noise) applies.
5. **Growth questions' unit.** T61 and T62 are asked per quarter, as the rows are, with the yearly equivalent written into the text
   and the unit; the answers map one-to-one to the rows.
6. **A failing test on main, not this block's.** `tests/test_model.py::test_infinite_stocks_without_tool_cuts_leave_china_unchanged`
   fails (scenario A3) with or without this block's change, which touches no model, parameter or config file. The test makes stocks
   infinite by setting `stock.cover_months` to 1e9, but since block CS (D226, `model.consumable_cover: own`) the part
   `hbm_thin.wheel_blade` reads its own `hbm_thin.wheel_blade.cover_months`, so its stock stays finite. The likely fix is to set
   every `<part>.cover_months` row to 1e9 in the test's overrides as well (CS's or the lead's).

## Files

- `validation/elicitation/questionnaire.yaml`: version 9 (header note, `selection.targets` text, two `not_observable` reasons
  extended, target questions T57-T63 new; T53, T26, T50 unchanged).
- `validation/results/elicitation_targets.csv`: regenerated by the module (23 rows; 10 targets, every one asked, no question for a
  non-target).
- Experts' copies rebuilt (`python -m pipeline.validation.elicitation_package build`): equipment 18 questions (12 seeds), West 12
  (8 seeds): `docs/elicitation/questionnaire_for_experts.md`, `questionnaire_for_experts_west.md`, both answer sheets (row counts
  changed: equipment 21 to 18, West 9 to 12) and `validation/elicitation/question_key.csv`, `question_key_west.csv` (codes
  reshuffled as the builder does).
- `docs/elicitation/protocol.md` brought to version 9 (run, targets, skips, counts, pool, D-HC-24 for T53, the gallium rule for T61).
- `evidence/parquet/elicitation_targets.parquet` rebuilt (`pipeline.derivations.generate --write`, `pipeline.evidence.parameters_table`,
  `pipeline.evidence.build_db`); the other parquet files it touched (`reproduction`, `runs`, `smic_backtest_scores`, and untracked
  `calibration_promotion`, `calibration_weights`, `headline_calibrated`, `spec_classes`) were restored or removed: they differ only
  because the worktree lacks the main checkout's run folders.
- `tests/test_validation.py`: the West module test now expects T53, T60, T61 and T62 (it still asserts that the West module holds
  exactly the `west.*` targets).

## What the lead does at merge

Nothing beyond the merge: no deviation, no FIX entry (no model, parameter, plan or VOI change). Optionally record the T61 rule (point
1). Rebuilding the database on main refreshes `elicitation_targets` from the CSV. Nothing was sent.
