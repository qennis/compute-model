# Validation: what has been checked, and what each check can and cannot show

**Pre-restructure record** (p6-4199c1bd08bb); the 8.93-month figures below are that run's. Current headline (pending canonical; candidate grid run grid-20261205-fffbc899): relative installed delay, S. 4281 x TC, q16 median 7.25 months (5-95%: 2.10 to 14.27; seeds 1-5 x 2,000); q28 17.71; China's own 7.45. Of the relative headline at q16, the uncalibrated service fade is 38-47% (37-40% at q28; 38% / 37% is the paired median (seed 1 x 300, relative only; D-RS-GRID-43a); 47% / 40% is the difference of medians on the grid (fade_none twin)); the largest CTS-set input, litho.M0 (CTS sets its central), moves it by -3.32 months across its range and +0.31 like for like (D-RS-GRID-42). Open items: `validation/restructure/docs/OPEN_ITEMS.csv`.

Technical notes for the methods section. Code at d41bc8fd; canonical run `runs/p6-4199c1bd08bb` (commit 6c63bae8, 1,000 draws,
seed 1). Every number below is read from a committed file named beside it. "Headline" means the relative delay in months, installed
compute, median, M vs TC, hold, no reallocation, p central, SMIC op defect, C-B-slow, bottleneck min, at 16 quarters after the
draw's cut (y4) = **8.93 months** (`runs/p6-4199c1bd08bb/p6_robustness_draws.parquet`, column `M|TC|installed|16`, spec
`default`, bottleneck `min`; the same value is in `headline_grid6.csv`).

## 1. Summary

| Check | Status | What it can validate | What it cannot |
|---|---|---|---|
| SMIC backtest (configs/smic.yaml; run `smic6-78bf98522abd`) | passes its registered reading (record-consistent growth in 95.2% of draws) | that the tool-inflow, parts and etch-bound logic chain can reproduce SMIC's continued advanced-node growth 2023-25 under US tool and parts cuts | the scanner fade, the allied cuts and the allied servicing reach: excluded by construction (see 2.3) |
| YMTC years 2-4, held out (D236; `validation/results/ymtc_y24_scores_registered.csv`) | PASS on all three registered observables | US etch service and parts denial on a NAND fab; the domestic-share response | lithography (untouched at YMTC), the scanner fade, allied measures |
| History matching (`validation/results/history_matching.csv`) | NROY 99.6% (SMIC), 75.7% (YMTC), 100% (magnets), 97.1% (gallium) | which draws the records rule out | the headline's drivers: the records rule out almost nothing that matters to them |
| Calibration (`validation/results/headline_calibrated.csv`) | y4 median 8.93 -> 8.79 under the registered weighting (ESS 930) | sensitivity of the headline to the backtests' information | it moves the headline by 0.14 months: the episodes carry little information about it |
| Held-out skill (`validation/results/heldout_scores.csv`) | skill between -0.18 and +0.10 across episode pairs | whether calibrating on one episode improves another | n/a |
| Replication on other platforms (`validation/replication/`) | last done on p6-2c20f5afd7eb (Linux aarch64, 200 and 1,000 draws): largest per-draw difference 4.55e-13 months | that the numbers do not depend on platform or BLAS | **pending for p6-4199c1bd08bb** |
| Reproduction from the committed tree | canonical run rebuilt by `make reproduce` from the committed tree (commits 5fddeb4d, d41bc8fd); file-by-file comparison in `validation/reproduction/p6-4199c1bd08bb.md` | that the canonical outputs come from the committed code and config | the comparison there is against the October reference run `20261015-162419`, so every file "differs (unexplained)": it is a change log, not a test |
| Range rule (CONVENTIONS.md, section 2) | applied mechanically by `pipeline.derivations` (`make params` regenerates params byte for byte) | that no range was narrowed or its central moved without grade A/B evidence | that the ranges are right |
| Monte Carlo error (`model/mcerror.py`, D233, FIX-054) | headline y4 median 8.93, 95% order-statistic interval 8.63-9.17 | which statements are within sampling error | parameter or structural uncertainty |
| Retaliation dollar backtests RB1-RB5 (D288 notes, D-HC-70) | **not implemented** (no `backtest.py`, no output) | (registered: 4 of 5 episodes inside the 5-95% band and within 3x of the median) | anything, until run |

## 2. Backtests

### 2.1 SMIC (phase 4 A3; phase 6 decision 6)
- Replay of the controls since October 2022 on SMIC's advanced lines (configs/smic.yaml, header lines 1-6): the October 2022 US rules
  (tools, parts, US persons, so US vendors' service ends), Japan's July 2023 controls, the Dutch NXT:1970i/1980i licence from
  September 2024. Logic only, no fleet split. Same parameter rows as the main model plus `params_smic/`.
- Record (B18): 7nm-class capacity from about 5k wafers a month in 2022 to 20-50k in 2025. Observable: annual growth 2023-25, record
  band 1.3-5 (central 2.7), and no stall.
- Result, run `runs/smic6-78bf98522abd/smic_backtest6_scores.csv`, variant `default`: no stall in 100% of draws; growth within the
  record in 95.2%; growth p5 / p50 / p95 = 1.31 / 1.95 / 2.71. Variants `no_slack` and `phase5` (no scanner slack) put 14.5-14.9% of
  draws below the record's low end.
- History matching: 996 of 1,000 draws not ruled out (`history_matching.csv`, `nroy_share` 0.996).

### 2.2 YMTC years 2-4 (held out; D236; analysis_plan/prereg/YMTC_Y24.md)
- Registered before the run. Observables: output 2024Q4, output 2026Q1, domestic share of tools added. Scores
  (`ymtc_y24_scores_registered.csv`, 300 draws): PASS on all three (share inside the discrepancy band 0.95, 0.70, 0.97; joint 0.69).
  The model reads low on 2026Q1 output (the record sits at the 98.7th percentile of the draws) and on the domestic share (100th).
- History matching: 757 of 1,000 draws not ruled out (0.757).

### 2.3 What the backtests can and cannot validate (review item CHINA_FAB-04; adjudicated ADJ-56, "already handled", disclosed in
MODEL_CARD "What history says", D-HC-16)
- **SMIC.** In the replay ASML service continues (`"service:NL": 0.0`, configs/smic.yaml:125), the Dutch and Japanese tool cuts
  bite at their small drawn effectiveness (`smic.nl_eff` 0|0.1|0.2, `smic.jp_eff`), and the scanners carry slack
  (`smic.litho.headroom` 1.3|1.8|2.3, configs/smic.yaml:104-105), so the lines are etch-bound. Hence neither the 22-row scanner
  drift table, the n2 yield curve, `service.scanner.cover` nor the allied leakage window can move the outcome. The one observable is
  matched by >99% of draws, in part because the tool-inflow ranges were set to reproduce the fleet counts.
- **YMTC.** Tests US etch service and parts denial on a NAND fab with lithography untouched. It rules out a quarter of draws.
- **Consequence.** The headline's largest first-order variance contributors (`validation/results/variance_share.csv`: the parts
  cut's effectiveness `scenario.cut_effectiveness.part` 19%, `etch.headroom` 11%, `cert.rule_q.slow` 5%, then the scanner drift
  rows, allied servicing reach `reach.cb.*`, HBM tool rows) are untested by any episode. Calibration on all four episodes moves the y4 median by
  -0.14 months (`headline_calibrated.csv`, lead row, H1 registered: 8.927 -> 8.788). Held-out skill is about zero (largest +0.10,
  YMTC -> SMIC growth CRPS). The backtests show the fab block is *consistent with* the two records; they do not validate the
  mechanisms that produce the months. No episode that identifies scanner fade has been found (candidates named in the review:
  service-licence refusals at named fabs since September 2024; SMIC SN2 overlay or yield reports).

### 2.4 Other episodes (West side and imports)
- Magnets 2025 and gallium 2023-24 (`episode_magnets*.parquet`, `episode_gallium*.parquet`): the records are "no 4-quarter
  disruption"; NROY 100% and 97.1%. Ceiling tests: they bound the West's sensitivity from above only.
- Import-response backtest (D202/D207; analysis_plan/prereg/IMPORT_BACKTEST.md; `validation/results/import_backtest_*.csv`): not in
  `make reproduce` (its customs inputs are gitignored); run where they exist.

### 2.5 Retaliation dollar step (pipeline/retal/)
- Registered (D288 notes, D-HC-70, D-HC-72 item 7): RB1 US magnets 2025, RB2 Japan 2025-26, RB3 Nexperia/Honda, RB4 Ga/Ge 2023-24,
  RB5 graphite 2023; an episode passes if the record lies inside the 5-95% band and the median is within 3x of it (zero records: at
  least 25% of draws at or below the ceiling); the build passes at 4 of 5; leave-one-out twins (`rc.*.loo_rb*`) for every
  episode-derived row; kint replaces the registered method only under D297's frozen rule.
- **Status at d41bc8fd: not implemented.** `spec/unread.csv` cites `backtest.py`, which is not in the tree; no output folder
  (`validation/results/retal/`) exists; the only stored output is a 40-draw regression fixture
  (`tests/snapshots/retal_dollar_by_country_40.csv`). See MATH.md 13.10-13.11.

## 3. Replication and reproduction
- **Replication** (`make replication`; workflow/Snakefile:256-; phase 7 E.1-E.2): the headline step on the canonical sample's first
  `replication_draws` draws (draws are prefix-consistent: draw i is the canonical run's draw i), on this platform, compared with the
  canonical per-draw table. Tolerance: medians within 0.05 months; quantiles within bootstrap Monte Carlo error.
  - Done: p6-2c20f5afd7eb on Linux aarch64 (200 draws; Docker, 1,000 draws) and Darwin arm64; p6-be5ef902dc85 on Darwin arm64.
    Largest per-draw difference 4.55e-13 months; 4,627 of 4,627 medians within tolerance.
  - **Pending for p6-4199c1bd08bb** (the canonical run of fix round 3): no platform replication has been run on it.
- **Reproduction**: the canonical run is made by the pipeline from the committed tree and registered (`evidence/tables/runs.csv:205`:
  git sha 6c63bae8, config hash 9067d76444ccd99e, parameter table 24fe6fa40314, uv.lock 2a91683e3811ec53). The
  Makefile's `make reproduce` rebuilds it from the raw layer. Batch and per-draw implementations agree draw by draw (`tests/test_batch_*.py`).
- **Independent recompute**: an other-model agent recomputed five numbers from MATH.md's equations and the parameter values; results
  in README.md ("Recompute check").

## 4. The range rule (CONVENTIONS.md, section 2)
- A range may be narrowed, or its central moved, only on a primary source or two independent secondary sources (grade A/B);
  otherwise widen only, with the before-range in the row's note. Research handoffs follow the same rule (widen-only union, the
  handoff's central as PERT mode, `pipeline.derivations.handoff_range`). Evidence corrections always carry (census-correction rule),
  and an unsupported central moves whatever the grade.
- Enforcement: every parameter row is generated from `evidence/tables/derivations.csv` (`make params` checks byte-for-byte
  regeneration). Grades: params/ 1,438 rows: A 19, B 41, C 732, D 261, ungraded 385; params_retal/ 5,310 rows: A 1,128, B 769,
  C 1,903, D 1,481, ungraded 29 (PARAMS_APPENDIX.csv).
- Examples in this round: `litho.beta` central moved to 0 (D298) on a pre-registered bar (size >= 0.2 months and no grade-B source),
  high end kept; `surge.parts.multiple` widened only (D304); `nonfab.rented.wind_q` central moved on grade-A text (D302).

## 5. Monte Carlo error (model/mcerror.py; D233, FIX-054)
- Means against a threshold: SE = sd / sqrt(n); "too close to call" within K = 2 SE. Shares against a verdict line t: binomial SE
  sqrt(t(1-t)/n) at the line. Quantiles: distribution-free order-statistic interval (binomial(n, q) points).
- Canonical headline (n = 1,000, M vs TC, installed, min): y2 (8 q) median 0.89 [0.80, 0.98]; y4 (16 q) 8.93 [8.63, 9.17];
  y6 (24 q) 17.37 [16.94, 17.85] (95% order-statistic intervals, computed from `p6_robustness_draws.parquet`).
- Common random numbers: one stream per parameter row seeded by (seed, crc32(name)) (model/core.py), so scenario and variant
  differences are paired and their Monte Carlo error is far smaller than that of either level (`paired` columns in CHOICES.csv).
- The headline's stop rule for convergence rounds (D-HC-76) is a 0.3-month move, about the half-width of the y4 interval.
