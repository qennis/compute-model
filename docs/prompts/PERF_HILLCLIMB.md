# Prompt for Claude Code: cut the canonical run from 4.5 hours to 5 minutes

You're working in `~/Projects/MATCH`. **`CONVENTIONS.md` is binding.**

**Don't start until phase 8 is finished:** its canonical run is registered and `PHASE8_STATUS.md` is generated. That run is the **reference** for everything below.

## Goal
Get the wall time of `make reproduce` (the full canonical run, currently about 4.5 hours) to **5 minutes or less**, on this Mac, from a cold start. Do it by hill climbing: profile, change one thing, check the outputs are equivalent, time it, then keep or revert.

## What must not change
These rules are hard. A speed-up that breaks any of them doesn't count.
1. **Nothing dropped.** Every Snakemake step, every output file, every slice, every scenario and variant (including the 30 restored robustness variants), Morris, Sobol, the chain, the backtests and every report the run produces now.
2. **Nothing smaller.** The same number of draws everywhere, the same quarters, the same horizon, and the same parameter set and structure. No subsampling, no early stopping, and no coarser grids.
3. **Nothing less accurate.** Keep float64. Keep the same random-number streams, so draw *i* of every scenario uses the same random numbers as in the reference run.
4. **Outputs equivalent to the reference.** Write `pipeline/perf/compare_runs.py`. It compares every output of a new run with the reference run, file by file and column by column:
   - integers and strings: exact;
   - floats: |difference| ≤ 1e-9 in absolute terms or relative to the value, whichever is looser;
   - every share or verdict decided at a threshold: identical, using the FIX-025 tie tolerance;
   - robustness verdicts and rankings: identical.

   A change is kept only if this passes in full. Different summation order from parallel or vectorised code is allowed only within that tolerance.
5. **No caching of model results between runs.** Every timed run starts from `params/` with the run's outputs deleted. Caching dependencies, the environment or compiled code (e.g. numba's cache) is fine. Reusing a result computed earlier *within the same run* (e.g. sharing an upstream computation across variants) is fine and encouraged.
6. **Model semantics stay the same.** You may restructure code; you may not change what it computes. If you find a bug along the way, log it as a FIX, but don't fix it in this task: a fix changes the outputs and must go through the normal process.

## Method
1. **Baseline.** Time the reference `make reproduce` per Snakemake step, and profile each expensive step: cProfile or py-spy for CPU, plus time spent on I/O and memory. Write `docs/perf/BASELINE.md`. It ranks where the time goes, down to the function. Last run, roughly:
   - robustness: 3 hours, including a 6.4 GB CSV;
   - Morris: 50 minutes;
   - the six slices: 21 minutes;
   - Sobol: 15 minutes;
   - the chain: 5 minutes.

   Confirm or correct these figures.
2. **Hill-climb loop.** Always attack the largest remaining cost first. For each attempt:
   1. a hypothesis;
   2. one change;
   3. `make check`;
   4. a timed run of the affected steps, plus `compare_runs` against the reference;
   5. keep it (and commit it) or revert it.

   Log every attempt, including the reverted ones, in `docs/perf/PERF_LOG.md`, with the time before and after, the comparison result and the reason. Run the full `make reproduce` end to end at least after every three kept changes, and whenever a step's share of the total shifts.
3. **Directions likely to pay off.** Measure each one; don't assume it helps.
   - **Don't redo shared work.** Variants that differ only downstream of a component can share the upstream computation within the run. The same goes for slices, Morris trajectories and Sobol matrices that share draws.
   - **Vectorise across draws** with numpy instead of Python loops over draws or quarters. Use numba for loops that can't be vectorised, keeping the random-number streams the same.
   - **I/O:** Parquet instead of CSV for large intermediates, with no 6 GB text files. Write once, and don't re-read files you already hold in memory. Keep the existing human-readable outputs only where something downstream or a person reads them, written from the same data.
   - **Parallelism:** check that all 10 cores are actually busy, with no step serialised behind another without need. Check the Snakemake DAG and thread counts, and check for process start-up and pickling overhead.
   - **Algorithms:** use better estimators for Sobol and Morris only if they compute the *same* quantities on the same draws to tolerance. Otherwise, no.
4. **Stopping.** Stop when the full cold `make reproduce` takes 5 minutes or less (the median of 3 runs) and passes `compare_runs`. Also stop if 10 consecutive attempts each gain less than 2% of the remaining total. In that case write `docs/perf/REMAINING.md`: the profile of what's left, why each remaining cost resists, and what it would take (e.g. a GPU, a rewrite in another language, or a structural change that would need Quinn's approval).

## Bookkeeping
- Commit in small, named steps, with `make check` and `compare_runs` passing at every commit.
- Register the final run in `runs.csv` with the role `canonical (performance)`. Its comparison against the phase 8 reference goes in its notes.
- Update the run-time note at the top of `workflow/Snakefile` and the README.
- Speed-ups that change no outputs are not deviations. Log them in `PERF_LOG.md`, not in `deviations.yaml`. Anything that changes an output beyond tolerance is not allowed in this task.
- Keep caffeinate running detached and kill it at the end.
- Final report, in `docs/perf/SUMMARY.md` and in chat:
  - the time per step, before and after;
  - the total, before and after;
  - the kept changes, ranked by time saved;
  - the comparison result;
  - anything in `REMAINING.md`.
