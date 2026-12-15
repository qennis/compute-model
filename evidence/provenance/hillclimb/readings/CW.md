# Hill-climb round 2, block CW: the calibrated reading beside the prior (D-HC-16)

Decision D-HC-16 (docs/hillclimb/DECISIONS.md), after debate 3 (docs/hillclimb/debates/3/). Deviation D214. No FIX entry: nothing was a
bug. No parameter range changed. Canonical run read: runs/p6-6fa8548e7d22 (read-only).

## 0. Order of work

1. Commit 8f00954 registered the reading and its promotion rule (analysis_plan.yaml `calibration`, D214, `results_seen_first: no`) before
   the module existed. The likelihood's grading, the smoother, the counted-once treatment, the per-spec rule, the sensitivity list and the
   promotion test were all fixed in that commit.
2. Commit 35b2a9d added the machinery and its tests. The module had not yet been run on the canonical draws.
3. The numbers below come from the first run of the module. Before that commit I had seen only debate 3's scratch figures (8.36-8.53
   months; P(> 3) 0.89-0.905), and D214 says so.

## 1. Tracing etch.service_loss and the other china_soften members (brief, step 2)

- **etch.service_loss (0.05 | 0.3 | 0.6): the high end rests on the YMTC record.** The derivation adopts B13-003-c1 and B5-003-c1, both
  0.05 | 0.3 | 0.6. B13-003's source title includes "RUNLOG YMTC backtest". The row's note records the change: "[2026-10-11 backtest:
  range was 0.05|0.3|0.95; high end lowered on the YMTC record ... at most 11% of draws avoid overshooting the record once the loss ...
  exceeds 0.4]". That change is D056 (`results_seen_first: yes`). B5-003 restated "the high end stays", citing CXMT, SMIC and the YMTC
  relays, but it adds no number. Both rows were regraded to C by the census.
- **track.service_loss (0.05 | 0.3 | 0.6)** copies etch's range ("no evidence specific to tracks"), so it inherits the same basis.
- **hbm_tsv.service_loss and hbm_depo.service_loss** moved their central with etch's but kept a high end of 0.95. They carry no YMTC cut.
- **Members that cite YMTC only as a qualitative fact**, beside SMIC, CXMT and other sources: service.etch.cover (B13b-002: "YMTC and
  SMIC output rose"), service.etch.cover_max, svc.etch.software.recal, default.group.service_recover, default.group.service_learn_q
  and service.local_lag_q. None of these numbers was set by replaying the record. I recorded the overlap and adjusted nothing. The
  default episode replay reads none of them (it uses the single-multiplier fade with service_shape plateau).
- **Where the canonical headline reads service_loss.** Every china group in configs/toy.yaml has a subsystem table, and the default fade is
  `subsystems`. So the headline reads etch.service_loss and track.service_loss only under the specs `fade_single` and `phase3`. The
  YMTC replay reads etch.service_loss in every spec (configs/ymtc.yaml uses the single fade).
- **What I did to count the record once:** the replay draws etch.service_loss on its range before D056, 0.05 | 0.3 | 0.95 (the same
  quantile stream, so the same draws). The weight w(f) = P(record | f) therefore uses the prior before the record touched it. Under the
  default spec the headline does not read the row, so the record enters the calibrated headline once, through the factor. Under
  `fade_single` and `phase3` the headline also reads the cut range. Those rows are flagged `reads_service_loss` in
  headline_calibrated.csv, and the overlap stays. The reading with the row as drawn (0.6, the record counted twice) is a sensitivity
  row. It moves the 16-quarter M, TC median by 0.03 months (8.33 against 8.30), so the double count is small either way.

## 2. The weighting (brief, step 3)

- **Likelihood per episode draw:** exp(-z1^2/2) for the year-1 loss (0.10, sd 0.039), times the graded dip
  exp(-(max(0, 1 - m)/0.028)^2/2), where m is the lowest quarterly output over the start. YMTC.simulate now also returns
  `min_vs_start`, and its other outputs are unchanged. There is no 3-sigma cut. Collapse is subsumed, because its likelihood is below
  e^-150.
- **Weights:** a fractional logistic fit of that likelihood on sample.china_soften.factor. Each canonical draw is weighted at its own
  factor value. The module checks that the episode's factor draws equal the canonical run's draw_parameters, with a maximum gap of 0.
- **Per spec:** all 106 specs under the 3 bottleneck rules (318 replays of 1,000 draws, about 7 minutes on 9 workers). Each replay uses
  configs/ymtc.yaml with that spec's variant: ymtc's own variant where it has one (spec_v1, no_leak, leak_all, service_recover), else
  toy.yaml's. None failed.
  - 9 specs under `min` change the replay: surge, pullforward, mechanisms_all, spec_v1, no_leak, service_recover, leak_all,
    service_facility, draws_uniform. fade_single does not, because the episode already runs the single fade.
  - Every replay under `ces` and `yield` differs from the min default. The bottleneck rule changes the episode a lot:

| bottleneck rule | median ESS | median slope on the factor | weighted factor mean (prior 0.495) |
|---|---|---|---|
| min | 869 | 2.25 | 0.606 |
| ces | 984 | 0.93 | 0.532 |
| yield | 1,000 | 0.12 | 0.500 |

  Under `yield` the record says almost nothing about the factor; under `ces`, little. The constraint is a min-bottleneck result.
  Across specs the ESS ranges from 641 (no_leak, min) to 1,000.

## 3. Numbers (default spec, min, lead slice; prior beside calibrated; ESS 869)

H1, relative delay on installed compute, months, medians (5-95% for the first rows):

| pair | 8 q | 16 q | 28 q |
|---|---|---|---|
| M, TC | 1.15 -> 1.09 | **8.93 -> 8.30** (5-95% 1.96-16.73 -> 1.63-16.02) | 26.85 -> 25.82 |
| M-mix, TC | 0.04 -> 0.03 | 0.75 -> 0.54 | 6.85 -> 5.83 |
| M-floor, TC | 0.00 -> 0.00 | 4.31 -> 3.25 | 22.18 -> 20.22 |
| M-full, TC | -0.04 -> -0.05 | 0.00 -> -0.06 | 0.00 -> 0.00 |
| M-fold, TCf | 0.91 -> 0.85 | 8.41 -> 7.91 | 26.18 -> 25.02 |
| M-mix-fold, TCf | 0.07 -> 0.07 | 0.97 -> 0.75 | 6.40 -> 5.70 |
| M-floor-fold, TCf | 0.00 -> 0.00 | 3.81 -> 2.88 | 21.45 -> 19.47 |
| M-full-fold, TCf | 0.00 -> 0.00 | 0.00 -> 0.00 | 0.00 -> 0.00 |

Claim shares at 16 quarters (claim_assertion), prior -> calibrated (standard error):

| pair | > 1 | > 3 | > 6 | > 12 |
|---|---|---|---|---|
| M, TC | 0.968 -> 0.959 | **0.905 -> 0.884 (0.011)** | 0.750 -> 0.716 | 0.245 -> 0.210 |
| M-full, TC | 0.153 -> 0.124 | 0.050 -> 0.036 | 0.008 -> 0.006 | 0 -> 0 |
| M-fold, TCf | 0.981 -> 0.974 | **0.911 -> 0.890 (0.011)** | 0.734 -> 0.699 | 0.202 -> 0.169 |
| M, R0 | 0.999 -> 0.998 | 0.962 -> 0.949 | 0.843 -> 0.812 | 0.309 -> 0.267 |

- **The claim to watch.** "> 3 months at 16 q" is marginal under both readings for M, TC and for M-fold, TCf. It is within 0.02 of 0.9
  and the move is about 2 standard errors. The model card says so.
- **Across specs.** The spec × bottleneck cells at or above 0.9 drop from 254 to 195 of 318 for M, TC > 3, and from 271 to 210 for
  M-fold, TCf > 3. No robustness verdict changes: the minimum over every spec and bottleneck rule (cert_none under ces) is 0.090 prior and
  0.083 calibrated, far below 0.9 either way. Of the 5,088 claim cells, 127 cross the 0.9 line; 120 of them are the two "> 3" claims.
- **Sensitivity** (M, TC, 16 q median; P(> 3)):

| reading | median | P(> 3) | ESS |
|---|---|---|---|
| registered | 8.30 | 0.884 | 869 |
| dip edge 0.98 | 8.31 | 0.884 | 878 |
| dip sd 0.014 | 8.29 | 0.882 | 858 |
| dip sd 0.056 | 8.31 | 0.885 | 882 |
| no dip | 8.41 | 0.890 | 926 |
| 3-sigma NROY indicator | 8.32 | 0.886 | 881 |
| service_loss as drawn (counted twice) | 8.33 | 0.887 | 902 |
| factor deciles | 8.31 | 0.887 | 869 |

  Prior: 8.93 and 0.905. Every reading moves the headline down by 0.5-0.65 months. That is a little more than debate 3's 0.4-0.57,
  because the counted-once range lets high service losses fail the record again. The grading barely matters.

## 4. The promotion test

- calibration_promotion.csv holds the result: lead **prior**, "no informative item scored yet".
- **Finding that matters for D-HC-16.** None of the six ensemble forecasts moves with the factor. Their |Spearman| values against
  sample.china_soften.factor are F1 0.057, F2 0.048, F3 0.016, F4 0.002, F5 0.031 and F7 0.050, all under the registered 0.1. They are
  baseline (no-cut) quantities. Under the registered rule they count as ties, so **the 2027 forecasts cannot promote or demote the
  calibrated reading**. Only an episode on logic or HBM recorded after 2026-10-23 can (Episode.chain and Episode.recorded mark one).
  This is the intended effect of the informativeness filter: without it, noise in factor-blind forecasts would decide the lead. A
  forecast that measures China's response under a cut, such as the import-response backtest's successor, is what the test needs.
- Tests cover the rule: no item, pending items, uninformative items, wins within 1%, one win against one loss, and a count that
  disagrees with the mean all keep the prior. Only informative wins with a positive mean promote.

## 5. Files

- New: pipeline/validation/calibrated.py; tests/test_calibrated.py (10 tests); validation/results/headline_calibrated.csv,
  calibration_weights.csv and calibration_promotion.csv (tracked); calibration_ymtc_replays.parquet (gitignored).
- Changed: pipeline/validation/episodes.py (YMTC returns min_vs_start; Episode.chain and Episode.recorded); workflow/Snakefile (rule
  `calibrated` after `calibrate`, 8 threads; its outputs feed build_db and `all`); pipeline/evidence/build_db.py and dictionary.py
  (three new tables); pipeline/reports/model_card.py (the calibrated reading and the claim to watch are printed after the history
  matching line, beside the prior, with the lead named); analysis_plan.yaml (`calibration`); deviations.yaml (D214).

## 6. For the lead at merge

- Deviation id used: **D214** (renumber if another block took it). It carries new_plan_sha256 8388e869...; if another block also edits
  analysis_plan.yaml, recompute the hash in the later deviation.
- The rule `calibrated` adds about 318,000 episode simulations to `make reproduce` (about 7 minutes on 9 cores, alongside other steps).
- Rerunning `episodes` adds a `min_vs_start` column to episode_ymtc.parquet. history_matching.csv is unchanged, because its
  observables are unchanged.
- The model card will show the new lines after the chain rebuilds the database. I did not run build_db or the card here; the card's
  lines are tested on a fixture.
- The decision brief (PLAN.md item 6) does not exist yet. When it is written, it should carry the calibrated line beside the prior and
  say that "> 3 months at 16 q, M, TC" is marginal (0.905 prior, 0.884 calibrated).
- Point for Quinn or the next round: the YMTC constraint holds under the min bottleneck only (see section 2). That argues further against
  promotion without unseen data. It also means the episode's mechanisms disagree with each other across the robustness set's
  bottleneck rules.
