# Block AR2: second adversarial review (b3238c3..3695e10)

**Scope.** I reviewed, read-only, what merged after the first review (docs/hillclimb/readings/AR.md):
- FX1: FIX-051, FIX-052 and D-HC-23's derivations;
- FX2: the reporting and evkit fixes;
- QV8: questionnaire version 8;
- SO: west.nd_magnet.supply_own and own_floor;
- CS: hbm_thin.wheel_blade.cover_months and model.consumable_cover;
- the merges' chain ordering and old-variant lists.

I also checked that AR's findings were fixed as D-HC-23 says. AR's findings are not repeated here unless they are still open.

I checked against the main checkout's runs/p6-f49e0abd64d5 (canonical, made at b27ba23, before SO and CS) and
runs/p8bchain-20261023-hc5. Nothing in the model, configs, evidence, params or tests changed; this file is the only commit. Scratch
scripts are outside the repository.

**Checks run**
- `pipeline.plan check`: 0 problems, plan sha256 92d028d4.
- Plan hashes recomputed from git:
  - the plan at SO's merge (4a18f28) hashes to 9ef0cb5b, which is D224/D225's new_plan_sha256;
  - the plan at HEAD hashes to 92d028d4, which is D226/D227's.
- An extra batch-against-per-draw run: 12 draws, seed 4242, against the tests' 5 to 8. No differing leaf anywhere.
  - West (bwest against west): every one of phase 6's retaliation texts, with the baseline, under default, nd_magnet_supply_common,
    west_floor_in_gate, west_supply_own_net, west_supply_own and tc_depth_fold.
  - China (bchina against china): C, N_Z and every shared pool on all 79 allied texts, under default and consumable_cover_scaled.
- The run's draws: the three truce-collapse depth rows have Spearman correlation 1. retal.TC.depth.ree is identical to retal.TC.depth
  (same range), and metals spans 0.66-0.99.
- Recomputed from draws.parquet, and matching the brief:
  - the headline at 16 and 28 q (10.55 (2.98 to 18.03), 28.66; mix 1.25; full -0.06);
  - P(> 1 month);
  - the S. 4281 means (-0.18 for M-full, TC);
  - the depth flip at 0.852.
- The calibrated p50 (9.80) and ESS (869) match headline_calibrated.csv.
- Chain hc5: its last step matches the canonical run (7e-15). FIX-051's step moves the M, TC mean by +0.02 months.
- The verdict counts recompute from ROBUSTNESS_VERDICTS.csv (29 / 27 / 1,839 / 177).
- Card redaction was probed with 12 range forms (finding E3).
- The fast test suite: see the end.

**Verdict.** No finding makes a headline or a reported number wrong. FIX-051, FIX-052, H1 and the chain ordering are sound. The main
new defects:
- the "unread rows" marking does not know CS's setting (V1);
- the value of information now lists one depth quantile three times (V2);
- two low process points: SO pinned a failing invariant test to the old rule, and the FIX-051 chain step mixes a rule fix with a
  value change.

## 1. Model code

### Sound
- **FIX-051 (core.sample `tied`).**
  - A tied row takes its anchor's quantile after the anchor's fold coupling, so the old single depth's coupling is kept.
  - A held anchor gets the quantile its draw would have had: the stream plus the same coupling. That keeps depthslices' common random
    numbers.
  - A tied row that is itself held is skipped.
  - `sampling_args` returns `tied`, and every caller in model/ and pipeline/validation unpacks `*sampling_args(cfg)` (17 call sites
    checked). calibrated.py's cache key includes it.
  - `phase2.robustness` refuses a spec whose tie differs from the base's.
  - `core.tie` (Sobol) maps the anchor's column linearly into the tied row's range. That is right for the designs' uniform columns.
    The tied row's AB columns are overwritten, so its first-order index is 0 and the anchor carries the effect.
- **SO (core.own_supply, own_floor).**
  - Under common, nd_magnet is not in `own`, so it is tracked under `unsourced` exactly as before, when it had no row.
  - Under own it is tracked through `sites_p3.own_floor`. The default always reads sites_p3 (west_inputs p3); west.sites (p2) has
    no nd_magnet, so the missing own_floor there matters nothing.
  - `nd_magnet_supply` is one of bwest's West flags.
  - The old variant reproduces the old rule: same ratio, same tracked set.
- **CS (core.cover_months).**
  - scaled is the old expression exactly.
  - Under own only wheel_blade has a row. The `.cover_months` stress suffix matches exactly two rows: stock.cover_months and the
    new row.
  - Both blocks call the same function.
- **Chain ordering.**
  - Every chain7_*, chain8_* and chain8b_* variant carries `*fix051_old, *so_old, *cs_old`, in that order.
  - The chain runs dy_magnet split (chain8b_dy: fix051, SO and CS old), then FIX-051 (chain8b_fix051: SO and CS old), then
    nd_magnet supply_own (chain8b_so: CS old), then consumable cover (default). Each step turns on exactly one rule.
  - phase8b.old_rows keeps metals at TS's 0.79 until FIX-051's step.
  - The phase-6 chain variants carry no old anchors, as before the hill-climb.

### Findings
- **M5 (low; process). The FIX-051 chain step mixes the dependence fix with D3's value change.**
  - Where: configs/phase8b_changes.yaml (FIX-051: [retal.TC.depth.metals]) and configs/toy.yaml phase8b.chain.
  - The step turns on comonotonic draws and moves metals' low end from 0.79 to 0.6 at once. So hc5 reports only their sum, which is
    what AR M1 criticised in TS's step.
  - Effect: none on the level; the attribution is blurred, with small totals (+0.02 months on M, TC).
  - Fix: a "D-HC-23 values" step before FIX-051, on chain8b_dy with metals at 0.6.
- **M6 (low to medium; a check moved off its failing case).** tests/test_model.py:820-824 pins
  `test_scarce_life_west_keeps_hardware_only_when_short_of_hardware` to nd_magnet_supply_common.
  - The property is that scarce_life never keeps more than the baseline's compute.
  - It fails under west_supply own_net (a robustness spec) whenever a site input is short at baseline: up to 0.14% above the
    baseline. SO showed the old rule fails too at that ratio, so the bug is older than SO. SO's new draw only reached it.
  - Moving the test to the old rule hides a reachable invariant violation. No FIX entry exists (D-HC-25: "no FIX is needed now").
  - Effect: at most 0.14% of West compute in own_net × scarce_life both, which is not a robustness spec. It does not touch the
    headline.
  - Fix: a FIX entry, logged before its effect is looked at, and an xfail test that names it, rather than a test pinned to a
    superseded variant.
- **M7 (low; documentation).** configs/toy.yaml:1451 (depth_slices comment) still gives metals as "0.79-1". The row is 0.6-1, and
  FIX-051 draws it at the shared row's quantile, not "on its own record". model/depthslices.py's docstring was updated; the config was
  not.
- **M8 (low).** Morris still draws metals and ree independently of the shared row (FX1 says so). Under the comonotonic default, their
  Morris effects describe a dependence the model no longer has. Fix: apply `tied` in the Morris design, or note it beside p6_morris.csv.

## 2-3. Derivations and evidence

### Sound
- **FIX-052.**
  - `quarterly` now takes a line-month from GACC where GACC has it, else from Comtrade.
  - CU1-001-c1's quarters sum to the annual counts: 2024 193+224+244+297 = 958, 2025 145+193+202+203 = 743. The 2023 quarters sum
    to 1,089 against 1,086, Comtrade's own monthly/annual revision, which FX1 states.
  - Dutch: 225 / 275 / 207. Means 232.5 and 58.9.
  - The value, the quote and the annual counts are unchanged. The superseding is through `supersedes`, and the census rule carries AR1.
- **D3 (retal.TC.depth.metals 0.6 | 0.9 | 1).**
  - The arithmetic holds: 7.5 / 18.8 is a cut of 0.60, and 7,520 / 36,656 is 0.795.
  - P4S-021 and P4A-010 are cited and grade A, so grade A stands.
- **D4 and D6.** src_flex_lag_q is judgement, grade C, and evidence/evkit/yields.json has "West" [0.0]. dy origin_share is grade B.
- **SO and CS rows.** Both are the old product's ends and central, judgement grade C, with nothing narrowed. Under the range rule that
  is a widening at most.

### Findings
- **E1 (low to medium; a coverage check made vacuous). FX1-001 is the derivation's own range, ingested as evidence.**
  - Where: evidence/tables/evidence.csv:5170 (FX1-001) and derivations.csv:1021 (west.dy_magnet.origin_share).
  - FX1-001 is a "derived" grade-B row whose value is 0.6 | 0.85 | 0.97, the row's own range. Its notes call it "a reading, not a
    measurement".
  - The derivation then lists `"FX1-001": [0.6, 0.85, 0.97]` in `covers`, so `covers_evidence` checks the range against itself.
  - Its quote is DY1-004's Census record, which shows none of the three numbers.
  - The grade moved the right way (A to B), so no value is wrong. But the pattern lets any range be "covered" by ingesting a restatement
    of it, and it was used to get around the grade rule (weakest covered row) rather than amending that rule.
  - Fix: a grade override with a stated reason in the grade machinery (or method `judgement` informed by MG1/DY1). Supersede FX1-001
    as not evidence. Optionally have `covers_evidence` refuse an evidence row whose depends_on and value restate the derivation.
- **E2 (low).** The CS and SO rows keep the product's support, but a PERT on the product's ends with the product of centrals as the mode
  moves the drawn distribution. No evidence argued for that move:
  - wheel_blade cover: mean 15.4 → 20.1 months (+30%), p95 31 → 43;
  - nd_magnet supply: mean 1.81 → 1.90, P(< 1) 0.09 → 0.04.
  - Both readings state the numbers, but call the change "no narrowing". Effect: means within 0.13 months on the 200-draw pairs.
  - Fix: say in D224 and D226 that the mean moves with the family. Or set the mode to keep the product's mean or median (CS: a mode
    of about 5 keeps the mean 15.4, since the PERT mean is (0.6 + 4m + 72) / 6).
- **E3 (low; AR P5 partly fixed).** pipeline/evkit/blind.py:69 (`PAIR`) leaves several forms visible to the verifier:
  - percent ranges ("50%-80%", "60 % to 90 %");
  - multiples ("1.2x-1.8x");
  - "between 0.6 and 1.8";
  - "low 0.6, central 0.85, high 0.97" for a neighbour's row (the target's own values are removed separately).
  - Shares are the commonest quantity in the cards. Fix: allow a unit suffix (%|x|×) on both numbers, and add "between a and b".
- **E4 (low; AR P2's cap set above the cases in view).** pipeline/evkit/locate.py:56 sets `MAX_PAGE_SPAN = 200`. c8's joins span 76
  and 96 pages, and most captured PDFs are shorter than 200 pages, so the cap never binds in practice. The real fix is the "never
  after meaning differs" rule, which landed. Fix: a cap tied to the document (for example the packet naming its pages), or about 20
  pages.

## 4. Reporting

### Sound
- **H1.** The card's SMIC line names smic6-56fc8b88218d, the backtest registered at the canonical run's commit b27ba23, as the brief
  does: 97%, 4%, 1.96x.
- **Live-set count.** It comes from the run's own specs (29).
- **Forecasts.** 14, counted from forecasts.yaml.
- **The brief's EVPI line.** It matches voi_decisions.csv, and settled decisions are worded as settled:
  - M, TC: 3 saturating rows;
  - M-fold, TCf: EVPI at its floor;
  - M-full, TC: 26 / 20 / 16%.
- **The depth table.** Recomputed from depth_decisions.csv and depth_flip.csv.

### Findings
- **V1 (medium; a marking that should flag does not). `unread_rows` does not know model.consumable_cover.**
  - Where: pipeline/reports/unread.py:35-43.
  - It has rules for share splits, own supply, import rate and tc_depth. It has none for CS's setting. Checked on HEAD's toy.yaml: the
    marked rows are nd/dy china_share, nd supply_ratio0 and etch.M0_rel. hbm_thin.wheel_blade.cover_scale is not marked, though the
    default no longer reads it (it is read and discarded in core.cover_months:353).
  - CS.md section 9 says "the 'unread rows' marking will flag it". It does not.
  - Effect: a brief or card built on p6-f49e0abd64d5 (or any run before CS) with current code ranks cover_scale second (VoI 10%, 20%
    of M-full, TC's EVPI). The questionnaire and gap list would point at a row the model no longer reads, while nd supply_ratio0,
    the analogous SO row, is marked.
  - The next canonical run scores it zero itself (FIX-047's read check), so this bites in the stale interval only. That interval is
    the one the marking exists for.
  - Fix: a rule in unread.py. Under consumable_cover own, `<part>.cover_scale` is unread for each part with a `<part>.cover_months`
    row; under scaled, `<part>.cover_months` is unread. Add a test beside test_nd_magnet_supply's unread test.
- **V2 (low to medium). The value of information lists one depth quantile three times.**
  - Where: validation/results/worth_learning.csv rows 23-25 and variance_share.csv.
  - Under FIX-051, retal.TC.depth.ree is the same draw as retal.TC.depth (same range), and metals is a monotone map of it. The VoI
    scores them as three parameters:
    - voi 0.0227 / 0.0224 / 0.0224;
    - variance share 0.0154 / 0.0153 / 0.0153.
  - The ranking, the elicitation selection and any sum over rows count one uncertainty three times. A metals-only study is credited
    with learning tungsten's and the rare earths' depth too.
  - Effect: today these rank 23-25, below the questionnaire's cut, so no reported choice moves. The duplication grows with the row's
    rank.
  - Fix: report tied rows under their anchor (a "tied" rule beside unread_rows, so they are marked "scored with retal.TC.depth"), or
    drop tied rows from the VoI parameter list.
- **V3 (low; information only). SO's and CS's old variants are classed differently.** validation/robustness/spec_classes.csv:113-114:
  - nd_magnet_supply_common is "superseded on evidence", so it leaves the live set;
  - consumable_cover_scaled is "superseded on judgement", so it stays.
  - The two changes have the same shape: the old product's range as an own judgement row, grade C. The difference comes only from
    D224's wording citing evidence ids, which D226 avoided on purpose (CS.md section 7). D-HC-25 notes SO's case.
  - Effect: none on the gate (D-HC-11: the live set is information). The live counts are inconsistent across two like changes.
  - Fix: classify both as judgement, with a manual class override that the classifier records.
- **V5 (low to medium; a check failing on main).** tests/test_phase8_voi.py::test_every_elicitation_target_has_a_question_and_every_question_asks_a_target
  fails at HEAD.
  - validation/results/elicitation_targets.csv, regenerated on round 5's p6-f49e0abd64d5, selects three targets that questionnaire
    version 8 has no question for: west.src_flex_lag_q, hbm_thin.wheel_blade.dom_share_end and west.gallium.supply_growth.
  - QV8 was selected on round 4's p6-172c9c6c33fe. FX2 reported the same failure after round 4.
  - Effect: the questionnaire on file does not ask three of the current run's ten elicitation targets.
  - Fix: re-select the questionnaire after each canonical run (QV9), or freeze the target list with the questionnaire.
- **V4 (low).** pipeline/evidence/research_lists.py:598 still names cover_scale for the HBM consumables' stock cover (CS.md says so;
  not done).

## 5. Process

### Sound
- **Deviation ids.** D224-D227 are unique and taken in merge order. Their SHAs match the plans at their merges (computed above). Both
  old variants are in phase6.specs and robustness_rule.specs.
- **FIX log.** FIX-051 and FIX-052 were logged at f2bf218 (05:24), before the code (fedf7a4 05:31, 93c1a4a 05:37) and before any run.
  - FIX-051's amendment (a held anchor's quantile) is stated as made before any run.
  - FIX-051's logged text said tc_depth_fold would be "in the robustness set". The fix left it out: the `Made` line states this and
    the robustness guard enforces it. A logged plan changed in the block, with its reason given.
- **Untouched rules.** The gate thresholds, the range rule, the census rule's logic and the grade rules are unchanged. COLLECTIONS
  gains AR1, a machinery commit with its test before use.
- **The evkit fixes.**
  - P1: a resolution is recorded in the ledger by hash, a second one is refused, propose ignores unrecorded or edited lines, and
    `--refiles` needs the key.
  - P2: "meaning differs" is never overridden.

### Still open from AR (accepted by D-HC-23 or not done; listed so they are not lost)
- D2: the shared depth's battery input is still narrowed from 0.1 to 0.5 with "no analogue". This was re-reasoned, not widened.
- D5: `covers_evidence` still checks only the listed numbers (see E1).
- M3: no note in D222 that dy_magnet_joint is a hybrid.
- M4 (rest): Morris, Sobol, the VoI and the gap list still include unread rows; see V1 for the marking gap.
- D7, D8, R5, R7 and P1's optional signing.

## Tests and checks
- `pipeline.plan check`: 0 problems.
- The fast suite (`-m "not snapshot and not slow" -n 4`): 839 passed, 13 skipped, 1 failed (V5). The suite rewrites the tracked evidence/parquet files; they were reverted, not
  committed.

## What the lead must do
Nothing is required to merge this file. Suggested order:
1. V1, the unread rule for consumable_cover. This is needed before any brief is rebuilt on a run made before CS.
2. V2, tied rows in the value of information.
3. V5, the questionnaire against round 5's targets.
4. M6, a FIX entry for scarce_life × own_net.
5. E1, replace FX1-001 with a grade override.
6. The lows, as convenient.

## Summary by severity
- **High:** none.
- **Medium:** V1, the unread-rows marking misses CS's hbm_thin.wheel_blade.cover_scale.
- **Low to medium:**
  - V2, the tied depth rows scored as three parameters;
  - M6, an invariant test pinned to the old rule instead of a FIX;
  - V5, three current elicitation targets have no question (a failing test on main);
  - E1, FX1-001 restates the derivation's range as evidence, so `covers` checks itself.
- **Low:** M5, M7, M8, E2, E3, E4, V3, V4.
