# Block SPL: SMIC's logic and CXMT's DRAM in the pooled front-end groups

As of 2026-10-29. Brief: docs/hillclimb/briefs/SPL.md (from block HFE's verifier). Files are in `docs/hillclimb/rederive/SPL/`:
- `split_effect.py`, with its output in `split_effect_out.txt`;
- `proposals.csv`: 1 row (keep);
- `verdicts.csv`: the verifier's pass (section 7).

No new parameter, no claims and no captures, so there is no params/hillclimb_spl.csv.

**Finding: the pooling understates China's delay under M by about 0.9 months at 16 quarters (median; p95 2.1). That is above the
brief's bar, so the split is implemented behind `model.front_end_split` (default `split`), with the rule before as the variant
`front_end_pooled` in the robustness set.**

## 1. Where the pool is in the model (code read)

- **The pool.** The AI subfleet of each logic-chain front-end group (litho, etch, track) is `fleet.<group or chain>.ai_fab_share` of
  the fleet times `ai_use_share` (`china.fleet_shares`). Its capacity is counted in logic chips (`_chain_output`: per chip
  `1 / (conv.d x conv.y_L)`).
- **Its level is calibrated.** Per-tool throughput is set so that capacity at t=0 = headroom x cap0 (`tau_w = headroom x unit x
  kappa0 / n0`). So the pool's absolute size does not set the logic chain's level. Only its relative path matters.
- **Where CXMT's share enters.** It enters only through the scanner fade's curved channels (overlay, focus, CD under `yield_map
  curves`). In `kept()` (china.py and bchina.py) the AI subfleet keeps `(1 - h) y(logic) + h y(hbm)`, with h =
  `fleet.logic.ai_hbm_share`.
- **Etch and track.** They fade on uncurved rows, the same for every tool, so pooling CXMT's tools there changes no relative path.
- **The SMIC backtest** (configs/smic.yaml) has no `hbm_share`, so h = 0 there already. It is unaffected by the flag.

## 2. The evidence the pool rests on

- **`fleet.logic.ai_fab_share` (0.18 | 0.33 | 0.53).** It includes CXMT by construction:
  - B14-002 (B): the documented floor is SMIC Shanghai 31 plus CXMT 42 of 343 immersion scanners;
  - B14-003 (C): CTS's allocation is "advanced logic + advanced DRAM", 0.36.
- **`fleet.logic.ai_hbm_share` (0.3 | 0.5 | 0.65).** CXMT's share of those scanners. CTS counts CXMT at 29/42/53 against SMIC Shanghai
  at 25/31/36, plus Guangdong at 3/6/22 (Q3-P04, C4-P02). Most of CXMT's DRAM is on G4 (RHFE-005).
- **`fleet.logic.ai_use_share` (0.05 | 0.1 | 0.33).** For CXMT's fabs the AI share is its HBM wafers (B14_fabs-002.5/003.5-c1,
  0.09-0.17).
- **`fleet.logic.ai_inflow_share` (B20-011, Q3-I-108-c1).** It counts SMIC's Shanghai group plus CXMT, so CXMT is in the pool's
  inflows too.

So the AI subfleet's CXMT part is CXMT's HBM front end. Its fade lands on DRAM wafers, not on logic dies.

## 3. The split chosen

- **The logic chain.** Its scanners are SMIC's advanced lines and the Huawei-linked fabs. They fade on the AI logic curve (`curve_ai`:
  N+2, or N+3 under `curve_n3`).
- **CXMT's DRAM share feeds nothing.** "Feeds the HBM side" would mean the same thing in the model. Block HFE found that CXMT's DRAM
  front end cannot bind the HBM chain in 2027-30:
  - it binds in 0-4% of draws, only in 2030, at k = 1;
  - HBM needs 10-22% of CXMT's capacity at the median;
  - the HBM groups' t=0 level is calibrated on output that already carries the front end.
  A front-end limit on the HBM chain would therefore be silent.
- **The proportionality assumption.** Every flow into the pool is taken to split in the same proportion: imports
  (`ai_inflow_share` includes CXMT), diversion, moves, parts and spares (all per slot or per tool). With the level calibrated, the
  logic chain's relative path is then the pool's path on the logic curve. In code that is h = 0 in `kept()`.
- **The split is a variant the set already ran.** Under the rule before, the robustness variant `hbm_n2` (`curve_hbm: ai`) gives
  (1 - h) y_L + h y_L = y_L, which is the split up to rounding. Under the new default `hbm_n2` duplicates the default (section 6).

## 4. The measured effect (the brief's item 1)

`split_effect.py`: 256 paired toy draws, seed 11, phase-6 block (the lead slice's defaults), on main's code (ed1b9a28). h is set to 0
against h as drawn (p5 0.38, median 0.50, p95 0.60). The flag's split equals this bit for bit. Delay in months; China's delay on
installed compute.

| Scenario | Quarter | Pooled median | Split median | Change: p5 | median | mean | p95 |
|---|---|---|---|---|---|---|---|
| M | 16 | 7.83 | 8.99 | 0.26 | **0.92** | 1.03 | **2.14** |
| M | 8 | 0.67 | 0.88 | 0.00 | 0.13 | 0.21 | 0.70 |
| M-mix | 16 | 0.76 | 0.84 | 0.00 | 0.00 | 0.15 | 0.72 |
| M-full | 16 | 0.00 | 0.01 | 0.00 | 0.00 | 0.01 | 0.00 |

The AI subfleet's scanner fade loss at 16 quarters under M rises from 0.28 to 0.34 (median), or +4.9 points. The West is untouched, so
the relative delay moves by the same amount.

**Decision.** Under M the change is 0.92 months at the median and 2.14 at p95, against the brief's bar of 0.2 and 0.5. So the split
is implemented. Under M-mix and M-full, reallocation fills most of the gap, so the change is 0 at the median there (p95 0.72 under
M-mix).

## 5. Code, identity and tests

**Code.**
- `china.hbm_curve_share(p, cfg)` returns None under `split` and the row under `pooled`. A config without the key (the backtests)
  gets the rule before.
- `kept()` in china.py and bchina.py reads it: `y(logic) if h is None else (1 - h) y(logic) + h y(hbm)`.
- `bchina_jit` needs no change, because the fade is computed before the step loop.
- `model/sides.py`: China-only.
- `model.core.unread_rows`: under split, `fleet.logic.ai_hbm_share` and the eight `curve.g4.*` rows are unread. They score zero in the
  VOI and are dropped from the screens.

**Config.**
- configs/toy.yaml has `model.front_end_split: split` and the variant `front_end_pooled` in phase6's specs. The same variant is in
  analysis_plan.yaml's robustness_rule specs.
- Every old-rule set carries `front_end_split: pooled`: `pre_hc49`, `chain8b_h49c` ... `chain8b_cs0`.
- There is a new `chain8b_dr` and a last phase-8b chain step, "SPL front-end split", on the default. configs/phase8b_changes.yaml has
  `SPL front-end split: []`.
- decision_brief.py describes the variant.
- **Not written (the lead's):** deviations.yaml, the spec_classes row and the replication snapshot.

**Identity.**
- With `front_end_split: pooled`, every output equals main's (ed1b9a28) byte for byte: 22,656 leaves. The check covered 8 draws per
  draw (baseline, M, M-mix, M-full) and 16 draws on both batch paths, numba kernel and numpy, with `full=True`.
- Under split, the baselines are unchanged. The kernel equals the numpy path bit for bit.

**Tests.**
- New: `tests/test_front_end_split.py`, 8 tests:
  - the config, sets, chain and unread rows;
  - split equals pooled at h = 0 bit for bit (default, N+3, linear overlay);
  - node_x unmoved;
  - split loses at least the pool's fade;
  - batch equals per draw at rtol 1e-9 (split and pooled; M and M-mix);
  - the kernel equals numpy (split and pooled).
- Updated: test_phase8b_chain (the step and HC49_OLD), test_drift_combine (`chain8b_lb`), and the old-variant lists in test_phase8_stb
  and test_phase8b_svc.
- Run (`pytest -n 2`, niced): the new file and test_phase8b_chain, test_drift_combine, test_chip_growth_hbm, test_demand_response,
  test_mt_methods, test_batch_china, test_batch_series and test_screens_ms: all passed.
  - test_phase8b_chain passed with main's runs/ linked read-only.
  - Tests that need runs/, research/ or docs/phase8b files skip or fail in the sparse worktree. The reproduction tests
    (test_phase8_stb, test_phase8b_svc) were not run (full ensembles). The lead re-runs them in a full checkout.

## 6. Mechanism findings (for the lead)

1. **`hbm_n2` now duplicates the default.** It was the split in all but name. Dropping it from the robustness set is a deviation, so
   it is left in and flagged here.
2. **The realloc channels pool too.** Under M-mix the "near" tools (the AI fabs' other products) move into the AI subfleet. CXMT's near
   tools are commodity-DRAM scanners and tracks, and in the model they become logic capacity. The split here touches only the curve.
   A follow-up would route CXMT's near tools to the HBM chain (or nowhere), using `ai_hbm_share` as their share. The effect is bounded
   above by the M-mix numbers (median 0 at 16 quarters).
3. **The proportionality assumption.** If CXMT took a larger share of the pool's imports than of its stock, the logic chain's own
   inflow would be smaller than the pool's. The split would then understate the logic loss further, and the reverse holds too. No
   source in the record splits the AI fabs' imports by firm. The AI subfleet share s itself is left at the pool's value too
   (realloc donors over s, service redistribution, `ai_import_share`): the same assumption (verifier).

## 7. Verification (Fable 5.1)

`verdicts.csv`: 7 items, all accepted (measurement, split choice, code, identity, tests, the proposal row, findings). No errors found.

- **Re-run** at 200 draws, seed 5. M at 16 quarters: median +0.86 months (p5 0.20, p95 1.90, mean 0.91), with 97% of draws above
  0.05. M at 8 quarters: median +0.11. M-mix: median 0, p95 0.85. M-full: 0. These clear the bar by about 4x.
- **Identity:** its own check, against an export of ed1b9a28 at `pooled`, found 8,408 leaves and 0 differences. Under split the
  baselines are identical.
- **unread_rows:** marks `fleet.logic.ai_hbm_share` and exactly the 8 `curve.g4.*` rows.
- **`hbm_n2`** is bit-identical to the default under split.
- **Notes for the lead:**
  - the `curve.n3.*` and `curve.n16.*` rows were never listed as unread under their own variants (a pre-existing asymmetry);
  - the proposal row is read under `pooled`, which means the variant and the old-rule chain sets;
  - deviations.yaml, the spec_classes row and the replication snapshot remain to be done on main.
