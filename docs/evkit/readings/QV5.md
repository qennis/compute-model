# QV5: the elicitation questionnaire re-selected after FIX-047 (version 5)

Commit 29cc7ea rebuilt the value of information on the canonical run `runs/p6-8b51de7f305a` under FIX-047 (deviation D201): a
parameter no decision depends on (`pipeline/validation/reads.py`) scores zero, and west_adjust's common factor is held fixed.
`validation/results/elicitation_targets.csv` then dropped five of version 4's targets (T22 `west.optics_module.sub_end_yr`, T31
`west.inp.supply_ratio0`, T32 `west.electronics.resp_lag_q`, T33 `west.germanium.design_out`, T36 `west.pv.resp_lag_q`) and selected
five with no question, so `tests/test_phase8_voi.py::test_every_elicitation_target_has_a_question_and_every_question_asks_a_target`
failed. Done as QV4 did for version 4. No parameter, derivation, evidence row, model code or value-of-information code changed.

## Observability judgement (`selection.not_observable`)

Each candidate read from its parameter note, its derivation (`evidence/tables/derivations.csv`) and the model code that reads it.
Two calls of not observable, each moving the selection down the ranking; `elicitation_targets.csv` regenerated with
`python -m pipeline.validation.elicitation_targets` after each, until every target was observable.

| rank | parameter | call | reason |
|---|---|---|---|
| 18 | `hbm_tsv.M0_rel` | observable | The model's baseline imports of HBM TSV-etch tools are `M0_rel x litho.M0 / litho.N_W0 x hbm_tsv.N_W0` (`model/china.py`, `_groups`): the TSV tools' yearly imports over their fleet acquired by 2027Q1, as a multiple of the same share for immersion scanners. Relative to another row, but a ratio of two observable import paces (as T26 is a ratio of two capacities), not a coefficient of a functional form. The question states the scanner pace (16 a quarter against 390, the centrals of `litho.M0` and `litho.N_W0`) so the answer maps to this row. |
| 20 | `hbm_bond.tau_D_rel` | observable | `tau_D = tau_W x tau_D_rel` (`_groups`): a Chinese-made bonder's output per tool relative to an imported one's. A relative productivity a packaging engineer can give. |
| 21 | `hbm_bond.bond_head.dom_start_yr` | observable | The year the domestic share of the bond heads' replacement purchases starts its ramp (`_parts`, `ramp(year, dom_start_yr, dom_end_yr, dom_share0, dom_share_end)`). Version 3 asked it (T25); T25's text is reused under a new id. |
| 22 | `reach.w.us.us_firm` | **not observable** | A relative weight with no scale of its own: `model/reach.py` normalises it within the set `reach.w.us.*` (us_firm, a5_us, us_firm_nonus, third_party, remote), so only its ratio to the other four matters. The observable quantity, the share of the servicing of US-produced tools at Chinese-owned fabs done by US-organised firms' US staff, depends on all five rows; an expert's share does not fix this row alone. (It is also a phase-8b grade-D placeholder and a research target, but grade D is eligible; the call is on the weight's form.) |
| 23 | `hbm_metro.sensor_module.omega_q` | observable | The repair turnaround: failed modules repaired at one step return `omega_q` quarters later (`_repairs`: `r_path[t] x f_hist[t - omega]`). |
| 24 | `hbm_depo.depo_kit.k` | **not observable** | The shape coefficient of the Weibull law the model assumes for the part's time to failure (`model/core.py`, `weibull_bins(k, mean_yr, ...)`): a coefficient of the model's own functional form, as `conv.gamma` is. What an expert can observe, the spread of the kit's service lives, depends on it and on the mean life together. |
| 25, 26 | `realloc.parts.reach.etch`, `west.perf_growth_q` | not eligible | set by transformation |
| 27 | `etch.esc.delta_q` | observable | The lag before extra Chinese-made electrostatic chucks arrive after imports stop (`<part>.delta_q`), asked as T11 asks the light sources'. Measure: with china_soften's factor held fixed. |

So `not_observable` now holds three: `conv.gamma` (version 3), `reach.w.us.us_firm` and `hbm_depo.depo_kit.k`.

## Targets (version 5)

| rank | voi_score | parameter | id |
|---|---|---|---|
| 2 | 0.0694 | `etch.A_ramp_q` | T30 (kept from version 4) |
| 3 | 0.0664 | `etch.headroom` | T26 (kept from version 3) |
| 4 | 0.0554 | `litho.light_src.delta_q` (factor held fixed) | T11 (kept from version 2) |
| 11 | 0.0442 | `west.src_flex_lag_q` | T34 (kept from version 4) |
| 12 | 0.0410 | `west.nd_magnet.soften_full_q` | T35 (kept from version 4) |
| 18 | 0.0327 | `hbm_tsv.M0_rel` | T37 (new) |
| 20 | 0.0309 | `hbm_bond.tau_D_rel` | T38 (new) |
| 21 | 0.0303 | `hbm_bond.bond_head.dom_start_yr` | T39 (new id, T25's text) |
| 23 | 0.0301 | `hbm_metro.sensor_module.omega_q` | T40 (new) |
| 27 | 0.0288 | `etch.esc.delta_q` (factor held fixed) | T41 (new) |

Retired: T22, T31, T32, T33, T36 (ids not reused). Kept questions keep their ids and text (only their rank comments changed); every
`current_range` was checked against `params/` (all ten match). Seeds (12) and the scenario are unchanged. Status stays "draft, not sent".

## Files

- `validation/elicitation/questionnaire.yaml`: version 5 (header note, `selection.targets` text, `not_observable`, target questions).
- `validation/results/elicitation_targets.csv`: regenerated by the module (27 rows down to rank 27; 10 targets, none without a
  question, no question for a non-target).
- Experts' copy rebuilt (`python -m pipeline.validation.elicitation_package build`: 22 questions): `docs/elicitation/questionnaire_for_experts.md`,
  `validation/elicitation/question_key.csv` (codes reshuffled as the builder does; the answer sheet is unchanged in content).
- `docs/elicitation/protocol.md` brought to version 5.
- `evidence/parquet/elicitation_targets.parquet` rebuilt (`pipeline.evidence.parameters_table`, then `pipeline.evidence.build_db`;
  `reproduction.parquet`, which it also touched, was restored: it differs only because the worktree lacks the main checkout's run folders).

## Panel fit

Version 4 had six West-side targets out of ten; version 5 has two. Eight targets are now about China's tools, their parts and their
suppliers: etch (T30, T26, T41), lithography light sources (T11) and the HBM back end (T37 TSV etch, T38 bonders, T39 bond heads,
T40 metrology modules). These fit the protocol's pool (field-service and applications engineers of ASML, Lam, KLA, Besi, ASMPT,
Hanmi; analysts of NAURA, AMEC and their parts suppliers) and the seeds' field (S9, S10 tool imports; S11, S12 Camtek and Nova,
inspection and metrology makers). Four HBM back-end targets want at least one or two experts from HBM packaging (bonders and bond heads:
Besi, ASMPT, Hanmi; TSV etch: Lam) and HBM metrology service (KLA, Onto, Camtek). The two West-side targets (T34, data-centre power
replacement lag; T35, the West's full magnet substitution time) are outside the pool and have one seed from a related field at most
(S8, gallium exports).

## For Quinn (or the lead)

1. **T34 and T35.** Add one or two experts (data-centre power development; rare-earth magnet supply) and seeds from their field, or
   drop the two from the panel's scoring (keep them as a separate, uncalibrated question set). Classical-model weights from
   equipment seeds do not transfer to them.
2. **T37's question states model values** (the scanner pace, 16 a quarter against 390 acquired: centrals of `litho.M0` and
   `litho.N_W0`) so that the answer is this row's ratio. If those rows change before sending, the text must be updated with them.
3. **T39's effect needs a non-zero end share.** `hbm_bond.bond_head.dom_share_end` has central 0 (range 0 to 1), so the start year
   moves nothing at the centrals; its value of information comes from draws with a positive end share. Not a reason to skip it (it
   is observable and selected), but an answer on it is most useful beside one on the end share.
4. Version 4's point 3 (where a compound decision's EVPI is small, the policy share may be mostly regression noise) still applies:
   the five new targets (ranks 18 to 27) have policy shares of 0.046 to 0.065 and claims shares of 0.0001 to 0.015, four of them
   under 0.004 (`worth_learning.csv`). Not acted on.

Nothing was sent.
