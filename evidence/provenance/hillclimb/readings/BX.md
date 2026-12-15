# Block BX: the import-response backtest, executed (D202; deviations D207, D208)

**What was done.** The pre-registered backtest (docs/hillclimb/prereg/IMPORT_BACKTEST.md, D202) was implemented and run.
- Module: pipeline/validation/import_backtest.py.
- Tests: tests/test_import_backtest.py, 25 tests on synthetic data.
- Outputs: validation/results/import_backtest_{cells,verdicts,secondary,series}.csv.
- Snakemake rule: `import_backtest`.

The code and tests were committed (d7a0a09) before any customs data file was opened. No model code, parameter, config, robustness
set or evidence row was changed.

**Result.** Every verdict is **INCONCLUSIVE**.
- surge, pullforward and mechanisms_all all stay in the robustness gate.
- The default is **CONSISTENT** on both primary observables. It is not CONFIRMED, because no spec was ruled out.
- The registered band, reported beside the governing one, gives the same verdicts and the same status.

## Order of work and what was seen when
1. **Code and tests on synthetic data (commit d7a0a09).** No customs file had been opened. The schema of the clean tables came from
   the scripts that write them (trade_data/scripts/pull.py, gacc.py), not from the data.
2. **The registered band failed the registration's own acceptance test** (section 4, test 2). It is corrected by D207, decided and
   committed in step 1, before the data were read (see the next section).
3. **First read of the data.** Every cell was NOT EXECUTABLE. The clean Comtrade table has no world (WLD) rows, only partner rows,
   and the loader had taken WLD rows.
   - D208: "all partners" is the sum of the partner rows (section 2.2's wording).
   - Seen before that decision: the table's columns and partner codes, and the all-not-executable output. No statistic was seen.
4. **Second run: the results below.** Nothing was changed after it.

## D207: why the governing band is not the registered one
- **The registered band is too narrow.** Coverage of a known zero, three seeds of 200 synthetic replicates pooled:
  - white noise: **78% on S, 80% on Q**;
  - AR(1) (phi 0.3) with lumps (3% of months, +40% on average): 72% and 73%.
  - The registration requires 90-99%.
- **Two causes:**
  - The fit deflates the pool's residuals: a 13-month moving average and twelve factors fitted on 38 ratios.
  - The band leaves out the seasonal factors' own error, which enters S through the adjusted baseline and window months.
- **A band that narrow makes both outcomes too easy:** a spec's exit, and a "failure" of the default.
- **The correction keeps every registered element:** pool, block length 3, 10,000 replicates, seed 20261023, basic 95% interval,
  every statistic, window, baseline, threshold and rule. It adds three things:
  - The residuals are rescaled by sqrt(38 / trace(A A')) = **1.2646**. A is the linearised map from the months' noise to the 38
    residuals, so the factor is a property of the design.
  - They are also rescaled by the t allowance t(0.975, nu = 22.88) / z(0.975) = **1.0558**. Together the two give a scale of
    **1.3351**.
  - For S, each replicate rebuilds a pseudo series f_m (1 + e*) and re-runs the whole estimation, so the factors' error is in the
    band. For Q, the pseudo totals carry the seasonal weights.
- **Coverage with the correction:**
  - white noise: **92.0% (S) and 90.7% (Q)**, inside the registration's 90-99%;
  - AR(1) with lumps: 88.8% (S) and 84.3% (Q), short of 90%. The moving average takes persistent noise out of the pool, and blocks of
    3 months do not put it back. Read a borderline cell with that in mind, especially Q.
- **The test suite pins all of this.** The white-noise criterion is asserted, and so is the registered band's failure. The AR(1)
  shortfall is pinned at 80% or more, and above the registered band's coverage.

## Data used (input SHA-256 in every output row)
- **Comtrade tariff-line table**, trade_data/clean/comtrade_tl.csv:
  - China as reporter, imports, sum of all partner rows;
  - monthly 2019-01..2024-12 (72 months, none missing);
  - annual 2024 and 2025, for etch, deposition and the secondary groups.
- **GACC portal table**, trade_data/clean/gacc.csv: litho lines 84862031 and 84862039, all 32 months 2024-01..2026-08 present.
  Partner rows were summed. Every litho row came from one export batch (A), so none was repeated across batches.
- **Q_A sources:**
  - litho 2024: the Comtrade months; litho 2025: the GACC months;
  - etch and deposition: the annual file for both 2024 and 2025, since both years exist.
- **Draws:**
  - The canonical sampler (params at this branch, configs/toy.yaml, 1,000 draws, seed 1). The run's
    runs/p6-8b51de7f305a/outputs/draw_parameters.parquet was checked equal to it on the four mechanism rows.
  - The ranges in force equal the registered ones: surge.multiple 1/1.4/2.4, surge.delivery_cap 1/1.6/2.6, pullforward_share
    0/0.15/0.4, decay_q 4/8/16. No derivation since registration rests on these customs series.
  - The predictions reproduce the registration's quantiles exactly.
  - **One correction to the registration's text:** it says every draw predicts S above 0.05. Seven of the 1,000 do not (minimum
    0.0056). It is a descriptive sentence and no rule rests on it.

## Primary cells (governing band; the registered band in brackets)
Pooled litho + etch + deposition. "Draws above / inside / below" are the spec's 1,000 draws against the governing band.

| Observable | Measure | Base / window | Point | 95% band | [registered] | Default inside | surge draws above / in / below | mechanisms_all above / in / below |
|---|---|---|---|---|---|---|---|---|
| S | counts | B1 / W2 (primary) | +0.037 | [-0.184, +0.319] | [-0.111, +0.216] | yes | 637 / 363 / 0 | 542 / 458 / 0 |
| S | counts | B1 / W1 | +0.042 | [-0.194, +0.337] | [-0.118, +0.234] | yes | 608 / 392 / 0 | 513 / 487 / 0 |
| S | counts | B12 / W2 | -0.063 | [-0.217, +0.124] | [-0.170, +0.063] | yes | 938 / 62 / 0 | 828 / 172 / 0 |
| S | counts | B12 / W1 | -0.059 | [-0.223, +0.147] | [-0.176, +0.084] | yes | 922 / 78 / 0 | 799 / 201 / 0 |
| S | values | B1 / W2 | +0.715 | [+0.226, +1.375] | [+0.384, +1.111] | **no** | 0 / 803 / 197 | 0 / 717 / 283 |
| S | values | B1 / W1 | +0.710 | [+0.208, +1.417] | [+0.367, +1.133] | **no** | 0 / 831 / 169 | 0 / 757 / 243 |
| S | values | B12 / W2 | +0.398 | [+0.101, +0.811] | [+0.191, +0.677] | **no** | 42 / 924 / 34 | 10 / 844 / 146 |
| S | values | B12 / W1 | +0.394 | [+0.080, +0.854] | [+0.176, +0.700] | **no** | 30 / 950 / 20 | 5 / 883 / 112 |

| Observable | Measure | Periods | Point | 95% band | [registered] | Default consistent (lower <= 0) | pullforward (= mechanisms_all) above / in / below |
|---|---|---|---|---|---|---|---|
| Q_A (primary) | counts | 2025 vs 2024 | -0.053 | [-0.167, +0.074] | [-0.139, +0.041] | yes | 0 / 956 / 44 |
| Q_A | values | 2025 vs 2024 | +0.064 | [-0.105, +0.271] | [-0.065, +0.216] | yes | 0 / 718 / 282 |
| Q_L (litho) | counts | Jan-Aug 2026 vs Jan-Aug 2024 | -0.307 | [-0.477, -0.076] | [-0.431, -0.154] | yes | 184 / 816 / 0 |
| Q_L (litho) | values | Jan-Aug 2026 vs Jan-Aug 2024 | -0.227 | [-0.460, +0.115] | [-0.407, +0.011] | yes | 0 / 1000 / 0 |

## Verdicts, by the registered rules (section 3.3)
- **surge: INCONCLUSIVE.**
  - Not ruled out: the exit needs all 8 cells. The four values cells exclude the default, and no counts cell has 950 draws above
    the band (the nearest is counts B12/W2 with 938).
  - Not SUPPORTED and not INCONSISTENT BOTH WAYS: the primary cell's band_lower (-0.184) is not above 0.
  - In machines, the window shows no surge. The multiple 1 + Ŝ is 1.04, with band [0.82, 1.32], against the prior's k of 1.11 / 1.39 /
    1.79 (5% / median / 95%).
- **pullforward: INCONCLUSIVE.**
  - The default is consistent in all four Q cells.
  - No cell has 950 draws below band_lower. The most is 282, in Q_A values; Q_A counts has 44.
  - As the registration expected from the prior, the noise is far wider than the run-off's predicted size.
- **mechanisms_all: INCONCLUSIVE.** Neither the surge conjunction (on its own predictions) nor the pull-forward conjunction is met.
- **The default: CONSISTENT on S** (counts B1/W2: the band holds 0) **and on Q** (counts Q_A: band_lower -0.167 <= 0). It does not
  fail, so nothing goes to the model card or the round's status line.
- **Under the registered band (no power):** the same three INCONCLUSIVE verdicts and CONSISTENT on both observables. D207 changed no
  outcome.

## Secondaries (section 3.5; no power over any verdict)
Governing band; the full table is in import_backtest_secondary.csv.

**Each group, S B1/W2 (counts):**

| Group | Point | 95% band |
|---|---|---|
| litho | +0.128 | [-0.260, +0.714] |
| etch | -0.191 | [-0.399, +0.096] |
| deposition | +0.234 | [-0.032, +0.564] |
| thermal | -0.080 | [-0.352, +0.301] |
| implant | +0.088 | [-0.833, +22.9] (a few machines a month) |
| other 8486.20 | +0.108 | [-0.257, +0.631] |
| all 8486.20 | +0.002 | [-0.299, +0.440] |

**Each group, S B1/W2 (values):**

| Group | Point | 95% band |
|---|---|---|
| litho | **+2.132** | [+0.728, +4.735] |
| etch | +0.079 | [-0.234, +0.503] |
| deposition | +0.379 | [-0.049, +0.977] |
| other | **+0.537** | [+0.123, +1.096] |
| all 8486.20 | **+0.528** | [+0.139, +1.048] |
| parts | +0.017 | [-0.147, +0.204] |

**Each group, Q_A:**
- litho counts **-0.225** [-0.379, -0.022]; litho values -0.010 [-0.253, +0.332].
- etch counts +0.023; etch values +0.166 [-0.030, +0.397].
- deposition counts -0.051; deposition values +0.081.
- thermal counts **-0.270** [-0.384, -0.138].
- implant values **-0.254** [-0.389, -0.089].
- parts values **+0.193** [+0.093, +0.307].
- all 8486.20 counts -0.058; all 8486.20 values +0.035.

**Other windows (pooled counts / pooled values; litho counts / litho values):**

| Window | Pooled counts | Pooled values | Litho counts | Litho values |
|---|---|---|---|---|
| US 2023 window (2023-10..11) vs B1 | +0.168 [-0.133, +0.595] | **+1.795** [+0.914, +3.408] | -0.354 | **+2.701** |
| US 2023 window vs 2023-09 | -0.113 | -0.252 | -0.160 | -0.453 |
| Pace after the effect (2023-12..2024-11) vs B1 | +0.039 [-0.151, +0.254] | **+1.259** [+0.689, +1.893] | -0.132 | **+2.850** |
| US 2022 aftermath (2022-11..2023-02 vs 2022-03..09) | -0.113 [-0.283, +0.095] | -0.244 [-0.430, +0.026] | | |
| Dutch 2025 litho window (2025-02..03 vs 2024-10..2025-01) | | | -0.353 [-0.627, +0.191] | -0.215 [-0.646, +0.816] |

**Block length 6:**
- The S bands are a little wider (counts B1/W2 [-0.199, +0.330]) and the Q bands a little narrower (counts Q_A [-0.161, +0.065];
  litho counts Q_L [-0.459, -0.112]).
- No cell's side of 0 changes.

**The seasonal factors' error alone** (section 3.5's sensitivity, resampling the ratios within each calendar month):
- counts S B1/W2: Ŝ from -0.050 to +0.122;
- values: +0.485 to +0.904.

## What the record says, in one paragraph (no power; for the lead)
- **China did not buy more machines between the allied announcements of March 2023 and their effect.**
  - The pooled count was flat against both baselines.
  - The litho count rose 13%, within the noise.
- **It paid much more for them.** The value of litho imports roughly tripled against the winter of 2022-23 (+213%), and it stayed at
  least that high through 2024 (+285%) while counts did not rise.
  - This is a mix shift toward high-value scanners. The model's surge, a multiple of the machine pace, does not represent it, and a
    machine-count test cannot tell it from a surge in value.
  - The registration made counts the primary measure and required counts and values to agree for an exit. Because they disagree here,
    surge is inconclusive rather than ruled out.
- **The Q_L decline in litho machines from 2024 to 2026 is real** (-31%, the band below 0). Neither side can read it, as the
  registration said in advance: the run-off and the default plus later cuts (US 2024-12, Dutch 2024-09 and 2025-04) predict the same
  sign.

## For the lead at merge
- **Deviation ids used: D207** (corrected noise model, decided before the data) **and D208** (loader sums partners), both
  `results_seen_first: no`. Renumber them if they collide. The plan's SHA-256 is unchanged.
- **No gate change.** No spec was RULED OUT, so phase6.specs and the plan's robustness_rule.specs are not touched and no further
  deviation is needed.
- **The Snakemake rule `import_backtest` is not in `rule all`.** Its inputs (trade_data/clean/*.csv) are gitignored, so adding it
  would break a fresh clone's `make reproduce`. It reads `{RUN}/outputs/draw_parameters.parquet` and checks it against the sampler.
  After the next canonical run the check still holds unless the four mechanism rows change.
  - If they change, the registration says the test runs on the ranges in force and reports both.
  - The outputs committed here were made with the run p6-8b51de7f305a.
- **The worktree holds untracked symlinks, not committed:**
  - trade_data/clean -> the main checkout's;
  - raw/trade and raw/sources -> the main checkout's;
  - runs/p6-8b51de7f305a/outputs -> the main checkout's.
- **Snapshot tests are untouched.** No model output changes.
