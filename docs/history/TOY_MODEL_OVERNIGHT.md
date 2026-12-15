# Prompt for Claude Code: overnight robustness loop (~6 hours)

You're working in `~/Projects/MATCH` on the MATCH toy model. Read these first: `RUNLOG.md` (especially `## Status`), `ASSUMPTIONS.md`, `TOY_MODEL_LOOP.md`.

## First, keep the machine awake
Start `caffeinate -dimsu &` before anything else and record its PID. Kill it when you finish. The last loop lost 1h45 to sleep.

## What this phase is for
This is still the toy phase. Its job is to find out **which conclusions are robust to wide uncertainty in every input**. Narrowing distributions is the *next* phase.

So in this phase:
- **Inputs stay uncertain.** Every parameter that isn't a hard physical or accounting fact is drawn from a wide distribution. When unsure, widen.
- **No narrowing based on sources.** Don't tighten ranges or move centrals on the strength of secondary sources. You may *widen* a range so it covers both the old value and a new source.
- **Regimes are outcomes, not assumptions.**
  - Which group binds at baseline (HBM or litho) must come out of the ensemble, never be set by a central value.
  - The same goes for whether retaliation matters and whether China is chip- or power-bound.
  - The cycle 21 change (HBM headroom 0.9) and the cycle 23 battery changes are exactly what to avoid: they flipped regimes on thin evidence. Revert their centrals, and give those parameters ranges that span both regimes.
- **Claims must carry their robustness.** Never state a result without the share of draws (and of structural variants) in which it holds.

## Setup changes (cycle 0)
1. **Make the four signed-off flags the default:** `kappa_mode: capacity_need`, `storage_mode: ups_bess`, `repair_mode: cut_dependent`, `service_mode: decay`. Keep the old behavior reachable as `spec_v1`. Un-`xfail` the κ monotonicity test, and confirm it passes.
2. **Widen the repair and service parameters.**
   - `r_keep`: 0.05–0.95 for every part.
   - `service_loss`: 0–0.8 for every group.
   - `service_tau_q`: 2–20.
   - Use uniform or wide triangular distributions with a centered mode.
3. **Make stochastic mode the default** for headline outputs: at least 1,000 draws with common random numbers across S and 0. Keep the deterministic central run only as a diagnostic.
4. **Audit every range.** Write `RANGE_AUDIT.csv` with: parameter, low, central, high, high/low ratio, evidence grade (none/C/B/A), and whether the range spans a regime change.
   - Placeholders with grade none or C need at least a ~3× ratio, or ±50% for shares. Shares that can plausibly be near 0 or 1 get the full feasible range.
   - Widen anything narrower than that and log it.
5. **Softer bottleneck as a structural alternative.** Add `bottleneck_mode`:
   - `min`: the current rule, output capped by the weakest group;
   - `ces`: a CES aggregate across tool groups and across HBM steps, with substitution elasticity σ drawn from a wide range (near-Leontief to moderately substitutable, e.g. 0.05–0.8);
   - `yield`: a shortfall in a non-litho group lowers yield instead of hard-stopping output.

   These are structural variants, not tunable defaults. Report results for each separately. Never weight or average them into one number.

## Cycle protocol (repeat until ~6 hours)
Same as `TOY_MODEL_LOOP.md`: pick an item → change → run → check → log in `RUNLOG.md` (start a new section `# Overnight robustness loop`) → commit.
- Aim for 20–40 minutes per cycle.
- Never hard-code values.
- Structural changes go behind flags, with defaults unchanged after cycle 0.
- **Search:** web searches are allowed only to *widen* ranges or to find structural mechanisms you've missed. Log anything you find in `SOURCING_LEADS.md` (parameter, source, date, grade, what it suggests) for the next phase. Don't apply it to centrals.

## Backlog (priority order)

### R1: robustness of the headline claims
For every claim below, compute the share of draws in which it holds, separately for each `bottleneck_mode` and for `spec_v1` vs the new defaults. Write `ROBUSTNESS.csv` and one chart (`robustness.png`).
- (a) Δ < 0 at 6 and at 18 quarters after the cut, for A1, A2 and A3.
- (b) A3 more negative than A2, at 6 and 18 quarters.
- (c) A2 more negative than A1.
- (d) Sweeping retaliation changes Δ by less than 0.05 at 18 quarters, for each of A1–A3.
- (e) China falls below 50% of baseline compute within the horizon (A2, A3).
- (f) Japan cut alone (on the baseline) beats US cut alone at 6 quarters.
- (g) At baseline, HBM binds rather than litho (classify each draw's regime).

Report a claim as **robust** only if it holds in at least 90% of draws under every structural variant. Report it as **fragile** if it flips between variants or holds in under 70%.

### R2: regime maps
For the parameters that decide regimes (HBM headrooms vs litho headroom; battery share, stock and substitution; starting chip stock, P_Z margin), make 2-D maps showing which regime results. Mark where the current central sits. The point is to show that conclusions depend on where in that space reality sits.

### R3: global sensitivity on wide priors
- Rerun Morris under the widened ranges and for each `bottleneck_mode`.
- Then run Sobol (Saltelli sampling, first- and total-order indices) on the top ~25 Morris parameters for A2 and A3 at 18 quarters after the cut, if runtime allows.
- Output: a ranked list of **what to narrow next phase**, by total-order index, with current evidence grade.

### R4: claims conditional on regime
For the fragile claims from R1, report them conditional on regime: e.g. "if HBM binds at baseline, X holds in N%; if litho binds, M%". That's the most honest form for the piece.

### R5: stress tests
- **Extremes:** run each scenario at the corners of the parameter box (all-favorable-to-China, all-unfavorable) to bound outcomes.
- **Removal tests:**
  - remove domestic substitution entirely;
  - remove repair entirely;
  - give infinite stocks.

  Confirm each behaves as expected, and log anything surprising.

### R6: backtest under the ensemble
Rerun the YMTC backtest with the new defaults, the widened ranges and each `bottleneck_mode`. Report the share of draws predicting collapse (should be low) and the share matching the early ~10% shock.

### R7: if time remains
- Implement stochastic failures (the binomial hook) so part-level randomness enters on top of parameter uncertainty. Compare band widths.
- Add a West sub-tier channel for PCBs/MLCCs/power electronics as a wide placeholder input, behind a flag.

## Rules
- **No prior.** Don't tune toward any outcome. If a result surprises you, check it's not a bug, then report it.
- Tests must pass at every commit. Add tests for the new modes (e.g. `ces` with σ→0 reproduces `min`).
- **Keep runtime sane.** If ensembles get slow, profile and vectorize before cutting draws below 1,000.
- No report files beyond `RUNLOG.md`, `ASSUMPTIONS.md`, `RANGE_AUDIT.csv`, `ROBUSTNESS.csv` and `SOURCING_LEADS.md`.

## At the end
Kill `caffeinate`. Add `## Overnight status` to `RUNLOG.md` with:
1. **Robust claims:** the claims that hold under every variant, with shares.
2. **Fragile claims:** with the parameter or structural choice they hinge on.
3. **Narrow next:** the top 10 parameters to narrow next phase (Sobol total order), with evidence grade, and any leads from `SOURCING_LEADS.md`.
4. **Structural questions for Quinn:** e.g. which `bottleneck_mode` is defensible, and why.
