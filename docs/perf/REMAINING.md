# What is left: why the canonical run takes ~10 minutes, not 5

The hill climb (docs/perf/PERF_LOG.md) took a cold `make reproduce` from 4 h 40 min to ~10 minutes with every output equivalent to the
phase 8 reference. It stopped short of the 5-minute target, at Quinn's word ("9 minutes is probably okay. wrap things here"), after the
last attempts each gained under 2% (attempts 14, 17, 18 and 20; attempt 19 gained 2.4%). That is fewer than the ten consecutive
attempts the prompt's stopping rule asks for; the reason to stop there is below (section 1): the run is now bound by its CPU work, and
the candidates left move it by less than the run-to-run spread (~5%).

## 1. The run is CPU-bound

In the last clean cold runs the machine did ~4,300 CPU-seconds of user time (plus ~400 system) in ~590 s: ~7.3 of the 10 cores busy on
average. The M2 Pro has 6 performance and 4 efficiency cores, and ten single-threaded processes at once each run ~2x slower than one
alone, so the machine delivers ~7-9 cores' worth of work: with perfect packing the present work needs ~8 minutes. Reordering it
(attempts 18, 20) moves time between jobs and does not shrink it. A 5-minute run needs the work itself cut to ~2,500 CPU-seconds.

| Where the CPU goes (cold run) | CPU-seconds | Wall time it sets |
|---|---|---|
| voi (pipeline/validation/voi.py): 1,216 group fits x 5 folds, of which the gradient-boosting ones are ~90% | ~1,850 | ~410 s beside the model; the tail of the run |
| the model's second job: robustness (294 variants x 13 pairs x 1,000 draws), Morris (145,650 points x 7 pairs), Sobol, the audit | ~1,800 | ~440 s |
| the slices and the chain (13 ensembles, 65 pairs each for the slices) | ~250 | 47 s, before everything that reads them |
| variance_share, the backtests, the checks, the database and documents | ~400 | beside the above |

## 2. Why each remaining cost resists, and what it would take

- **voi's gradient boosting (~1,850 CPU-seconds).** Each fit is scikit-learn's HistGradientBoostingRegressor (200 iterations, 15
  leaves) on 800 rows of a block's parameters (up to 290 columns); the time is in its compiled split search, one thread a fit (more
  threads do not make a fit faster). No two fits share work: every decision has its own outcome, and the permuted fits (the noise
  floors) have their own rows. What would cut it changes the analysis, so it is Quinn's call, with a deviation: run the boosting check
  (an interaction check beside the additive estimate, not the ranking itself) on the two compound decisions instead of all 19, or on
  fewer permutations — roughly -1,000 to -1,500 CPU-seconds, ~2-3 minutes off the total.
- **The China batch block (~150 ms a call at 1,000 draws, ~80% of the model's CPU).** Now compiled (numba) and bit for bit the per-draw
  model. What is left: the age-bin pools of the cohort parts (~48 ms a call; ~600,000 cells a step, bound by memory traffic), economic
  retirement by age under retire_mode split (~26 ms; three libm transcendentals per bin per draw-step: exactness rules out cheaper
  approximations), and per-call setup (`_groups`, `_parts`: ~30 ms). Further speed-ups in the same code are each worth a few percent.
  What would take it further:
  - **more cores** — the work parallelises across variants, draws and points with no serial core; on a machine with ~20 performance
    cores the model's part would take ~2-3 minutes;
  - **less work by design** (Quinn's call, with deviations): fewer robustness variants or bottleneck rules, or a Morris design with
    fewer trajectories; the run computes 294 x 13 China runs on 1,000 draws for the robustness set alone;
  - **sharing across variants that are exactly equal**: attempt 4 showed it is exact (25 of 98 specs change only West settings) but
    lost to memory pressure; with the block's memory now lower it could be retried (estimated -5 to -10% of robustness).
- **Scheduling.** ~28 single-threaded processes share 10 cores during the model's second job; tried both ways (attempts 13, 18, 20).
  Within the noise.

## 3. Untried candidates and their estimates

| Candidate | Estimate | Why not tried |
|---|---|---|
| Share a China run across the three bottleneck rules' identical setup per allied text (bseries) | -3 to -5% of robustness | NUMBA2 already shares the static groups and parts per parameter set |
| Retry attempt 4 (run sharing across variants) with a smaller cache | -5 to -10% of robustness | memory; the gain is near the noise |
| Share the subsystem "kept" table per draw row (bchina) | ~4 ms a call, ~2% | small |
| voi with fewer workers to ease oversubscription | unclear | the run is CPU-bound |

## 4. Caveats on the numbers

- The quote check's extracted source texts are a dependency cache (attempt 8: keyed by the archived files' content and the extractors'
  versions, kept in .cache/). With it emptied, a cold run spends ~1,500 more CPU-seconds extracting PDFs (~+2 minutes on this machine).
- The compiled kernels are cached in model/__pycache__ (numba); on a machine that has never run them the first call compiles for ~15 s.
- Cold runs vary by ~5% run to run on this machine (other processes; thermal state).
