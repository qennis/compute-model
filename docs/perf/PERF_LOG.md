# Performance log: the hill climb on `make reproduce`

The attempt log of docs/prompts/PERF_HILLCLIMB.md (method, step 2): every attempt, kept or reverted, in the order it was made. The
reference is the phase 8 canonical run; the baseline (time per step and per section, the profile) is in `docs/perf/BASELINE.md`.

## Format

One section per attempt, `## Attempt N: <the change in a few words>`, with these fields:

- **Hypothesis.** What costs the time and why the change should cut it (the profile or timing that points to it).
- **Change.** The one change (files and functions; the commit if kept).
- **make check.** Pass or fail (and what failed).
- **Time.** The affected steps (Snakemake rules, or the model run's sections), before and after, in seconds, measured with
  `python -m pipeline.perf.timing` (files under `docs/perf/`): `| Step | Before | After |`.
- **compare_runs.** The result of `python -m pipeline.perf.compare_runs NEW_RUN --reference REF_RUN` (PASS/FAIL, the report's path
  under `validation/perf/`, the largest difference within tolerance; on FAIL, the files and columns that differ).
- **Kept or reverted.** And the reason (a FAIL, a gain under 2% of the remaining total, a cost elsewhere).
- **Remaining total.** The total wall time after the attempt (the median of 3 cold runs at each full `make reproduce`, which is run
  at least after every three kept changes).

A bug found along the way is logged as a FIX in docs/reorg/FIX_LOG.md, not fixed here (rule 6), and named in the attempt.

## Attempts

## Attempt 1: the batch engine (every draw at once)

- **Hypothesis.** 96% of `make reproduce` is the model run, and 86% of that is china.simulate and 12.5% west.simulate called one draw
  at a time: ~26 ms per call of Python and numpy call overhead on arrays of 36 quarters (BASELINE.md, section 3). Running every draw
  of a block in one call, with each per-draw quantity an array over the draws, pays the overhead once per step for all draws.
- **Change.** The batch twins of the blocks and of the delay layer, and the routing of every pmap over draws or points through them:
  model/batch.py (batch parameter sets, stacking, the leaf-by-leaf comparison), model/bchina.py, model/bwest.py, model/bseries.py;
  model/phase2.py routes ensemble, robustness (blocks of 50 draws x all 294 variants per task), Morris and Sobol (blocks of up to
  200 points), attribution and japan_thresholds to them (`MATCH_BATCH=0` keeps the per-draw path). The per-draw modules are untouched:
  they stay the reference, and tests/test_batch_*.py check the twins against them leaf by leaf on every configuration the canonical
  run uses (230 China configurations, 34 West ones, every scenario; bit for bit, no tolerance). Commits: the merges of perf/vchina,
  perf/vwest, perf/vseries into perf/hillclimb (36da125, fa0d3a4, the West block before them), a6d9cdc (section time stamps).
- **make check.** Pass (a0d0e26: 480 passed; the small replication snapshot reproduced through the batch path).
- **Time.** The model run alone (`python -m model.run --steps audit,p6,p6robust,p6sens`), the machine otherwise idle:

  | Section | Before (phase 7 clean run, s) | After (s) |
  |---|---|---|
  | audit | 49 | 39 |
  | six slices | 1,260 | 128 |
  | chain | 293 | 82 |
  | robustness (with the 6.7 GB CSV) | 10,690 | 609 |
  | Morris | 2,994 | 98 |
  | Sobol | 912 | 31 |
  | **model total** | **16,164** | **987** |

- **compare_runs.** PASS against runs/p6-66109b1a0114: 130 of 130 files (with the pipeline's Parquet exports made by
  pipeline.runs.outputs). Largest difference within tolerance 2.1e-14 months (p6_robustness_draws, `M-full|TC|used_trend|24`;
  relative 2.4e-15); p6_morris mu_star 4.4e-16. Every share, verdict and ranking identical.
- **Kept.** The model run 16,164 s -> 987 s (16.4x).
- **Remaining total.** Model 987 s plus the pipeline around it (about 10 min on the logged critical path): see attempt 2.

## Attempt 2: the robustness draws as Parquet, not a 6.7 GB CSV

- **Hypothesis.** After attempt 1, writing p6_robustness_draws.csv (294,000 rows x 1,248 columns, 6.7 GB of text) is 190 of the
  robustness section's 609 s, and run_outputs parses it back (118 s); nothing else reads the file (pipeline/runs/outputs.py converts it
  to outputs/robustness_draws.parquet, which the database reads; the reproduction rule and the inventory only list it).
- **Change.** model/run.py writes the same table as p6_robustness_draws.parquet; pipeline/runs/outputs.py reads a Parquet table (or
  the CSV of older runs); pipeline/runs/compare.py and pipeline/audit/inventory.py know the new name. compare_runs compares a
  reference X.csv with a new X.parquet as tables.
- **make check.** See the commit.
- **Time.**

  | Step | Before (s) | After (s) |
  |---|---|---|
  | robustness section | 609 | 443 |
  | - writing the draws table | 192 | 5 |
  | run_outputs | 118 | 12 |

- **compare_runs.** PASS, 130 of 130 files (p6_robustness_draws.csv against the new .parquet, value by value); largest difference as in
  attempt 1.
- **Kept.** -272 s.

## Attempt 3: robustness tasks by spec, every draw in one batch call

- **Hypothesis.** Attempt 1 split robustness into 20 tasks of 50 draws x all 294 variants. At 50 draws a China batch call costs
  ~37 ms (0.73 ms a draw), at 1,000 draws ~225 ms (0.22 ms a draw): the blocks still pay fixed overhead at 50. One task per spec
  (its variant under each of the three bottleneck modes) on all 1,000 draws pays it once per 1,000 draws (98 tasks for 10 workers).
- **Change.** model/bseries.py: `robust_draws` groups the variants by spec; `_robust_block` runs a group on every draw (the draws
  travel in the pool's context, once per worker); the results are put back in the per-draw order (draw, then variant).
- **make check.** See the commit.
- **Time.** Robustness section 443 s -> 360 s (the pool 351 s at ~8.5 cores busy). One task alone runs 4.1 s a variant; in the pool
  the same work takes ~2.5x longer per process: ten processes share the memory bandwidth (the China block's age-bin pools stream
  ~1M cells a step).
- **compare_runs.** PASS, 130 of 130 files; largest difference as before (2.1e-14).
- **Kept.** -83 s.

## Full make reproduce after attempts 1-3 (cold, every rule forced)

`make reproduce` with build/ and .snakemake/ removed and `--forceall` (scratchpad/perf_cold.sh): **1,254 s (20.9 min)** against 16,798 s
(4 h 40 min) for phase 7's clean run. The first attempt stopped at build_db, whose key checks found the Parquet exports of three attempt
runs left under runs/ without a registration (the check doing its job); with them moved out the remaining rules ran (13 s). The run
folder (p6-95413fa54d01) passes compare_runs (130 of 130 files); every committed table the pipeline rebuilt (validation/results: the
value of information, the variance shares, the calibration, the elicitation targets) is byte for byte the reference's, and the
documents differ only in the run ids and the commit they name.

| Critical path | Seconds |
|---|---|
| before the model (parameters_table, quote_check: the model waits for free cores) | 106 |
| canonical_run | 703 |
| run_outputs | 12 |
| variance_share | 130 |
| voi | 249 |
| smic_backtest, prior_predictive, episodes, calibrate (scheduled after the model) | 37 |
| build_db, documents, report | 17 |

## Attempt 4: share China and West runs across robustness variants (reverted)

- **Hypothesis.** A block run depends only on its parameter set, the settings it reads, its scenario and its baseline. 25 of the 98
  specs change only West settings (`west*`, which no China code reads), so their China runs equal the default's under the same
  bottleneck rule; the 294 variants have only 31 distinct West configurations (bwest.west_flags). Sharing within a task should cut
  ~25% of the China runs.
- **Change.** bseries: a per-task LRU cache in `_china` / `_west`, keyed on (parameter set, the settings the block reads, scenario,
  baseline); robustness tasks grouped by China settings. First as one task for the default and the West-only specs (all rules), then
  split by rule into chunks of 7 variants, longest tasks first.
- **Time.** Robustness section 360 s (attempt 3) -> 548 s (one large task: it ran alone at the end) -> 422 s (balanced). System time
  rose to 500 s and the parent's peak to 7.4 GB: with each worker holding up to 24 block runs at 1,000 draws (~25 MB each) the machine
  ran short of memory (16 GB).
- **compare_runs.** PASS both times (the sharing is exact).
- **Reverted.** Slower. What the profile shows instead: the robustness section is limited by memory (bandwidth and capacity), not by
  the number of block runs; that is attacked next. The change is kept as a diff in the scratchpad for a retry once memory is lower.

## Attempt 5: variance_share's noise floor and group fits in the process pool

- **Hypothesis.** variance_share takes 130 s on the critical path but uses ~1.2 cores: its per-parameter fits run in a pool of 8, but
  the noise floor (40 permutations x 5 outputs = 200 spline fits) and the groups (19 groups x 5 outputs, each an additive-spline and a
  gradient-boosting fit, 5 folds) run one after another in the parent.
- **Change.** pipeline/validation/evppi.py: the permutations are drawn in the parent in the order the loop drew them (one generator,
  seed 7), and every fit (null, groups, parameters) runs in the pool; the group tasks are submitted first (the longest). One thread for
  the linear algebra in every worker, as before (OMP_NUM_THREADS=1), so each fit is the same computation as in the parent.
- **Time.** variance_share 133 s -> 36 s (on run p6-95413fa54d01, alone).
- **compare.** validation/results/variance_share.csv, variance_share_detail.csv and variance_share_groups.csv byte for byte the
  committed reference's (the phase 8 run's).
- **Kept.** -97 s on the critical path.

## Attempt 6: voi on every core, its costliest group fits first

- **Hypothesis.** voi (249 s on the critical path) spends 317 of its 373 s (measured alone) in its groups: 1,216 fits, of which the
  gradient-boosting ones on the large blocks take ~6 s each (the West block, 290 parameters) and the additive ones ~0.5 s. It ran on 8
  of the 10 cores, with the tasks in a fixed order, so a block of large boosting fits could end the run on a few cores.
- **Change.** pipeline/validation/voi.py: `--workers` defaults to the number of cores (the pipeline passes none); the group tasks go to
  the pool costliest first (members x 10 for boosting), the results back in the tasks' order.
- **compare.** Every voi output (validation/results/voi_*.csv, worth_learning.csv, the by-voi tables) byte for byte the reference's.
- **Time.** 260 s measured with the machine loaded by another job (load average ~24): to be measured again at the next cold run.
- **Kept provisionally** (no change to any output; the cold run decides).

## Attempt 7: parameters_table reads the table's ranges once

- **Hypothesis.** parameters_table (79 s, before the model starts) calls model.core.family once per ranged parameter and context
  (3,864 calls), and family recomputes ranged(table) (an iterrows over 1,210 rows) each time: 4.6 million pandas row reads.
- **Change.** model/core.py: family takes the caller's ranged(table) as an optional argument (the same value it computes);
  pipeline/evidence/parameters_table.py passes it.
- **Time.** 79 s -> 1.5 s (alone).
- **compare.** build/parameters.csv byte for byte the same.
- **Kept.** -78 s off the work before the model.

## Attempt 8: the quote check's extracted source texts as a dependency cache, keyed by content

- **Hypothesis.** A cold quote_check costs 93-133 s on 8 workers, ~1,500 CPU-seconds, competing with everything else: 168 archived PDFs
  read by pypdf (pure Python; the largest 57 s alone) and 734 HTML pages; matching the 1,913 quotes against the texts takes 7 s. The
  pipeline already kept the texts in build/source_text/ between runs (the logged reference runs took 7 s), but a cold run removes build/.
  The texts are a pure function of the raw layer (immutable, hash-checked by verify_raw) and the extractor: a dependency, like the
  environment or compiled code, which the prompt allows to be cached; not a model result.
- **Change.** pipeline/evidence/quote_check.py: the texts are cached in .cache/source_text/ (gitignored, kept by a cold run), each
  keyed on the archived file's SHA-256, the module's extractor version (TEXT_VERSION) and the versions of pypdf, pdfminer.six,
  beautifulsoup4 and lxml, and written whole then renamed (two workers on one source never mix). pipeline/validation/census.py finds a
  source's text through the same key. The cache was filled once from build/source_text (the same extractor version and libraries).
- **Time.** quote_check from a cold build/: 93-133 s -> 6.9 s (with the dependency cache present; without it, as before).
- **compare.** build/quote_checks.csv byte for byte the reference's (main's, from the phase 8 run).
- **Kept.** -1,500 CPU-seconds and ~90 s before the model. SUMMARY.md reports the total both with this cache and with it emptied.

## Attempt 9: the model run starts at once; the small jobs run beside it

- **Hypothesis.** In the cold run the model waited 106 s for the checks before it (it declares every core, so one single-threaded job
  still running holds it back), and the backtests and validation ensembles (smic_backtest, prior_predictive, episodes, then calibrate
  and reconcile: 37 s) ran after voi, because each declared every core too. None depends on the model, and together they need about
  a minute of one core.
- **Change.** workflow/Snakefile: canonical_run has priority and declares two cores fewer than the machine (it still runs on every
  core: morris.workers null); smic_backtest, episodes, prior_predictive and quote_check declare 2 threads (`--workers 2`), so they fit
  beside the model; variance_share and voi declare every core (their pools), so nothing is started beside them by mistake.
- **compare.** With 2 workers, smic_backtest6_draws.csv and _scores.csv, prior_predictive.csv, every episode_*.parquet and
  prior_predictive_baseline.parquet are byte for byte the same as with 10 (results are collected in order).
- **Time.** To be measured at the next cold run (the machine is shared with another job now).

## Attempt 10: the six slices and the chain's seven steps in parallel processes

- **Hypothesis.** The slices (128 s) and the chain (82 s) ran one after another, each ensemble over its own pool in blocks of 50 draws,
  with each slice's tables and figures made in the parent between pools (4-8 s a slice), so the cores idled between and at the end of
  13 pools. The 13 are independent.
- **Change.** model/p6out.py: one pool of every core; a task is a slice (its ensemble computed in the worker's own process in batch
  blocks of 500 draws, then its tables, figures and folder, returning only its rows of the combined tables) or a chain step's ensemble
  (returning only the series the chain table reads); the combined tables and chain6.csv are put together in the parent in the slices'
  and steps' order. MATCH_BATCH=0 keeps the sequential path.
- **Time.** The p6 step (slices and chain) 210 s -> 63 s, measured with the machine shared (load average ~15); peak memory 6.7 GB in all.
- **compare_runs.** PASS, 130 of 130 files.
- **Kept.**

## Attempt 11: the range audit's points in batch blocks

- **Hypothesis.** The audit (39 s) runs scenarios.claim_inputs per point (1,940 points: each ranged parameter at its low and its
  high, the others at central), one per-draw China baseline, four China cuts and two West runs a point, through the old pmap.
- **Change.** model/bseries.py: `claim_inputs` on a batch parameter set (a point is a draw with one column moved off central) and
  `audit_points` in blocks of 250 points; scenarios.range_audit routes to it (MATCH_BATCH=0 keeps the per-point loop). Test:
  tests/test_batch_series.py::test_audit_points_equal_the_per_point_audit (values and types, against the per-point function).
- **Time.** The audit step 39 s -> 14 s (of which ~8 s loading the tables and the config).
- **compare.** RANGE_AUDIT.csv byte for byte the reference's.
- **Kept.**

## Attempt 12: compiled kernels (numba) for the batch China block

- **Hypothesis.** After attempt 3 a China batch call (~220 ms at 1,000 draws) streams large temporaries; ten processes in parallel ran
  ~2.5x slower each than one alone. Compiled loops over draws that keep each draw's state in registers cut both instructions and memory
  traffic.
- **Change.** model/bchina_jit.py (numba 0.61.2 added with `uv add`; uv.lock gains numba and llvmlite only, numpy stays 2.1.3): kernels
  for the cohort parts (failures, replacement, ageing), retirement by age, the slots and flow parts, the reallocation, the chain output
  and bottleneck, wear and the power budget, with numpy's pairwise sums, NaN rules and np.interp's fused multiply-add reproduced
  (no fastmath; a test checks no other FMA is contracted). model/bchina.py calls them (MATCH_NUMBA=0, or numba absent: the numpy path).
  The compiled code is cached in model/__pycache__ (the prompt allows caching compiled code). Merge of perf/numba (e60a534).
- **Tests.** The full China sweep (230 configurations x every scenario) bit for bit; the kernel path against the numpy path on 12
  configurations, 40 draws, every output.
- **Time.** One robustness task (13 pairs x 3 rules x 1,000 draws), ten copies at once: 35.9 s -> 22.2 s each; one alone 12.1 s -> 8.8 s.
- **Kept.** Measured in the full run below.

## Full make reproduce after attempts 5-12 (cold, every rule forced)

**663 s (11.0 min)** (scratchpad/perf_cold.sh; the machine otherwise quiet). Timings: docs/perf/timing/cold_after_attempt11_numba.csv
(and cold_after_attempt3.csv for the run after attempts 1-3). compare_runs PASS (run p6-8f046f68520e, 130 of 130 files); every table under
validation/results byte for byte the reference's; the documents differ only in run ids and the commit.

| Step | After attempts 1-3 (s) | After attempts 5-12 (s) |
|---|---|---|
| before the model starts | 106 | 0 (the checks, backtests and ensembles ran beside it) |
| canonical_run | 703 | 351 (audit 13, slices and chain 43, robustness 199, Morris 67, Sobol 26) |
| run_outputs | 12 | 12 |
| variance_share | 130 | 35 |
| voi | 249 | 251 |
| after voi (backtests before; now only build_db, documents) | 54 | 12 |
| **total** | **1,254** | **663** |

The machine did 4,300 CPU-seconds of user time in the 663 s (6.5 cores busy on average): packing alone cannot bring the total under
~7 minutes; the next gains must cut work or overlap the remaining serial stretch (voi waits for the whole model run but reads only the
slices' outputs).

## Attempt 13: the model run as two jobs; what reads only the slices starts after the first

- **Hypothesis.** voi (251 s) and variance_share (35 s) waited for the whole model run, but read only the slices' Parquet export,
  which exists 1 minute into the run; the robustness and sensitivity steps that follow (~290 s) could share the machine with them.
- **Change.** workflow/Snakefile: `canonical_slices` (steps audit,p6) then `canonical_run` (p6robust,p6sens) into the same run folder
  (model/run.py `--continue`: the folder's config.yaml and params_used.csv must be this call's byte for byte, and are not rewritten);
  run_outputs exports the slices after the first job, `robustness_outputs` the robustness table after the second
  (pipeline/runs/outputs.py `--part`); variance_share and voi declare 2 threads so they run beside the second job. The run's files are
  those of the one command CANONICAL_CMD, plus the marker .p6.complete (gitignored; pipeline.runs.compare skips it).
- **Time.** Cold make reproduce 663 s -> 621 s. The model's second job slowed (290 s -> 441 s) and voi too (251 s -> 378 s), sharing
  the cores; voi now ends 2 minutes after the model and is the tail of the run.
- **compare_runs.** PASS (run p6-4e0207701977, 130 of 130 files); validation tables byte for byte the reference's.
- **Kept.** -42 s (6%).

## Attempt 14: robustness in blocks of 250 draws (reverted)

- **Hypothesis.** With the compiled kernels, ten copies of a robustness task ran faster at 250 draws a call (17.9 s) than at 1,000
  (22.2 s): smaller blocks keep a call's arrays in cache.
- **Change.** model/bseries.py: robustness tasks of one spec group x 250 draws (392 tasks) instead of x 1,000 (98).
- **Time.** The robustness step alone 254 s -> 248 s (2%, within the run-to-run noise).
- **compare.** ROBUSTNESS.csv and the draws table identical between the two.
- **Reverted.** Under 2% of the remaining total; the simpler code stays. (First of the attempts that gain under 2%.)

## Attempt 15: the value of information's computation does not wait for the variance shares

- **Hypothesis.** In the cold run after attempt 13, voi started only after variance_share (95 s, sharing the machine) and ended 110 s
  after the model: the tail of the run. voi reads the variance shares only at its very end, to show them beside the ranking in
  worth_learning.csv.
- **Change.** pipeline/validation/voi.py `--stage compute|rank|all` (all, the default, as before): compute writes every output but
  worth_learning.csv and the ranking's inputs (build/voi_rank_inputs.pkl); rank writes worth_learning.csv from them and the variance
  shares. workflow/Snakefile: `voi` (compute) needs only the slices' export; `worth_learning` (rank) needs voi and variance_share.
- **compare.** Run in two stages on run p6-4e0207701977, every voi output and worth_learning.csv byte for byte the committed reference's.
- **Time.** At the next cold run.
- **Note (cold run c4).** compare_runs PASS, validation tables byte for byte; its time (781 s) is not usable: another job loaded the
  machine (load average up to 115). It showed a flaw: with the model's second job declaring 8 of 10 cores and variance_share and voi 2
  each, only one of them fitted beside it, so variance_share waited for the model. Both now declare 1 (their pools share the cores).

## Attempt 16: the China block's whole step loop as one compiled kernel

- **Hypothesis.** After attempt 12 a China call at 1,000 draws still spent ~100 ms in per-step kernel calls with ~40 arrays each and
  ~60 ms in numpy setup; a block of draws carried through all 36 steps in one kernel keeps its state in cache, and more of the setup
  can be computed once per parameter set and shared by the baseline and its scenarios.
- **Change.** Merge of perf/numba2 (77674dd, a1e4bd0): model/bchina_jit.run_loop (blocks of 32 draws through every step: cohorts,
  slots, reallocation, chain and bottleneck, memory tiers, wear, stock, retirement, new tools); `_spow` reproduces numpy's shortcuts
  for x**2, x**0.5, x**-1; results shared per parameter set (the shared key no longer includes bottleneck_mode, which none reads).
- **Tests.** Full sweep 288 passed (the 230 canonical configurations against the per-draw code, and the kernel path against the numpy
  path on 58 configurations that take every value of every model key); block sizes 1, 8 and 1,000 give identical outputs.
- **Time.** China call at 1,000 draws: baseline 189 -> 154 ms, scenario 166 -> 148 ms; ten robustness tasks at once 18.3 -> 14.5 s each.
- **Full run.** Cold make reproduce **600.7 s** (attempts 15 and 16 together; 621 s at attempt 13): docs/perf/timing/cold_after_attempt16.csv;
  compare_runs PASS; validation tables byte for byte. (Cold runs c4 and c5 between them were made while another job loaded the machine
  and are not used.) The machine's load average reaches ~144 in this run with no other job: ~28 single-threaded processes (the model's
  pool, voi's and variance_share's) share the 10 cores by design since attempt 13 (macOS counts ~2.5 load a running thread).
- **Kept.**

## Attempt 17: Morris and Sobol in blocks of 1,000 points (reverted)

- **Hypothesis.** Blocks of 200 points pay the batch blocks' fixed cost per call 5 times more often than blocks of 1,000.
- **Change.** bseries.scalar_points cap 200 -> 1,000.
- **Time.** Morris 68 s -> 78 s, Sobol 25 s -> 24 s (the p6sens step alone); outputs identical.
- **Reverted.** Slower (fewer, longer tasks balance worse over the cores). Second attempt under 2%.

## Attempt 18: the model's second job at a lower priority (reverted)

- **Hypothesis.** In the cold run after attempt 16 voi ended 78 s after the model; with the model's second job under `nice -n 5`, voi
  and the variance shares would take the cores first and the two would end together.
- **Change.** workflow/Snakefile: `nice -n 5` on canonical_run.
- **Time.** Cold make reproduce 600.7 s -> 647.7 s (the model 451 -> 484 s, voi 426 -> 465 s; outputs as before).
- **Reverted.** Slower. Third attempt in a row under 2%. Cold runs vary by ~5% run to run (e.g. run_outputs 24-32 s, the slices
  57-61 s), which is now more than the candidates left are expected to gain.

## Attempt 19: the range audit in the model's second job

- **Hypothesis.** The first job (audit, then the slices) holds back everything that reads the slices; the audit (13 s) writes only
  RANGE_AUDIT.csv, which nothing downstream of the slices reads.
- **Change.** workflow/Snakefile: the first job runs the slices alone (p6), the second the audit, robustness and sensitivity.
- **Time.** Cold make reproduce 600.7 s -> 586.0 s (docs/perf/timing/cold_after_attempt19.csv); the first job 57 s -> 47 s.
- **compare_runs.** PASS; validation tables byte for byte.
- **Kept.** -15 s (2.4%, near the run-to-run spread). The run shows the next waste: run_outputs (the slices' export, which voi and the
  variance shares wait for) started 90 s after the slices were done, because the model's second job (8 declared cores) and the
  episodes (2) held every slot.

## Attempt 20: a free slot and priority for what reads the slices (reverted)

- **Hypothesis.** run_outputs waited 90 s for a slot (attempt 19's run); with the model's second job declaring 7 cores and priority
  for run_outputs, variance_share, voi and worth_learning, they start as soon as the slices are done.
- **Change.** workflow/Snakefile: canonical_run declares cores - 3; priority 90 on those four rules.
- **Time.** Cold make reproduce 586.0 s -> 608.6 s. run_outputs started at once (6 s), voi and the model ended together, but the model's
  second job took 543 s (439 s before): the work moved, it did not shrink. The run is bound by its CPU work (~4,300 CPU-seconds of user
  time in ~600 s on 10 cores), so reordering it changes the total by less than the run-to-run spread.
- **Reverted.** Slower. Fourth attempt under 2% since attempt 16 (14, 17, 18, 20; 19 gained 2.4%).

## Plan 2026-10-29, items 4, 5, 9 and 11: block runs once per distinct configuration; the robustness parent's memory (branch perf-robust)

- **Change (4, 11).** model/sides.py lists the settings only the West reads (32) and only China reads (87), each checked against the
  sources at run time (`verified()`: a setting the other side's code names anywhere, comments included, leaves the list; core.py by
  the functions each side calls). bseries.robust_draws runs China once per China class (the model block less the West-only
  settings, with the draws read: 339 of 441 variants) and the West once per West class (46), in tasks of 250 draws (West tasks
  first, then each China configuration under its three bottleneck rules in one task); tasks return the delays at the claim quarters
  only and the parent forms 3 * (China's delay - the West's), series' operations. bseries.derived is memoized on P, so
  bchina._pmemo now shares the static parts across the bottleneck rules as _UNSHARED_KEYS intended.
- **Change (5).** phase2.robustness(joined=False) returns the table before the join; run.write_robust_draws writes the joined
  Parquet column by column (the same bytes); the claim shares are groupby means in blocks of 256 claims (the mean casts its block
  to floats); mechanism_effects selects its columns first.
- **Change (9).** bseries.relative_settings: the depth slices run China once for all 14 settings (the retal rows are the West's;
  every other row's draws checked equal bit for bit), the held slices the West once a block (etch., svc. rows are China's), and
  hcheld reads hcdepth's drawn setting (same table, draws and model).
- **Time (2 workers, other agents on the machine).** p6robust 891 s -> 676 s (user 1,404 -> 1,167 CPU-s); hcdepth 53 -> 19 s,
  hcheld 29 -> 14 s.
- **Memory.** Robustness workers' peak 2.25 -> 0.97 GB RSS. Parent peak footprint 11.6 GB (old); measured by phase at the canonical
  size on the run's own table: the claim shares 11.1 -> 3.5 GB, the Parquet write 10.0 -> 5.1 GB.
- **compare.** Byte for byte, old code against new, on the full step (1,000 draws, 441 variants): ROBUSTNESS.csv,
  ROBUSTNESS_VERDICTS.csv, ROBUSTNESS_FLOORS.csv, mechanism_effects6.csv, p6_robustness_draws.parquet; depth_slices.csv,
  depth_decisions.csv, depth_flip.csv, held_slices.csv. tests/test_batch_sharing.py: every class's China (West) runs equal on every
  output key; robust_draws against series on every variant (memos cleared); the slices against one ensemble a setting.

## Plan 2026-10-29, item 3 (voi shards) and the scheduler under load: builds C, D and E

Each build is `make reproduce` at `--cores 4 --resources mem_mb=10000`, nice 10, on the night of 2026-10-29. Builds D and E ran with
`--forceall` (every check, the secret scan and both backtests rerun; the worst case) and with a stand-in for open apps: 3 busy
threads at normal priority and 4 GB held for the whole build. Build C ran with no load, because its load script attached to the
unlock call and exited at once.

- **Build C (voi in 4 one-core shards, branch perf-voishard): 1,438 s, slower than B's 1,102 s.** The greedy scheduler holds no
  cores for a waiting job. canonical_run declared 9,000 MB of the 10,000 MB budget (the parent's peak before perf-robust), so it
  could not start beside `episodes`. The four shards took the free cores and memory, and the model started at 680 s (153 s in B).
- **Change 1.** MEM: the model's parent peak 9,000 -> 5,600 MB and its workers 1,900 -> 1,100 MB, measured after perf-robust (5.1 GB
  and 0.97 GB above). voi in 8 shards (229-268 s each), so three run beside the model and the rest pack after it.
- **Build D: 1,249 s under load.** The model started at 242 s: with the checks rerunning, each core that freed went to a ready one-core
  job, and the three-core slices job waited 156 s for three free cores at once.
- **Change 2.** The long jobs off the critical path (smic_backtest, episodes, ymtc_replays, ymtc_y24, prior_predictive, no_effect,
  quote_check, secret_scan) wait for the slices (`SLICES_GATE`, an `ancient` input: an order, never a rerun trigger; with make's
  `--rerun-triggers mtime`, nothing reran after the change).
- **Build E: 1,180 s (19 min 40 s) under load, forced.** Slices at 1 s, the model at 88 s, which is now the critical path (1,015 s
  under load against 691 s quiet). Swap rose 1.3 -> 2.2 GB and stayed flat; free memory never fell below 71%.
- **compare.** C, D and E's run folders against B's, all 147 files (Parquet sorted and compared as frames): identical. Results and
  documents against the reference A (made before the speed work): only the parts_room_none spec's rows, the brief's run line and
  the enforcement wording fixed in ef2f4960. voi's eight outputs equal A's under 4 and under 8 shards.

## 100,000 draws: memory bounded where it grows with the draws (branch worktree-agent-a167680ecd20f32dd, 2026-11-03)

Quinn: make the canonical pipeline able to run at `stochastic.draws=100000` (100x the canonical 1,000) on this Mac (M2 Pro: 6
performance and 4 efficiency cores, 16 GB) without running out of memory; no run slower per draw than before; the robustness step
under 3 hours at 100,000. Rule as before: the canonical run's files the same, byte for byte. No 100,000-draw run was made.

- **Measured first (1,000 draws, build W's code).** p6robust: 288 s at 6 workers, of which the pool 265 s; parent peak 4.9-6.1 GB
  (the draws x variants frame: 495,000 rows x 320 columns, the claims, the joined Parquet), workers 0.6-1.0 GB. One slice's ensemble
  stack: 106 pairs x 31 series x 31 quarters, **815 MB at 1,000 draws (81.5 GB at 100,000)**, not the ~70 MB thought. One China
  robustness task (a group of three bottleneck rules x 15 China runs): 2.4 s at 250 draws, 8.3 s at 1,000 (~7.6 ms a draw at the
  margin, 0.6 s fixed); the compiled step loop is ~58% of it, the numpy set-up of each run (bchina._groups, _parts) most of the rest.
  `core.sample`: 2.3 s at 1,000 draws, 16-20 s at 10,000 (~160 s at 100,000), nearly all scipy's PERT inverse (the incomplete beta).
- **Change 1, robustness streamed by variant.** bseries.robust_variants yields each variant's claim columns over every draw as its
  China group completes (tasks as before: ROBUST_BLOCK draws, West classes first, China groups longest first, a group's blocks in
  order; each task carries its block's draws instead of every worker holding X and X_u). phase2.robustness_streamed counts each
  claim per variant (count / draws: groupby's mean of the boolean column, the same float); the claims are one list (phase2.claims)
  for the frame path and the streamed one. model.run.p6robust makes the mechanism effects from each min-rule variant's columns and the
  default's (p4out.mechanism_rows, the same function mechanism_effects now calls) and the draws table from the first
  robust_table_draws draws. robust_draws (the frame, for the other phases and the tests) is built from the same generator.
- **The draws table (p6_robustness_draws.parquet) needs Quinn's decision at 100,000.** It is draws x variants rows: 51 GB of
  Parquet at 100,000 (claim columns are 97% of it: dropping the parameter join saves ~3%), plus the 41 GB copy pipeline.runs.outputs
  makes, against 18 GB free on this disk, and 125 GB to hold before writing. New setting `robustness.table_draws` (absent: every
  draw, the rule before): the table keeps the first k draws. The first draws of a larger sample are the smaller sample's (one stream
  per parameter), so `table_draws: 1000` at 100,000 writes the canonical run's table value for value. Absent the setting, a run whose
  table would exceed 4 GB stops at its start (model.run.robust_table_draws), not hours in. Shares, verdicts and mechanism effects
  read every draw whatever it says.
- **Change 2, `core.sample` on threads.** The inverse CDFs are elementwise and release the GIL: the columns run on threads in a main
  process (MATCH_WORKERS or every core; one in a pool's worker), each filled into a preallocated X with its quantiles let go (the
  sample is held once, not twice). Same bytes (checked at 16, 1,000 and 10,000 draws, three sampling rules). 2.4 -> 0.8 s at 1,000
  draws, 20.4 -> 4.5 s at 10,000 under load. `rows=(start, stop)` draws a block of a sample alone (each stream advanced): tested equal
  to the slice of the whole.
- **Change 3, ensembles bounded.** ensemble_stack: blocks of at most ENSEMBLE_BLOCK = 500 draws (what an inline slice ran at 1,000:
  the same blocks there), each block put into the stack as it arrives (not the blocks and their concatenation at once), and `keep`:
  only the series a caller reads, dropped in the worker. p8bheadline keeps the four series its rows read (24 pairs: ~20 GB -> 2.4 GB
  at 100,000), p8bcounsel the headline only, the chain steps what chain_table reads. relative_settings (hcdepth, hcheld): each
  setting's draws kept once per distinct column (settings hold a row or two; 12 x 0.86 GB -> ~0.9 GB at 100,000), tasks carry their
  block's rows, the owners found block by block (the names that differ on the whole are those that differ on some block), results
  put in place as they arrive.
- **Change 4, pipeline.runs.outputs streams the slices.** p5_draws.csv read 1,000 draws at a time, each part melted and appended
  through a ParquetWriter per file (types of the first part): at most 1,000 draws, one part, the same bytes (checked on build W's
  lead slice: draws.parquet, draw_parameters.parquet, draw_info.parquet). Past 1,000 draws the long table's rows come part by part
  (draws 0-999 for every output, then 1,000-1,999, ...) rather than output by output; the values are the same.
- **compare (robustness).** p6robust at 1,000 draws, HEAD's code against this one, back to back, MATCH_WORKERS=6: ROBUSTNESS.csv,
  mechanism_effects6.csv, p6_robustness_draws.parquet, ROBUSTNESS_VERDICTS.csv, ROBUSTNESS_FLOORS.csv identical byte for byte.
  tests/test_batch_sharing.py: the streamed step against the frame path (12 draws: the three files byte for byte; table_draws 5 =
  the frame's first five draws), robust_table_draws' stop; all 31 of test_batch_sharing.py and test_batch_series.py pass.
- **Time and memory (robustness).** 1,000 draws, 6 workers, the machine shared (another session's evppi on 4 cores): HEAD 288 s wall,
  1,483 CPU-s; this 251 s, 1,303 CPU-s. Parent peak 6.1 -> 5.7 GB at 1,000 (the whole table is still held there: it is the canonical
  table), workers 1.0 -> 0.8 GB. 3,000 draws with table_draws 1000: 728 s (2.9x: linear in the draws), parent 1.5 GB while the pool
  runs (1.25 GB of it the 1,000-draw table) and 5.9 GB at the table's write (the same as at 1,000: it does not grow with the draws),
  workers 0.77 GB. What grows with the draws in the parent is ~80 MB a 1,000 (X and X_u, the West's delays, the groups in flight):
  ~8 GB at 100,000 while the pool runs, then ~6.8 GB at the write (the West's delays and the groups let go first); workers do not
  grow. At 100,000: ~8.5 GB parent + 0.8 GB a worker: MATCH_WORKERS=8 fits in ~15 GB; 10 does not leave room for the system.
- **Not met: robustness under 3 hours at 100,000.** Linear from the runs above: ~243 s a 1,000 draws at 6 workers under load, so
  ~6.7 h at 6 workers and ~4.5-5 h at 8-10 (the efficiency cores ~0.4 of a performance core, and ten processes share the memory
  bandwidth: attempt 3). The pool is ~95% of it: China runs, ~1.07 CPU-s a draw on a performance core (130 groups x 3 rules x 15
  runs). Nothing cheap is left in the set-up: the 14 allied texts are all distinct for China, the horizon is all needed (claims to
  28 quarters after a cut at up to 5.5 of 36 steps), block size gains <15% (0.6 s fixed a task). What would do it, both exact:
  (a) share a text's China run across classes whose differing settings that run never reads (read-tracking of cfg["model"] per run:
  the memo keys repr the whole block and `dict(cfg["model"], ...)` copies escape tracking, so it needs care and a full-canonical
  equality check), likely the largest saving since most specs touch a few texts; (b) the kernel resumed from the base run's state at
  each block's earliest cut (~10%); (c) the per-run numpy set-up (_groups, _parts: ~30% of a task) shared across a class's texts.
- **compare (the other steps).** p8bheadline, p8bcounsel, hcdepth and hcheld at 1,000 draws, HEAD against this, back to back,
  MATCH_WORKERS=3: all 10 files identical byte for byte. 106 -> 75 s (p8bheadline 28 -> 24, p8bcounsel 39 -> 26, hcdepth 17 -> 10,
  hcheld 20 -> 13: mostly the sample on threads), CPU 57 -> 60 s, parent peak 1.33 -> 0.56 GB. pipeline.runs.outputs on build W's
  lead slice: 13.1 -> 12.7 s, the same peak (3.5 GB: one part of 1,000 draws), the three files identical.
- **compare (p6).** The six slices and the chain at 1,000 draws, HEAD against this, MATCH_WORKERS=2: all 124 files identical (chain6.csv
  from the kept series, every slice's tables and figures); 116.7 vs 117.2 s, the lead slice's worker 3.7 GB either way.
- **Still unbounded at 100,000 (not changed here).** (1) p6's slices: each holds its whole stack, 106 pairs x 31 series x 31
  quarters, 0.8 GB at 1,000 draws and **81.5 GB at 100,000**, more than this Mac's memory or free disk; p5out's tables read across
  pairs (the paired differences), so a slice would have to run in passes of pairs closed under what its tables read, or p5out be
  cut into tables each reading its own pairs from a pass of the ensemble. (2) Disk: ~18 GB free; at 100,000 the lead slice's
  p5_draws.csv is ~14 GB of text and draws.parquet ~5 GB, the robustness table 51 GB plus its 41 GB copy unless table_draws is set.
  (3) Readers that take whole files or assume 1,000 draws (survey 2026-11-03): calibrate.py (`np.ones(1000)` weights from the
  1,000-draw episodes), import_backtest.py (DRAWS = 1000 and a length check), calibrated.py (the analysis plan's draws must equal the
  run's), evppi.py, tail_split.py, decision_brief.py and history_idle.py (whole draw_parameters / robustness keys; history_idle's
  column cache of 128), runs/compare.py (read_bytes and string CSVs of every file). voi, history_weighted, sb_ and lever_decomposition
  read filtered or 300 draws. These are Quinn's calls where they tie validation to 1,000 draws, engineering otherwise.
- **What can run at 100,000 now**, bounded (estimates from the runs above, the machine to itself): `MATCH_WORKERS=8 python -m
  model.run --steps p6robust,p8bheadline,p8bcounsel,hcdepth,hcheld --set stochastic.draws=100000 --set robustness.table_draws=1000
  --run-id <id>`: robustness ~8.5 GB parent + 0.8 GB a worker, ~5 h; p8bheadline (4 responses x the four series, 2.4 GB a stack)
  ~40 min, p8bcounsel (22 readings, the headline series of 2 pairs) ~45 min, hcdepth and hcheld (relative delay only, settings
  kept once) ~30 min together. Not p6 (above), so not the pipeline's canonical run.
