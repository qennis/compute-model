# Pre-registration: China's import response to the controls of 2022-2025 (the import-response backtest)

Registered 2026-10-23 by block BR (hill-climb round 1), deviation D202, `results_seen_first: no`. DECISIONS.md D-HC-11 point 3;
PLAN.md round 2 item 2. **Committed before anyone on the project has looked at the customs series this test uses.** The author did
not open trade_data/out, trade_data/clean, trade_data/raw*, raw/gacc, raw/trade, collection CU1, the A1/A3 ledger rows, any file of
block CU, or any web page that gives China's imports of fab tools by month or year (docs/hillclimb/readings/BR.md says what was read).

The executing block follows this file as written. It may not change a line, month, window, baseline, statistic, noise model or
threshold after it has opened the data. If something here cannot be executed as written, the cell it affects is reported **not
executable** with the reason; it is not repaired with a new choice. Anything new it wants to add is a secondary analysis, labelled
results-seen, with no power over verdicts.

## 0. What the test can and cannot decide

| Specification (configs/toy.yaml variants; all in the robustness set) | Switches | Tested here? |
|---|---|---|
| `surge` | model.surge: true | **yes**: the surge observable S (section 1.1) |
| `pullforward` | model.pullforward: true | **yes**: the run-off observable Q (section 1.2) |
| `mechanisms_all` | surge, pullforward, idle_tools, service_local | **yes, on its surge and pull-forward parts** (section 1.3). idle_tools and service_local are not tested, and stay in the gate as their own specs |
| `import_qual_arrival`, `import_qual_all`, `fix046_old` | the qualification pipeline (import_qual, import_qual_scope, import_backlog) | **no.** Customs counts record a tool's *arrival*. The qualification lag runs from arrival to production, so no customs observable separates these specs from the default. They cannot leave the gate through this test |
| `no_imports` | model.chip_imports: false | **no.** That switch concerns chip imports, not tool imports |

The default (model.surge false, model.pullforward false) is tested on the same observables. Section 3.4 says when it fails.

**Whether the model can be run on the historical dates.** It cannot be run as it stands. Its grid starts in 2027Q1, its fleets and
import paces are calibrated to that date, and the cut timing is measured from the bill's enactment. The SMIC replay
(configs/smic.yaml, from 2022Q4) covers SMIC's advanced lines only, and its cuts begin at its first step, so no window before a cut
exists in it. The two mechanisms tested here, however, act on a group's import path in closed form: the path is a function of four
parameters and the dates. The predictions are therefore computed **analytically from the model's own formulas**, on the canonical
run's own parameter draws. Those formulas are model/china.py `_groups` (pullforward, lines 287-290; surge, lines 328-334; parts,
lines 552-554) and model/bchina.py (lines 760-761, 867-874, 1115-1120). A test asserts that the replica equals the model's import path
(section 4).

## 1. Mechanisms and what each predicts

Notation: `m0` is a group's baseline import pace (tools a quarter) under the rules already in force, `k = min(surge.multiple,
surge.delivery_cap)`, `s = import.pullforward_share` and `D = import.pullforward_decay_q`. Draws: the canonical sampler
`model.core.sample(load_params("params"), 1000, seed 1, *sampling_args(configs/toy.yaml))`, which uses PERT and the configured
copulas: the 1,000 draws of the canonical run. The ranges registered with this test are surge.multiple [1, 1.4, 2.4],
surge.delivery_cap [1, 1.6, 2.6], import.pullforward_share [0, 0.15, 0.4] and import.pullforward_decay_q [4, 8, 16] (quarters).
If one of these rows changes before the test runs, the test runs on the ranges in force and reports both. **There is one exception.
If the change rests on evidence that includes the customs series used here (for example through block CU), the test runs on the
ranges registered here,** because a test cannot use its own data twice.

### 1.1 surge (model.surge)
The model's mechanism: between a rule's passage and its cut, China orders ahead. The tools of `surge.window_q` quarters, at `k`
times the baseline pace less the baseline's own, arrive before the cut begins: an excess of `(k - 1) x window x m0`. The model
applies this to every group the cut reaches, at the group's whole pace, and to part imports with the same `k`. On the historical
record the window is fixed by the rule dates: it runs from announcement to effect.
- **Observable S** = (mean seasonally adjusted pace in the window) / (mean seasonally adjusted pace in the baseline period) - 1.
- **surge predicts S = k - 1**, whatever the window's length (the excess divided by window x m0). On the canonical draws:
  2.5% 0.090, 5% 0.114, median 0.391, 95% 0.788, 97.5% 0.875. Every draw is above 0.05, because the low ends of both ranges are 1
  and the PERT puts almost no mass there.
- **The default predicts S = 0.** Imports run at the baseline pace until the cut.
- A draw's surge falls inside the window, so where it falls within the window does not change S. The model places it in the step
  before the cut, which is why every window below runs to the cut.

### 1.2 pullforward (model.pullforward)
The model's mechanism: the share `s` of today's pace is buying ahead of controls. It runs off linearly over `D` quarters, cut or no
cut: `m0(t) = M0 x (1 - s x min(t/D, 1))`, with t in quarters from the reference date T0 at which the pace is measured.
- **T0 = 2024-01**: the first month with every 2022-2023 rule in force. These are the US rule of 2023-11-17, the Dutch measure of
  2023-09-01 and Japan's of 2023-07-23. The pace measured from T0 corresponds to the model's M0, which is the pace under the rules in
  force at its own t = 0.
- **Observable Q** = (imports in the later period) / (imports in the earlier period) - 1, on the same calendar months, so seasonality
  cancels:
  - **Q_A (primary):** calendar 2025 against calendar 2024, the pooled groups (section 2).
  - **Q_L (co-primary, litho only):** January-August 2026 against January-August 2024.
- **pullforward predicts Q = mean over the later months of (1 - s min(t/D,1)) / mean over the earlier months - 1**, with t at the
  middle of each month. On the canonical draws:
  - Q_A: 2.5% -0.179, 5% -0.162, median -0.078, 95% -0.024, 97.5% -0.019.
  - Q_L: 2.5% -0.266, 5% -0.248, median -0.133, 95% -0.042, 97.5% -0.032.
- **The default predicts a constant pace less whatever later cuts remove: Q at or below 0**, by an amount the test does not know (the
  US rule of 2024-12-02, the Dutch measures of 2024-09-07 and 2025-04-01). Cuts only lower Q.
- **The confound and why the exit stays valid.** Later cuts lower Q, and the size of each cut on a customs line is not known.
  - A decline is therefore evidence neither for pullforward nor against the default.
  - A draw is nevertheless inconsistent with the record whenever its own predicted Q is below the record's lower bound. Adding a cut
    could only push its prediction further down.
  - That one-sided comparison is the exit rule in section 3.3.

### 1.3 mechanisms_all
Its surge and pull-forward parts act together.
- **On S**, the pace in both periods carries the run-off. The run-off is taken from the start of the baseline period in use (the
  "today" pace is the baseline), so the prediction is `S = k x pf(window) / pf(baseline) - 1`, where pf is the mean run-off factor
  over the period's months.
  - This lowers the predicted surge, so it makes an exit harder: it is the conservative choice.
  - Canonical draws (5%, median, 95%): baseline B1 with window W2, 0.073, 0.339, 0.729; baseline B12 with window W2, 0.025, 0.299,
    0.683. With window W1 the figures are within 0.008 of these.
- **On Q**, mechanisms_all predicts what pullforward predicts. No surge window falls inside the Q periods except the litho window of
  2025-02 to 2025-03, and that window lies outside both of Q_L's periods.
- idle_tools and service_local have no customs observable.

### 1.4 Rule dates (from the evidence tables' rule rows; no customs data)
| Cluster | Announcement (row) | Effect (row) | Window months used |
|---|---|---|---|
| US 2022 | 2022-10-07 (Q8-R2-048, Q5-R1-025) | 2022-10-07; some parts 2022-10-12 and 2022-10-21 (Q8-R2-048) | none (zero window): S is not defined |
| **Allied 2023 (primary surge episode)** | Netherlands 2023-03-08, cabinet letter (Q8-R3-057 / EVK32-Q8-R3-057); Japan's draft 2023-03-31 (EVK32-Q7-B-056) | Japan 2023-07-23 (Q8-R2-055; EVK32-Q8-R3-049); Netherlands 2023-09-01 (Q8-R3-035 / EVK32-Q8-R3-035) | **W2 = 2023-04..2023-08 (primary); W1 = 2023-04..2023-07** |
| US 2023 | 2023-10-17; Federal Register filing 2023-10-18 (EVK32-Q8-R2-049) | 2023-11-17 (Q8-R2-049) | 2023-10..2023-11 (secondary) |
| Netherlands 2024 | 2024-09-06 (Q8-R3-033) | 2024-09-07 (Q8-R3-033) | none (zero window) |
| US 2024 | 2024-12-02 (Q8-R2-050) | 2024-12-02, with compliance dates up to 29 days later (Q8-R2-050) | none for S (an excluded month, 2024-12, in the secondaries) |
| Netherlands 2025 | 2025-01-15 (Q8-R3-034) | 2025-04-01 (Q8-R3-034) | litho 2025-02..2025-03 (secondary) |

- **Why the windows run to the effect.** The model's surge arrives in the step before the cut, so a window must run up to the effect.
  - W2 runs to the last effect of the cluster that was announced first, the Dutch one.
  - W1 stops at Japan's effect.
  - Japan's cut covers about a week of July and all of August inside W2, for its own vendors. A cut inside the window lowers S, so
    an exit must hold on both windows (section 3.3).
- **Months before the announcement are not in the window.** Press reports of an allied agreement before 2023-03-08 are not on
  record. If such buying ahead exists, it raises the baseline and so lowers S, and the exit conjunction with the 12-month baseline
  B12 (section 2.2) guards against it. The executing block may not move the window on such reports.
- **Rows the record lacks.** Rule rows that are not on record are not used: licence revocations, the end dates of shipping licences,
  and reports of agreements. The executing block may ingest such a row before it opens the data, and use it only to add a secondary.

## 2. The data

### 2.1 Lines (China's 8-digit import lines, trade_data/HS_MAPPING.md section A; counts in machines `u`, values CIF in USD)
| Group | Lines | Role |
|---|---|---|
| **litho** | 84862031 + 84862039, always summed (the mid-2023 reclassification between them; HS_MAPPING.md) | primary pooled series; the co-primary Q_L |
| **etch** | 84862041 + 84862049 | primary pooled series |
| **deposition** | 84862021 + 84862022 + 84862029 | primary pooled series |
| thermal | 84862010 | secondary |
| implant | 84862050 | secondary |
| other 8486.20 | 84862090 | secondary (inside "all 8486.20") |
| parts | 84869099 (values only: parts have no machine count) | secondary; the model's surge on parts uses the same `k` |

**The primary series is the pooled count of litho, etch and deposition machines**, summed by month: these are the model's tool
groups (litho; etch; deposition is the HBM chain's hbm_depo context). Values (the same lines summed in USD) are the second measure.
An exit needs both (section 3.3).

### 2.2 Months
- **Comtrade monthly, China as reporter, all partners:** 2019-01 to 2024-12, every line above.
- **GACC monthly** (HS_MAPPING.md: the browser exports, 2024-01 to 2026-08) for the litho lines from 2025-01 on. 2024 comes from
  Comtrade; HS_MAPPING.md records that the two sources agree to 0.01% in 2024.
- **Annual 2025** for the non-litho groups: the annual tariff-line file for China.
  - Q_A takes 2024 and 2025 from the same kind of file: the annual file for both years where both exist. Otherwise 2024 is the sum
    of the Comtrade months and 2025 is the annual file, and the report says so.
  - Litho's 2025 is the sum of the GACC months.
  - If no annual 2025 file exists for a non-litho group, Q_A is not executable. Q_L still runs, and section 3.3's pull-forward exit
    then rests on Q_L alone, with the same conjunction over measures.
- **Periods:**
  - **Residual pool (noise):** the months 2019-07 to 2022-08 at which the centred 2x12 moving average is defined on 2019-01 to
    2023-02. That is 38 months, all before any window in this test.
  - **Baselines for S:**
    - **B1 = 2022-11..2023-02** (primary): after every part of the US 2022 rule had taken effect (2022-10-21) and before the first
      allied announcement.
    - **B12 = 2022-03..2023-02**: twelve months. It mixes the months before and after the 2022 rule and averages over every
      calendar month.
  - **Windows for S:** W2 (primary) and W1 (section 1.4).
  - **Q periods:** for Q_A, calendar 2024 and calendar 2025; for Q_L, 2024-01..2024-08 and 2026-01..2026-08.
- **Missing months.** A missing month in any period of a primary cell makes that cell not executable: there is no imputation. A zero
  reported as zero is data. A line code that changes inside 2019-2026, other than the documented litho split, is summed with its
  predecessor where the tariff maps one to the other. Otherwise the cell is not executable.

### 2.3 Seasonality
Ratio to the moving average, fixed now:
- On each series (pooled counts; pooled values; each secondary group) over 2019-01..2023-02, MA_t is the centred 2x12 moving average.
  The ratio is r_t = x_t / MA_t for t in 2019-07..2022-08.
- The factor f_m is the mean of r_t over the months with calendar month m, rescaled so the twelve factors sum to 12.
- The adjusted series is Y_t = x_t / f_m(t).
- Lunar New Year moves between January and February. B1 holds both months, so it averages across the move. The factors are not
  re-estimated on later data.
- Q compares the same calendar months, so it uses the unadjusted totals. Seasonality cancels.

### 2.4 Lumpiness (single high-value machines) and other noise
- No winsorising and no deletion of outliers. A lump is part of the noise, and the noise model draws it from the series' own past.
- The residuals e_t = r_t / f_m(t) - 1 over the pool carry every lumpy month of 2019-2022 (a single scanner in a month's value) into
  the bootstrap. Pooling three groups dampens lumps in counts.
- Values are the measure most exposed to lumps, so an exit needs counts and values to agree.
- Prices are not deflated. The periods compared are at most 32 months apart, and a test of the mechanism compares paces, not
  dollars.

## 3. Statistics, noise model and thresholds

### 3.1 Point estimates
- **Ŝ** = mean_W(Y) / mean_B(Y) - 1, for each measure (counts, values), baseline (B1, B12) and window (W2, W1).
- **Q̂_A** = Σ2025 / Σ2024 - 1 and **Q̂_L** = Σ(2026-01..08) / Σ(2024-01..08) - 1, for each measure.
  - For Q_A on values, litho 2025 is the GACC sum.
  - For Q_L the measure is litho only.

### 3.2 Noise: a block bootstrap of the data's own month-to-month variation
- **Resampling:** circular moving-block bootstrap of the residual pool {e_t}, 38 months, with **block length 3 months** (6 as a
  reported sensitivity that has no power over verdicts), **R = 10,000 replicates** and seed **20261023**
  (`numpy.random.default_rng`).
- **Each replicate** builds one contiguous pseudo-sequence of residuals from random blocks. The sequence covers the cell's months in
  calendar order, including the months between periods, and those months are then dropped.
  - For S: (B, the gap months, W). B1/W2 has a one-month gap (2023-03); B12/W2 is 12 + 1 + 5 months.
  - For Q_A: 24 months. For Q_L: 32 months, with months 9-24 dropped.
- **Null statistic:** S* = mean_W(1 + e) / mean_B(1 + e) - 1, and Q* likewise. The pool used is the series' own: pooled counts,
  pooled values, or litho alone for Q_L.
- **Band:** the data's 95% band for S is [(1 + Ŝ)/(1 + q97.5(S*)) - 1, (1 + Ŝ)/(1 + q2.5(S*)) - 1], and the same for Q. It is the
  basic bootstrap interval of a ratio.
- **Not in the band:** the error of the seasonal factors. It is reported, from a bootstrap of the factors as a sensitivity, without
  power over verdicts.

### 3.3 Verdicts on a specification (per mechanism; the thresholds are fixed)
For each spec, compute the spec's predicted observable on each of the 1,000 canonical draws (section 1) and compare it with the band.

- **RULED OUT: the spec leaves the robustness gate** (D-HC-11 point 3). The record must side with the default against the spec in
  **every** cell of the conjunction.
  - **surge:** in each of the 8 cells {counts, values} x {B1, B12} x {W2, W1}:
    - the default's prediction lies inside the band (band_lower <= 0 <= band_upper); and
    - **at least 950 of the 1,000 draws predict S above band_upper.**
  - **pullforward:** in each of the cells {counts, values} x {Q_A, Q_L} (or the Q_L cells alone where Q_A is not executable):
    - the default is consistent (band_lower <= 0); and
    - **at least 950 of 1,000 draws predict Q below band_lower.**
  - **mechanisms_all:** ruled out when its own predictions (section 1.3) meet the surge conjunction **or** the pullforward
    conjunction. A composite that asserts a ruled-out mechanism at that mechanism's ranges is ruled out as specified.
    - idle_tools and service_local stay in the gate as their own specs.
    - A reduced composite ("mechanisms_all without surge") is a new specification designed after the results. If the lead wants
      one, it is a deviation with `results_seen_first: yes`.
- **SUPPORTED over the default (surge only).** On the primary cell (counts, B1, W2):
  - band_lower > 0, so the record shows a surge the default omits; and
  - at least 50 of the 1,000 draws predict S inside the band.
  - The spec stays in the gate, the default fails (section 3.4), and the finding goes to the lead. Changing the default would be a
    deviation with `results_seen_first: yes`; this test does not make it.
  - pullforward has no SUPPORTED verdict here, because a decline is also what the default plus the unknown cuts predicts (section
    1.2).
- **INCONSISTENT BOTH WAYS (surge).** On the primary cell, band_lower > 0 and fewer than 50 draws fall inside: the record's surge is
  larger than the spec's whole range.
  - The spec stays, the default fails, and the report gives the multiple `1 + Ŝ` with its band against the range of `k`.
  - The range rule governs any change to surge.multiple or surge.delivery_cap, which goes through derivations on these data as
    evidence. That is not this test's business.
- **INCONCLUSIVE:** every other case. The spec stays in the gate.

The share thresholds are 950 and 50 of 1,000 draws, and the band is the bootstrap's 95%. Neither the thresholds nor the band change.

**What the prior says about power (computed now, from the draws alone):**
- **surge** leaves only if the upper end of the band lies below 0.114 (the 5th percentile of k - 1) in every cell while the band
  still holds 0.
- **mechanisms_all** (surge part) leaves only if the band's upper end lies below 0.073 under B1 and below 0.025 under B12.
- **pullforward** leaves only if the band's lower end lies in (-0.024, 0] for Q_A, or in (-0.042, 0] for Q_L.
- The pull-forward exit is therefore unlikely with any realistic monthly noise. The likely outcome for pullforward is INCONCLUSIVE.
  It is registered anyway, so that a default failure on Q cannot go unreported.

### 3.4 When the test counts as failed for the default model (a finding to report, not hide)
The test is computed on the primary cells:
- **Surge observable:** counts, B1, W2.
- **Run-off observable:** counts, Q_A, or Q_L where Q_A is not executable.

The default **FAILS** the test when:
- **S, band_lower > 0:** China's imports rose in the window between the allied announcements and their effect, beyond the noise.
  The default has no surge.
- **S, band_upper < 0:** imports fell before the rules took effect (a chill). Neither the default nor any spec predicts that.
- **Q, band_lower > 0:** imports grew after T0 beyond the noise. The default's constant baseline pace, which every spec shares,
  cannot produce growth.
  - A pull-forward run-off is then not identifiable on Q, because growth would mask it. pullforward is INCONCLUSIVE, even if its
    draws fall below the band.

**Reporting.**
- Otherwise the default is **CONSISTENT** with the observable. It is **CONFIRMED** on an observable only where, in addition, a spec
  is RULED OUT on it: the record discriminates in the default's favour.
- A failure of the default is written in the readings, the model card's validation section and the round's status line, with its
  numbers. It changes no default by itself.
- Every number in every cell is reported in a results table, with the verdict it supports. This covers both measures, both
  baselines, both windows and every secondary.

### 3.5 Secondary analyses (reported; no power over any verdict)
- Each group alone (litho, etch, deposition, thermal, implant, all 8486.20, parts in values), on the primary cells.
- The US 2023 window (2023-10..2023-11), against B1 and against 2023-09 alone.
- The Dutch 2025 litho window (2025-02..2025-03), against 2024-10..2025-01.
- The pace after the effect, 2023-12..2024-11 against B1: the size of the cuts, which no spec here tests.
- The aftermath of the US 2022 rule, 2022-11..2023-02 against 2022-03..2022-09.
- Block length 6.
- The seasonal factors' own error.

## 4. Code plan (the executing block follows it; the thresholds are module constants)

**Module:** `pipeline/validation/import_backtest.py`.

- **Usage:** `python -m pipeline.validation.import_backtest OUT_DIR --monthly <clean monthly China import table> --gacc <clean GACC
  litho table> --annual <annual 2025 table>`. The executing block names the paths, and the module records each input's SHA-256 in
  its outputs.
- **Constants**, copied from this file:
  - LINES (section 2.1)
  - POOL_MONTHS, B1, B12, W1, W2, T0, QA_PERIODS, QL_PERIODS (section 2.2)
  - BLOCK = 3, R = 10_000, SEED = 20261023, BAND = (0.025, 0.975)
  - OUT_SHARE = 0.95, IN_SHARE = 0.05, DRAWS = 1000, CANON_SEED = 1
- **Functions:**
  - `seasonal_factors(series)` and `residual_pool(series)`: section 2.3.
  - `block_bootstrap(pool, layout, rng)`: section 3.2.
  - `band(point, null)`.
  - `predict_surge(X, names, periods)`, `predict_pullforward(X, names, periods)` and `predict_mechanisms_all(X, names, periods)`:
    section 1, on `model.core.sample(...)`.
  - `verdict(...)`: section 3.3.
  - `default_status(...)`: section 3.4.
- **Outputs** in OUT_DIR:
  - `import_backtest_cells.csv`: one row per observable x measure x baseline x window, with the point estimate, the band, the
    default inside or not, the spec's draws above, inside and below the band, n_months and the input hashes.
  - `import_backtest_verdicts.csv`: per spec, its verdict and the cells that decide it; the default's status per observable.
  - `import_backtest_secondary.csv`.
  - `import_backtest_series.csv`: the pooled monthly series and its seasonal factors.
- **Pipeline:** a Snakemake rule `import_backtest` writing to `validation/results/`, so nothing reported depends on a manual step
  (CONVENTIONS.md section 6).
- **Tests:** `tests/test_import_backtest.py`, **written and committed before the data are read:**
  1. The replica equals the model.
     - `predict_surge` gives the same excess as `china._groups(...)[g]["surge"] x m0`.
     - The pull-forward path equals the group's `M` under import_qual arrival with no cut, on a toy grid, in china and in bchina.
  2. On synthetic series (white noise and AR(1) with lumps), the band covers a known zero effect in about 95% of 200 synthetic
     replicates (between 90% and 99%). A planted S = 0.5 is detected.
  3. The verdict function, on hand-built bands, returns every verdict of section 3.3, including the conjunction and the attribution
     rule of section 3.4.
  4. The module's constants equal the values in this file. The test reads them from a small YAML block that the executing block
     copies from section 4 verbatim, or from this file by pattern.
- **Order of work for the executing block:**
  1. Write the code and tests on synthetic data and commit them.
  2. Then read the data once and run the module.
  3. Write `docs/hillclimb/readings/<TAG>.md` with every cell, and the verdicts as the module returns them.
- **Where a verdict goes.** A RULED OUT verdict is carried into the robustness set by a deviation that cites D202 and this file:
  - `phase6.specs` in configs/toy.yaml and the plan's `robustness_rule.specs` lose the spec;
  - the live-set and lead verdicts are recomputed by the lead in the next canonical run.
  Any other verdict changes nothing in the gate.

## 5. What this file fixes, in one list
- **Spec draws:** the canonical 1,000 draws (seed 1, PERT, copulas).
- **Ranges:** surge.multiple [1, 1.4, 2.4], surge.delivery_cap [1, 1.6, 2.6], import.pullforward_share [0, 0.15, 0.4],
  import.pullforward_decay_q [4, 8, 16].
- **Primary series:** pooled machine counts of litho (84862031+39), etch (84862041+49) and deposition (84862021+22+29); values as the
  second measure.
- **Surge:** windows W2 = 2023-04..2023-08 (primary) and W1 = 2023-04..2023-07; baselines B1 = 2022-11..2023-02 (primary) and
  B12 = 2022-03..2023-02.
- **Run-off:** T0 = 2024-01; Q_A = 2025 against 2024 (primary); Q_L = Jan-Aug 2026 against Jan-Aug 2024 (litho).
- **Noise:** residual pool 2019-07..2022-08, ratio-to-moving-average seasonality, circular block bootstrap with blocks of 3 months,
  10,000 replicates, seed 20261023, 95% band.
- **Exit:** the default inside the band and at least 950 of 1,000 draws beyond it on the mechanism's side, in every cell of the
  conjunction.
- **Support:** band_lower > 0 and at least 50 draws inside (surge, primary cell).
- **Default failure:** the bands of section 3.4.
- **Not tested here:** import_qual_arrival, import_qual_all, fix046_old and no_imports, and the idle_tools and service_local parts of
  mechanisms_all.
