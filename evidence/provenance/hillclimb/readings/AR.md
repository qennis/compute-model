# Block AR: adversarial review of the hill-climb's changes (be0f234..81c4134)

**What was done.** I reviewed, read-only, every change merged since be0f234 (134 commits) in five areas:
1. model code;
2. derivations;
3. evidence;
4. reporting;
5. process and the evkit machinery.

I checked against the main checkout's runs/p6-02e25a9d3a50 and runs/p8bchain-20261023-hc3. Nothing in the model, configs, evidence,
params or tests changed; this file is the only commit. Scratch scripts are outside the repository.

Checks run:
- `pipeline.plan check`: 0 problems.
- `pipeline.checks --only lint types secrets raw params plan`: all pass. 1,262 derivations reproduce and 921 raw files verify.
- An extra batch-against-per-draw equivalence run: 12 draws (seed 4242) against the tests' 4, on the default, pullforward,
  mechanisms_all, cert_CA, cert_CA_mirror, growth_per_tool, import_rate_relative and leak_runoff_exponential configurations, every allied
  text. Results are in section 1.
- Headline, calibration, verdicts, depth slices, chain and the R2 forecasts were recomputed from the run files.

**Verdict.** No finding makes a headline number wrong. The headline numbers recompute exactly from the run files:
- 10.53 months at 16 q (3.22 to 18.03), 28.49 at 28 q;
- M-mix 1.12 and M-full -0.22;
- P(> 3 months) 0.955 under the prior and 0.943 calibrated, ESS 869.

One reported number is wrong: the model card's SMIC backtest (finding H1). Several medium findings concern checks or arguments that
passed on weaker grounds than stated. The summary by severity is at the end.

## 1. Model code

### Sound
- **The leakage step (D-HC-13).** The run-off term is clip((window - since) / dt, 0, 1), with `since` the start of the step. It lets
  through the share of each step that falls inside the window, in quarters, in both blocks.
  - In the batch block the parameters are (N, 1) columns (`bchina._columns`), so the window broadcasts per draw over steps.
  - None means no run-off under both rules: `val(None, inf)` for the step and `val(None, 1e9)` for the exponential.
  - A reimposition restarts the window, as the exponential's clock did.
- **C-A's own layer (D-HC-02).** `cert.apply` (model/cert.py:124-130) rewrites only switched levers. It sets the C-A row, decay_q None
  and window None per lever, and the per-lever key takes precedence over the scenario's key in both blocks.
- **FIX-050.** `fleet_growth` counts the working fleet n0, the imports through the same pipeline the run uses, and the domestic tools
  at the A_qualified lag (qual_lag_q) × tau_D_rel. Each is summed to the step before. This matches what the run builds with no cut, and
  the batch twin computes the same thing (model/bchina.py:52-56).
- **Etch's own import rate.** `import_pace` is one function shared by both blocks.
- **The batch memo.** `bchina._pmemo` keys on the whole model block, so variants on one P cannot share stale group statics.
- **The depth split (TS).** `core.depth_rows` matches the exact string `retal.TC.depth`. Every truce-collapse text names the row exactly
  (TC, with TCf and TC6 built on it), and no text writes a product with the depth, so no input escapes the split.
- **The magnet shares (MG, DY).** `core.share_rows` runs after `derived` in both blocks and both West modes. Under split, china_share /
  origin_share = exposure and china_share × (1/origin - 1) = exposure × (1 - origin), both consistent with the new reading of
  origin_share. `west_flags` carries the three new settings.
- **Verdicts.** `verdicts.rule` is the old expression, character for character.
- **Equivalence.** The extra 12-draw run found 0 differing leaves in every configuration and scenario (see the list above).

### Findings
- **M1 (medium; a dependence change without a basis).** configs/toy.yaml:1504 adds `retal.TC.depth.*` to the copula group `fold`.
  - Under the split, the truce collapse's three depth rows are drawn as separate PERTs, coupled only through the fold factor. Its
    correlation, sample.fold.corr, is 0 | 0.5 | 0.9 and marked a placeholder.
  - Before the split, all eight TC inputs read one draw: perfect co-movement.
  - A truce collapse is one decision, so the old rule's co-movement is the better default. Partial independence averages the depths
    across inputs and thins the joint tail where every input is cut deep at once.
  - TS.md:67-69 describes the change but gives no evidence for it. D217 treats it as part of the split.
  - Effect: it moves the West-side delay distribution under TC and TCf. The chain step "TC depth split" mixes this with the value change
    of the metals row, so neither effect is reported on its own.
  - Fix: draw the group rows comonotonically with the shared row. That means the same uniform mapped through each row's own PERT: one
    depth quantile, three ranges. Otherwise state and grade the decoupling as its own deviation and robustness spec.
- **M2 (low; documentation).** configs/phase8b_changes.yaml:32-33 says the chain's variants "carry no ca_layer key, so C-A would read
  the mirror rows". That is false.
  - A variant inherits configs/toy.yaml's `ca_layer: own`. I checked `variant_cfg`: chain7_phase6, chain8_phase7, chain8b_phase8 and
    cert_CA all give own.
  - `cert.ca_layer`'s mirror fallback applies only to a config with no key at all.
  - Effect: none today, because no chain pair runs C-A (the chain's certification scenario is legacy or C-B-fast).
  - Fix: correct the comment. If a chain or reproduction ever runs C-A, give the old steps `ca_layer: mirror` (a `*ca_old` anchor).
- **M3 (low).** The variant dy_magnet_joint is not exactly the rule before.
  - west.dy_magnet.origin_share moved from 0.92 to 0.85 central, and it is still read under joint: by the sites mode's non-Chinese
    supply term and by west_stock_dep.
  - So the robustness spec pairs the old joint china_share with the new origin_share. The chain handles this correctly (its step
    carries the value change); only the robustness spec is a hybrid.
  - Fix: say so in D222 and in the spec class.
- **M4 (low).** Rows still drawn that the default no longer reads:
  - etch.M0_rel under import_rate own;
  - west.nd_magnet.china_share and west.dy_magnet.china_share under split.
  - They still enter Morris/Sobol, the value of information, the gap list and the elicitation, where they will rank as zero or, in a
    stale run, as influential (see R2).
  - Fix: mark rows unread under the default (for example from the flags) and drop or tag them in the value of information and the gap list.

## 2-3. Derivations and evidence

### Sound
- **MG1 and DY1.** Recomputed from the raw Census JSON:
  - by weight 0.921 / 0.889 / 0.903 / 0.824;
  - by value 0.868 / 0.840 / 0.813 / 0.734;
  - unit values $44.5 against $79.3 a kg.
  - Citing MG1, DY1, TD-017 and B2-005 together on one Census series is not double counting, because one grade-A primary source
    suffices.
- **The exposure × origin products.** With independent PERTs they keep the old distributions: means 0.375 → 0.363 (nd) and 0.167 → 0.164
  (dy), quantiles within about 0.01.
- **CU1.** The annual and 2026 counts reproduce from raw.
- **etch.rate_q's arithmetic.** 0.0326 / 0.0499 / 0.0239, and 10,536 = the sum of 2019-2025.
- **RS1 and ally.leakage.window_q.** 122 days = 1.34 q; the low end is 1.0; the units are quarters.
- **C4, C5 and c7's arithmetic, and ally.leakage_ca.NL / .JP.** These match their B17 rows. The NT and QV reason-only edits move no value.

### Findings
- **D1 (medium; a stated basis overstated).** pipeline/evidence/customs_cu1.py:101 (`quarterly`) double counts lithography's 2024 months.
  - The code concatenates Comtrade months before 2025 with every GACC month. GACC's "A" file covers 84862031/84862039 from 2024-01,
    so both sources' 2024 months are summed.
  - Lithography's 2024 quarters total 1,916 against an annual 958. Dutch lithography's total 550 against 275. Every other line's quarters
    match its annual total.
  - Wrong as a result:
    - evidence/hillclimb/cu1_claims.csv CU1-001 and CU1-010: 2024Q1-Q4 386/448/488/594 and 108/132/146/164;
    - the "mean 2023-2025 a quarter" figures: 312.3, which should be 232.3, and 81.8, which should be 58.9;
    - the sentence "lithography fell by two thirds from 2024Q4" in CU.md:65-66 and :116, GR.md:16, FC.md:39 and D212's reason
      (analysis_plan/deviations.yaml around line 3451).
  - True figures: 2024Q4 was 297 (82 Dutch). All lithography's 2025 quarters are 32-51% below that, the Dutch 24-46%. By year, 958 → 743.
  - Nothing computed reads these quarters: the annual counts, etch.rate_q, F8-F14 and BX do not (BX's loader starts GACC at 2025-01).
    GR's decoupling argument still holds, but more weakly: etch flat, lithography down about 20-40%.
  - Fix:
    - take GACC from 2025-01 for these lines;
    - add a test that each group's quarters sum to its annual total;
    - re-ingest CU1-001 and CU1-010 with `supersedes`;
    - correct the sentence in the four places with a census-rule note.
- **D2 (medium; a range rule passed on another quantity's evidence).** retal.TC.depth (derivations.csv:212) keeps its 0.5 low end.
  - D-HC-12 raised it from 0.1 to 0.5 on P4S-011, rare earths, one grade-B secondary relay.
  - After TS, the shared row is read only by tungsten, InP and battery. configs/toy.yaml:351-352 says these have "no record of either
    kind".
  - So their narrowing rests on another group's evidence, which is the reasoning TS rejected when it split. It also rested on a single
    secondary source, which CONVENTIONS' range rule does not allow for narrowing.
  - Effect: about 5% of the old PERT mass (depths 0.1-0.5) is removed for those three inputs under TC.
  - Fix: restore 0.1 for the shared row (widen-only), or give the three inputs their own judgement row as a deviation.
- **D3 (medium).** retal.TC.depth.metals (derivations.csv:1262) narrows to 0.79 on one germanium ratio.
  - That ratio is Jan-Sep 2025 against Jan-Sep 2023. The 2023 base includes the buying ahead of the August 2023 licensing, as the reason
    itself says.
  - The same USGS series against 2024 gives 0.60 (P4S-021). That was set aside because 2024 was "under licensing", yet gallium's 2024
    base was accepted.
  - 0.60 is not listed in `covers`, so the coverage check passes.
  - Fix: a low end of about 0.6, or 0.5 until a clean 2022 baseline is captured.
- **D4 (medium; a metric that flatters).** west.src_flex_lag_q (derivations.csv:827; parameter_grades.csv:977) became "bounding", grade B.
  - Its reason says Bloom bears only on the low end; the 6 and 16 are unchanged judgement.
  - The relabel alone produced campaign 5's corrected yield, 0.5128 → 0.4416 (commit 7539f0c, evidence/evkit/yields.json), described as
    "the first non-zero campaign yield".
  - It also cut the row's gapness from about 0.9 to 0.25.
  - Fix: keep the judgement method (or add a partial-evidence status), grade the central and high C or none, and recompute c5's yield
    (about 0).
- **D5 (low to medium; machinery).** pipeline/derivations/methods.py:229-242 (`covers_evidence`) checks only the numbers the author lists.
  `_states` (:202-207) is a substring test.
  - Left out so the check passes: C5-P02 = 0.93 months below west.battery.stock_months' low end of 1 (derivations.csv:781, kept on a
    noise argument in D-HC-15), and P4S-021 = 0.60 (D3).
  - Fix:
    - require every cited value of the same quantity to be listed or explicitly excluded with a reason;
    - match numbers with `writes_number`;
    - widen the battery stock to 0.93 or record the exception as a deviation.
- **D6 (low).** west.dy_magnet.origin_share is graded A (derivations.csv:1021, parameter_grades.csv:1171) while its reason calls every
  record a proxy. Its central, 0.85, is B10-032's figure for all NdFeB. Fix: grade B or C.
- **D7 (low; conservative).** pipeline/evkit/hillclimb.py:291 does not filter existing claims by `kind` when testing conflicts. An older
  one-sided bound can block a valid narrowing, but it can never cause a wrong one.
- **D8 (low).** etch.rate_q's high end (derivations.csv:1261) is 2023's pace over the end-2023 fleet, while the central and low use the
  fleet at t=0.
  - So F9's upper tail sits above any observed year's pace: p95 515 a quarter against at most 485 in 2021.
  - Fix: say so in the reason and in F8/F9's mapping notes when they resolve.

## 4. Reporting

### Sound
- **Headline and calibration.** These reproduce exactly from draws.parquet, headline_grid6.csv and calibration_weights.csv:
  - logistic on sample.china_soften.factor, intercept -1.72653, slope 2.25004;
  - weights normalised; ESS 869.29;
  - weighted p50 9.788 (2.627 to 17.200); P(> 3) 0.9432.
- **Weighted quantiles.** `wquantile` reduces to type 7 when the weights are equal.
- **Verdict tables.** Recomputing min and max from ROBUSTNESS.csv reproduces ROBUSTNESS_VERDICTS.csv: 29 robust and 177 robust false,
  with robust false always a subset of fragile. Floors and binding specs show no off-by-one.
- **Depth flip.** The flip for M-full, TC (0.841) is the right interpolation.
- **Chain hc3.** Its last step equals the canonical run (differences about 1e-14).
- **BIS.** 8.25 / 12.52 match cert_headline8b.csv.
- **R2.** `forecasts_r2 --check` passes, and its sampler matches the run's draw_parameters.parquet to 6e-14.
- **Staleness after MG and DY.** The canonical run predates them. Their 200-draw estimates move the means by 0.01-0.08 months and P(> 3)
  by at most 0.035, with no S. 4281 choice changed, so the headline is not materially stale. The value of information is stale (R2).

### Findings
- **H1 (high; a reported number wrong).** pipeline/reports/model_card.py:56 hard-codes the SMIC backtest run "20261015-smic-p6"
  (phase 6).
  - The card reports 92% in range, 13% at or above central, median 1.97×.
  - The canonical run's own backtest (smic6-73227613e127, same commit) gives 97%, 4.5% and 1.96×, which the decision brief reports.
    The two documents disagree.
  - This is older than the hill-climb, which put the two documents side by side.
  - Fix: use `decision_brief.smic_run(run)`.
- **R2 (medium).** The value-of-information ranking in the brief and card ranks west.nd_magnet.china_share first (10%, "elicitation
  T42"). Under the default split, that row is drawn but no longer read.
  - decision_brief.py:464-468 flags only rows whose values changed, so a structural change passes silently.
  - Fix: also flag ranked rows the current config does not read (see M4), or note the merges after the run.
- **R3 (medium).** The brief's EVPI line for the S. 4281 choice (decision_brief.py:470-480, from validation/results/voi_decisions.csv)
  presents saturated or noise-level shares as decisive.
  - For M, TC (EVPI 0.0154 months), four rows each have EVPPI = EVPI exactly.
  - For M-fold, TCf, every row equals EVPI equals the noise floor (0.004819), with above_noise False. The brief still prints three etch
    rows at 100%, because it filters on `above_noise_ranked`.
  - Fix: when EVPI is at or below the noise floor, or two or more rows saturate, say the choice is settled. Look at the EVPPI estimator's
    overfit on small EVPI.
- **R4 (low).** verdicts_md.py:38 counts superseded specs from the current spec_classes.csv (now 29), not from the run's set (27). The
  card says "without the 28". Fix: count only the specs in the run.
- **R5 (low).** The C-A scenario set in model/verdicts.py includes cert_CA_mirror, which is classed superseded on evidence. The C-A
  reading therefore spans both layers, while the brief's C-A band is own-only. Fix: state this, or drop superseded specs from scenario
  sets.
- **R6 (low).** decision_brief.py:426 says "retal.TC.depth held at each depth". After TS, the rare-earth row is held too and the metals
  row stays drawn. Fix: reword.
- **R7 (low; latent).** pipeline/validation/calibrated.py:208-211 (`h1_rows`) does not filter draws.parquet by slice. It is harmless
  while only one slice is stored.
- **R8 (low).** Provenance and stale counts:
  - the brief's header says "5e19780+uncommitted";
  - "of 1,000" is hard-coded;
  - the card says "7 forecasts, first resolves 2027-06-15" (now 14, first 2027-02-28);
  - the brief counts 1,234 graded rows while the card's database counts 1,260 derivations.
  - Fix: rebuild after the next canonical run, and refuse a dirty tree for a release brief.

## 5. Process and evkit

### Sound
- **Deviations D202-D223.** The ids are unique. Every merge's plan SHA equals the `new_plan_sha256` of the deviations it brought: CA D204,
  HG D205/206, RV D209/210, D-HC-14 D211, GR D212/213, CW D214, RS D215/216, TS D217/218, MG D219/220, DY D221/222/223. D203 is type
  `changed`, which needs no SHA.
- **Robustness specs.** The old rule of every replaced default is in both the plan's and toy.yaml's specs.
- **FIX-050.** It was logged at 054344d (00:27), before the fix at 7438bc6 (00:41). Its effect lines came later. No unlogged fix was
  found.
- **Untouched rules.** The gate thresholds (fuzzy_min 90), the census rule and the derivation machinery were not changed.
- **Machinery before use.** Each machinery change landed in its own commits with tests before it was used: resolve, cross-page quotes,
  RR, rekey, regate.
- **regate** re-gates only packets whose last gating failed.
- **rekey** is append-only and allowed once per plan.
- **Independence by producer** only merges sources, never splits them.
- **One-sided bounds** narrow only their own end, need the A/B threshold, and turn a contradiction into a conflict. I tested 2|6|16:
  a grade-A lower bound of 3 narrows it to 3|6|16; a lower bound of 7 is a conflict.

### Findings
- **P1 (medium; a check could pass wrongly).** Lead resolutions are neither signed nor in the ledger.
  - Where: pipeline/evkit/cli.py:267-301 (resolve) and :316-328 (propose).
  - Verifier verdicts are signed with an HMAC, but a line in verify/resolutions.jsonl is not, and propose does not reject a second line
    for a packet. Anyone who can write the file can turn a signed needs-human verdict into "accepted" at grade A, which alone meets the
    narrowing threshold.
  - `--refiles` (cli.py:225-236) accepts a packet the blind verifier never saw (C5-P08, cited for west.src_flex_lag_q).
  - Effect today: none. Every resolution matches D-HC-15, D-HC-18 and D-HC-19.
  - Fix: record resolutions in the ledger and have propose ignore any the ledger lacks; reject duplicates; optionally sign with a lead
    key.
- **P2 (low to medium).** pipeline/evkit/locate.py:352-419 (`_across_pages`) has no limit on page span.
  - It also runs after a single-page "meaning differs", so a join of fragments from page 1 and page 80 can replace a single page that
    states a different number.
  - It was built after c8's packets had failed, so the gate was loosened with those packets in view. Outcome: nil, because every c8
    packet ended rejected.
  - Fix: no cross-page fallback after "meaning differs"; cap the span or require the packet to name its pages.
- **P3 (low).** docs/hillclimb/DECISIONS.md:212-213 (D-HC-17) says "every earlier proposal is unchanged". For c5 that is false: the
  Bloom claims now key to one producer (RR.md:115-122 says so).
  - evidence/evkit/campaigns/c5-west/proposals.csv still holds the pre-RR proposal, which narrows 16 to 1.287 on one firm.
  - No value is affected (D-HC-15 set 1|6|16 by hand).
  - Fix: correct the sentence; re-run propose on c5 or mark the file superseded.
- **P4 (low).** Renumbering left references out of step:
  - validation/forecasts.yaml:301 (frozen R2) cites D221, while the code (forecasts_r2.py:164) and deviations.yaml say D223;
  - FC.md:102 gives D223's SHA as ed4ee592…, while the merged entry has 4f9d0bcf….
  - Fix: a note outside the hashed part, and update FC.md.
- **P5 (low).** pipeline/evkit/blind.py:67-77 (`redact_card`) redacts only "a | b | c" triples. A neighbouring row's "0.5-1" or
  "0.5 to 1" reaches the verifier. Fix: also redact those forms.

## What the lead must do at merge
Nothing is required to merge this file. Suggested order of fixes:
1. H1, the model card's SMIC run.
2. D1, CU1's quarters and the "two thirds" sentence.
3. M1, a comonotonic truce-collapse depth, or its own deviation and spec.
4. D2 and D3, the TC depth low ends, through derivations with deviations.
5. D4, src_flex_lag_q's grade and c5's yield.
6. P1, resolutions in the ledger.
7. R2, R3 and M4, the value of information.
8. The low findings, as convenient.

## Summary by severity
- **High:** H1, the model card's SMIC backtest from a hard-coded phase-6 run.
- **Medium:**
  - M1, truce-collapse depths decoupled through a placeholder correlation;
  - D1, lithography's 2024 quarters double counted, which overstates GR's basis;
  - D2, the shared TC depth narrowed on another group's evidence;
  - D3, the metals depth narrowed on an inflated base;
  - D4, src_flex_lag_q's relabel counted as campaign yield;
  - R2, a stale value-of-information ranking;
  - R3, saturated EVPI shares shown as decisive;
  - P1, unsigned resolutions outside the ledger.
- **Low to medium:** D5 (`covers_evidence` checks only listed numbers); P2 (the cross-page locator).
- **Low:** M2, M3, M4, D6, D7, D8, R4, R5, R6, R7, R8, P3, P4, P5.
