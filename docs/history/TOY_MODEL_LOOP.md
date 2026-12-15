# Prompt for Claude Code: refinement loop (~3 hours)

You're working in `~/Projects/MATCH` on the deterministic MATCH toy model. Read these first:
- `ASSUMPTIONS.md`
- the latest run in `runs/` (20261009-192431)
- `morris_rank.csv`

Work autonomously for about **3 hours** in repeated cycles. Don't stop to ask questions. When a decision is needed, take the simplest defensible option, log it, and keep going.

## Cycle protocol (repeat)
1. **Pick** the highest-priority open item from the backlog below, or one you discovered and added.
2. **Change** the model, params or tests. Never hard-code a parameter value in model code.
3. **Run** the full pipeline: tests, the scenarios, then Morris.
4. **Check** that tests pass, monotonicity holds (or the reason is logged), and Δ curves have no unexplained jumps.
5. **Log** one entry in `RUNLOG.md` (5–10 lines):
   - what changed and why;
   - the run folder;
   - Δ at 2028Q4 and 2031Q4 for A1, A2, A3 (none and sweeping);
   - the top 5 Morris parameters;
   - anything surprising.
6. **Commit**, with a message naming the backlog item.

Aim for cycles of 20–40 minutes. If an item stalls past 45 minutes, log what blocked it, mark it `blocked`, and move on.

## Rules
- **Spec changes need sign-off.** If a fix changes an equation in the model spec (the doc behind `TOY_MODEL_PROMPT.md` and `TOY_MODEL_REVISION_1.md`):
  - implement it behind a config flag;
  - keep the spec version as default;
  - run both;
  - log it under `## Spec changes awaiting Quinn's sign-off` in `RUNLOG.md`, with the Δ difference between them.
- **Sourcing.** Quick web searches are fine for parameter values. Record every sourced value in `params/*.csv` with its source and date, and keep `placeholder = y` unless the source is primary or a ledger row graded A/B. Never present a guess as sourced. Search the pair ledgers (`pair*/ledger_combined.csv`) and `trade_data/out/` before the web.
- **No prior.** Don't tune parameters toward any outcome. Ranges should reflect evidence, and be wide where evidence is thin.
- Keep code lean. No report files beyond `RUNLOG.md` and `ASSUMPTIONS.md`.

## Backlog (in priority order)

### P1: structural fixes
1. **κ feedback.** Add a flag for κ driven by litho capacity relative to need, instead of the uptime ratio U_litho/N_litho. This is a spec change, so it stays behind a flag. Report whether it removes the remaining monotonicity failure, and the Δ difference.
2. **Split shared defaults.** Split the `default.*` parameters so each HBM group and part has its own rows. Morris currently reports joint effects.
3. **HBM consumables knife-edge.** The `hbm_thin` consumable (DISCO wheels and blades, JP lever) drives A3's near-zero output in 2028Q3–Q4. Source its consumption rate, typical stockholding and any Chinese domestic grinder or wheel supply. Widen the ranges if unsourced. Check whether the cliff survives realistic ranges.
4. **Bonding lever.** Add a scenario variant where KR is a lever (c_A[KR] = 1, "A3+KR"), to test whether Hanmi bonders matter.
5. **West storage complementarity.** `west.storage_share` is inert under strict complementarity. Add a flag to split UPS (strictly required per MW) from grid-scale BESS (optional, shifts timing only). Run both and log.

### P2: sourcing the top Morris parameters
6. **`stock.cover_months`.** Check `trade_data/out/A1_stockpile*` for evidence of pre-control parts stockpiling (months of extra imports versus trend), and set the range from it.
7. **`default.part.r` and `litho.light_src.r`** (repair shares). Search for refurbishment and repair evidence for light-source modules and chamber parts in China (e.g. domestic refurbishers, ASML Beijing repair centre). Set evidence-based ranges.
8. **`litho.M0`.** Reconcile the trade-derived 18/quarter with CTS. Log the reconciliation.
9. **`conv.N_Z0_quarters` and `conv.rho`.** Ground the starting chip stock and retirement rate in public estimates of Huawei Ascend installed base and output (CTS report, SemiAnalysis-style secondary estimates). Ranges, not points.

### P3: validation
10. **YMTC backtest.**
    - Configure a historical replay: US-only cut on etch and deposition tools, parts and service from Oct 2022, Japan and the Netherlands still supplying.
    - Run it with the current parameter ranges and compare the predicted output path with what's observed:
      - YMTC kept running ~200k wafers/month with yield and node-cadence penalties (P1 memo, P1S-039/049);
      - TrendForce's "out of NAND by 2024" forecast failed.
    - Log whether the model would have predicted collapse. If it would have, say which parameters are responsible.
11. **Japan sensitivity.** For each JP-lever part or tool, report the change in Δ when only that lever is cut (A2 + that one JP lever), at 6 and 18 quarters after the cut. Write a small table to the run folder. This is not a headline output, just a diagnostic.

### P4: if time remains
12. **West inputs.** Add GOES as a sub-tier input to transformers (China share of Mexico GOES 29–58%, P3 memo), and Dy magnets for cooling as a minor input. Placeholders flagged.
13. **Stochastic mode.** Add a stochastic mode behind a flag: triangular distributions from low/central/high, 200 draws, common random numbers across S and 0. Produce Δ bands for A1–A3. Keep deterministic as the default.

## When time is up
Finish the current cycle cleanly (tests passing, committed). Then add a final `RUNLOG.md` entry, `## Status`, with:
- items done, blocked and not started;
- the current top 10 Morris parameters, with sourced vs placeholder marked;
- any spec changes awaiting sign-off;
- the three things you'd do next.
