# Phase 8, block VOI: readings (Q96, Q12, section 4.5)

- **Q96, "with the factor held fixed".** A china_soften member's quantile is `couple(u, sign, factor, corr)` = Φ(sign·√corr·Φ⁻¹(factor)
  + √(1 − corr)·z): what every member shares is √corr·Φ⁻¹(factor), and given it and the correlation the members are independent.
  Holding the factor's quantile alone fixed would leave the correlation draw, which every member also shares, moving them together.
  So "the factor" is read as the group's shared component: the two columns (√corr·Φ⁻¹(factor), corr), both rows of the sampler's
  machinery (`sample.china_soften.factor`, `.corr`). A member's conditional EVPPI is EVPPI(member, shared component) − EVPPI(shared
  component): the value of learning the member once the factor's draw is known.
- **Q96, the estimator.** voi.py's own: cross-fitted penalised cubic splines (5 knots, 5 folds, the same folds for both terms so their
  fitting noise largely cancels), additive over the member and the two shared columns. Capped as voi.py caps: the difference is floored
  at 0 and capped at EVPI less the shared component's value (EVPPI of the pair can be no more than EVPI). Its own noise floor: the same
  estimator on 40 permutations of a member with the shared component kept, per decision and per compound decision (95th percentile),
  as voi.py builds its floor from one permuted column. The four ways of representing the factor tried on the canonical run's twelve
  highest-ranked members are recorded in deviation D186 (results_seen_first).
- **Q96, the factor's value "separately as structural".** The shared component's own EVPPI, per compound decision, against its own
  floor (its rows permuted 40 times), is a row of `voi_structural.csv` (role "shared component (held fixed in the ranking)") and of
  `voi_conditional.csv` (role "shared component"); the gap list shows it in section 4. The phase-7 rows (the factor's and the
  correlation's own EVPPI, and the members' attributed share of the group value) stay as they were.
- **Q96, "other parameters keep their current measure".** Only china_soften's members are ranked on the conditional measure (the
  plan's new key `decisions.conditional_on_factor: [china_soften]`). The other copula groups (west_adjust, ally, fold) keep their
  members' own EVPPI: Q96 names china_soften only. The ranking score of a member is still the mean over the two compound decisions of
  its share of their EVPI (Q12: losses 9 and 1, the two compound decisions weighted equally), with the conditional EVPPI in place of
  its own; the share's denominator is the decision's whole EVPI, as for every other parameter, so the scores stay on one scale.
- **Q96, the gap list and the elicitation targets.** The gap list (docs/GAP_LIST.md, generated) reads the ranking, so it is rebuilt by
  its rule; its decisions table (section 2) uses each member's conditional share. The elicitation targets' selection rule is kept as
  phase 7 wrote it (questionnaire.yaml, selection), and is now applied by a module with a Snakemake rule
  (`pipeline.validation.elicitation_targets`, writing `validation/results/elicitation_targets.csv`), so that a new canonical run
  re-selects the targets; the question texts stay hand-written in the questionnaire (version 3), and the test of the questionnaire
  fails if a selected target has no question or a question's parameter is no longer selected. The rule's one judgement ("an expert can
  answer it as an observable quantity") is recorded as a list, `selection.not_observable`, with a reason per parameter.
- **"Conditional EVPPI of the reallocation block" (section 4.5).** Read as the Q96 method applied to the block as a group: the value of
  learning every parameter of the reallocation block together once china_soften's shared component is known, EVPPI(block, shared
  component) − EVPPI(shared component), by the additive splines voi.py uses for blocks (4 knots), capped likewise, beside the
  unconditional group value and each one's floor (the block's rows permuted together, the shared component kept). "The block" is
  voi.py's own reallocation block (realloc.*, idle.*, fleet.*: the channels, the donor pools and the fleet split the reallocation
  reads); the channels alone (realloc.*) are given as a second group. None of the block's parameters is a china_soften member, so
  holding the factor fixed removes only what the block's value shared with the Chinese response through the outcome; the reading
  "conditional on the reallocation policy" was not taken, since the policy is a reported slice, not a draw (section 4.5: do not draw it
  as a probability), and the plan's decisions already fix it per pair (none under `M` and `M-fold`, full priority under `M-full`).
- **"Every reallocation channel ... and any others the model's reallocation reads".** The report lists the whole reallocation block as
  voi.py defines it (58 parameters drawn in the canonical run's lead slice), grouped by channel: the policy rows (intensity, the floor on
  the rest's output), the five channels (mix, parts, consumables, whole tools, service: reach, lag, ramp, ceiling and their per-group
  rows), the donor pools (idle tools, the rest's spare capacity) and the AI subfleet rows the allocation reads (fleet split, inflow,
  qualification lag). For each, the evidence ids its derivation cites, what each row says (its quantity, values and quote), its grade and
  whether a later row supersedes it, all read from the database.
- **The research-brief list.** Its text is a data file (`docs/phase8/reallocation_brief_inputs.yaml`), written from the evidence gaps
  in section 2, the channels' value of information in section 3 and the open questions table; the module checks that every parameter
  pattern and open-question id it names exists, and adds the values, grades and the open questions' text from the database, so the
  numbers in the list are regenerated with the run.
