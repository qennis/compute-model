# MT: the method findings of the fresh-eyes reviews (FE1-FE4) and the blocks, checked in code and measured (2026-10-26/27)

Agent MT (methods), for the lead. Scope: every method or structural finding of FE4 (F1-F9), FE3 (F1, F2, F3, F8, F9, F10,
mechanisms), FE2 (F1, F4, F5, F9, mechanisms), FE1 (F1, F3-F8, M1-M8), and the lead's additions from blocks ET, HB, LI, SC, WM and
WP. Parameter values are the block agents'; none is touched here.

**How the effects were measured.** Scratch harness (not cited, not registered; scratchpad `mt/h.py`): `phase2.ensemble` on the
`phase6` block at the lead slice (p central, defect-limited), pairs (M, TC), (M-full, TC), (M-fold, TCf), the canonical seed and
sampler, **1,000 draws, on a frozen copy of the parameter tables at HEAD cc2446b** (the blocks were committing parameter changes
while I ran; every number below comes from that one frozen table, so all comparisons are paired on the same draws and the same
parameters). Settings are applied with config flags, named variants, or a parameter held at a value (`overrides`), or a row
added in memory for a flag that needs one. MC noise on a 16q median at 1,000 draws: about +-0.4 months. "Headline" = median
relative delay on installed compute for (M, TC), months, at 8 / 16 / 28 quarters since the cut, with the 5-95% band.

Default on the frozen table (the reference for every comparison; it is 0.5 months below the registered canonical run's 10.5 at 16q
because of tonight's parameter commits):

| pair | 8q | 16q | 28q |
|---|---|---|---|
| M, TC | 1.6 [-2.0, 4.8] | 10.0 [3.0, 17.5] | 28.4 [14.3, 41.9] |
| M-full, TC | -0.1 [-3.6, 2.3] | 0.0 [-4.2, 4.5] | 0.0 [-3.1, 12.3] |
| M-fold, TCf | 1.2 [-1.0, 4.4] | 9.5 [3.1, 16.5] | 27.6 [13.3, 41.2] |

West delay under TC: 0.6 months at 16q. Relative change in compute (new co-headline): 26.6% [7.6, 47.9] at 16q.

---

## Summary for the lead

### What I changed (final state, 2026-10-26 ~23:50)

| file | change |
|---|---|
| `model/phase2.py` | `REL_COMPUTE` (`relative_compute_pct`), `add_relative_compute`, `sign_disagreement` (FE4-1 co-headline); `west_perf` (flag `west_perf`, WP) used by `series` |
| `model/bseries.py` | `west_perf` in the batch series (same function) |
| `model/p5out.py` | co-headline rows and `share_sign_disagree` in `headline_table5.csv` / `headline_grid6.csv`; `d_west`, `relative_compute_pct` in `p5_draws.csv`; new `response_strength5.csv` |
| `model/china.py` | flag `fade_floor` (FE1-1); flag `chip_growth_hbm` (FE4-8, per-draw) |
| `model/bchina.py` | `fade_floor` twin; `supports()` False under `chip_growth_hbm: logic` |
| `model/west.py`, `model/bwest.py` | flag `retal_depth` (the GA FIX; default `total`); flag `west_supply_growth` (WP) |
| `model/core.py` | `unread_rows` rules (FIX: service-fade forms, drift draws, scanner table, set-up event, fade floor, leak scope, `west.*.japan_share`); flag `tc_cells` via `_tc_groups` in `depth_rows`, `tied_rows`, `unread_rows` |
| `configs/toy.yaml` | **defaults changed (lead's decision):** `drift_draws: common` (second key deleted), `svc.severity.*` out of china_soften, `leak_scope: class`, `esc_follow_vendors: true` (two `esc` entries), `tc_cells: own`, `retal_depth: total` (FIX), `west_supply_growth: demand`; new flags at their old rule: `fade_floor: none`, `chip_growth_hbm: all`, `west_perf: fleet`; `phase6.specs` gains `drift_independent, leak_goods, esc_origin_lever, tc_cells_shared, west_supply_absolute, chip_growth_hbm_logic, west_perf_embodied`; variants `drift_independent`, `leak_goods`, `esc_follow_vendors`, `esc_origin_lever`, `tc_cells_own`, `tc_cells_shared`, `retal_depth_increment`, `fade_floor_row`, `west_supply_demand`, `west_supply_absolute`, `chip_growth_hbm_logic`, `west_perf_embodied`; anchors `*mtd_old *mtl_old *mte_old *mtc_old *fixdepth_old *wsg_old` merged into every `chain7_*`, `chain8_*`, `chain8b_*` variant; `phase8b.chain` steps `MT drift common`, `MT leak class`, `MT esc vendors`, `MT cells`, `FIX depth total` (variant `chain8b_fixd`), `MT supply demand` (+ TF's `D-HC-42 values` last); `hbm binding headroom` on `chain8b_hb` |
| `configs/phase8b_changes.yaml` | change lists for the five new steps (`MT cells`: `retal.TC.depth.cells`) |
| `pipeline/reports/decision_brief.py` | `held_text` reads `model.core._tc_groups`; new `coheadline_lines` (relative compute, sign disagreement, response-strength terciles) after the headline table |
| `tests/test_mt_methods.py` | 15 tests (floor, esc split, batch = per-draw for the China and West flags, co-headline, unread rules, tc_cells, depth arithmetic, west_perf, chip_growth_hbm) |
| `docs/hillclimb/readings/MT.md` | this reading |

Checked: `ruff` clean; `tests/test_mt_methods.py` passes; full-suite attribution in "Round 2" and the message to the lead (three
tests fail only because of the new defaults and need TF's update; the rest fail under the old rules too, from parameter commits).
A 200-draw `--steps p6` run into the scratchpad wrote every file with the new rows, column and `response_strength5.csv`; deleted.

### Recommendations: status

Adopted by the lead and in the tree: 1 `drift_draws: common`, 2 `tc_cells: own`, 3 `leak_scope: class`, 4 `esc_follow_vendors:
true`, the GA FIX `retal_depth: total`, and `west_supply_growth: demand` (5a). In the robustness set, off by default:
`chip_growth_hbm_logic` (5b; default once batched) and `west_perf_embodied` (5c). Still recommended: the fade floor as a reported slice
(needs `svc.scanner_q1.floor`); the unread-rows FIX's two columns in
pipeline/validation/voi.py. Reported beside the headline: relative compute and response terciles (done in code), `draws_uniform`,
etch-headroom slices, `surge`, `growth_slip`, the all-chips stock.

### All findings at a glance

| finding | verdict | rec. | measured (M, TC median, 16q unless stated; default 10.0) |
|---|---|---|---|
| FE4-1 months vs relative compute | real; sign issue rare, scale issue large | (c) done | sign disagrees in 0.7% of draws (3.5% at 8q; 2.7% under full priority); months per 1% loss 0.20-0.53 (p05-p95) |
| FE1-1 no floor on the fade | real | (b) mechanism done, level as slices | floor 0.3: 9.0; 0.6: 8.2; no scanner fade 7.2; no fade at all 7.0 |
| FE4-2 independent drift rows | real (P(sum <= Q1 central) = 0.000) | (b) common factor | 9.5 |
| FE3-3 fade unvalidated | real | (d) | the fade carries 2.8-3.0 of the 10.0 months |
| FE4-3/FE3-2 PERT | decided (Quinn 6) and defensible; texts stale | (c), (d), (e) on "draw unions uniform" | uniform: 10.5 [1.8, 19.3]; 28q 25.2; full-priority 28q 4.1 vs 0.0 |
| FE4-5/LI curves | real, inert on the headline | value change only; joint draws (e) for now | widened 10.0, comonotone 9.9, both 10.0 |
| FE4-6 fold copula | real, immaterial | (c) one row; (e) default | corr 0: 9.9 |
| HB china_soften factor | real: the factor is what decides | (c) done (terciles) | weak / middle / strong third: 11.5 / 10.0 / 8.4 |
| FE4-8 chip growth vs HBM | real (HBM binds in 63% of draws) | (d) now, split later | rate held 0.05 / 0.10 / 0.15: 10.1 / 10.0 / 9.7 months; relative compute 19.7 / 27.5 / 34.9% |
| WP perf on the whole fleet | real | (d) | no perf growth: 9.0, West 1.4 |
| WP supply_growth placeholder | real, artificial | (b) structural (not done) | at 0.11: West 0.0, relative 10.7 |
| FE2-1 no demand-side response | real | (d) now | non-fab = 43% of 2027 additions; e = 0.5 would cost ~0.5-1 month |
| SC/FE2-6 cells in TC | real | (b) done (flag), row needed | West 0.6 -> 0.1; relative 10.1; full-priority P(rel > 0) 0.48 -> 0.57 |
| SC/FE3-4 leak by class | real | (b) | 9.8 |
| SC/FE2-3 surge | partly (tools window only) | (c) | 9.0; full-priority P(rel > 0) 0.32 |
| FE3-9 etch headroom | real, regime-deciding | (c) slices | 0.75 / 1.0 / 1.3: 9.3 / 11.9 / 12.3 |
| FE3-10 FU stock | real | (c), in place | all chips 10.7 |
| FE2-5/FE3-1 no roadmap slip | real | (c) | growth_slip 10.5; 28q 30.7 |
| ET esc lever | real | (b) done (flag) | 9.9 |
| ET/HB/LI/WM unread rows in VOI | bug | (a) FIX done in model.core | ranking unchanged (FIX-047 already zeroed them) |
| FE4-4, FE4-7, FE4-9, FE2-4, FE2-9, FE3-8, FE1 F3-F7, M1-M8 | see triage | (c)/(d) | - |

---

## Measurements (1,000 draws, frozen parameters, paired)

| setting | M, TC 16q [5%, 95%] | 28q | West 16q | rel. compute 16q | M-full P(rel > 0) 16q | M-full 28q |
|---|---|---|---|---|---|---|
| **default** | 10.0 [3.0, 17.5] | 28.4 | 0.6 | 26.6% | 0.48 | 0.0 |
| `draws_uniform` (FE4-3) | 10.5 [1.8, 19.3] | 25.2 | 0.1 | 26.1% | 0.64 | 4.1 |
| `drift_common_factor` (FE4-2) | 9.5 [2.6, 17.2] | 27.7 | 0.6 | 25.5% | 0.48 | 0.0 |
| fade floor 0.3 (FE1-1) | 9.0 [2.5, 16.6] | 26.0 | 0.6 | 24.5% | 0.48 | 0.0 |
| fade floor 0.6 | 8.2 [2.0, 15.6] | 24.0 | 0.6 | 22.4% | 0.48 | 0.0 |
| common factor and floor 0.3 | 8.7 [2.2, 16.4] | 25.7 | 0.6 | 23.8% | 0.48 | 0.0 |
| no scanner fade (floor 1) | 7.2 [1.3, 14.4] | 21.5 | 0.6 | 20.1% | 0.48 | 0.0 |
| no service fade in any group | 7.0 [1.1, 14.4] | 21.2 | 0.6 | 19.5% | 0.48 | 0.0 |
| sample.fold.corr held at 0 (FE4-6) | 9.9 [2.8, 17.4] | 28.3 | 0.7 | 26.8% | 0.47 | 0.0 |
| sample.china_soften.corr held at 0 (HB) | 10.2 [3.4, 17.3] | 28.6 | 0.6 | 27.1% | 0.48 | 0.1 |
| sample.china_soften.corr held at 1 | 9.7 [2.4, 17.7] | 27.9 | 0.6 | 26.0% | 0.46 | 0.0 |
| conv.chip_growth_q held at 0.05 (FE4-8) | 10.1 [3.2, 18.1] | 31.0 | 0.6 | 19.7% | 0.49 | 0.1 |
| conv.chip_growth_q held at 0.10 | 10.0 [3.0, 17.6] | 28.2 | 0.6 | 27.5% | 0.48 | 0.0 |
| conv.chip_growth_q held at 0.15 | 9.7 [2.8, 17.0] | 25.8 | 0.6 | 34.9% | 0.47 | 0.0 |
| curve.* widened to P10 - 0.4w, P90 + 0.4w (FE4-5) | 10.0 [3.0, 17.6] | 28.4 | 0.6 | 26.7% | 0.48 | 0.0 |
| curve D50, beta comonotone | 9.9 [3.0, 17.6] | 28.4 | 0.6 | 26.5% | 0.48 | 0.0 |
| widened and comonotone | 10.0 [3.0, 17.7] | 28.5 | 0.6 | 26.6% | 0.48 | 0.0 |
| `growth_slip` (FE2-5, FE3-1) | 10.5 [3.1, 18.2] | 30.7 | 0.6 | 27.8% | 0.48 | 0.0 |
| `leak_by_class` (FE3-4, SC) | 9.8 [3.0, 17.0] | 28.1 | 0.6 | 26.1% | 0.48 | 0.0 |
| `surge` (FE2-3, SC) | 9.0 [2.0, 16.7] | 27.2 | 0.6 | 24.2% | 0.32 | 0.0 |
| cells row 0 \| 0.1 \| 0.5, tied (SC) | 10.1 [3.0, 17.8] | 28.4 | 0.1 | 26.8% | 0.57 | 0.1 |
| TC6 (no cells) | 10.1 [3.0, 17.8] | 28.4 | 0.1 | 26.8% | 0.57 | 0.1 |
| etch.headroom held at 0.75 (FE3-9) | 9.3 [2.8, 16.5] | 27.2 | 0.6 | 24.8% | 0.46 | 0.0 |
| etch.headroom held at 1.0 | 11.9 [5.6, 18.6] | 31.1 | 0.6 | 31.2% | 0.53 | 0.5 |
| etch.headroom held at 1.3 | 12.3 [6.1, 19.1] | 32.0 | 0.6 | 32.6% | 0.52 | 0.7 |
| `west_no_perf_growth` (WP) | 9.0 [-1.0, 17.1] | 27.2 | 1.4 | 26.6% | 0.41 | 0.0 |
| `stock_all` (FE3-10) | 10.7 [3.2, 18.4] | 28.7 | 0.6 | 30.1% | 0.49 | 0.0 |
| West supply_growth 0.11 for the 13 placeholder inputs (WP) | 10.7 [3.9, 18.0] | 29.0 | 0.0 | 28.2% | 0.66 | 0.3 |
| `esc_follow_vendors` (ET) | 9.9 [2.9, 17.5] | 28.2 | 0.6 | 26.4% | 0.48 | 0.0 |

From the default draws (no rerun), by third of a drawn common factor, M, TC 16q / 28q medians and M-full P(rel > 3) at 16q:
`sample.china_soften.factor` weak / middle / strong: 11.5 / 10.0 / 8.4; 31.2 / 28.6 / 24.7; 0.22 / 0.08 / 0.03.
`sample.fold.factor`: 10.8 / 9.9 / 9.3. Thirds of `sample.fold.corr`: 9.7 / 9.8 / 10.2; of `sample.china_soften.corr`: 10.3 / 9.8 / 9.6.

(An earlier pass on live parameter tables, while blocks were committing, gave different shifts for some rows, e.g. comonotone curves
-0.6; those runs are superseded by this table and not used anywhere below.)

---

## FE4-1 (and FE3-1, FE3-M1): the months metric against the change in relative compute

**Verdict: real as stated, the arithmetic is right; in the run the sign disagreement is rare, the scale problem is not.**

*Code.* `model/phase2.py:lag` (t - t' with baseline(t') = scenario(t), log-linear between quarters) and `series` (relative =
3 x (dz - dw)); the batch twin `model/bseries.py:207-241, 330-341`. `d_china` and `d_west` (log ratios scenario / baseline) were
already in every stack, and `d_china` alone in `p5_draws.csv` (FIX-057), but no headline table carried the relative change in
compute and nothing compared the two signs.

*History.* Phase 2 chose months of delay as the outcome (`model/phase2.py` docstring; ODD section 3); `relative_approx`
(-ln(C^S/C^0)/g) is reported beside it as a check (`divergence`). FIX-057 (AR4 D1) added `d_china` to the per-draw file. No decision
weighs months against the log ratio; nothing rules a co-headline out.

*Measured.*
- **Sign disagreement** (relative delay > 0 while China's compute relative to the West's rises, or the reverse): M, TC 3.5% / 0.7% /
  0.1% of draws at 8 / 16 / 28q; M-full 1.4% / 2.7% / 2.8%; M-fold 1.9% / 0.5% / 0.0%. The disagreeing draws sit near zero on both
  measures because the West's delay is small (0.6 months at 16q). FE4's example needs a West loss close to China's, which the
  headline pairs almost never produce. Real in principle, immaterial in the headline. With no West perf growth it rises to 5.1% at
  16q (M, TC), which shows the mechanism.
- **Scale.** Months per 1% of China's own loss: p05 / p50 / p95 = 0.20 / 0.29 / 0.46 at 8q, 0.20 / 0.32 / 0.53 at 16q, 0.24 / 0.39 /
  0.67 at 28q. The same loss is worth 2.6-2.8 times more months in a slow-growth draw. Rank correlation of the relative delay with
  the relative change in compute: 0.95 / 0.80 / 0.60 at 8 / 16 / 28q (M, TC); a linear fit explains 87% / 62% / 35% of the months'
  variance. The residual (months not explained by the loss) ranks on `conv.chip_growth_q` (|rho| 0.47 / 0.59 / 0.55),
  `conv.growth_break_yr` (0.26 / 0.32 at 16 / 28q), `conv.growth_late_share` (0.29 at 28q); under full priority also
  `west.perf_growth_q` (0.41 at 8q). And `conv.chip_growth_q` moves the two metrics in **opposite directions**: held at 0.05 / 0.10 /
  0.15 the months at 28q are 31.0 / 28.2 / 25.8 while the relative compute loss is 41.5 / 52.6 / 59.5% (19.7 / 27.5 / 34.9% at 16q).
  A faster-growing China loses more compute and fewer months.
- **Clipping and censoring (FE4-1.3).** No draw of a headline pair reaches CAP_Q (largest |delay| 79 months against 240) and no draw
  is censored. The mean-based policy rule (`depthslices.py:128-130`) is not moved by the cap or the backward extrapolation in the
  canonical pairs; mean and median agree at 16q (10.0 / 10.0).

*Recommendation: (c), implemented.* The relative change in compute is a co-headline beside the months in every headline table, from
the same draws, with the share of draws whose signs disagree. No default changes; the months stay the plan's outcome.
- `model/phase2.py`: `REL_COMPUTE = "relative_compute_pct"` = 100 x (1 - (C_Z^S/C_Z^0) / (C_W^S/C_W^0)), installed compute, positive
  when China loses more; `add_relative_compute(stack)`; `sign_disagreement(ser, tol)` (ties within the tie tolerance agree).
- `model/p5out.py`: rows `series = relative_compute_pct` in `headline_table5.csv` and so `headline_grid6.csv` (all six slices;
  `share_over_1/3/6/12` read as over 1/3/6/12 percent, so the database's `headline_summary` recomputes them identically from the
  per-draw file) and a column `share_sign_disagree` on the `relative_installed` rows (NaN elsewhere); `p5_draws.csv` keeps `d_west`
  and `relative_compute_pct`; `p5_bands.csv` has the series automatically. `build_db` reads headline_grid6 with `union_by_name`, so
  the new column is safe.
- For the reports (pipeline/, not mine): print the relative-compute median and band and the disagreement share beside each
  headline month figure, and the limitation text.

*Deviation entry:*
```yaml
- id: D2xx
  type: new
  date: '2026-10-27'
  phase: hill-climb, block MT (fresh-eyes reviews FE4-1, FE3-1; docs/hillclimb/readings/MT.md)
  category: reporting
  change: 'Every headline table (headline_table5.csv, headline_grid6.csv, p5_bands.csv, p5_draws.csv) reports beside the relative
    delay in months the relative change in installed compute, relative_compute_pct = 100 x (1 - (C_Z^S / C_Z^0) / (C_W^S / C_W^0))
    (positive: China loses more relative to the West), from the same draws, and on each relative-delay row on installed compute the
    share of draws whose sign disagrees with it (share_sign_disagree). The months stay the plan''s outcome; the relative change in
    compute is a co-headline printed beside every headline month figure in the brief and the card.'
  reason: 'FE4-1 and FE3-1: months convert each side''s proportional loss at its own baseline growth rate, so placeholder growth rows
    (conv.chip_growth_q, conv.growth_break_yr, conv.growth_late_share, west.perf_growth_q) scale the months without touching the loss
    (months per 1% of China''s loss 0.20-0.53, p05-p95, at 16q; conv.chip_growth_q moves months and relative compute in opposite
    directions), and the two signs can disagree.'
  flag_or_variant: none (outputs only; no model number changes)
  results_seen_first: 'yes: block MT measured the disagreement share (0.7% of draws at 16q for M, TC) and the scale spread on
    1,000 scratch draws before writing this'
  decided_by: lead, on block MT's recommendation
  status_now: default
```

*Model-card text:* "Months of delay convert each side's loss of compute into time at that side's own baseline growth rate, and those
growth rates are wide judgements (`conv.chip_growth_q` 0.01-0.20 a quarter). The same proportional loss is worth about 2.6 times more
months in a slow-growth draw than in a fast one, and a faster-growing China loses more compute but fewer months. The relative change
in compute, which does not depend on the growth rates, is reported beside every month figure; the two disagree in sign in under 1% of
draws at 16 quarters (3.5% at 8 quarters), all of them near zero on both measures."

---

## FE1-1, FE4-2, FE3-3, FE3-M2: the scanner service fade

### What the code does (verified)

- `model/china.py:_groups` (~lines 430-555): under `service_fade: subsystems` each of the 22 Q1 rows (`china.subsystems.scanner_q1`)
  drifts at `drift_rate` x (1 - recal x cover(t)), plus the coupling term U x r x t on five rows, with the set-up rows replaced by
  lambda x v x p (`setup_mode: event`). An unserviced tool keeps exp(-D_uptime) x the product of its yield channels on the segment's
  curve (`kept`, `on_curve`). **Nothing bounds it below: an unserviced tool's output heads to zero.** The batch twin
  `model/bchina.py:~985-1050` is the same.
- `drift_draws: independent`: each `svc.scanner_q1.*.drift_q` drawn triangular on its own, out of every copula group.
- **FE1's "etch got a capped plateau, scanners not" is half right.** `etch.service_loss` 0.05 | 0.3 | 0.6 and its plateau belong to
  the single-multiplier form (`fade_single`), which the default does not read. Under the default the etch, TSV, bonder and other HBM
  tables compound to zero exactly as the scanners do; they drift more slowly and Chinese cover is higher (`service.etch.cover`
  0.5 | 0.8 | 1). (This is also why the single-form service rows are unread: FIX below.)

### FE1's arithmetic (verified at central values, scratchpad `mt/fade_central.py`)

Gross sum of the 22 centrals 0.171 a quarter (FE1: 0.171). With the set-up rows as events at p central (0.016 yield + 0.006 uptime),
coupling, and cover growing from 0.10 by 0.04 a quarter, the net rate is 0.130 / 0.151 / 0.162 at 0 / 4 / 8 quarters: **it rises
with time**, because coupling grows faster than cover. An unserviced tool on the AI logic curve keeps 49% / 26% / 7% / 1% at 4 / 8 /
16 / 28 quarters (FE1: about 55% and 33% at 4 and 8; FE1 understated it). On the AI subfleet with CXMT's share on its own curve:
61% / 43% / 25% / 14%. Q1's own bracket (research/Q1/bracket.md) calls the event row plus coupling "an upper reading, not a central
one", which is what the default runs at central values.

### What the fade carries in the headline (measured)

The fleet-level fade (`fade_loss_ai`) saturates near 0.30 at 28q because only the share of tools that loses ASML service fades (`c`
in the code: cut x reach x scope); the tool-level path to zero sets the timing, not the plateau's height. Switching off the scanner
fade lowers the 16q headline from 10.0 to 7.2 (-2.8); every service fade, to 7.0 (-3.0); at 28q from 28.4 to 21.5 / 21.2. The
registered decomposition agrees in size (`validation/results/sb_decomposition.csv`, run p6-be5ef902dc85, 300 draws: `no_fade`
-2.7 [-3.1, -2.4] at 16q). **The fade carries 28-30% of the 16q headline and a quarter at 28q.** Three reviewers call it the weakest
point; they are right about its evidence and overstate its weight. The brief should say both.

### FE4-2: the 22 drift rows drawn independently

*Verified* (200,000 draws, the sampler's triangular families, set-up rows excluded): sum of Q1 centrals 0.116; independent draws:
mean 0.209, 5-95% [0.165, 0.256], **P(sum <= Q1's central sum) = 0.000**, CV 0.13; comonotone: [0.056, 0.411], P 0.22, CV 0.52. By
channel FE4's table reproduces (uptime P 1.7%, focus 2.3%; overlay 5.7% on my map, which puts the two `split` rows apart).

*History.* Phase 5 (A2, RUNLOG.md:1921) introduced the common severity factor; **phase 6 R2 removed it by Quinn's instruction** ("No
common severity factor ... Draw each subsystem row independently ... Physical coupling enters only through the reference-coupling
term"; docs/history/TOY_MODEL_PHASE6.md; deviation D124, decided_by Quinn). The phase-6 agent also took the rows out of
`china_soften`. The common-factor scheme survives as the variant `drift_common_factor` (robustness set).

*Judgement.* R2's reason is physical (the subsystems drift by separate mechanisms). FE4's objection is epistemic: the rates are 22
grade-D judgements by one team with one method, so their *errors* are correlated even if the physical drifts are not. A physical
independence does not license independent sampling of the uncertainty about the rates. As drawn, the ensemble asserts a summed fade
1.8 times Q1's central in every draw, with a quarter of the honest spread; an expert referee would call that wrong. The phase-5
scheme fixes both: row = table central x dev (Tri 0.5 | 1 | 1.5) x severity (split triangular 0 | 1 | 3.3, median 1), clipped to
the row's range, so the median sum sits at Q1's central and the spread is wide.

*Effect:* 10.0 -> 9.5 [2.6, 17.2] at 16q; 28.4 -> 27.7 at 28q.

*Recommendation: (b), adopt `drift_draws: common`;* old rule as the variant `drift_independent` (added to `variants`; add to the
plan's robustness specs). This reverses a Quinn decision (R2) on a reason R2 did not address; the lead decides whether Quinn is asked
first. Keep the coupling (R2's physical link). Move `svc.severity.*` out of the china_soften copula (see HB below). *Mechanics:* the
`model:` block sets `drift_draws` twice (`common` at ~line 323 with its phase-5 comment, `independent` at ~line 455 with the phase-6
comment; YAML keeps the last); delete the second occurrence and update the first comment.

*Deviation entry:*
```yaml
- id: D2xx
  type: new
  date: '2026-10-27'
  phase: hill-climb, block MT (fresh-eyes reviews FE4-2, FE1-1, FE3-3; docs/hillclimb/readings/MT.md)
  category: sampling
  change: 'The scanner and process-tool drift rows (svc.*.drift_q) are drawn on a common severity factor again (model.drift_draws
    common, phase 5''s scheme: row = table central x its own deviation svc.<table>.<sub>.dev x svc.severity.<mechanism>, kept in
    the row''s range), with the coupling term (R2) unchanged; svc.severity.* leaves the china_soften copula and is drawn on its own
    (split triangular). The rule since phase 6 (each row independent, triangular on Q1''s central) is the variant
    drift_independent, in the robustness set; drift_common_factor is retired as a name.'
  reason: 'Q1''s 22 rows are grade-D judgements from one team and one method (research/Q1/bracket.md: "no measured drift rate exists
    for any unserviced scanner"), so their errors are correlated whatever the physics. Drawn independently and right-skewed, they put
    the summed fade above Q1''s central sum in every one of 200,000 draws (mean 1.8 times it, CV 0.13 against 0.52 comonotone). R2
    (D124) removed the common factor on a physical argument, kept here through the coupling term; it did not address the correlation
    of the estimation errors. No source ties the fade''s severity to the strength of China''s response, so the severity is drawn
    apart from china_soften.'
  flag_or_variant: '`drift_draws: common` (default); variant `drift_independent` (the rule from D124 to here)'
  results_seen_first: 'yes: block MT measured the paired effect (-0.5 months at 16q, 1,000 scratch draws) before writing this'
  decided_by: lead, on block MT's recommendation (reverses Quinn's phase-6 R2; Quinn told)
  status_now: default
```

### FE1-1: no floor on an unserviced scanner's output

*Judgement.* The subsystem form compounds every drift to zero output. Q1's rows are rates near the cut; nothing in Q1 or B13b says
they hold for seven years, and fab practice when a scanner drifts out of spec on critical layers is to move it to looser layers or
products (FE1-M1). An expert would call "output heads to zero" wrong; no source gives the floor's level.

*Implemented: flag `model.fade_floor`* (`model/china.py:fade_floor`; the share lost becomes (1 - floor) x (1 - kept); the batch twin
in `model/bchina.py`). `none` (default): no floor, the rule since phase 4. `row`: each subsystem table's row `svc.<table>.floor` (0
where a table has none). With the flag off, or the floor 0, the result equals the old rule bit for bit (tested).

*Effect:* floor 0.3: 9.0 [2.5, 16.6] at 16q, 26.0 at 28q; 0.6: 8.2, 24.0; with the common factor and floor 0.3 together: 8.7, 25.7.

*Recommendation: (b) for the mechanism, its level as slices.* Add `svc.scanner_q1.floor` through the derivations (judgement, grade
none: "the share of a serviced scanner's output an unserviced one keeps in the long run, by moving to non-critical layers; FE1-M1;
no source gives a value") and report 0 / 0.3 / 0.6 side by side, never averaged (like `setup_p`); lead slice 0 until a source exists.
The slice picker is not built (it needs the rows); with the row added, `--set model.fade_floor=row` per slice works today. Etch and
HBM tables can take the same rows later (FE1-F7).

*Deviation entry (when the row exists and the slices are reported):*
```yaml
- id: D2xx
  type: new
  date: '2026-10-27'
  phase: hill-climb, block MT (FE1-1, FE1-M1)
  category: structure
  change: 'Flag model.fade_floor: under row, an unserviced tool keeps svc.<table>.floor of its output for good (the share lost is
    (1 - floor) x (1 - the subsystem product)); the scanner table''s floor is reported at 0 / 0.3 / 0.6 side by side, never
    averaged, lead slice 0. none (the rule since phase 4, every slice''s 0) keeps the old behaviour exactly.'
  reason: 'The subsystem fade compounds every drift to zero output, which no source supports beyond the first quarters; a drifted
    scanner is moved to looser layers, not idled. No source gives the level, hence slices.'
  flag_or_variant: '`fade_floor: row` with slice rows; `none` is the lead slice and the old rule'
  results_seen_first: 'yes: -1.0 / -1.8 months at 16q for floors 0.3 / 0.6 (block MT, 1,000 scratch draws)'
  decided_by: lead, on block MT's recommendation
  status_now: reported slice
```

*Model-card text:* "The scanner service fade rests on 22 drift rates that no measurement supports (every row grade D: no unserviced
scanner's drift has been measured) and that no backtest tests: ASML serviced every scanner in China through the 2022-2026 record the
model is checked against. At central values an unserviced scanner on the AI logic lines keeps about half its output after one year
and a quarter after two, with no floor. The fade carries 28-30% of the 16-quarter headline (switching off every service fade lowers
it from 10.0 to 7.0 months). A long-run floor of 30% or 60% of output on unserviced scanners would lower it by about 1.0 or 1.8
months."

*Also for the brief (FE1's request):* the central-draw path of an unserviced AI-logic scanner (49% / 26% / 7% at 4 / 8 / 16 quarters)
as a named figure; `fade_loss6.csv` gives only the fleet-level loss.

---

## FE4-3, FE3-2: Beta-PERT against uniform, the midpoint switch, and PERT on widened unions

*Verified.* `model/core.py:64-68, 113-147`: under `stochastic.distribution: pert` a ranged row whose central is more than 1e-6 of its
width from the midpoint is drawn Beta-PERT (lambda 4) with its mode at the central; a row at the midpoint, and every event draw, stays
uniform. Families today: 759 PERT, 137 uniform, 125 triangular, 2 split triangular (FE4's count). 135 PERT rows have their central
within 10% of the width of the midpoint, so they are drawn near Beta(3, 3), with an SD 0.65 of the uniform they would get if the
central moved onto the midpoint: the switch is discontinuous, as FE4 says.

*History.* Quinn's decision 6 (phase 7; docs/history/TOY_MODEL_PHASE7.md item 6; deviation D136, results seen: no): "Where a range's
central value is not its midpoint, switch from uniform to PERT, with the mode at the stated central" (uniform put the AI share of
advanced-fab litho at a median of 0.19 against CTS's 0.10). `draws_uniform` is in the robustness set (D138). The stance was chosen:
ranges are subjective distributions with their mode at the stated central. FE4's "disowned where it does not suit" is about wording
(ODD section 1, "shares of draws ... not probabilities"), not the sampler.

*Measured (`draws_uniform`):* 16q 10.5 [1.8, 19.3] against 10.0 [3.0, 17.5]; 28q 25.2 [7.1, 45.1] against 28.4 [14.3, 41.9]; 8q 2.1
against 1.6. Full priority moves most: 16q 0.1 [-4.9, 7.7] against 0.0 [-4.2, 4.5]; 28q 4.1 [-3.3, 25.0] against 0.0. The West's
delay falls from 0.6 to 0.1. PERT narrows the band by about a fifth and decides the full-priority claims late in the horizon.

*FE3-2 checked.* PERT on a widened union puts *more* mass near the stated central than uniform does: `nonfab.licensed.share`
0.005 | 0.03 | 0.75 has PERT mean 0.146, uniform mean 0.378. The problem FE3 points at is the central itself (`etch.sic_ring.jp_share`
mode 1 against evidence 0.3; ET has since moved it to 0.35 on grade-A customs data), a parameter question for the blocks and the
range rule. FE3's "draw the union uniform" would move most of its examples further from the evidence: **(e) reject** that part.
FE3's other fix (let a handoff's central replace an older central of no better grade) changes CONVENTIONS section 2: the lead's and
Quinn's call; it is consistent with the census rule's logic (an unsupported central moves).

*Recommendation.*
- (c): print the `draws_uniform` headline (8 / 16 / 28q, hold and full) beside the PERT headline in the brief and the card (it is
  computed in the robustness step; a report change).
- (d), the stale texts: ODD section 4 and docs/ASSUMPTIONS.md lines 135-136 still say "uniform ... independently, no correlations".
  Replace with: "Each ranged parameter is drawn Beta-PERT with its mode at the stated central when the central is off the range's
  midpoint, uniform when it is at the midpoint, and triangular for the drift, set-up and yield-curve rows (Quinn's decision 6, D136;
  variant draws_uniform). Four groups of parameters move together through one-factor Gaussian copulas (west_adjust, china_soften,
  ally, fold) and the TC depth rows are tied; everything else is drawn independently. The ranges are read as subjective
  distributions: shares of draws are probabilities under those distributions and no more."
- (d), the 1e-6 switch, model-card text: "A range whose central sits exactly at its midpoint is drawn uniform; any other range is
  drawn PERT. The switch is discontinuous (a central moved by a hair from the midpoint narrows the draw's spread by a third); 135
  ranges have their central within a tenth of their width of the midpoint. Drawing every range uniform raises the 16-quarter median
  by 0.5 months and widens its band by a fifth." No new rule tonight: FE4's "PERT only for grade C or better" would turn 301
  ungraded rows uniform, a sampling deviation with no decision behind it, and `draws_uniform` already brackets it.

---

## Unread rows in the value of information (blocks ET, HB, LI, WM)

**FIX entry (written before any effect was looked at; the lead files it as the next number, FIX-076 if none intervenes):**

## FIX-0xx: the unread-row rules miss the single-multiplier service rows under the subsystem fade (and other rows no setting reads), and the conditional value-of-information file does not mark unread rows (hill-climb block MT, from blocks ET, HB, LI, WM)

- **Found:** 2026-10-27 by blocks ET, HB and LI independently, checked by block MT. Under the default `model.service_fade:
  subsystems` every China group has a subsystem table (`china.groups.<g>.subsystems`), so `china._groups` and `bchina._groups` never
  read `<g>.service_loss`, `<g>.service_tau_q`, `<g>.service_recover`, `<g>.service_learn_q` or `default.group.service_*` (read only
  on the single-multiplier branch). Under `fade_single` the reverse holds for the `svc.*` rows. Under `drift_draws: independent`
  the rows `svc.severity.*` and `svc.*.dev` are drawn and not read; under `common` the drift rows' own draws are not read (their
  table values are). Under `scanner_table: q1` the B13b scanner table's drift rows are not read; under `setup_mode: event` the two
  set-up drift rows are not read. `west.*.japan_share` (6 rows) is read by no model code since phase 3 (block WM). `model.core.
  unread_rows` had no rule for any of these, so (i) the Morris and Sobol screens (D229) keep them as factors, (ii)
  `voi_decisions.csv` and `worth_learning.csv` carry no `unread` reason for them (they score zero there only through FIX-047's
  no-effect test), and (iii) `voi_conditional.csv` (the china_soften members' conditional EVPPI, `pipeline.validation.voi.conditional`)
  has no `moves_decisions` or `unread` column, so a reader of that file (block ET) ranks `etch.service_tau_q` first on an estimate
  that is the copula factor's signal or noise (the row is a china_soften member), and the questionnaire selected such rows.
- **Fix:** `model.core.unread_rows` gains the rules above (service_fade subsystems: the single-multiplier rows of every group with a
  table, and `default.group.` when every group has one; single: every `svc.*` row; drift_draws independent: `svc.severity.*`,
  `svc.*.dev`; common: the `svc.*.drift_q` draws; fade_floor none: `svc.*.floor`; scanner_table: the other table's drift and dev rows;
  setup_mode event: the set-up drift rows; always: `west.*.japan_share`). Under the canonical config the unread set goes from 7 to
  83 rows. `pipeline.validation.voi` (the pipeline's owner): `voi_conditional.csv` gains `moves_decisions` and `unread` columns, its
  unread or no-effect members' `counted` set to 0, as voi_decisions.csv does.
- **Expected change:** worth_learning's ranking does not change (FIX-047 already scores these rows zero); the `unread` column names
  the setting; the Morris and Sobol screens drop them as factors (their other numbers move by trajectory noise only); the variance
  shares of unread rows (0.04-0.08 for the service rows in worth_learning.csv, the china_soften factor's signal) should be zeroed the
  same way; ET's #1 and #10 ranks disappear from any list read from voi_conditional.csv.

**How voi_conditional.csv is made.** `python -m pipeline.validation.voi`, on the canonical run's per-draw outputs, lead slice,
`relative_installed`, the plan's decision list, default spec only (no pooling of variants). The ranks ET read are estimates on rows
the default does not read, carrying the china_soften factor's signal through the copula. The authoritative ranking (worth_learning.csv,
voi_score) already gives them 0.

**WM's noise point.** The VOI already computes a 95% permutation noise floor per decision (`noise_floor_95`, `above_noise`) and
counts a row only above it (`counted`, `share_ranked`); FIX-047 zeroes rows that move no decision (e.g. `west.hf.design_lag_q`, with
`west.hf.design_out` fixed at 0, which `unread_rows` cannot see because a fixed row is not in the draw table). *Recommendation:* every
ranked list and every reading should use `voi_score` / `share_ranked`, never raw `evppi` or `claims_share`; the raw EVPPIs quoted by
ET (0.049) and WM (0.021) are the unfloored column. Card text: "A row's value of information is counted only above the 95th
percentile of its decision's permutation noise floor; rows the model does not read score zero."

**Recommendation: (a), fixed in `model.core.unread_rows`; the voi.py columns are a small change for the pipeline's owner.**

---

## FIX (verifier GA): retaliation depths applied on top of the pre-control cut in the West block

**FIX entry (written 2026-10-27 before any effect was measured; the lead files it as the next number after the unread-rows FIX):**

## FIX-0yy: a retaliation depth is applied to the Chinese supply left after the live control, while every depth row is a total share of the pre-control flow (hill-climb block MT, from the GA verifier)

- **Found:** 2026-10-27 by the GA verifier (docs/hillclimb/rederive/GA/), checked by block MT in `model/west.py:_sites` (~lines 505-512)
  and `model/bwest.py:_sites` (~lines 548-551, 679-681). The direct Chinese share is first reduced by the live control
  (`china *= 1 - pre_cut`), then the cut withholds `c x china` with c = the retaliation's depth x its time shape. The total withheld
  is therefore pre_cut + (1 - pre_cut) x depth, while the depth rows (retal.R1-R4.depth, retal.TC.depth and its group rows
  .metals, .ree, .cells) are written and measured as the total share of the pre-control flow that is withheld (the episodes' export
  falls from before any control). The pre-control cut is counted twice wherever pre_cut > 0 and depth < 1: gallium and germanium
  most (gallium at the new centrals: 0.2625 of the West's supply coded against 0.175 intended; germanium about 1.8 times). The spare
  capacity terms (`c x live x spare_china`, `depth = c x live`) inherit the same base. The allied-node cascade (`max(node_cut,
  cascade x direct)`) applies depths to the nodes' own Chinese upstream, where no pre_cut is taken first, so it is not affected.
- **Fix:** before the time shape, each input's depth becomes its increment over the live control on the supply that control
  leaves: depth_eff = max(0, depth - pre_cut) / (1 - pre_cut) (0 where pre_cut >= 1), in both twins, so the total withheld is
  max(depth, pre_cut). `live` and the spare-capacity terms keep their form and so carry the same total. Flag
  `model.retal_depth: total` (default, the fix) | `increment` (variant `retal_depth_increment`, the rule before). The node cascade
  keeps the stated depth (`direct` is unchanged).
- **Expected change:** the West's losses under every retaliation text fall where pre_cut > 0 (gallium, germanium, any input with a
  pre-control row); none at depth 1 or pre_cut 0. The West's delay under TC falls; China's delay does not move; the relative delay
  rises slightly.

---

## HB and FE4-6: the copulas. The fold group is immaterial; the china_soften factor decides

**FE4-6, fold copula.** *Verified* (`stochastic.common.fold`: up = retal.TC.depth*, fold.prob*, fold.relief_*, fold.cert_extra_q*;
down = fold.q*; `model/core.py:couple`; `sample.fold.corr` 0 | 0.5 | 0.9, derivation: "the record supports a positive link ... but
it is confounded"). The signs match the stated intent. *History:* phase 4 (A0b.5), kept by the Q5 handoff (Quinn's decision 10).
*Measured:* corr held at 0: 9.9 [2.8, 17.4] against 10.0 at 16q, 28.3 against 28.4, M-full P(rel > 0) 0.47 against 0.48; by third
of the drawn correlation 9.7 / 9.8 / 10.2. The lower tail does not fatten because the West's delay is small whatever the depth.
**(c)** print the corr = 0 row once in the card's robustness table; **(e)** no default change. Card text: "The retaliation and fold
rows move together through a one-factor copula whose correlation (0-0.9) rests on a confounded record; holding it at zero changes
the headline by 0.1 months."

**HB, the china_soften group.** *Verified:* `stochastic.common.china_soften` couples the Chinese response rows (`*.alpha`,
`*.alpha_tool`, `*.r_keep`, `svc.*.recal`, `service.*.cover*`, `service.local_cover` up; `*.delta_q`, `*.delta_tool_q`,
`*.service_learn_q`, `svc.severity.*`, `service.local_lag_q` down; and `*.service_loss`, `*.service_tau_q`, unread under the default).
`sample.china_soften.corr` 0 | 0.5 | 1, derivation "Explicit judgement ... No evidence row supports the values". HB's finding (the
factor scores 0.236 on M-full / TC while members sit below that decision's noise floor) is what one expects: with a common factor the
decision-relevant uncertainty is the factor, not any member.

*Measured:* by third of the factor, M, TC 11.5 / 10.0 / 8.4 months at 16q, 31.2 / 28.6 / 24.7 at 28q; under full priority P(> 3
months) 0.22 / 0.08 / 0.03. The correlation's level matters little (held at 0: 10.2; at 1: 9.7). So the defensibility problem is not
the correlation's value but that the headline averages over a latent ("how well China's domestic response works") the reader cannot
see.

*Recommendation: (c), implemented:* `response_strength5.csv` (each slice folder) gives the headline by third of
`sample.china_soften.factor`, labelled weak / middle / strong, every regime and policy, with P(> 3); the brief should print it beside
the reallocation slices of D-HC-21, with no probability on the thirds. In the VOI, present the shared component (voi_structural.csv)
as the quantity worth learning and say that no single response row is. Keep the copula and its range: **(e)** no change (neither end
moves the headline by more than 0.3 months). FE3-M8's sign question: under the default `svc.severity.*` is unread, so no
fade-response coupling exists today; with drift_draws common it would enter `down` (harsher fade with weaker response), which no
source argues: move it out (in the drift_draws deviation above).

*Card text:* "China's ability to substitute and repair is about a hundred judgement rows moving together through one common factor.
The headline is reported for the weakest, middle and strongest third of that factor (11.5, 10.0 and 8.4 months at 16 quarters); it
is the largest single source of spread among China's response assumptions."

---

## FE4-5 (and block LI): yield curves with P10/P90 as end-points, D50 and beta independent

*Verified:* `curve.*` triangular on Q2's P10 | P50 | P90 (`stochastic.triangular`; RUNLOG phase 6 R1: "Quinn specified P10-P90;
this is narrower than the grade-C width rule"); D50 and beta drawn independently. *What the reviews miss:* on the AI logic lines the
segment curve is the reference curve (`china.on_curve`, seg = ref = SMIC N+2 defect-limited), so Y = exp(-D) exactly and **the curve
rows cancel** there. They act only on CXMT's share of the AI subfleet (G4), the rest of the fleet and the variants.

*Measured:* widened to P10 - 0.4w, P90 + 0.4w: 10.0 / 28.4 (no change); D50 and beta comonotone (the bound of Q2's rank correlation
0.59-0.96): 9.9 / 28.4; both: 10.0 / 28.5. Each step separately and together: within MC noise.

*Recommendation:* LI's widening is right on the arithmetic (a triangular on [P10, P90] has an SD of 0.20 w against a normal's
0.39 w) and is a value change for the derivations; joint draws, **(e) for now**: an effect under MC noise does not justify a new
pairwise copula mechanism in `core.sample` tonight. If it is built later, it sits on LI's marginals (marginals from the
quantile-matched triangles, rank dependence from Q2's draws), as the lead expects. Card text: "The yield-curve parameters cancel on
the AI logic lines, where Q1's drift units are defined; they shape only CXMT's share of the AI subfleet and the rest of the fleet.
Widening them to Q2's full spread, or drawing each curve's midpoint and steepness together, changes the headline by under 0.1
months."

---

## FE4-8 (and WP): compute per chip and compute per watt

**FE4-8, China.** *Verified:* `model/china.py` (made = chip_rate x chip_gain[t], ~line 1446; chip_gain from `conv.chip_growth_q`
whatever binds); `_chain_output` sizes chips with `conv.h` = 1 HBM unit per chip; the HBM chain grows on its own at `hbm.growth_q`
(FIX-050). The batch twin and compiled loop match (`bchina.py:2107`, `bchina_jit.py:989`). **The HBM chain binds China's baseline at
the cut in 63% of draws**, so baseline compute there grows at about (1 + hbm.growth_q)(1 + chip_growth_q). The row bundles yield,
node, design and the AI share of the fleet; yield gains add logic dies that need an HBM stack each, so when HBM binds they add no
chips while design gains still count. The yield part is double counted in HBM-bound draws, as FE4 says. Not a coding error: the row is
defined as applying "to the baseline and every scenario alike"; it is a units simplification.

*Measured bound* (no fix: the binding is decided inside the compiled step loop, and the split needs a new row): held at 0.05 / 0.10 /
0.15, 10.1 / 10.0 / 9.7 months at 16q, 31.0 / 28.2 / 25.8 at 28q; relative compute loss 19.7 / 27.5 / 34.9% at 16q. Removing the yield
half in HBM-bound draws is roughly the 0.10 -> 0.05 step in 63% of draws: about +0.1 months at 16q and +2 at 28q, and about 5 points
less relative compute loss.

*Recommendation: (d) now; (c) later* (split the row into a yield part applied to the logic chain's chips and a per-die design part,
in `_chain_output`, both twins and the compiled loop; old rule as variant `chip_growth_all`). Card text: "Compute per chip grows at
one rate (`conv.chip_growth_q`, 1-20% a quarter) whichever chain binds. When the domestic HBM chain is the bottleneck (63% of draws
at the cut) the yield part of that growth adds logic dies without memory to pair them with, so China's baseline growth is overstated
there; halving the rate in those draws would raise the 28-quarter delay by about 2 months."

**WP, West compute per watt.** *Verified:* `phase2.series` multiplies the West's baseline and scenario by the same
(1 + west.perf_growth_q)^t (`perf`; `bseries.py:308`): the ratio is unchanged and only the months shrink. The gain is physically
embodied in new hardware, so a building delay removes the newest, most efficient watts; the West's compute loss is then larger than
its power loss by roughly perf(new)/perf(fleet average), about 1.2-1.3 at 5% a quarter and an 8-12 quarter fleet age. China's side
is embodied (each quarter's chips enter the stock at that quarter's gain), so the sides are treated asymmetrically, the parallel the
lead drew. *Measured bound:* with no perf growth (`west_no_perf_growth`) the West's delay at 16q is 1.4 against 0.6 and the
relative delay 9.0 against 10.0; the embodied form sits between (a larger compute loss, the same faster baseline), about 0.1-0.2
months of relative delay. *Recommendation: (d)*, card text: "Western compute per watt grows on the whole fleet at once, so a
building delay costs the West only its missing watts, not the efficiency of the newest hardware they would have carried; the West's
delay is understated by roughly a quarter (about 0.15 months at 16 quarters)." The embodied form (perf on each quarter's additions in
`west._sites`' hardware vintages, old rule as variant `west_perf_fleet`) is a later structural addition.

---

## WP part 3: the West's supply_growth placeholder

*Verified:* `west.py:~491`: capacity = supply_ratio0 x demand0 x (1 + supply_growth)^t, floored at the baseline's own order for
tracked inputs (`west_floor: unsourced`); demand grows with the gate path (0.105-0.13 a quarter, RWP-025). With capacity at 0.03 a
quarter and demand at 0.11, spare capacity above the baseline's order is gone within about four quarters for every input on the
placeholder (battery, GOES, dy_magnet, electronics, PV, germanium, faraday, tungsten, yttrium, HF, nd_magnet, gallium, and
optics_module until tonight), after which any cut is uncovered. *Measured:* those 13 rows at 0.11 remove the West's delay at 16q
(0.6 -> 0.0) and move the full-priority sign (P(rel > 0) 0.48 -> 0.66); the relative delay rises to 10.7. So the West's delay comes
from two places: the finished-cell cut (SC: 0.6 -> 0.1) and this tightening. *Judgement:* not intended: the placeholder's note says
nothing about demand, and no evidence row says non-Chinese capacity grows at a quarter of AI demand's pace.

*Recommendation: (b), structural default, not implemented tonight* (west.py and bwest.py, and the West block should set any
input-specific offsets): capacity grows with the West's demand path (spare capacity a constant share of demand unless a row says
otherwise); inputs with their own evidenced growth (transformer, InP) keep it as an offset; old rule `west_supply_absolute`. At
minimum the card says: "For thirteen Western inputs the non-Chinese supply capacity grows at a placeholder 2-6% a quarter while
the West's demand grows at 10-13%, so spare capacity outside China disappears within about a year and any later cut is uncovered.
With capacity growing with demand the West's delay at 16 quarters falls from 0.6 to 0.0 months: read the West's delay as an upper
bound."

*Deviation entry (when implemented):*
```yaml
- id: D2xx
  type: new
  date: '2026-10-27'
  phase: hill-climb, blocks WP and MT
  category: structure
  change: 'Non-Chinese supply capacity of each West input grows with the West''s demand path (capacity = supply_ratio0 x demand(t),
    times (1 + the input''s own offset)^t where a row gives one); the rule before (growth at supply_growth from t=0 demand) is the
    variant west_supply_absolute.'
  reason: 'The shared placeholder 0.02-0.06 a quarter sits far below the West''s demand growth (0.105-0.13 a quarter, RWP-025), so
    spare capacity above the baseline''s order vanishes within about four quarters for 13 inputs and every later cut is uncovered by
    construction; no evidence row supports that.'
  flag_or_variant: '`west_supply_growth: relative`; variant `west_supply_absolute`'
  results_seen_first: 'yes: block MT measured the bound (West delay at 16q 0.6 -> 0.0 months with the 13 rows at 0.11)'
  decided_by: lead, on blocks WP and MT
  status_now: default
```

---

## FE2-1: no demand-side response in China's non-fab compute

*Verified:* `model/china.py` non-fab streams (~lines 1185-1200 and the step loop): each stream is `nonfab.<k>.share` x the baseline's
t=0 chip output x its own growth path, the same in the baseline and every scenario (`start = base["chip_rate"][0]`); the licensed
state is drawn once per draw and shared by baseline and scenarios. No stream responds to the domestic shortfall.

*History:* phase 3 (nonfab components), phase 7 Q6 (growth rows), D-HC-21 / D-HC-36 (China's *supply-side* responses reported as
unranked slices). Demand-side substitution was never modelled or decided.

*Size (default draws):* the non-fab streams are 43% of what China adds in 2027 (rented 26%, smuggled 15%, licensed 2%) and 12% in
2030, because domestic output grows with `conv.chip_growth_q` and the streams do not. A response of elasticity e offsets about e x
that share of the loss in additions: e = 0.5 gives about 20% of the 2027 loss and 6% of the 2030 loss, roughly 0.5-1 month of the 16q
headline. A cut-induced switch of the licensed state from ration to fill (0.03 -> 0.4 of t=0 output a quarter) is the most
plausible response (Beijing's rationing is premised on domestic sufficiency) and is larger early; its probability is unevidenced.

*Recommendation: (d) now; (c) when rows exist* (flag `nonfab_response: none | shortfall`, rows `nonfab.<k>.elasticity`,
`nonfab.licensed.fill_kappa`, owned by the non-fab block). Card text: "China's compute rented abroad, smuggled chips and licensed
imports follow the same paths with and without the bill: the model gives China no demand-side substitution when domestic supply falls
short, which overstates China's delay. These streams are about 40% of China's additions in 2027 and 12% in 2030; a response that made
up half the shortfall through them would lower the 16-quarter delay by roughly 0.5-1 month. Beijing lifting its own rationing of
licensed Nvidia purchases is the likeliest such response and is not modelled."

---

## SC (1) and FE2-6: the truce collapse cuts finished LFP cells

*Verified:* TC sets `battery: retal.TC.depth` (0.5 | 0.9 | 1) beside the minerals; `tc_depth: split` gives the minerals their own
rows and leaves `battery` on the shared row. TC6 (`battery: 0`) is reported only in `west_delay5.csv`. SC checked against MOFCOM
Ann. 58 and 70 that the only finished-cell item was cells >= 300 Wh/kg, suspended before it took effect.

*Measured:* **the cells carry almost all of the West's delay**: 0.6 months at 16q under TC, 0.1 with a cells row 0 | 0.1 | 0.5 tied
to the depth quantile, identical to TC6. The relative delay barely moves (10.0 -> 10.1) because the West term is small, but every
West-delay claim and the full-priority sign (P(rel > 0) 0.48 -> 0.57) change.

*Recommendation: (b), adopt.* *Implemented:* flag `model.tc_cells` (`shared` default, the rule before; `own` gives `battery` the
group row `retal.TC.depth.cells` in `core.depth_rows` and ties it to retal.TC.depth's quantile in `core.tied_rows`, through
`core._tc_groups`); variants `tc_cells_own`, `tc_cells_shared`; tested. *To adopt:* add the row (0 | 0.1 | 0.5; reason as below)
through the derivations, then `tc_cells: own`. Under the depth slices (D-HC-12) the cells row keeps its own quantile mapping when
the shared row is held, as the metals row does. `pipeline/reports/decision_brief.py:1100` reads `tc_depth_groups.groups` directly and
should call `model.core._tc_groups(cfg)` to list the cells row.

*Deviation entry:*
```yaml
- id: D2xx
  type: new
  date: '2026-10-27'
  phase: hill-climb, blocks SC and MT (FE2-F6; docs/hillclimb/readings/SC.md, MT.md)
  category: structure
  change: 'Under the truce collapse the finished-cell input (battery) reads its own depth row retal.TC.depth.cells (0 | 0.1 | 0.5),
    drawn at retal.TC.depth''s quantile (FIX-051''s tie), in place of the shared depth (0.5 | 0.9 | 1). The rule before is the
    variant tc_cells_shared.'
  reason: 'China''s only control on finished lithium cells (MOFCOM Ann. 58) covered cells at or above 300 Wh/kg and was suspended by
    Ann. 70 before it took effect; data-centre UPS and storage cells are LFP far below the threshold. A 0.9-depth cut on them has no
    precedent; the precedented channel is upstream materials (node.KR.battery, cascade).'
  flag_or_variant: '`tc_cells: own` (model.core._tc_groups adds retal.TC.depth.cells: [battery]); variant `tc_cells_shared`'
  results_seen_first: 'yes: West delay at 16q 0.6 -> 0.1 months; relative delay 10.0 -> 10.1 (block MT, 1,000 scratch draws)'
  decided_by: lead, on blocks SC and MT
  status_now: default
```

## SC (2), FE3-4, FE2-2: leakage by class

*Verified:* `leak_scope: goods` (default) applies `scenario.cut_effectiveness` (0.2 | 0.7 | 1) to US tool and part imports alike
(`china.py` bite0); `leak_scope: class` (variant `leak_by_class`) reads `.tool` (0.2 | 0.85 | 1) and `.part` (0.1 | 0.5 | 1).
*Measured:* 9.8 [3.0, 17.0] against 10.0; 28q 28.1 against 28.4. *Recommendation: (b), adopt `leak_scope: class`* (whole tools under
denial leak almost nothing; parts are the documented channel; SC, FE3 and FE2 agree), the class rows' values to the re-derivation
(the tool row's low end 0.2 has no analogue). Old rule: variant `leak_goods` (`{leak_scope: goods}`; to add). FE2's allied-window
point (allied parts stop leaking after the window) needs a parts-floor row: (c) later.

*Deviation entry:*
```yaml
- id: D2xx
  type: new
  date: '2026-10-27'
  phase: hill-climb, block MT (FE3-4, FE2-2, block SC)
  category: structure
  change: 'US-lever leakage is read by class (model.leak_scope class): whole tools at scenario.cut_effectiveness.tool, parts at
    scenario.cut_effectiveness.part, in place of one row for both. The rule before is the variant leak_goods.'
  reason: 'The record separates them: serial-numbered, vendor-installed tools under a denial leak almost nothing (the adjudicated
    diversion under 1% of the flow; the NXT:2000i episode), while parts and subassemblies move through brokers (B15-022, KSE). One
    row for both is wrong in both directions.'
  flag_or_variant: '`leak_scope: class`; variant `leak_goods`'
  results_seen_first: 'yes: -0.2 months at 16q with the current class rows (block MT, 1,000 scratch draws)'
  decided_by: lead, on FE3, FE2, SC and MT
  status_now: default
```

## SC (3), FE2-3: buying ahead between enactment and the cut (surge)

*Verified:* `surge: false`, `pullforward: false`; variants `surge`, `pullforward`, `mechanisms_all`; the surge multiplies tool and
part orders between passage and the cut. *Measured:* 9.0 [2.0, 16.7] against 10.0 at 16q (-1.0), 27.2 against 28.4; full priority
P(rel > 0) 0.32 against 0.48. *Record (SC):* one pre-control surge (the 2023 Dutch window, tools 1.7-2.0x units); none before US rules
(+3% before Oct 2022, -14% before Dec 2024); parts never surged. *Recommendation: (c), not a default:* a parts surge has no record and
a tools surge only where a known window lets licensed tools ship. Report `surge` beside the headline (the largest China-favourable
mechanism left out). A tools-only, allied-lever surge (`surge_scope: tools_allied`) would be the defensible default form; not
implemented tonight. Card text: "Buying ahead between enactment and the cut is not in the headline. The record shows one such surge
(Dutch scanners, 2023, under a known licensing window) and none for US rules or for parts; switched on for tools and parts it lowers
the 16-quarter delay by 1.0 month."

## FE3-9: etch.headroom decides whether the scanner lever bites at once

*Verified:* `china._groups` (headroom x cap0), `_bottleneck` (min). *Measured:* held at 0.75 / 1.0 / 1.3: 9.3 / 11.9 / 12.3 at 16q,
27.2 / 31.1 / 32.0 at 28q (drawn 0.45 | 0.75 | 1.6: 10.0 / 28.4). The step sits between 0.75 (etch binds, so the first ~25% of
scanner loss is free) and 1.0. *Recommendation: (c)*, report the three slices, never averaged (FE3, ET); no default change. Card
text: "Whether China's advanced lines are short of etch or of lithography at the start decides whether the first quarter of the
scanner fade costs any chips: with etch binding (headroom 0.75) the 16-quarter delay is 9.3 months, balanced (1.0) 11.9, lithography
binding (1.3) 12.3. No line-level equipment list settles it."

## FE3-10: the frontier-usable stock as the headline

*Measured:* `stock_all` 10.7 [3.2, 18.4] against 10.0; 28.7 against 28.4. The all-chips series is computed beside the headline
(`relative_installed_all`, Quinn's answer Q13). *Recommendation: (c), in place:* print it beside the headline (it is 0.7 months
higher, so the grade-D FU rows do not inflate the headline) and grade the FU rows D in the card.

## FE2-5, FE3-1, FE3-M5: the roadmap does not slip under the cut

*Verified:* `chip_growth_cut: none`; variant `growth_slip` (shortfall) with `conv.chip_growth_tool_share` 0 | 0.5 | 1 (grade none).
*Measured:* 10.5 [3.1, 18.2] at 16q, 30.7 at 28q (+0.5, +2.3). *Recommendation: (c)*, report beside the headline (it runs against
China, the opposite of the demand-side omission, and both should be stated); no default while its share row is a full-range
placeholder. Card text: "The model does not slow China's node and yield roadmap when Western tools and service are cut; letting it
slip with the lithography shortfall raises the delay by 0.5 months at 16 quarters and 2.3 at 28."

## ET (2): the etch chucks' lever (esc follow_vendors)

*Verified.* `esc` sits on `etch.esc.lever` = JP ("Japan 84.7% of ESC production", P1A-007) for the whole etch fleet, while the etch
group is split by vendor under `tool_vendors: share` and `china.part_specs` already splits a `follow_vendors` part per vendor lever
(as the HBM kits do). FE1-F8/M4 and ET (RET-001: Lam's CFO, "we can no longer provide service and spares"; P1S-008): the chuck follows
the chamber's vendor, not the ceramic's origin.

*Implemented: flag `model.esc_follow_vendors`* (two `esc` entries, `unless:` and `flag:`; variants `esc_follow_vendors`,
`esc_origin_lever`); default false; batch = per-draw (tested). *Measured:* 9.9 [2.9, 17.5] against 10.0; 28.2 against 28.4. Under M
both levers are cut, so moving chucks between them barely matters; it matters where one lever is cut alone (ally lens, fold, lever
decomposition).

*Recommendation: (b), adopt `esc_follow_vendors: true`* (grade-A record; today's assignment is wrong for 62% of the chucks at the
central `etch.us_vendor_share`); add `etch.esc.lever` to `unread_rows` under it when adopting.

*Deviation entry:*
```yaml
- id: D2xx
  type: new
  date: '2026-10-27'
  phase: hill-climb, block MT (block ET's recommendation 2; FE1-F8 and M4)
  category: structure
  change: 'The etch electrostatic chucks follow their tool vendor''s lever (model.esc_follow_vendors true; china.part_specs
    follow_vendors): US on the US vendors'' share of the etch fleet (etch.us_vendor_share), JP on the rest. The rule before (one
    alternative on etch.esc.lever, JP, the ceramics'' origin) is the variant esc_origin_lever, in the robustness set.'
  reason: 'A chuck in a Lam or AMAT chamber is an OEM-specified part sold through the OEM; Lam-chamber chucks stopped with the US
    lever in 2022-23 (RET-001, grade A; P1S-008), whatever the ceramic''s country. The domestic and refurbish channels stay in
    etch.esc.r_keep and alpha.'
  flag_or_variant: '`esc_follow_vendors: true` (default); variant `esc_origin_lever`'
  results_seen_first: 'yes: -0.1 months at 16q on M, TC (block MT, 1,000 scratch draws)'
  decided_by: lead, on blocks ET and MT
  status_now: default
```

---

## The other method findings, triaged

**FE4-4, min() over independent placeholders.** *Verified* structure (`china._bottleneck` min; `west._sites` worst input). Real in
principle (E[min] falls with the number and width of inputs). The regime-deciding instance is etch headroom (slices above); the HBM
chain already uses one binding headroom. **(c)** the etch slices; **(d)** card text: "Each side's output is limited by its scarcest
input, and the inputs' uncertainties are drawn independently; more and wider placeholder inputs push a side's draws toward binding.
The etch-to-scanner balance, the one such input that decides a regime, is reported in slices." A common factor for the West's stock
months is the West block's question.

**FE4-7, unidentified rows.** `west.gate_growth`: *verified*, the ceiling binds in 79% of draws (reach = 1, 1,000 default draws), so
the drawn growth is discarded in most; **(d)** mark it in the register ("overridden by west.gate_ceiling in about four draws in
five"). `<hbm group>.N_W0` and `etch.N_W0` under fractional tools: normalisations (the count cancels); **(d)** mark them. FIX-047
already scores inert rows zero. `fleet.rest.headroom` proxy width: a parameter question.

**FE4-9, smaller points.** (i) Morris/Sobol on legacy outputs with uniform marginals: *verified*; **(d)** label them legacy and lead
with the EVPPI. (ii) Plain MC, 1,000 draws; the robustness verdict's minimum over specs is biased low by selection: **(d)** state it.
(iii) Event draws in a copula: fine. (iv) Expected-value part failures in small HBM fleets: `part_failures: true` runs only per draw
(the batch twin does not support rng); **(c)** one 200-draw robustness run next phase; **(d)** say part failures are expected values.
(v) Stale ODD/ASSUMPTIONS sampling text: replacement text in the PERT section.

**FE2-4, domestic tools carry no Western parts and no capacity cap.** *Verified* (`docs/ASSUMPTIONS.md`: "This flatters them").
RUNLOG.md:1009-1011 tested a capacity cap and imported subsystems under the phase-3 structure ("the tool response barely matters").
**(d)**: "Chinese-made etch, track and HBM tools carry no Western subsystems in the model and Chinese toolmakers have no capacity
limit; both flatter China's response. An earlier test of both found the effect small because the domestic response arrives late."
Re-test under today's structure next phase.

**FE2-9, moving a scanner is nearly free.** *Verified* (`realloc.tools.derate`; no set-up event on relocation). Affects only the mix
and full slices (D-HC-21). **(c)** a set-up event per moved scanner as a variant of the full slice when the reallocation block next
opens; **(d)**: "Moving a scanner between fabs under a servicing ban costs only a derating; the set-up calibration such a move needs is
not charged, which flatters the full-priority slice."

**FE3-8, method labels overstate provenance.** A derivations labelling question, outside model/: **(d)** add the method "adopted
judgement (sourcing memo)" and count it in the ODD.

**FE1 F3 (no implant, inspection or deposition groups), F4/M2 (tracks as a group, not a per-scanner multiplier), F5/M7 (five
placeholder HBM back-end groups; CXMT's front end fades in litho and its back end again), F6 (scanner parts list), M3.** Structural
additions with no evidence rows yet: **(d)** tonight. Card texts: "The logic chain's process tools are etch and coater/developers
only; ion implant, inspection and metrology and advanced deposition, where China's domestic share is lowest, are not modelled. Because
US OEM service was already withdrawn from the advanced fabs in 2022 (`logic.pre_cut.US`), adding them may change little, but the model
cannot show it." "Coater/developers are a separate capacity group rather than part of each scanner line; at baseline they can bind on
their own in a few draws (track.headroom low end 0.9)." "CXMT's scanners fade with the lithography group and its HBM back-end tools
fade on their own tables; the HBM chain's shortfall is not split into front-end and back-end parts." Cheapest fix: `track.headroom`'s
low end at 1 (a row, the block's call).

**FE1 M1** is the mechanism behind the floor (implemented as a floor; a two-curve layer assignment would need a critical-layer row).
**M4** (part levers by component origin): the esc case is the flag above; the HBM kits already follow vendors. **M5** (HBM capacity
growth while CXMT's DRAM wafers fade): real; **(d)** with M7's text. **M6** (lossless cannibalisation): **(d)** "Idling a tool to strip
its parts is free and complete in the model." **M8** (CMP ceria): the West block's scope.

**FE3-F3 severity slices.** Under the default `svc.severity.scanner` is unread, so FE3's slices 0 / 1 / 3.3 apply only once drift_draws
common is adopted; then they are a cheap (c) (terciles of the severity draw; `fade_conditional5.csv` already bins it).

---

## Ready to paste: every deviation and FIX entry from block MT (final, 2026-10-26 23:50)

Effects are from the second frozen parameter copy (1,000 draws, paired) unless stated. The plan change for the lead: in
`analysis_plan/analysis_plan.yaml` `robustness_rule.specs`, append `drift_independent, leak_goods, esc_origin_lever, tc_cells_shared,
west_supply_absolute, chip_growth_hbm_logic, west_perf_embodied` (configs/toy.yaml `phase6.specs` already lists them; 123 specs).
`chip_growth_hbm_logic` runs per draw (the batch layer falls back), so the robustness step takes longer by about one spec's worth of
per-draw runs per bottleneck rule.

### FIX entries (docs/reorg/FIX_LOG.md; both written before their effect was looked at)

```markdown
## FIX-076: the unread-row rules miss rows no setting reads, and the conditional value-of-information file does not mark them (hill-climb block MT, from blocks ET, HB, LI, WM)

- **Found:** 2026-10-27 by blocks ET, HB and LI independently, checked by block MT. Under the default service_fade subsystems every
  China group has a subsystem table, so <g>.service_loss, <g>.service_tau_q, <g>.service_recover, <g>.service_learn_q and
  default.group.service_* are never read (only the single-multiplier branch reads them); under fade_single the reverse holds for svc.*;
  under drift_draws independent svc.severity.* and svc.*.dev are drawn and not read, under common the drift rows' own draws are not
  read; under scanner_table q1 the B13b scanner table's drift rows are not read; under setup_mode event the two set-up drift rows are
  not read; under leak_scope class scenario.cut_effectiveness is not read (under goods or all, its .tool/.part/.service rows);
  west.*.japan_share is read by no code since phase 3 (block WM). model.core.unread_rows had no rule for any of them, so the Morris and
  Sobol screens kept them as factors, voi_decisions.csv and worth_learning.csv carried no reason for them (FIX-047's no-effect test
  scored them zero), and voi_conditional.csv (china_soften members' conditional EVPPI) has no moves_decisions or unread column, so
  block ET ranked etch.service_tau_q first on the copula factor's signal and the questionnaire selected such rows.
- **Fix:** model.core.unread_rows gains those rules (canonical config: 7 -> 80 unread rows). pipeline.validation.voi:
  voi_conditional.csv gains moves_decisions and unread, with such members' counted set to 0.
- **Expected change:** worth_learning's ranking unchanged (FIX-047 already zeroed them); the unread column names the setting; the
  screens drop them as factors (other numbers move by trajectory noise); their variance shares should be zeroed the same way.

## FIX-077: a retaliation depth is applied to the Chinese supply left after the live control, while every depth row is a total share of the pre-control flow (hill-climb block MT, from the GA verifier)

- **Found:** 2026-10-27 by the GA verifier (docs/hillclimb/rederive/GA/), checked by block MT in model/west.py _sites and
  model/bwest.py _sites: china *= (1 - pre_cut), then the cut withholds depth x shape x china, so the total withheld is
  pre_cut + (1 - pre_cut) x depth, while retal.R1-R4.depth, retal.TC.depth and its group rows are totals of the pre-control flow.
  Double count wherever pre_cut > 0 and depth < 1 (gallium at the new centrals 0.2625 coded against 0.175 intended; germanium about
  1.8 times). The spare-capacity terms inherit the same base. The allied-node cascade applies depths to the nodes' own upstream (no
  pre_cut taken there) and the segments mode has no pre_cut: neither is affected.
- **Fix:** before the time shape, depth_eff = max(0, depth - pre_cut) / (1 - pre_cut) (0 where pre_cut >= 1), so the total withheld is
  max(depth, pre_cut); live and the spare-capacity terms keep their form; the node cascade reads the stated depth. Flag
  model.retal_depth total (default) | increment (variant retal_depth_increment, the rule before).
- **Expected change:** the West's losses under every retaliation text fall where pre_cut > 0; none at depth 1 or pre_cut 0; China's
  delay unchanged.
- **Measured after writing this entry:** relative delay +0.1 months at 16q (9.5 -> 9.6); the West's mean delay under TC 0.96 -> 0.93
  at 16q and 0.73 -> 0.68 at 28q (P(> 1 month) 0.30 -> 0.29).
```

### Deviation entries (analysis_plan/deviations.yaml)

```yaml
- id: D2xx
  type: new
  date: '2026-10-27'
  phase: hill-climb, block MT (fresh-eyes reviews FE4-1, FE3-1; docs/hillclimb/readings/MT.md)
  category: reporting
  change: 'Every headline table (headline_table5.csv, headline_grid6.csv, p5_bands.csv, p5_draws.csv) reports beside the relative
    delay in months the relative change in installed compute, relative_compute_pct = 100 x (1 - (C_Z^S / C_Z^0) / (C_W^S / C_W^0)),
    from the same draws, and on each relative-delay row on installed compute the share of draws whose sign disagrees with it
    (share_sign_disagree); the brief prints both beside the headline, and the headline by third of China''s response factor
    (response_strength5.csv). The months stay the plan''s outcome.'
  reason: 'FE4-1, FE3-1: months convert each side''s proportional loss at its own baseline growth rate, so placeholder growth rows
    scale the months without touching the loss (months per 1% of China''s loss 0.20-0.53, p05-p95, at 16q; conv.chip_growth_q moves
    months and relative compute in opposite directions), and the two signs can disagree. HB: the china_soften factor is the
    decision-relevant response uncertainty (11.5 / 10.0 / 8.4 months at 16q by third).'
  flag_or_variant: none (outputs only; no model number changes)
  results_seen_first: 'yes: block MT measured the disagreement share (0.7% of draws at 16q) and the scale spread on 1,000 scratch draws first'
  decided_by: lead, on block MT's recommendation
  status_now: default
- id: D2xx
  type: new
  date: '2026-10-27'
  phase: hill-climb, block MT (fresh-eyes reviews FE4-2, FE1-1, FE3-3)
  category: sampling
  change: 'The drift rows (svc.*.drift_q) are drawn on a common severity factor again (model.drift_draws common, phase 5''s scheme:
    table central x svc.<table>.<sub>.dev x svc.severity.<mechanism>, kept in the row''s range), with the coupling term (R2) unchanged;
    svc.severity.* leaves the china_soften copula and is drawn on its own (split triangular). The rule since phase 6 is the variant
    drift_independent, in the robustness set. The duplicate drift_draws key in the model block is removed.'
  reason: 'Q1''s 22 rows are grade-D judgements from one team and one method, so their errors are correlated whatever the physics.
    Drawn independently and right-skewed, they put the summed fade above Q1''s central sum in every one of 200,000 draws (mean 1.8
    times it, CV 0.13 against 0.52 comonotone). R2 (D124) removed the common factor on a physical argument, kept through the coupling
    term; it did not address the correlation of the estimation errors. No source ties the fade''s severity to China''s response.'
  flag_or_variant: '`drift_draws: common`; variant `drift_independent`'
  results_seen_first: 'yes: -0.5 months at 16q (1,000 scratch draws, first frozen copy) before the decision'
  decided_by: lead, on block MT's recommendation (reverses Quinn''s phase-6 R2; Quinn told)
  status_now: default
- id: D2xx
  type: new
  date: '2026-10-27'
  phase: hill-climb, block MT (FE3-4, FE2-2, block SC)
  category: structure
  change: 'US-lever leakage is read by class (model.leak_scope class): whole tools at scenario.cut_effectiveness.tool, parts at .part,
    and OEM service at .service for texts without their own service key (M keeps service:US 1.0). The rule before (one row for tool
    and part imports; service does not leak) is the variant leak_goods.'
  reason: 'The record separates them: serial-numbered, vendor-installed tools under a denial leak almost nothing (the adjudicated
    diversion under 1% of the flow; the NXT:2000i episode), while parts and subassemblies move through brokers (B15-022, KSE).'
  flag_or_variant: '`leak_scope: class`; variant `leak_goods`'
  results_seen_first: 'yes: -0.2 months at 16q with the current class rows (1,000 scratch draws)'
  decided_by: lead, on FE3, FE2, SC and MT
  status_now: default
- id: D2xx
  type: new
  date: '2026-10-27'
  phase: hill-climb, block MT (block ET; FE1-F8, M4)
  category: structure
  change: 'The etch electrostatic chucks follow their tool vendor''s lever (model.esc_follow_vendors true; china.part_specs
    follow_vendors): US on etch.us_vendor_share of the etch fleet, JP on the rest. The rule before (one alternative on etch.esc.lever,
    JP) is the variant esc_origin_lever.'
  reason: 'A chuck in a Lam or AMAT chamber is an OEM-specified part sold through the OEM; Lam-chamber chucks stopped with the US lever
    in 2022-23 (RET-001, grade A; P1S-008). The refurbish and domestic channels stay in etch.esc.r_keep and alpha.'
  flag_or_variant: '`esc_follow_vendors: true`; variant `esc_origin_lever`'
  results_seen_first: 'yes: -0.1 months at 16q (1,000 scratch draws)'
  decided_by: lead, on blocks ET and MT
  status_now: default
- id: D2xx
  type: new
  date: '2026-10-27'
  phase: hill-climb, blocks SC and MT (FE2-F6)
  category: structure
  change: 'Under the truce collapse the finished-cell input (battery) reads its own depth row retal.TC.depth.cells (0 | 0.1 | 0.5),
    drawn at retal.TC.depth''s quantile (FIX-051''s tie), in place of the shared depth (model.tc_cells own; core._tc_groups). The rule
    before is the variant tc_cells_shared.'
  reason: 'China''s only control on finished lithium cells (MOFCOM Ann. 58) covered cells at or above 300 Wh/kg and was suspended by
    Ann. 70 before it took effect; data-centre UPS and storage cells are LFP far below it. The precedented channel is upstream
    materials (node.KR.battery, cascade).'
  flag_or_variant: '`tc_cells: own`; variant `tc_cells_shared`'
  results_seen_first: 'yes: the West''s median delay at 16q 0.6 -> 0.1 months, relative delay +0.1 (1,000 scratch draws)'
  decided_by: lead, on blocks SC and MT
  status_now: default
- id: D2xx
  type: new
  date: '2026-10-27'
  phase: hill-climb, blocks WP and MT
  category: structure
  change: 'Non-Chinese supply capacity of each West input grows at least with the West''s demand path (model.west_supply_growth
    demand: ratio x demand0 x max((1 + supply_growth)^t, the gate path)), so spare capacity keeps at least its t=0 share of demand.
    The rule before (growth at supply_growth from t=0 demand) is the variant west_supply_absolute.'
  reason: 'The shared placeholder 0.02-0.06 a quarter sits far below the West''s demand growth (0.105-0.13 a quarter, RWP-025), so
    spare capacity above the baseline''s order vanished within about four quarters for 13 inputs and any later cut was uncovered by
    construction; no evidence row supports that.'
  flag_or_variant: '`west_supply_growth: demand`; variant `west_supply_absolute`'
  results_seen_first: 'yes: no measurable effect under the other hill-climb defaults (the West''s mean delay 0.93 -> 0.92 at 16q); before
    the cells row it removed the West''s median delay (0.6 -> 0.0)'
  decided_by: lead, on blocks WP and MT
  status_now: default
- id: D2xx
  type: new
  date: '2026-10-27'
  phase: hill-climb, block MT (FE4-8; WP)
  category: claim-definition
  change: 'Two mechanisms join the robustness set as variants, off by default and reported beside the headline:
    chip_growth_hbm_logic (model.chip_growth_hbm logic: the yield-and-node share of conv.chip_growth_q, conv.chip_growth_tool_share,
    raises only the logic chain''s chips, so it adds nothing where the HBM chain binds; per-draw only) and west_perf_embodied
    (model.west_perf embodied: each quarter''s net additions carry that quarter''s West compute per watt). With them the MT old rules
    (drift_independent, leak_goods, esc_origin_lever, tc_cells_shared, west_supply_absolute) join the set.'
  reason: 'FE4-8: yield growth applied to chips the memory chain cannot pair is a units error (HBM binds China''s baseline in 63% of
    draws); WP: compute per watt is embodied in new hardware. Neither is the default yet (the first lacks a batch twin and its own
    split row; the second does not replace retirements at the new efficiency).'
  flag_or_variant: '`chip_growth_hbm: all`, `west_perf: fleet` (defaults); variants `chip_growth_hbm_logic`, `west_perf_embodied`'
  results_seen_first: 'yes: chip_growth_hbm_logic -0.2 / -0.7 months at 16 / 28q on hold, full priority P(> 3 months) at 28q 0.25 ->
    0.48; west_perf_embodied -0.3 at 16q, the West''s mean delay 0.93 -> 1.37 (1,000 scratch draws)'
  decided_by: lead, on block MT's recommendation
  status_now: variant
- id: D2xx
  type: new
  date: '2026-10-27'
  phase: hill-climb, block MT (FE1-1, FE1-M1)  # for when the floor row exists
  category: structure
  change: 'Flag model.fade_floor: under row an unserviced tool keeps svc.<table>.floor of its output for good; the scanner table''s floor
    is reported at 0 / 0.3 / 0.6 side by side, never averaged, lead slice 0 (none, the rule since phase 4).'
  reason: 'The subsystem fade compounds every drift to zero output, which no source supports beyond the first quarters; a drifted
    scanner moves to looser layers. No source gives the level, hence slices.'
  flag_or_variant: '`fade_floor: none` (lead slice); `fade_floor: row` with the slice rows'
  results_seen_first: 'yes: -1.0 / -1.8 months at 16q for floors 0.3 / 0.6 (1,000 scratch draws)'
  decided_by: lead, on block MT's recommendation
  status_now: reported slice (pending the row)
```

---

## Round 2 (after the lead's decisions, 2026-10-26 23:15-23:45): adopted defaults, the depth FIX, and the flags for 5a-5c

**Adopted as defaults in configs/toy.yaml (lead's decision):** `drift_draws: common` (the second, phase-6 key deleted; comment
updated; `svc.severity.*` out of the china_soften `down` list), `tc_cells: own` (row added by the lead), `leak_scope: class`
(variant `leak_goods`), `esc_follow_vendors: true` (variant `esc_origin_lever`), and the FIX `retal_depth: total` (variant
`retal_depth_increment`). The paired chain (configs/toy.yaml `phase8b.chain`, configs/phase8b_changes.yaml) gains the steps
`MT drift common`, `MT leak class`, `MT esc vendors`, `MT cells` and `FIX depth total`, each on the later ones' old rules (anchors
`*mtd_old`, `*mtl_old`, `*mte_old`, `*mtc_old`, `*fixdepth_old`, appended to every `chain7_*`, `chain8_*`, `chain8b_*` variant so
earlier steps reproduce their runs); `hbm binding headroom` now runs `chain8b_hb`; the row `retal.TC.depth.cells` is listed under
`MT cells`. `pipeline/reports/decision_brief.py` reads `model.core._tc_groups` and prints two new paragraphs after the headline table
(`coheadline_lines`: relative compute and sign disagreement; China's response strength), empty for runs made before them.

**Measured on a second frozen parameter copy (working tree at 23:31, with the cells row; 1,000 draws, paired).** New default: M, TC
9.6 [2.9, 17.2] at 16q, 27.5 at 28q; relative compute 25.6%; West delay median 0.0, mean 0.93 at 16q (P(> 1 month) 0.29); M-full
P(rel > 0) 0.60. The four MT defaults together (against `chain8b_hb`, their old rules): 16q 10.1 -> 9.6, 28q 28.5 -> 27.5, West
median 0.4 -> 0.0.

| flag (1,000 draws unless stated) | M, TC 16q | 28q | relative compute 16q | West 16q mean (P > 1) | M-full |
|---|---|---|---|---|---|
| new default | 9.6 [2.9, 17.2] | 27.5 | 25.6% | 0.93 (0.29) | P(rel > 3) 0.13 at 16q, 0.25 at 28q |
| FIX old rule (`retal_depth_increment`) | 9.5 | 27.4 | 25.5% | 0.96 (0.30); 28q mean 0.73 vs 0.68 | unchanged |
| 5a `west_supply_demand` | 9.6 | 27.6 | 25.6% | 0.92 (0.28) | unchanged |
| 5b `chip_growth_hbm_logic` (per-draw) | 9.4 [2.7, 17.5] | 26.8 | 23.8% | 0.93 | P(rel > 3) 0.27 at 16q, 0.48 at 28q; 28q median 2.6 [-2.1, 22.7] |
| 5c `west_perf_embodied` | 9.3 [1.7, 17.1] | 27.7 | 25.5% | 1.37 (0.33) | unchanged |

**The depth FIX (GA).** Implemented as written above (`model.west._sites`, `model.bwest._sites`; the node cascade keeps the stated
depth, `cz_node` in the batch twin). Effect on the headline: +0.1 months at 16q (the West's mean delay -0.03 months, its 28q mean -0.05),
small because the new cells row already removed most of the West's delay and pre_cut is large only for gallium and germanium.
Every place a retaliation depth meets the West's inputs was checked: the direct channel (fixed), spare capacity (`live`, consistent
under the fix), the node cascade (no pre_cut on the nodes' upstream: unaffected), the segments mode (`west._segments`: no pre_cut:
unaffected).

**5a, West supply capacity with demand.** Flag `west_supply_growth: absolute | demand` (west and bwest; variant
`west_supply_demand`; batch = per-draw tested). Under the new defaults its effect is nil (West mean delay 0.93 -> 0.92): the earlier
0.6 -> 0.0 was measured with cells cut at 0.9, which the cells row removed. *Would an expert call the current default wrong?* Yes as
a statement (non-Chinese capacity for 13 inputs growing at a quarter of AI demand's pace has no source), no as a result (it no longer
moves anything). *Recommendation: (b), adopt `west_supply_growth: demand`:* it removes an unsupported mechanism at no measured cost.
Deviation text as in the WP section above, with flag `west_supply_growth: demand` and variant `west_supply_absolute` (rename the
variant when adopting; `results_seen_first`: "yes: no measurable effect under the hill-climb defaults").

**5b, chip growth when HBM binds (FE4-8).** Flag `chip_growth_hbm: all | logic` (`china.simulate`): under `logic` the yield-and-node
share of `conv.chip_growth_q` (`conv.chip_growth_tool_share`, whose own definition is "node migration, yield learning", read here as
the part that makes more good dies from the same logic capacity) raises the logic chain's chips only: made = min(L x g^s, H) x
g^(1 - s), with L the logic chain's chips, H the HBM side (plus memory tiers), g the chip gain and s that share; bottleneck `min` only,
not under `chip_growth_cut`. Per-draw only (`bchina.supports` is False under it; the batch layer falls back), so a full canonical
run under it is much slower. *Effect:* small on the hold headline (-0.2 / -0.7 months at 16 / 28q; relative compute -1.8 points) but
large on full priority: P(relative delay > 3 months) 0.13 -> 0.27 at 16q and 0.25 -> 0.48 at 28q, 28q median 0.0 -> 2.6. Where China
reprioritises, HBM binds more often, and the double-counted yield growth was carrying China. *Would an expert call the current
default wrong?* Yes: applying yield growth to chips the memory chain cannot pair is a units error. *Recommendation: (b) on the merits,
but (c) for tonight's canonical run:* report `chip_growth_hbm_logic` beside the headline (a 1,000-draw per-draw run of the headline
pairs takes about a minute); make it the default once the batch twin and the compiled loop carry it and the yield share has its own
row (`conv.chip_growth_yield_share`; today it borrows the slip row's definition). Card text: "Compute per chip grows at one rate
whichever chain binds; when the HBM chain binds, the yield part of that growth adds dies that have no memory to pair with. Removing it
leaves the hold headline within 0.7 months but doubles the share of draws in which full reprioritisation still leaves China more than
three months behind at 28 quarters (0.25 to 0.48)."

**5c, West compute per watt on new hardware (WP).** Flag `west_perf: fleet | embodied` (`phase2.west_perf`, used by `phase2.series`
and `bseries.series` alike; variant `west_perf_embodied`): under `embodied` each quarter's net additions to the West's compute level
carry that quarter's compute per watt (the t=0 fleet at perf[0]; a fall in the level takes nothing back; retirements are not
replaced at the new efficiency, a simplification). *Effect:* the West's mean delay at 16q 0.93 -> 1.37 (P(> 1) 0.29 -> 0.33); the
relative delay 9.6 -> 9.3 [1.7, 17.1]. *Recommendation: (c)*, report beside the headline; adopt as default only with retirements
replaced at the new efficiency (west._sites tracks hardware by age, so the full embodied form belongs there), next phase. Card text:
"The West's compute per watt grows on its whole fleet; carried only by each quarter's new hardware, a building delay costs the West
about 0.4 more months at 16 quarters and the relative delay falls by 0.3."

### 6. What the report code needs for the "reported beside" items
- Done (pipeline/reports/decision_brief.py `coheadline_lines`): relative compute and sign disagreement; China's response strength.
- `draws_uniform`, `growth_slip`, `surge`, `stock_all`, `west_perf_embodied`, `leak_goods`, `drift_independent`, `esc_origin_lever`,
  `tc_cells_shared`, `retal_depth_increment`, `west_supply_demand`: each is a named variant; the brief's `paired_change(run_dir, spec,
  mode)` (as `stockpiling_sentence` uses for `surge`) prints any spec that the robustness step runs. Add the ones wanted to
  `phase6.specs` (configs/toy.yaml) and the plan's `robustness_rule.specs` (a deviation for the plan: the lead), then one sentence each
  in `section2`/`section4`. Do not add `chip_growth_hbm_logic` to the robustness specs (per-draw: 74 specs x 3 rules would be slow);
  report it from a separate 1,000-draw run of the headline pairs.
- Fade floor slices (0 / 0.3 / 0.6) and etch-headroom slices (0.75 / 1.0 / 1.3): these hold a parameter, which `model.depthslices`
  already does for retal.TC.depth (step `hcdepth`: re-run the canonical draws with a row held). The smallest change is a second
  depth-slices block keyed on `svc.scanner_q1.floor` (with `fade_floor: row` set for that block) and one on `etch.headroom`; the
  floor needs the row first. Not done tonight.
- `pipeline/reports/model_card.py`: the limitation texts in this reading go into its known-limitations list; I did not edit it.

---

## Housekeeping for the lead

- **Replication snapshot.** `python -m pipeline.runs.replicate --check` now fails (largest difference 3.34 months). The cause is the
  blocks' parameter commits tonight (RET/RHB, RWP), not my code: every flag I added defaults to the old rule (tested bit for bit),
  and my outputs only add rows and columns. Update the snapshot after the parameter commits are logged (`--update`), as its docstring
  says.
- **`tests/test_model.py::test_phase7_chain_starts_from_the_canonical_run`** fails on `west.optics_module.resp_lag_q` (a row the West
  re-derivation touched), not on my changes.
- **Config hygiene.** `drift_draws` is set twice in the `model:` block (see FE4-2 mechanics).
- My scratch harness and outputs are in the scratchpad (`mt/`); no run folder was written under runs/.
