# Pre-registration: YMTC years 2-4 as a held-out observable (block YM, AR4 A3)

Registered 2026-10-23 by hill-climb block YM, deviation D236. Brief: docs/hillclimb/briefs/YM.md; finding: docs/hillclimb/readings/AR4.md
("YMTC is used for year 1 only", A3, and "What the lead should do", item 4). **Committed before the model was run on any year-2-4
quantity.**

## 0. What was seen before this file

- **The record was seen.** AR4 read it, and so did the author of this file: the evidence rows named below, and one new capture (Yole,
  May 2023, YM-001). The values of the observables are therefore known. What is not known is the model's prediction of them.
- **No model output for years 2-4 was computed or looked at** by the author before this commit. That covers the YMTC replay's
  chip_rate, its fleets (N), its domestic deliveries (A), the no-cut baseline path, and any of these at any quarter after 2023Q4.
  The run's year-1 results (validation/results/episode_ymtc.parquet in the main checkout, and AR4's table) were not opened either.
- **What the author did look at:**
  - the replay's structure: configs/ymtc.yaml, model/china.py `_groups` and the fleet loop;
  - the names (not the values) of the keys that `china.simulate` returns;
  - the replay's input rows (params, params_ymtc);
  - whether 300 draws of the episode's sampler are the first 300 of its 1,000 (they are).
- **One structural expectation follows from the inputs alone, and is stated now so that it cannot be found later.**
  - In this replay the no-cut fleet grows at China's national import pace: litho.M0 / litho.N_W0, about 16/390 = 4.1% of the t=0
    fleet a quarter at the centrals, with etch at the same relative pace.
  - Lithography is not cut. Under bottleneck_mode min it caps output at about 1 + 13 x 0.041 = 1.53 times the t=0 level by 2026Q1
    at the centrals. Draws with a high litho.M0 (up to 30) raise that cap.
  - The record's 2026Q1 central is 1.90. A shortfall on observable O1 can therefore come from the replay's baseline pace, which is
    not YMTC's own expansion plan, as well as from the domestic response. Section 3 decomposes the two, using a no-cut diagnostic
    registered here.

## 1. Observables

The draws are the first 300 of the YMTC episode's sampler: `model.core.sample` on configs/ymtc.yaml, seed 1, PERT with the copulas.
- They are draws 0-299 of validation/results/episode_ymtc.parquet, and, parameter for parameter, draws 0-299 of the canonical run
  (one stream per parameter).
- The run is one process, with no parallel workers (COMMON.md machine limits).
- The replay is configs/ymtc.yaml as it stands at this commit. Its grid is 2022Q4 to 2026Q3, steps 0-15, which covers every quarter
  below, so **no extension of the horizon is needed.**
- Quarter indices: 0 = 2022Q4 (the cut), 8 = 2024Q4, 13 = 2026Q1.
- `out` is chip_rate under scenario US_only and `base` is chip_rate under scenario 0, both at quarter steps. The existing dip
  observable already measures against `base[0]`.

| id | Model quantity | Record: value (low-high, read as a 95% interval) | Scale | Model discrepancy (sd) | Evidence |
|---|---|---|---|---|---|
| O1 `out_2026q1` | out[13] / base[0] | 1.90 (1.57-2.42) | log | 0.15 | YM-002 (from B16-025, P1A-016, P1S-039, B14_fabs-018.2, P1A-061, Q3-I-104, YM-001) |
| O2 `out_2024q4` | out[8] / base[0] | 1.24 (1.00-1.53) | log | 0.15 | YM-003 (from P1S-010, YM-001, P2S-045, P1A-015, P1A-061, Q3-I-104) |
| O3 `dom_share_added` | etch group, US_only: (N_D[13] - N_D[0]) / ((N_W[13] - N_W[0]) + (N_D[13] - N_D[0])) | 0.80 (0.50-1.00) | linear | 0.10 | YM-004 (from Q7-C-134, Q3-I-081, P2S-046, P1S-011, B16-025, P1A-061, YM-001) |

How the records were turned into these values. YM-002 to YM-004 in evidence/tables/evidence.csv give the full derivations.
- **O1.**
  - 2026Q1 capacity is 180|200|230 k wafers a month: B16-025, and Reuters via P1A-016 (two fabs, 200k).
  - The 2022 pre-cut level is 95|105|115 k: TrendForce gives about 105k for 2022 (P1A-061); the phase-1 design was 100k (Q3-I-104);
    Yole put the 2023 cap at 115-120k (YM-001).
  - The ratio's central is 200/105. Its interval runs between the extremes of the two ranges.
  - These are capacities, not output. Utilisation was 98% in 2026Q1, and 2022's is unknown. The replay has no demand side, so its
    output is its capacity.
- **O2 (the stall).**
  - End-2024 capacity is about 130k (P1S-010, a single secondhand report).
  - Low: 115k, the Yole cap held, with the 12-month freeze in expansion (P2S-045).
  - High: 145k, YMTC's pre-cut plan for 2023 (TrendForce), the path with no stall at all.
  - The denominator is the same as O1's.
- **O3.**
  - The domestic share of the tools added since the cut is derived from the fleet, as (s26 C26 - d0 C22) / (C26 - C22).
    - s26: the April 2026 fleet-wide domestic share, 0.40|0.45|0.50.
    - d0: the pre-cut share, 0.05|0.12|0.20; P1S-011 has about 80% of tools from the US and Japan in 2020.
  - The central is 0.815 and the lowest corner 0.54. The low is rounded outward to 0.5, the level of Phase 3, the one fab built
    wholly after the cut. The high is capped at 1.
  - The sources' basis (count or value, all tools or etch and deposition only) is not stated. YMTC's lithography is all foreign,
    so an etch-and-deposition share is at or above the all-tool share. The model's etch group stands for etch and deposition.

**The model-discrepancy terms are fixed now and are not fitted.**
- 0.15 on the log scale for O1 and O2. The SMIC episode uses 0.1. Here the term is half as large again, because the replay's no-cut
  growth is China's national pace and not YMTC's own NAND plan, and because NAND is not the logic the rows were built for.
- 0.10 for O3, for the unknown basis of the shares.

**The scoring rule** is the one every other observable uses: `Observable.implausibility`,
|transform(pred) - transform(value)| / sqrt(sigma_obs^2 + discrepancy^2), with sigma_obs = (transform(high) - transform(low)) / 4.
A draw is ruled out by an observable when that value is 3 or more (CUTOFF in calibrate.py). In numbers:
- O1 rules a draw out when its prediction is below 1.09 or above 3.31.
- O2 rules a draw out when its prediction is below 0.71 or above 2.15.
- O3 rules a draw out when its prediction is below 0.32. Nothing above can be ruled out, since 0.80 + 3 x 0.16 is beyond 1.

**Not registered, and why.**
- *Quarters until output regains its pre-cut level.* The record shows no fall below the pre-cut level: capacity held and then grew.
  The existing year-1 observable `dip` already scores that.
- *YMTC's share of world NAND, about 13% by 2026Q1.* The replay has no world NAND market to divide by.
- *Phase 3's domestic share on its own.* Phase 3 produces from 2027, after the grid ends. It enters only as O3's low-side corroboration.

**Diagnostics** are reported but not scored:
- `base_2026q1` = base[13] / base[0] and `base_2024q4` = base[8] / base[0]: the replay's no-cut path.
- `cut_ratio_2026q1` = out[13] / base[13].
- The year-1 observables of the same draws (year1_loss, collapse, dip), for the joint reading.

## 2. Verdicts (fixed now)

For each of O1-O3, on the 300 draws:
- **share_ok**: the share of draws with implausibility under 3.
- **The record's central's percentile** in the draws' predictions.
- **The median signed residual**, (transform(pred) - transform(value)) / s: its sign says whether the model is low or high.

The verdict on each observable:
- **PASS** if share_ok >= 0.50.
- **WEAK** if 0.05 <= share_ok < 0.50.
- **FAIL** if share_ok < 0.05.

**A directional bias** is flagged, whatever the verdict, when the record's central lies outside the 5th-95th percentiles of the
predictions.

**The joint reading** is the share of draws with all three under 3, and that share among the draws the year-1 observables do not rule
out (I_max of year1_loss, collapse and dip under 3).

**A held-out score.** The weights from calibrating on year 1 (year-1 NROY indicators) score O1-O3 by CRPS on the observable's scale,
against equal weights. Skill = 1 - CRPS_calibrated / CRPS_prior. A positive skill means year 1 points towards years 2-4.

## 3. What a pass or a fail means, and what it is evidence about

**Which parameters.** For each scored observable, on the 300 draws, the following are reported:
- the Spearman correlation of the signed residual with each row below;
- the two-sample KS statistic of the observable's NROY draws against all draws, with its 5% critical value;
- the median shift as a share of each row's sampled range.

The same measures as calibrate.py are used, so the results compare with constrained_parameters.csv. The rows are:
- etch.alpha_tool, etch.delta_tool_q, etch.A_rel_start, etch.A_rel_end, etch.A_ramp_q;
- etch.qual_lag_q, etch.tau_D_rel;
- sample.china_soften.factor;
- ymtc.us_share;
- etch.service_loss, etch.service_tau_q;
- litho.M0, litho.N_W0, etch.M0_rel, etch.headroom.

All other sampled rows are reported too, ranked by KS. "Constrains" means KS above its 5% critical value, as in calibrate.py.

**How the result is read.**
- **O1 or O2 low, with the no-cut diagnostic also below the record's low.** The gap belongs to the replay's baseline pace: China's
  national import pace, and the uncut lithography cap of section 0. It is not evidence about the domestic response, and it is
  reported as a limitation of the replay.
- **O1 or O2 low, with the no-cut diagnostic inside or above the record's interval.** The cut's loss net of the response is too large
  in the model. Read the residual correlations:
  - a positive correlation with etch.alpha_tool or etch.A_rel_end, or a negative one with etch.delta_tool_q, says the default
    domestic response is too slow;
  - the same with the service rows says the fade is too strong.
  Either is the direction AR4 found in the SMIC backtest: the model overstates the damage of controls.
- **O1 or O2 high.** The model is too optimistic about YMTC under the cut. That direction would lower confidence in the low-delay
  stories.
- **O3 low.** The model's domestic share of new tools is too low: evidence on etch.A_rel_start, etch.A_rel_end and
  etch.alpha_tool, read through the correlations.
- **A PASS** says that the record at the headline's horizon does not contradict the default's domestic-response rows. That holds
  only for etch and deposition: YMTC kept lithography and its service, so the test says nothing about substituting for scanners,
  and it bounds that speed only from above (AR4).

**What the lead must do with it:**
- Report the result in the history section of the brief and the card, whatever the verdict.
- Not re-fit, and not change a default, a range or the calibration's weights on this result. A change that the result suggests is
  its own registered decision and deviation.
- Leave the calibration untouched. The held-out observables are kept out of `Episode.observables`, so history_matching.csv,
  heldout_scores.csv, calibration_weights.csv and the calibrated reading are unchanged. This is a memory-chain episode, so under
  D214 it is not a promotion datum.

## 4. Execution

- **Code.** pipeline/validation/episodes.py gains `Episode.held_out`, a list of `Observable` scored separately from `observables`.
  `YMTC.held_out` holds O1-O3, and `YMTC.simulate` returns the quantities above.
  pipeline/validation/ymtc_y24.py runs the 300 draws in one process and writes validation/results/ymtc_y24_scores.csv and
  validation/results/ymtc_y24_params.csv.
- **Tests** check, before the run, that the held-out quantities are computed as defined above from `run_scenarios`' paths, and that
  `observables` and `I_max` are unchanged.
- **The result** is reported exactly as registered, a failure included, in docs/hillclimb/readings/YM.md.
- **If something here cannot be run as written**, the observable affected is reported as not executable, with the reason. It is
  not repaired with a new choice after the result is seen.
