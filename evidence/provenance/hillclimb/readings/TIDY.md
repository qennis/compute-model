# Block TIDY: three loose ends from blocks DR and SPL (2026-10-29)

Brief: `docs/hillclimb/briefs/TIDY.md`. Files are in `docs/hillclimb/rederive/TIDY/`:
- `claims.csv` (RTIDY-001, -002), `claims_verified.csv` (use this for ingest; the verifier amended RTIDY-002's as_of);
- `proposals.csv` (1 row), `verdicts.csv` and `claim_verdicts.csv` (Fable 5.1);
- `mix_cxmt_effect.py` and its output `mix_cxmt_effect_out.txt` (item 3).

Code: branch `hc-tidy`. Not written (the lead's): `deviations.yaml`, the spec_classes row for `near_pooled`, the replication
snapshot, the ingest of RTIDY and the derivations.csv row.

## 1. `nonfab.licensed.share_ration`: low 0.005 -> 0.002 (widen)

| Row | Before | Proposed | Function | Verdict |
|---|---|---|---|---|
| `nonfab.licensed.share_ration` | 0.005 / 0.03 / 0.15 (widen_only_union) | **0.002** / 0.03 / 0.15 | covers_evidence | accept (Fable 5.1) |

- **The lowest full quarter under Beijing's 2025 guidance is Aug-Oct 2025, at about 0.002 x a quarter.**
  - Nvidia's H20 sales were about USD 50M (RDR-004, A), against USD 2-5bn it said it could ship (RDR-003, A).
  - AMD recorded no MI308 revenue from China-based customers in Jul-Sep 2025 (RTIDY-001, AMD 10-Q, A). It began shipping only at the
    end of its fiscal 2025 (RTIDY-002, A). The verifier added that AMD's Q3 call excluded MI308 from the Q4 guide, so October had
    none either.
  - No H200 or MI325 licence existed until Feb 2026.
  - So the quarter's total licensed flow is H20 alone: 50M / 12.7k x 0.15 H100e / 0.30M H100e = 0.002 x.
- **Later quarters are higher.** Nov-Jan: H20 0.0004 x (RDR-005), but MI308 USD 390M, 0.03-0.04 x (Q6-2-038). Feb-Apr 2026: about
  0.01 x. May-Jul 2026: H200 about 0.067 x.
- **The low is not 0.** The zero quarters on record are single products (H200 in Feb-Jun 2026, RDR-009), not the licensed total.
  The row is also a level the model holds over the horizon. If AMD's Q3 2026 report (early Nov 2026) shows about no MI308 alongside
  Nvidia's guided zero, the low should be revisited at 0 (verifier's note).
- **Central and high are kept.** The central is Q6-2-038's observed average (0.03). The high is the phase-6 range's 0.15.
- **Range rule.** A widening carries without a grade condition. covers_evidence checks RDR-004's 0.002 and Q6-2-038's 0.03 and 0.07.
  `methods.call` returns 0.002 | 0.03 | 0.15.
- The dry-run on `claims_verified.csv` gives 2 valid, 0 errors.

## 2. Unread rows: every yield-curve row (`model.core._unread_curves`)

**The fix.**
- `unread_rows` now lists every `curve.*` row the configuration's segments do not read. This mirrors `china._curve` and the
  scanner fade's `kept()`.
- **Which curves are read:**
  - only under yield_map curves and service_fade subsystems, and only for the curved channels (overlay, focus, cd; split feeds
    overlay and focus) of the scanner table in use;
  - the reference curve (SMIC N+2, defect) always;
  - the AI logic curve (curve_ai at smic_op);
  - the HBM curve (curve_hbm) under front_end_split pooled only;
  - the rest curve (curve_rest) under fleet_split;
  - overlay in overlay_mode's columns, and N+2's and N+3's overlay D50 at the operating point.
- **SPL's rule had a bug as well as the gap.** Under split with curve_hbm ai, it left `curve.g4.*` listed as read. No segment reads
  G4 there.

**What is newly listed.**

| Configuration | Before | Now | Rows newly listed |
|---|---|---|---|
| Default | 8 | 32 | N+3 (10), 16/14nm (8), N+2's linear-overlay and litho D50 columns (4), 28nm linear overlay (2) |
| curve_n3 | 8 | 26 | |
| rest_n16 | 8 | 32 | The 28nm rows; the 16/14nm rows are read |
| front_end_pooled | 0 | 26 | |
| node_x, phase3, scanner_table b13b | 8 | 44 | Every curve row: none is read |

**Confirmed against the model itself** (`tests/test_unread_curves.py`).
- The rows `china.simulate` actually reads were recorded: baseline, M, M-mix and M-full.
- The listing equals the curve rows it did not read, on 14 settings:
  - default, front_end_pooled, curve_n3, hbm_n2, rest_n16, overlay_linear, smic_op_litho, node_x, fleet_whole, phase3;
  - scanner_table b13b;
  - three mixed settings.
- Moving every listed row to its range's low, then its high, moves no output, bit for bit (5 settings).

**What it changes.** No model output: `unread_rows` is read only by the reports and screens, never by `sample` or the simulation.
- **VOI and EVPPI** (`pipeline/validation/voi.py`, `evppi.py`): the 24 newly listed rows score zero. Before, they had noise-level
  scores.
- **Morris and Sobol screens** (`model/scenarios.py`, `model/phase2.py`, via `core.screened`): the rows drop out as factors, with the
  reason "unread under model.<key>: <value>". The screen designs then have 24 fewer columns under the default, so the other rows'
  screen estimates are drawn on a different design. Their values move by sampling only.
- **The gap list and the decision brief** mark the rows unread.

**One existing assertion relaxed.** test_front_end_split's "no G4 row unread under pooled" now exempts the linear-overlay columns,
which rss never reads.

## 3. M-mix and CXMT's tools: implemented behind `model.near_split`

**The measurement** (`mix_cxmt_effect.py`, 256 paired toy draws, seed 5, phase-6 block, on main's code a180e868). The logic chain's
near pool was scaled by 1 - h, with h = fleet.logic.ai_hbm_share (median 0.49), against the pool as it is.
- The scaling acts on every use of `near`:
  - the mix channel;
  - the service channel's donors under mix (the rest's servicers sent to the AI subfleet);
  - the idle_tools net pool (off by default).
- The HBM chain's near pool is CXMT's own and is left alone.

China's delay in months, on installed compute:

| Scenario | Quarter | As is (median) | No CXMT near (median) | Change: median | mean | p95 | max | Draws moved > 0.05 |
|---|---|---|---|---|---|---|---|---|
| M | 16 | 8.60 | 8.60 | 0 | 0 | 0 | 0 | 0 |
| **M-mix** | 16 | 0.94 | 1.29 | 0.00 | 0.66 | **3.61** | 6.10 | 33% |
| M-mix | 8 | 0.08 | 0.08 | 0.00 | 0.03 | 0.07 | 1.44 | 6% |
| M-full | 16 | 0.005 | 0.005 | 0 | 0.02 | 0.00 | 1.72 | 2% |

- **Decision.** The median change is 0, but p95 is 3.6 months under M-mix, against the brief's bar of 0.5. So the change is
  implemented.
- **Where it bites.** It bites in a third of draws: those where the mix channel's other donors cannot close the gap without CXMT's
  DRAM tools. Under M-full the far pool (the rest of China's fleet) fills the gap, so the change is nil at the median and p95.
- **M is untouched.** No reallocation runs under M, and idle_tools is off by default.

**Code.**
- **`model.near_split`: split (default), variant `near_pooled` (the rule before).**
  - `china.near_cxmt_share(p, cfg, chain)` returns h on the logic chain under split. It returns None on the HBM chain, under pooled,
    or without `china.hbm_share`, so the backtests are unchanged.
  - china.py: the logic groups' `fleet_shares` near pool becomes near x (1 - h).
  - bchina.py: `_near_split` does the same on the batch paths. The numba kernel takes the pool from there, so it needs no change.
  - model/sides.py: China-only.
- **Assumption.** The same proportionality assumption as block SPL: CXMT's share of each logic group's near pool equals its share of
  the AI fabs' scanners.
- **unread_rows.** `fleet.logic.ai_hbm_share` is now read under the default: the near pool reads it, under front_end_split split too.
  It is unread only under near_pooled with front_end_split split.

**Config.**
- configs/toy.yaml:
  - `near_split: split`;
  - variant `near_pooled` in phase6's specs (analysis_plan.yaml's robustness specs too);
  - every old-rule set carries `near_split: pooled` (pre_hc49, chain8b_h49c ... chain8b_dr);
  - new `chain8b_spl: {near_split: pooled}`. The SPL step now runs chain8b_spl, and a last step "TIDY near split" runs the default.
- configs/phase8b_changes.yaml has `TIDY near split: []`.
- decision_brief.py describes the variant.

**Identity.**
- With `near_split: pooled`, every output equals main's (a180e868) model code byte for byte: **89,885 leaves, 0 differences**.
- What was compared:
  - seven configurations: default, front_end_pooled, idle_tools, idle_tools_net_ai, fleet_whole, realloc_hbm_yield_off, pre_hc49;
  - per draw (3 draws): baseline, M, M-mix, M-floor, M-full;
  - batch, 6 draws, on both the numba kernel and the numpy path, full=True.
- Under split: 9,802 leaves differ, all in reallocation scenarios.

**Tests.**
- New: `tests/test_near_split.py`, 8 tests:
  - the config, sets, chain, helper and unread row;
  - split equals pooled at h = 0 bit for bit (M-mix, M-full);
  - M and the baseline are unmoved by the flag;
  - split never gives China more compute. With demand_response off, it is lower somewhere by over 1% and nowhere higher by more
    than 1e-4. The rest's own output can rise a hair because the donors keep their tools. With the demand response on, a deeper
    shortfall draws more imports, so compute can rise;
  - the flag equals the measured scaling bit for bit (batch);
  - batch equals per draw at rtol 1e-9 (split and pooled; M-mix, M-full);
  - the kernel equals the numpy path.
- Updated: test_phase8b_chain (the step, HC49_OLD), test_drift_combine (chain8b_lb), test_front_end_split (chain8b_dr, the chain's
  second-last step, the unread row under near_pooled), and the old-variant lists in test_phase8_stb and test_phase8b_svc.
- Run (`pytest -n 2`, niced; test_phase8b_chain with main's runs/ linked read-only):
  - the new files, test_front_end_split, test_drift_combine, test_phase8b_chain;
  - test_screens_ms, test_mt_methods, test_mt2_methods, test_mt2_fe5, test_hbm_headroom, test_chip_growth_hbm;
  - test_reports_fx3, test_nd_magnet_supply, and the batch, decision-brief, demand-response, idle-pool and compliant tests.
- Not run: test_phase8_stb and test_phase8b_svc (full ensembles; the lead re-runs them in a full checkout). test_reports_fx2 needs
  validation/forecasts.yaml, which the sparse worktree lacks.

**Open (for the lead).**
- **The AI subfleet share s.** It is still the pool's value for the logic chain: the realloc donors over s, and the service
  redistribution. The same assumption as SPL's finding 3.
- **The `idle_tools` pools.** Under split they also lose CXMT's near share. That is right for the same reason, but it is a change to
  the idle_tools variants' results.
