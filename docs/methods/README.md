# docs/methods/

Technical material for the methods section of the ChinaTalk compute model write-up: equations with code citations, every modelling choice with its
alternatives' results, the parameter appendix, diagrams, and the validation record. Precise notes, not publication prose; the owner
writes the section from them.

Pinned to code at **d41bc8fd** (model, configs, params, params_retal and pipeline/retal identical to 6c63bae8) and the canonical run
**runs/p6-4199c1bd08bb** (`evidence/tables/runs.csv:205`). Line numbers refer to that commit.

**Pre-restructure.** This pack describes the model before the December 2026 restructure. It does not cover the West
core (D-RS-C2-14), the fleet-wear rule (D-RS-B4A-05), China's t=0 at end-2026 (D-RS-D1T-01) or the results grid (`grid/README.md`).
Re-pin it to the canonical run once that run is registered (pending canonical).

| File | What it is | How it is made |
|---|---|---|
| `MATH.md` | The model's mathematics, block by block, each equation citing `file:line`: draws and copula (2), clocks (3), scenarios (4), China block A: cuts, certification, reach, tool groups, servicing fade, parts, run-off, chain (5), China block B: set-up and quarterly loop, **near_need** (6.5), streams, rented compute, **the IFR rule as parameterised** (6.11a), retirement, stock and compute (6), West (7), retaliation inputs to the West (8), the delay metric (9), outputs (10), batch layer (11), **code vs docs, re-verified** (12), **the retaliation dollar step, pipeline/retal/** (13), changes since the 2026-11-16 draft (14) | by hand from the code; citations remapped mechanically from the draft's commit (f86aa1b5) with difflib, then audited cite by cite by an independent agent (52 corrections) |
| `DIAGRAMS.md` | Mermaid source: D1 stock-and-flow, D2 per-quarter order, D3 where measures, the IFR rule, retaliation and folds act, D4 the pipeline, D5 the retaliation dollar step | by hand. **Source only**: no renderer is installed here (no node/npx, no Python Mermaid package, no Graphviz). Render elsewhere with `npx -y @mermaid-js/mermaid-cli@11.4.0 -i DIAGRAMS.md -o diagrams.svg` |
| `CHOICES.csv` | 212 choices: the 186 keys of the canonical run's `model:` block and 26 structural choices; options, default, where set and read, record ids, which variants exist and which the canonical run ran, and the **y4 headline under each computed alternative** beside the default (8.93 months; on M-mix 0.83) | `uv run --offline python docs/methods/tools/build_choices.py` (reads the run; needs pandas/pyarrow) |
| `PARAMS_APPENDIX.csv` | One row per parameter row of `params/` (1,438; 1,187 ranged), `params_retal/` (5,310; 1,833 ranged), `params_smic/`, `params_ymtc/` and config-held rows: values, unit, ranged, grade and cap reason, method, derivation function, evidence ids, ledger id, file and row, whether params/ values match the canonical run's `params_used.csv` (all do), first 300 characters of the reason | `python3 docs/methods/tools/params_appendix.py` (reads `evidence/tables/`) |
| `VALIDATION.md` | Backtests (SMIC, YMTC; what they can and cannot validate, review item CHINA_FAB-04), history matching and calibration, replication (pending for this run), reproduction, the range rule, Monte Carlo error, the retaliation step's unimplemented backtests | by hand from the committed results |
| `tools/build_choices.py`, `tools/choices_manual.csv` | the CHOICES generator and its hand-written structural rows (`{RUN}` is replaced by the run path) | |
| `tools/params_appendix.py` | the appendix generator | |

## Regenerating

From the repo root, after a new canonical run:

```
uv run --offline python docs/methods/tools/build_choices.py --run runs/<run-id>
python3 docs/methods/tools/params_appendix.py --run runs/<run-id>
```

`build_choices.py` also reads side runs from `../MATCH_notes/runs_review/round3/RESULTS.csv` if present (`--review` to change; skipped
if absent): only the `rented_rule: none` alternative comes from there, on its own stated basis. MATH.md, DIAGRAMS.md and
VALIDATION.md are hand-maintained: after a code change, re-check the cited lines (the diff of `model/` since d41bc8fd shows which).

## Reading CHOICES.csv

- Basis of every y4 number: relative delay (China's less the West's), installed compute, months, median of the 1,000 draws, M vs TC,
  hold, p central, SMIC op defect, C-B-slow, bottleneck rule min, 16 quarters after the draw's cut. `y4_alternatives` gives
  `variant=value: median (paired median change)`; the paired change is the median of per-draw differences on common random numbers.
  A variant that sets several keys says so (`[variant sets n keys]`); its number is not the flag's effect alone.
- `y4_default_mix` / `y4_alternatives_mix`: the same on M-mix. Reallocation flags (`near_need`, `idle_pool`, ...) act only where a
  policy reallocates, so on M they show 0.00 by construction.
- Other sources by flag: `bottleneck_mode` (same draws, ces / yield), `cert_scenario` and `bis_response` (cert_headline8b.csv),
  `setup_p` and `smic_op` (slices of headline_grid6.csv, never averaged), `fade_floor` and the held rows (held_slices.csv), TC depth
  (depth_slices.csv), counsel readings (counsel_readings8b.csv), reallocation, fold and retaliation cases (headline_grid6.csv).
- `alternative_computed`: **yes** 161, **no** 39 (an alternative is defined, no output on the canonical tree computes it; the `notes`
  column names older side outputs where they exist, which are not on the current tree and are not quoted), **n/a** 12 (no
  alternative exists).

## Recompute check

Independent agent on another model (Fable), 2026-11-17. It reimplemented the equations of MATH.md in numpy from the parameter
tables and compared them with the outputs of p6-4199c1bd08bb. It did not import or read `model/`. Each check runs in under 2 seconds.

| # | Equation block (MATH.md) | Recomputed | Run value | Agreement | Method |
|---|---|---|---|---|---|
| 1 | Draws: PERT, uniform, triangular, split-triangular marginals; copula; ties; IFR rule and run-off branch events (2.2-2.6, 6.11a, E79) | every per-draw value of `stock.cover_months`, `scenario.cut_start_q`, `svc.scanner.lens.dev`, `svc.severity.scanner`, four copula members and three tied rows; rule share 0.965 against expected 0.967; branch G share 0.286 against expected 0.300 | `outputs/draw_parameters.parquet`, `draw_info.parquet` | **agree**: values to 1e-15; event shares within 1 s.e. | full, exact per draw |
| 2 | Metric: gap, relative compute, headline statistics, K (3.3, 9.5, 9.7, 10) | y4 median 8.927105; shares > 1/3/6/12 months = .994/.945/.756/.199; K = 30 | `draws.parquet`, `headline_grid6.csv`, `p6_robustness_draws.parquet` | **agree** to 1e-14 | bookkeeping only. **The delay interpolation, falls_out shift and growth extrapolation (9.1-9.4) cannot be checked independently: no compute path is stored in the outputs.** |
| 3 | IFR run-off table at central rows (E79-E81, 6.11a) | $A_W$ = [0.4777, 0.000708, 0, ...]; $A_G$ = 0.92 for age < 16 | not exposed by any output | **reproduces** the values in 6.11a. These are reference values; no run value exists to compare | full table, central |
| 4 | China block: non-fab streams with the rule's $(1-r_b)$ factor and $t_r=0$ (6.9, 6.11a); stockpile end; near_need mix-channel fill (6.5) | stream ratios for every draw, 2027 and 2030; 82 stockpile draws; logic `short` = 0, HBM 0.11-0.99 | `draw_info` `nonfab_*`; `donor_pool5.csv` | **agree**: streams to 8e-14 relative, stockpile in 1000 of 1000 draws; near_need consistent (logic exact, HBM inside the range) | full per draw for the streams; **simplified single-draw central** for near_need |
| 5 | Retaliation dollar step (13.3-13.6, 13.10) | TCB-72, US, all inputs at central rows: value added lost y1 10.6, y2 18.5, y4 8.2, y6 0.4 bn USD (2025 prices); fixture structure (cumulative = sum of in-year, VA <= GO, TCB >= its parts, TAI >= TAI-loc and TAI-own) | `tests/snapshots/retal_dollar_by_country_40.csv` medians: y1 11.2, y2 30.0, y4 16.6, y6 7.7 | **y1 agrees** (within 6% of the median). **y2-y6 fall below the fixture's lower quartile**: a central-row path is not the median of a convex stock-out timing, so this is expected and not a disagreement. Structure agrees in full | **simplified single-draw central**; structure is bookkeeping |

Corrections made to MATH.md from this check:
- 2.4: `sample.fold.corr` is 0|0.5|0.9 and so drawn PERT, not uniform.
- 2.3: the generator is `default_rng([seed, crc32(name)])`.
- 6.9: `cut_lag_q` is 0|0|0 (D302).
- 6.11a: $A[0]$ is given to 4 digits.
- 13.3: the closed-form stock-out time is a limiting case only.

Open:
- `share_sign_disagree` (headline_grid6.csv) is not defined in MATH.md. The recompute's reading differs from the grid by one draw at y4.
- How `nonfab_<k>_2027/2030` aggregate over time is not stated in 6.16. The data fit a calendar-year sum with one common denominator.

Scripts and outputs are in `MATCH_notes/methods_final/recompute/`, outside the repo.
