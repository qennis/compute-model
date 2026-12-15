# QV7: the elicitation questionnaire re-selected on the round-3 canonical run (version 7)

`make reproduce` on the round-3 canonical run `runs/p6-02e25a9d3a50` rebuilt `validation/results/worth_learning.csv`, now with every
copula group's factor held fixed (D-HC-14: `china_soften`, `west_adjust`, `ally`, `fold`). From it the module rebuilt
`validation/results/elicitation_targets.csv`. The rule selected nine targets with no question (`hbm_thin.wheel_blade.cover_scale`,
`west.nd_magnet.supply_ratio0`, `hbm.headroom`, `hbm_thin.wheel_blade.alpha`, `reach.us.a5_us`, `reach.cur.us_firm_nonus`,
`hbm_bond.tau_D_rel`, and below them) and dropped seven of version 6's, so
`tests/test_phase8_voi.py::test_every_elicitation_target_has_a_question_and_every_question_asks_a_target` failed. Done as QV5 and QV6
did (`docs/evkit/readings/QV5.md`, `docs/hillclimb/readings/QV6.md`). No parameter, derivation, evidence row, model code or
value-of-information code changed.

## Observability judgement (`selection.not_observable`)

Each candidate read from its parameter note (`params/`), its derivation (`evidence/tables/derivations.csv`) and the model code
that reads it. Five new calls of not observable, which moved the selection down the ranking to rank 30;
`elicitation_targets.csv` regenerated with `python -m pipeline.validation.elicitation_targets` (not by hand) until every target was
observable and asked. The rule QV5 and QV6 applied (`reach.w.us.us_firm`, `west.gallium.supply_ratio0`) is applied the same way:
a row that the model multiplies by, or normalises against, another ranged row has no scale of its own, and an expert's answer about
the observable quantity fixes only the product.

| rank | parameter | call | reason |
|---|---|---|---|
| 1 | `west.nd_magnet.china_share` | observable (kept, T42) | Version 6's call; the question asks the observable product, as before. If block MG decomposes the row, T42 still asks the product (the brief). |
| 3 | `hbm_thin.wheel_blade.cover_scale` | **not observable** | A multiplier on the common `stock.cover_months` (6 to 24, shared by every part): `model/china.py`, `_parts`, `pool_per_slot = stock.cover_months x cover_scale / 12 x ...`. The observable quantity (months of wheels and blades in stock) is the product; the derivation itself reads B12-076's 12 months as 1 at the common cover's central. |
| 4 | `etch.headroom` | observable (kept, T26) | Read alone (the etch group has no `headroom_scale` or `slack`). |
| 6 | `west.nd_magnet.supply_ratio0` | **not observable** | As `west.gallium.supply_ratio0`: `model/west.py` `ratio = west.supply_slack x supply_ratio0` under the default `west_mode: sites`; the default `west_supply: own_gate` replaces this only for an input with a `west.<j>.supply_own` row, and `nd_magnet` has none. |
| 7 | `hbm.headroom` | **not observable** | The common factor of the five HBM steps: `model/china.py`, `_groups`: `headroom = <step>.headroom x hbm.headroom` (`headroom_scale` in `configs/toy.yaml`), each step multiplier 0.6 to 1.8, central 1. The chain's capacity over logic at t=0 is `hbm.headroom x min(step multipliers)`, any step's is `hbm.headroom x` its own; neither fixes this row alone. The roles of factor and multiplier are reversed from gallium's, the logic is the same. (Its note calls it "capacity of the HBM chain over logic output", but the model does not read it as that.) |
| 8 | `hbm_thin.wheel_blade.delta_q` | observable (kept, T45) | Version 6's call. |
| 9 | `hbm_thin.wheel_blade.alpha` | observable | `a_path = a0 + alpha x lagged(shortfall, delta_q)` (`_parts`): the share of the lost imports that extra Chinese supply replaces after the lag. A share of a physical flow, asked as version 2's T15 and T16 asked their alphas. Measure: with `china_soften`'s factor held fixed. |
| 11 | `reach.us.a5_us` | observable | A cell of the servicing reach table (`model/reach.py`), read on its own 0-1 scale (unlike the `reach.w.*` weights, which are normalised): the share of the servicing of US-made tools at Chinese-owned fabs by US persons employed by A:5/A:6 firms (US citizens at ASML, TEL) that the bill's licence requirement with a denial policy covers. The range averages over contested legal readings, but the quantity itself is a share of a defined flow conditional on a stated control, as `ally.leakage.NL` (T44) was; once the bill is applied it is a matter of record. |
| 12 | `reach.cur.us_firm_nonus` | observable | The same table's cell for non-US staff of US firms (mostly Chinese nationals at AMAT/Lam/KLA China subsidiaries) under today's EAR. It enters only today's coverage B (`base()`, `f = (R - B) / (1 - B)`; not fab-specific, so it counts in B on the US lever). A quantity of today's rules: the question says it is not about the scenario. |
| 15 | `hbm_depo.depo_kit.k` | not observable (stays) | Version 5's call. |
| 20 | `hbm_bond.tau_D_rel` | observable | Version 5's T38 (retired in version 6). `tau_D = tau_W x tau_D_rel` (`_groups`); block NT's definition in the note matches T38's text (good stacks per day of a Chinese bonder over an imported one). Asked with T38's text under a new id, as QV5 did for T25 / T39. |
| 21 | `hbm_thin.tau_D_rel` | observable | The same ratio for the thinning step's grinders and dicing saws. New text in T38's form. |
| 23 | `realloc.consumables.ceiling` | **not observable** | A bound on a step of the model's own reallocation algorithm: `allocate` applies `min(realloc.parts.ceiling, realloc.consumables.ceiling) x need` to one combined parts-and-consumables channel, after the idle and mix channels have taken theirs; the note calls it a placeholder ("1 is no ceiling"). What an expert could observe (how much of the AI fabs' shortfall diverted parts and consumables could fill) does not fix it alone. |
| 25 | `west.gallium.supply_ratio0` | not observable (stays) | Version 6's call. |
| 27 | `hbm_bond.bond_head.pi` | observable | The share of failures the shared pool of spares can serve (`_parts`, `pi`; the rest need dedicated spares), asked as version 3's T23 asked `etch.esc.pi`. |
| 28 | `litho.light_src.cover_scale` | **not observable** | As `hbm_thin.wheel_blade.cover_scale` (its note: "part-specific multiplier on stock.cover_months"). |
| 30 | `service.hbm.cover_growth_q` | observable | Version 2's T13 (retired). `cover = service.hbm.cover + cover_growth_q x quarters since the cut`, up to `cover_max` (1): T13's text describes exactly that. Asked with T13's text under a new id. Measure: with `china_soften`'s factor held fixed. |

Ranks 2, 5, 10, 13, 14, 16 to 19, 22, 24, 26 and 29 are not judgements of grade C, D or none (transformation, bounding, or grade B)
and are not eligible. `not_observable` now holds nine: `conv.gamma`, `reach.w.us.us_firm`, `hbm_depo.depo_kit.k`,
`west.gallium.supply_ratio0`, and the five new ones.

## Targets (version 7)

| rank | voi_score | parameter | id | module | current_range |
|---|---|---|---|---|---|
| 1 | 0.0986 | `west.nd_magnet.china_share` | T42 (kept, version 6) | west | 0.05, 0.35, 0.8 |
| 4 | 0.0654 | `etch.headroom` | T26 (kept, version 3) | equipment | 0.45, 0.75, 1.6 |
| 8 | 0.0430 | `hbm_thin.wheel_blade.delta_q` (china_soften factor fixed) | T45 (kept, version 6) | equipment | 2, 6, 16 (log) |
| 9 | 0.0423 | `hbm_thin.wheel_blade.alpha` (china_soften factor fixed) | T46 (new) | equipment | 0, 0.3, 1.0 |
| 11 | 0.0272 | `reach.us.a5_us` | T47 (new) | equipment | 0, 0.3, 1 |
| 12 | 0.0237 | `reach.cur.us_firm_nonus` | T48 (new) | equipment | 0.2, 0.4, 0.6 |
| 20 | 0.0158 | `hbm_bond.tau_D_rel` | T49 (new id, T38's text) | equipment | 0.2, 0.5, 1 |
| 21 | 0.0155 | `hbm_thin.tau_D_rel` | T50 (new) | equipment | 0.2, 0.5, 1 |
| 27 | 0.0139 | `hbm_bond.bond_head.pi` | T51 (new) | equipment | 0.2, 1, 1 |
| 30 | 0.0135 | `service.hbm.cover_growth_q` (china_soften factor fixed) | T52 (new id, T13's text) | equipment | 0, 0.03, 0.1 |

Before/after: version 6's targets were T26, T42, T34, T30, T11, T35, T43, T44, T40, T45; version 7's are T42, T26, T45, T46, T47,
T48, T49, T50, T51, T52. Retired: T34 (`west.src_flex_lag_q`, now rank 46), T30 (`etch.A_ramp_q`, 226, score 0), T11
(`litho.light_src.delta_q`, 50), T35 (`west.nd_magnet.soften_full_q`, 47), T43 (`west.tungsten.alpha`, 944, score 0 with
west_adjust's factor fixed), T44 (`ally.leakage.NL`, 100, score 0 now that the ally factor is held fixed: D-HC-14 removed exactly
the partner signal QV6's point 3 suspected), T40 (`hbm_metro.sensor_module.omega_q`, 341, score 0); ids not reused. Kept questions
are byte-identical in the YAML (checked by parsing: id, module, parameter, text, unit, scale, current_range); only their rank
comments changed. Every `current_range` was checked against `params/`: all ten match. Seeds (S1-S20), modules and the scenario
are unchanged. Status stays "draft, not sent".

Every new target is selected on its policy share, not its claims share (policy shares 0.03 to 0.085; claims above noise only for
`reach.us.a5_us`, 0.012). QV5's point 4 (a small compound-decision EVPI, so a policy share may be partly regression noise) applies
to all seven.

## Panel fit per module

**Equipment module (9 targets, 12 seeds S1-S12; 21 questions).**
- T26 (etch over litho capacity): the pool's core field; seeds S9 and S10 (China's dry-etch and CVD tool imports) and S3 calibrate it.
- T45, T46 (HBM thinning wheels and blades: lag and share replaced), T50 (Chinese grinders and saws against DISCO's), T49 (Chinese
  bonders against imported ones), T51 (bond-head spares pooling), T52 (growth of non-OEM servicing of the HBM back end): six HBM
  back-end questions. They want the HBM back-end experts the protocol already asks for, now weighted to bonding (Hanmi, ASMPT,
  Besi, SEMES staff; their field-service engineers for T51) and thinning/dicing (DISCO, Accretech; consumables distributors for
  T46). The pool's metrology people (KLA, Onto, Camtek), needed for version 6's T40, are no longer needed. Seeds S11 and S12
  (Camtek's and Nova's China shares) are the nearest calibration; none is about bonding or thinning.
- T47, T48 (how far US export-control law reaches servicing in China, under the bill and today): **outside the seeds' field**.
  They want one or two export-control practitioners (toolmakers' trade-compliance staff, or counsel who advise them); field-service
  engineers know the practice (which jobs need controlled parts) but not the legal reading. No seed is about export-control law or
  licensing; calibration from tool-market seeds transfers only loosely. S1 and S2 (ASML's China share and staff) are the nearest.
- Fit: seven of nine targets in the seeds' field (against six of six in version 6), and the HBM back-end weight is higher than ever
  (six of nine).

**West module (1 target, 8 seeds S13-S20; 9 questions).** T42 (Chinese NdFeB share of new data-centre cooling) alone: the
power targets T34 and the magnet-substitution target T35 dropped (ranks 46 and 47), and T43 (tungsten, rank 944) with them, so
D-HC-14's equal-weight rule for T43 lapses. The module's four magnet seeds (S13-S16) calibrate T42 directly; its four power
seeds (S17-S20) calibrate nothing now. A 3-to-5-person panel for one question is costly for what it buys: magnet supply-chain and
data-centre cooling experts fit T42, the power experts are not needed.

## For Quinn (or the lead)

1. **West module of one question.** Either run it as is (magnet and cooling experts only; the power seeds could be dropped from
   their copy, though the builder sends every seed of the module), or fold T42 into a later round. A panel decision (D-HC-03 set
   the pool); not acted on.
2. **T47 and T48 are legal-coverage questions.** Either add one or two export-control practitioners to the equipment pool (and
   ideally a seed or two from that field, e.g. BIS licensing statistics for China, captured with evkit), or score T47 and T48 with
   the equal-weight decision maker only, as D-HC-14 did for T43. Not acted on: adding experts or seeds is a panel decision, and the
   equal-weight rule is the lead's (as D-HC-14 was).
3. **`hbm.headroom` (rank 7) skipped.** The largest value of information lost to an observability call in this round. If the lead
   prefers, it could be asked as the chain's observable bottleneck (China's HBM capacity over its AI-logic output at 2027) and the
   answer read through the five step multipliers' prior; I did not, because the same reading would make `west.gallium.supply_ratio0`
   and `reach.w.us.us_firm` askable, and QV5 and QV6 decided against that.
4. **`stock.cover_months` (rank 5)** is set by transformation and so not eligible; the two `cover_scale` rows below it are skipped as
   its multipliers. Learning stock cover is worth asking about, but it is that row's evidence (the derivation), not this
   questionnaire's.

## Files

- `validation/elicitation/questionnaire.yaml`: version 7 (header note, `selection.targets` text, `not_observable`, target questions).
- `validation/results/elicitation_targets.csv`: regenerated by the module (30 rows; 10 targets, every one asked, no question for a
  non-target).
- Experts' copies rebuilt (`python -m pipeline.validation.elicitation_package build`): equipment 21 questions (12 seeds), West 9
  (8 seeds): `docs/elicitation/questionnaire_for_experts.md`, `docs/elicitation/questionnaire_for_experts_west.md`, both answer
  sheets and `validation/elicitation/question_key.csv`, `question_key_west.csv` (codes reshuffled as the builder does).
- `docs/elicitation/protocol.md` brought to version 7 (run, targets, skips, counts, pool).
- `evidence/parquet/elicitation_targets.parquet` rebuilt (`pipeline.derivations.generate --write`, `pipeline.evidence.parameters_table`,
  `pipeline.evidence.build_db`); the other parquet files it touched (`reproduction`, `runs`, `smic_backtest_scores`, and untracked
  `calibration_promotion`, `calibration_weights`, `headline_calibrated`, `spec_classes`) were restored or removed: they differ only
  because the worktree lacks the main checkout's run folders and belong to the lead's chain.
- `tests/test_validation.py`: the West module test now expects T42 alone (it still asserts that the West module holds exactly the
  `west.*` targets).

## What the lead does at merge

Nothing beyond the merge: no deviation, no FIX entry (no model, parameter, plan or VOI change). Rebuilding the database on main
refreshes `elicitation_targets` from the CSV. If a later canonical run moves the ranking again, the same procedure applies. Nothing
was sent.
