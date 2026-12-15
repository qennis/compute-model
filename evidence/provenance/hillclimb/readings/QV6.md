# QV6: the elicitation questionnaire re-selected on the round-1 canonical run (version 6)

`make reproduce` on the round-1 canonical run `runs/p6-6fa8548e7d22` rebuilt `validation/results/worth_learning.csv` and, from it,
`validation/results/elicitation_targets.csv`. The rule selected four targets with no question (`west.nd_magnet.china_share`,
`west.tungsten.alpha`, `ally.leakage.NL`, `west.gallium.supply_ratio0`) and dropped four of version 5's (T37 `hbm_tsv.M0_rel`,
T38 `hbm_bond.tau_D_rel`, T39 `hbm_bond.bond_head.dom_start_yr`, T41 `etch.esc.delta_q`), so
`tests/test_phase8_voi.py::test_every_elicitation_target_has_a_question_and_every_question_asks_a_target` failed. Done as QV5 did
(`docs/evkit/readings/QV5.md`). No parameter, derivation, evidence row, model code or value-of-information code changed.

## Observability judgement (`selection.not_observable`)

Each candidate read from its parameter note (`params/`), its derivation (`evidence/tables/derivations.csv`) and the model code
that reads it. One new call of not observable, which moved the selection down the ranking to rank 27; `elicitation_targets.csv`
regenerated with `python -m pipeline.validation.elicitation_targets` (not by hand) until every target was observable and asked.

| rank | parameter | call | reason |
|---|---|---|---|
| 6 | `west.nd_magnet.china_share` | observable | Phase 3's row is a product: the share of sites whose cooling needs NdFeB magnets without dysprosium x the Chinese share of those magnets (`west.nd_magnet.origin_share` is the second factor; the first is unsourced). `model/west.py` reads the row itself as the Chinese share of the input's supply (`china = g(j, "china_share") ...`; non-Chinese supply `china_share x (1 / origin_share - 1)`), not as a factor of something else, so an expert's answer to the product fixes it. Asked as the product: the share of new US AI data centres' cooling capacity (2027) that uses Chinese-made NdFeB magnets, as magnets or inside imported motors. (Not the `reach.w.us.us_firm` case: no normalisation, no shared factor.) |
| 11 | `hbm_depo.depo_kit.k` | not observable (stays) | Version 5's call: a Weibull shape coefficient. |
| 17 | `west.tungsten.alpha` | observable | "Share of the lost Chinese supply replaced after resp_lag_q": after `west.tungsten.resp_lag_q` from the cut, the rerouted cut is multiplied by `1 - alpha` (`model/west.py`, `c *= 1 - g(j, "alpha")`). A share of a physical flow an expert can give. Rerouting, redesign (`design_out`) and outbidding are separate rows, so the question leaves them aside; the lag is a separate row, so the question says it is not asked. Measure: with `west_adjust`'s common factor held fixed (the comment says so, as T11's does for `china_soften`). |
| 18 | `ally.leakage.NL` | observable | The share of the Dutch lever's cut, goods and servicing alike, still getting through at the start when the Netherlands mirrors the US rules with a policy of denial (`model/china.py`, `leak:<lever>`, running off with `ally.leakage.decay_q`, a bounding row). An expert can give the first quarter's share of the pre-control flow (B17's records are of exactly this kind: 0.45 of a year's flow in 1.3 quarters under a grandfather window; 0.88-0.9 under case-by-case licensing). A scenario-class row, but a quantity conditional on a stated form of control, not a scenario definition. In the equipment module (brief: `ally.leakage.*` belongs with the equipment pool). |
| 21 | `west.gallium.supply_ratio0` | **not observable** | A multiplier on a common factor, with no scale of its own: under the default `west_mode: sites`, `model/west.py` sets each input's supply capacity over baseline demand to `west.supply_slack x west.<j>.supply_ratio0`, and `west.supply_slack` (1 to 2) is one factor shared by every site and hardware input. The observable quantity (gallium capacity over the baseline demand of the hardware that needs it) is the product of the two rows, so an expert's ratio does not fix this row alone: the `reach.w.us.us_firm` case. (Under `west_mode: segments`, not the default, the row is read alone.) |
| 27 | `hbm_thin.wheel_blade.delta_q` | observable | The lag before extra Chinese-made grinding wheels and dicing blades (HBM thinning; lever JP, DISCO) arrive after imports stop (`<part>.delta_q`), asked as T11 and T41 asked theirs. Measure: with `china_soften`'s factor held fixed. |

Ranks 22 to 26 are not judgements (transformation or bounding) and are not eligible. `not_observable` now holds four:
`conv.gamma`, `reach.w.us.us_firm`, `hbm_depo.depo_kit.k` and `west.gallium.supply_ratio0`.

## Targets (version 6)

| rank | voi_score | parameter | id | module | current_range |
|---|---|---|---|---|---|
| 2 | 0.0609 | `etch.headroom` | T26 (kept, version 3) | equipment | 0.45, 0.75, 1.6 |
| 6 | 0.0454 | `west.nd_magnet.china_share` | T42 (new) | west | 0.05, 0.35, 0.8 |
| 7 | 0.0383 | `west.src_flex_lag_q` | T34 (kept, version 4) | west | 2, 6, 16 |
| 10 | 0.0353 | `etch.A_ramp_q` | T30 (kept, version 4) | equipment | 4, 10, 16 |
| 13 | 0.0284 | `litho.light_src.delta_q` (china_soften factor fixed) | T11 (kept, version 2) | equipment | 2, 6, 16 |
| 14 | 0.0281 | `west.nd_magnet.soften_full_q` | T35 (kept, version 4) | west | 16, 28, 60 |
| 17 | 0.0262 | `west.tungsten.alpha` (west_adjust factor fixed) | T43 (new) | west | 0, 0.3, 1 |
| 18 | 0.0254 | `ally.leakage.NL` | T44 (new) | equipment | 0.1, 0.45, 0.9 |
| 20 | 0.0230 | `hbm_metro.sensor_module.omega_q` | T40 (kept, version 5) | equipment | 1, 2, 6 |
| 27 | 0.0208 | `hbm_thin.wheel_blade.delta_q` (china_soften factor fixed) | T45 (new) | equipment | 2, 6, 16 (log) |

Before/after: version 5's targets were T30, T26, T11, T34, T35, T37, T38, T39, T40, T41; version 6's are T26, T42, T34, T30,
T11, T35, T43, T44, T40, T45. Retired: T37, T38, T39, T41 (ids not reused; on this run they rank 36, 35, 48 and 43).
Kept questions are byte-identical in the YAML (checked: id, parameter, text, unit, scale, current_range); only their rank comments
changed (T35's comment now says the truce-collapse retaliation TC also cuts the magnets, as block NT corrected the notes). Every
`current_range` was checked against `params/`: all ten match. Seeds (S1-S20), modules and the scenario are unchanged. Status stays
"draft, not sent".

## Panel fit per module

**Equipment module (6 targets, 12 seeds S1-S12; 18 questions).** T26 (etch over litho capacity), T30 (etch-tool ramp), T11
(light-source parts lag), T44 (Dutch leakage), T40 (HBM metrology module repair turnaround), T45 (HBM thinning wheels and blades
lag). All in the pool's field: field-service and applications engineers and analysts of China's tool supply. T44 wants at least
one person who knows ASML's China sales and service under licensing (ASML staff, former or current; or trade-compliance
practitioners); the seeds S1 and S2 (ASML's China share and staff) are its closest calibration. T40 and T45 want HBM back-end
knowledge: metrology fleets (KLA, Onto, Camtek; seeds S11, S12) and thinning/dicing consumables (DISCO). Version 5's four HBM
back-end targets (TSV etch, bonders, bond heads) are gone, so the pool's bonding experts (Besi, ASMPT, Hanmi) are no longer needed;
`docs/elicitation/protocol.md` now asks for metrology and thinning/dicing instead. The fit is better than version 5's: six of
six targets in the seeds' field.

**West module (4 targets, 8 seeds S13-S20; 12 questions).** T34 (data-centre power replacement lag), T35 (magnet substitution
time), T42 (Chinese NdFeB share of new data-centre cooling), T43 (non-Chinese tungsten supply response). T34, T35 and T42 fit the
D-HC-03 pool exactly (data-centre power; rare-earth magnets) and have four seeds each (S13-S16 magnets, S17-S20 power). T42 is a
magnet-and-cooling-equipment question: a magnet supply-chain analyst knows the second factor (China's share of NdFeB, about 0.85),
a data-centre cooling or HVAC engineer the first (which motors use NdFeB); one expert of each kind would cover it. **T43 is
outside both fields**: tungsten for chip fabs (WF6, APT) is mineral and fab-chemical supply, and no seed is about tungsten or WF6.
Calibration weights from magnet and power seeds transfer to it only loosely.

## For Quinn (or the lead)

1. **T43 (tungsten).** Either add one expert from tungsten / fab specialty-gas supply to the West module (and ideally one or two
   seeds from that field, e.g. US tungsten imports or WF6 trade, captured with evkit), or score T43 with the equal-weight decision
   maker only. Not acted on: adding experts or seeds is a panel decision (D-HC-03 set the pool), and new seeds need captures.
2. **T44's wording against the scenario.** The scenario says covered imports "fall to near zero"; T44 asks the first-quarter share
   still getting through, so it says that "near zero" is where the flow ends up. The scenario text is unchanged (it conditions every
   equipment question).
3. **T44 and the ally copula group.** `ally.leakage.NL` draws jointly with certification timing (`stochastic.common.ally`), but its
   value of information is measured on its own (`measure: own`): the VOI code holds only `china_soften`'s and `west_adjust`'s
   factors fixed. Its claims share is 0.051, its policy share 0.001 (`worth_learning.csv`): it is selected for the claims. A VOI
   question, not this block's.
4. **T43's conditional value exceeds its unconditional** (0.026 against 0.0075, `voi_score_unconditional`): with west_adjust's
   factor held fixed its own effect shows; it is policy-driven (policy share 0.052, claims 0.0007, claims not above noise). QV5's
   point 4 (small compound-decision EVPI, so the policy share may be mostly regression noise) applies to T43 and T45 (policy shares
   0.052 and 0.042, claims not above noise).
5. QV5's point 2 (T37 states model values) and point 3 (T39) lapse with their retirement.

## Files

- `validation/elicitation/questionnaire.yaml`: version 6 (header note, `selection.targets` text, `not_observable`, target questions).
- `validation/results/elicitation_targets.csv`: regenerated by the module (27 rows; 10 targets, every one asked, no question for a
  non-target).
- Experts' copies rebuilt (`python -m pipeline.validation.elicitation_package build`): equipment 18 questions (12 seeds), West 12
  (8 seeds): `docs/elicitation/questionnaire_for_experts.md`, `docs/elicitation/questionnaire_for_experts_west.md`, both answer
  sheets and `validation/elicitation/question_key.csv`, `question_key_west.csv` (codes reshuffled as the builder does).
- `docs/elicitation/protocol.md` brought to version 6 (targets, counts, pool).
- `evidence/parquet/elicitation_targets.parquet` rebuilt (`pipeline.derivations.generate --write`, `pipeline.evidence.parameters_table`,
  `pipeline.evidence.build_db`); the other parquet files it touched (`analysis_plan_claims`, `deviations`, `runs`, and an untracked
  `spec_classes.parquet`) were restored or removed: they differ only because the worktree lacks the main checkout's run folders and
  belong to the lead's chain.
- `tests/test_validation.py`: the West module test asserted the West targets were exactly T34 and T35; it now asserts that the West
  module holds exactly the `west.*` targets (T34, T35, T42, T43).

## What the lead does at merge

Nothing beyond the merge: no deviation, no FIX entry (no model, parameter, plan or VOI change). If a later canonical run moves the
ranking again, the same procedure applies. Nothing was sent.
