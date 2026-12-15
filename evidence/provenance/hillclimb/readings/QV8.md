# QV8: the elicitation questionnaire re-selected on the round-4 canonical run (version 8)

`make reproduce` on the round-4 canonical run `runs/p6-172c9c6c33fe` rebuilt `validation/results/worth_learning.csv` and, from it,
`validation/results/elicitation_targets.csv`. The rule selected four targets with no question (`west.nd_magnet.exposure`,
`west.faraday.supply_ratio0`, `litho.gen_spares.cover_scale`, `west.src.gas.share`) and dropped four of version 7's (T42
`west.nd_magnet.china_share`, T48 `reach.cur.us_firm_nonus`, T49 `hbm_bond.tau_D_rel`, T52 `service.hbm.cover_growth_q`), so
`tests/test_phase8_voi.py::test_every_elicitation_target_has_a_question_and_every_question_asks_a_target` failed. Done as QV5, QV6
and QV7 did (`docs/evkit/readings/QV5.md`, `docs/hillclimb/readings/QV6.md`, `QV7.md`). No parameter, derivation, evidence row,
model code or value-of-information code changed.

## Observability judgement (`selection.not_observable`)

Each candidate read from its parameter note (`params/`), its derivation (`evidence/tables/derivations.csv`) and the model code
that reads it. Three new calls of not observable, which moved the selection down the ranking to rank 26; `elicitation_targets.csv`
regenerated with `python -m pipeline.validation.elicitation_targets` (not by hand) until every target was observable and asked. The
rule of QV5 to QV7 is applied the same way: a row that the model multiplies by, or normalises against, another ranged row has no
scale of its own, and an expert's answer about the observable quantity fixes only the product.

| rank | parameter | call | reason |
|---|---|---|---|
| 1 | `west.nd_magnet.exposure` | observable (new, T53) | Block MG (D219, `model.nd_magnet_share: split`, the default) split T42's product: `west.nd_magnet.china_share = exposure x origin_share` (`model.core.share_rows`). The exposure is the share of new US AI data-centre cooling capacity whose motors use sintered NdFeB magnets, wherever made: a share of a physical stock with its own scale, defined by the row itself, not a multiplier on a shared factor. The other factor, `origin_share`, is measured (US Census, MG1) and is a bounding row, so not a candidate. Not the gallium case: there the row is defined only as a multiplier of `west.supply_slack` and the observable is the product; here the product is what the model builds from two quantities each observable on its own. Asked with T42's description of the motors, without the origin. |
| 2 | `hbm_thin.wheel_blade.cover_scale` | not observable (stays) | Version 7's call. |
| 4 | `etch.headroom` | observable (kept, T26) | |
| 5 | `hbm.headroom` | not observable (stays) | Version 7's call; D-HC-20 confirmed it. |
| 7 | `west.nd_magnet.supply_ratio0` | not observable (stays) | Version 7's call. |
| 8 | `hbm_thin.wheel_blade.alpha` | observable (kept, T46) | |
| 10 | `hbm_thin.wheel_blade.delta_q` | observable (kept, T45) | |
| 11 | `reach.us.a5_us` | observable (kept, T47) | |
| 13 | `west.faraday.supply_ratio0` | **not observable** | As `west.gallium.supply_ratio0`: under the default `west_mode: sites` with `west_hardware: true` (which builds the optics layer that needs Faraday rotators and isolators), `model/west.py` sets `ratio = west.supply_slack x supply_ratio0`; the default `west_supply: own_gate` replaces the product only for an input with a `west.<j>.supply_own` row, and `faraday` has none. The row's note says so ("now a multiplier on west.supply_slack under west_mode: sites"). |
| 14 | `litho.gen_spares.cover_scale` | **not observable** | As `litho.light_src.cover_scale`: `model/china.py`, `_parts`, `pool_per_slot = stock.cover_months x cover_scale / 12 x ...`, `stock.cover_months` (6 to 24) shared by every part. |
| 16 | `hbm_thin.tau_D_rel` | observable (kept, T50) | |
| 18 | `hbm_bond.bond_head.pi` | observable (kept, T51) | |
| 19 | `hbm_depo.depo_kit.k` | not observable (stays) | Version 5's call. |
| 21 | `west.src.gas.share` | **not observable** | A weight normalised within its set, as `reach.w.us.us_firm`: `model/west.py` (`_sites`; `bwest.py` the same) sets each source's gate as `gate0 x P_W0 x share_k / sum of the shares` over the three sources (grid, gas, solar_storage); the unit is "weight" and `west.src.grid.share`'s note says "weights are normalised over sources". The observable quantity (on-site gas's share of new US data-centre power; Enverus and McKinsey put on-site power at 25-36% of additions, 94% of it gas) depends on all three rows. |
| 22 | `litho.light_src.delta_q` | observable (new id T54, T11's text) | Version 2's T11 (kept to version 6, retired in version 7). The lag before extra Chinese light-source parts arrive (`<part>.delta_q`, `lagged(shortfall, delta_q)` in `_parts`); T11's text describes exactly that. Asked with T11's text under a new id, as QV7 did for T49 and T52. Measure: with `china_soften`'s factor held fixed. |
| 25 | `litho.N_W0` | observable (new, T55) | The ASML immersion fleet acquired by Chinese-owned fabs by 2027Q1: `model/china.py` reads it as the litho group's fleet acquired by t=0 (`n_acq`; the working fleet is `n_acq` less the import backlog, FIX-046), and the import pace as `litho.M0 / litho.N_W0` (`M0` a separate row). A count with its own scale (CTS's 343 at 2026Q1 is the row's anchor, P2S-001). The question counts deliveries (the note: "'acquired' is not installed"), leaves out foreign-owned fabs and dry scanners, and says it is about the start of 2027, before the scenario's controls. Linear scale (330 to 420). |
| 26 | `hbm_bond.A_ramp_q` | observable (new, T56) | The length of the linear ramp of China's own HBM bonder deliveries relative to the baseline import pace (`a0 = m0 x ramp(quarters, 0, A_ramp_q, A_rel_start, A_rel_end)`, `core.ramp` linear and flat after); asked as version 4's T30 asked `etch.A_ramp_q`, as the time at which the comparison stops growing. The start and end levels are separate rows. |

Ranks 3, 6, 9, 12, 15, 17, 20, 23 and 24 are not judgements (transformation or bounding) and are not eligible. `not_observable`
now holds twelve: `conv.gamma`, `reach.w.us.us_firm`, `hbm_depo.depo_kit.k`, `west.gallium.supply_ratio0`,
`hbm_thin.wheel_blade.cover_scale`, `litho.light_src.cover_scale`, `west.nd_magnet.supply_ratio0`, `hbm.headroom`,
`realloc.consumables.ceiling`, and the three new ones.

## Targets (version 8)

| rank | voi_score | parameter | id | module | current_range |
|---|---|---|---|---|---|
| 1 | 0.1404 | `west.nd_magnet.exposure` | T53 (new; T42's successor) | west | 0.05, 0.41, 0.95 |
| 4 | 0.0774 | `etch.headroom` | T26 (kept, version 3) | equipment | 0.45, 0.75, 1.6 |
| 8 | 0.0510 | `hbm_thin.wheel_blade.alpha` (china_soften factor fixed) | T46 (kept, version 7) | equipment | 0, 0.3, 1.0 |
| 10 | 0.0453 | `hbm_thin.wheel_blade.delta_q` (china_soften factor fixed) | T45 (kept, version 6) | equipment | 2, 6, 16 (log) |
| 11 | 0.0387 | `reach.us.a5_us` | T47 (kept, version 7) | equipment | 0, 0.3, 1 |
| 16 | 0.0249 | `hbm_thin.tau_D_rel` | T50 (kept, version 7) | equipment | 0.2, 0.5, 1 |
| 18 | 0.0233 | `hbm_bond.bond_head.pi` | T51 (kept, version 7) | equipment | 0.2, 1, 1 |
| 22 | 0.0199 | `litho.light_src.delta_q` (china_soften factor fixed) | T54 (new id, T11's text) | equipment | 2, 6, 16 (log) |
| 25 | 0.0179 | `litho.N_W0` | T55 (new) | equipment | 330, 390, 420 |
| 26 | 0.0177 | `hbm_bond.A_ramp_q` | T56 (new) | equipment | 2, 4, 12 |

Before/after: version 7's targets were T42, T26, T45, T46, T47, T48, T49, T50, T51, T52; version 8's are T53, T26, T46, T45, T47,
T50, T51, T54, T55, T56. Retired: T42 (`west.nd_magnet.china_share`, now rank 885, score 0: not drawn under MG's split, T53 asks
its unmeasured factor), T48 (`reach.cur.us_firm_nonus`, 533, score 0), T49 (`hbm_bond.tau_D_rel`, 317, score 0), T52
(`service.hbm.cover_growth_q`, 42, score 0.0138); ids not reused. Kept questions are identical in the YAML (checked by parsing: id,
kind, module, parameter, text, unit, scale, current_range); only their comments changed (rank and score, and T47's now records
D-HC-20). T54 is field-for-field T11's question of version 6 except its id. Every `current_range` was checked against `params/`:
all ten match. Seeds (S1-S20), modules and the scenario are unchanged. Status stays "draft, not sent".

Shares (worth_learning.csv): T53 is selected on its policy share alone (0.281, claims 0.001 not above noise), the largest single
policy share in the ranking; T26's is mostly claims (0.126). Claims above noise also for T47 (0.011), T54 (0.010) and T56 (0.007);
the others are policy-driven. QV5's point 4 (a small compound-decision EVPI, so a policy share may be partly regression noise)
applies to T46, T45, T50, T51 and T55 (policy only).

## Panel fit per module

**Equipment module (9 targets, 12 seeds S1-S12; 21 questions).**
- T26 (etch over litho capacity) and T55 (China's ASML immersion fleet at 2027): the pool's core field. Seeds S1 and S2 (ASML's
  China share and staff), S9 and S10 (China's dry-etch and CVD imports) and S3 calibrate them directly. T55 is the nearest any
  target has come to a seed: an analyst of China's scanner imports (CTS-style trackers) knows it, and so does ASML's China field
  service.
- T54 (light-source parts lag): ASML / Cymer / Gigaphoton field service, or analysts of China's laser and optics suppliers; version
  2 to 6 asked it of the same pool.
- T45, T46, T50 (HBM thinning: wheels and blades lag and share, Chinese grinders and saws against DISCO's), T51 (bond-head spares
  pooling), T56 (ramp of Chinese HBM bonder deliveries): five HBM back-end questions, against six in version 7. They want the
  HBM back-end experts the protocol already asks for: thinning/dicing (DISCO, Accretech; consumables distributors) and bonding
  (Hanmi, ASMPT, Besi, SEMES; analysts of Chinese bonder makers for T56). Seeds S11 and S12 (Camtek's and Nova's China shares) are
  the nearest calibration; none is about bonding or thinning.
- T47 (the bill's reach over US persons at allied toolmakers): **outside the seeds' field**, as in version 7. D-HC-20 applied: it is
  scored with the equal-weight decision maker until an export-control seed is captured (recorded in T47's comment in the YAML and in
  the protocol). T48 is retired, so one legal-coverage question remains where version 7 had two; the protocol now asks for one or
  two export-control practitioners for T47 alone.
- Fit: eight of nine targets in the seeds' field (seven of nine in version 7); the field closest to the seeds (scanners, ASML)
  gains two questions.

**West module (1 target, 8 seeds S13-S20; 9 questions).** T53 (the share of new US AI data-centre cooling on NdFeB magnets) alone,
as T42 was. D-HC-20's West point carries over: the module is kept and put to magnet and cooling experts with the four magnet seeds;
the four power seeds stay written for a later version. The fit shifts: T42 mixed a magnet-trade quantity (the Chinese origin, which
magnet analysts know and the seeds S13-S16 calibrate) with a cooling-equipment one; T53 is the cooling-equipment quantity alone
(which fans, pumps and compressors use NdFeB motors), which data-centre cooling, HVAC and motor engineers know better than magnet
traders. The magnet seeds (China's magnet exports, US NdFeB imports, NdPr price, MP's output) calibrate T53 only loosely: no seed is
about cooling equipment. D-HC-14's T43 rule does not apply (T43 was retired in version 7).

## For Quinn (or the lead)

1. **T53's panel.** The West module's one target is now a cooling-equipment question with magnet-market seeds. Either recruit at
   least one data-centre cooling or motor engineer (and ideally capture one cooling-equipment seed, e.g. US imports of a fan or
   chiller HTS line, with evkit) or score T53 with the equal-weight decision maker as D-HC-14 and D-HC-20 did for T43 and T47. Not
   acted on: adding experts or seeds is a panel decision, the equal-weight rule the lead's.
2. **T53 carries the largest value of information of any target so far (0.140), all of it policy share.** It is the unmeasured half
   of block MG's split; campaign c5-west found no count of cooling motors by magnet type. If the lead prefers a desk route before
   any panel, the same quantity could go back to a capture campaign (makers' catalogues: EC fan motor types, magnetic-bearing
   chiller shares).
3. **`west.src.gas.share` (rank 21) skipped** as a normalised weight, consistent with `reach.w.us.us_firm`. The observable (on-site
   gas's share of new data-centre power) has secondary estimates (Enverus, McKinsey); if it matters, the fix is reparametrising the
   three source weights as shares (a model change, not this block's).

## Files

- `validation/elicitation/questionnaire.yaml`: version 8 (header note, `selection.targets` text, `not_observable`, target questions).
- `validation/results/elicitation_targets.csv`: regenerated by the module (26 rows; 10 targets, every one asked, no question for a
  non-target).
- Experts' copies rebuilt (`python -m pipeline.validation.elicitation_package build`): equipment 21 questions (12 seeds), West 9
  (8 seeds): `docs/elicitation/questionnaire_for_experts.md`, `docs/elicitation/questionnaire_for_experts_west.md`, and
  `validation/elicitation/question_key.csv`, `question_key_west.csv` (codes reshuffled as the builder does; the answer sheets'
  rows are codes only and did not change).
- `docs/elicitation/protocol.md` brought to version 8 (run, targets, skips, counts, pool, D-HC-20 for T47).
- `evidence/parquet/elicitation_targets.parquet` rebuilt (`pipeline.derivations.generate --write`, `pipeline.evidence.parameters_table`,
  `pipeline.evidence.build_db`); the other parquet files it touched (`reproduction`, `runs`, `smic_backtest_scores`, and untracked
  `calibration_promotion`, `calibration_weights`, `headline_calibrated`, `spec_classes`) were restored or removed: they differ only
  because the worktree lacks the main checkout's run folders and belong to the lead's chain.
- `tests/test_validation.py`: the West module test now expects T53 alone (it still asserts that the West module holds exactly the
  `west.*` targets).

## What the lead does at merge

Nothing beyond the merge: no deviation, no FIX entry (no model, parameter, plan or VOI change). Rebuilding the database on main
refreshes `elicitation_targets` from the CSV. If a later canonical run moves the ranking again, the same procedure applies. Nothing
was sent.
