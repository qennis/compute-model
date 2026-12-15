# MT3: methods, round 3 (FE10-1 and FE10-5), checked in code and measured (2026-10-27)

Agent MT3 (methods, round 3), for the lead, before the final canonical run. Scope: FE10 finding 1 (the embodied West compute per
watt, D250) and finding 5 (the allied nodes' cascade against pre_cut).

**How the effects were measured.** Scratch harness (scratchpad `mt3/h.py`, not cited, not registered): `phase2.ensemble` on the
`phase8b` block at the lead slice (p central, defect-limited), pairs (M, TC), (M-full, TC), (M-fold, TCf), canonical seed and sampler,
1,000 draws on the current params/, paired on the same draws. "Headline" = median relative delay on installed compute, months.

| run | west_perf | node_depth | M, TC 16q [5%, 95%] | 28q | West mean 16q / 28q | P(West < -0.5 mo) 28q | M-fold, TCf 16q | M-full, TC 16q mean |
|---|---|---|---|---|---|---|---|---|
| A (pre-MT3 defaults) | embodied | stated | 7.39 [1.96, 14.60] | 22.30 | 0.68 / 0.36 | 0.060 | 6.89 | -0.47 |
| B | fleet | stated | 7.52 [2.41, 14.66] | 22.28 | 0.46 / 0.37 | 0 | 7.04 | -0.24 |
| **C (MT3 defaults)** | **fleet** | **net** | **7.55 [2.42, 14.66]** | **22.34** | 0.45 / 0.32 | 0 | 7.05 | -0.23 |
| D | embodied | net | 7.42 [1.96, 14.60] | 22.36 | 0.66 / 0.27 | 0.058 | 6.96 | -0.44 |

A reproduces the canonical run's 7.4 at 16q. MC noise on a 16q median at 1,000 draws is about +-0.4 months.

## FE10-1: the embodied West perf (D250) reverted (D252)

**Verified.** `phase2.west_perf` under embodied is `cumsum(x0 perf0, max(dx, 0) perf_t)`: a fall in the level removes nothing and
every later rise is booked again at the current perf. A new assertion in `tests/test_mt_methods.py` shows it: a path 1.0, 0.7, 1.0, 1.0
ends more than 5% above the fleet rule's compute. On the ensemble the defect is visible in the tail: under embodied 6% of draws have
a West delay below -0.5 months at 28q (5% quantile -0.64), none under fleet. The 5% quantile of the M, TC relative delay at 16q is
2.0 under embodied and 2.4 under fleet. The median barely moves (7.4 -> 7.5), because embodied also counts the newest hardware's gain
on a persistent gap (the effect MT2 intended; the West's mean delay at 16q is higher under embodied, 0.68 against 0.46).

**Done.** `model.west_perf: fleet` (default again). `west_perf_embodied` stays a named variant in the robustness set, with its defect
stated in the variant comment, the model comment, the brief's label and the card. `west_perf_fleet` stays in the set (now equal to
the default) so that earlier runs' tables classify; the plan file is unchanged (sha `4a0e20b5...`). Deviation **D252** (D250
reverted; reason FE10-1; results seen first: FE10's replication and runs A/B above; decided_by: lead). D250's status_now is now
"superseded (reverted by D252; the variant west_perf_embodied)".

**Chain.** I kept D250's step and added the revert as its own step, so the chain still reproduces the runs made on embodied:
`MT2 west perf embodied` (variant `chain8b_mt2w` = embodied, cut_start_pert, node_depth_stated) -> `FIX-079` (`chain8b_fix079` =
embodied, node_depth_stated) -> **`MT3 west perf fleet`** (`chain8b_mt3w` = node_depth_stated) -> **`FIX-080`** (default). New anchors
`*wperf_emb` and `*fix080_old`; `*fix080_old` is merged into every `chain7_*`, `chain8_*`, `chain8b_*` variant. The earlier variants'
`*wperf_old` (fleet) now equals the default, which is what those runs used. `configs/phase8b_changes.yaml` gains `MT3 west perf
fleet: []` and `FIX-080: []`. `tests/test_phase8b_chain.py` updated (step list, the variants' contents); the phase-8 reproduction
test passes.

**Text.** ODD section 2 (West compute), section 7 (step 7), the West-supply table row and the robustness paragraph now describe the
fleet rule as the default and the embodied variant's defect. `docs/ASSUMPTIONS.md:362` and the `west.perf_growth_q` note ("changes no
ratio") are true under fleet and are left unchanged. FE10's other point stands as a known limitation: the rate is measured on
accelerators sold, and applying it to the whole fleet makes old hardware faster (FE8-1's asymmetry, which lowers the West's months
for a given loss). The fix for both is a ledger by cohort (perf at the build quarter, retirements at the retiring vintage's perf,
darkening at the fleet's average embodied perf), next phase.

## FE10-5: the allied nodes' cascade against pre_cut (FIX-080, bug)

**Does the baseline already cut the nodes' Chinese feed by pre_cut?** No, and it should not. In `west._sites` the node loss is
`node_dep x max(node_cut, cascade x direct) x shape x node_buffer`, zero without a retaliation, and the node rows
(`node.<n>.<j>.share`, `.upstream`) and the non-Chinese supply (`nonchina`) are today's flows, so the baseline is the node feed as
the live control leaves it. The direct Chinese flow is treated the same way (`china *= 1 - pre_cut` in every run). The two channels
differ only in the cut: the direct flow loses max(0, depth - pre_cut)/(1 - pre_cut) of today's flow (FIX-077), the node feed lost
the stated depth of today's flow, which is the increment rule FIX-077 removed. That is a double count of the live control **if** the
control in force bites the nodes' feed. It does for all six inputs with both a pre_cut row and node rows: gallium and germanium (MOFCOM
Ann. 46 licensing, all destinations; 98.5% of 2025 gallium exports went to allied refiners, B4-005-c1), tungsten and InP (Ann. 10),
Faraday and dy_magnet (Ann. 18, all-destination licensing; the "China-to-US flow about zero" in the notes is evidence of the
control's bite on one destination, not its scope). HF, battery and electronics have no pre_cut row, so nothing changes for them. So
there is no "other" inconsistency: the baseline is consistent (today's flows on both channels), and only the node cut was not netted.

**Fix (FIX-080, written in docs/reorg/FIX_LOG.md before any run):** `model.node_depth: net` (default; `west._sites` reads `direct =
cz_j`, the netted depth; `bwest` sets `cz_node = cz` after the netting). Under `retal_depth: increment` the netted and stated depths
are the same, so the flag only acts under total. Variant `node_depth_stated` (the rule before), outside the robustness set like the
other FIX old rules. Parity test extended (`test_west_batch_equals_per_draw` with node_depth net and stated).

**Measured:** immaterial (runs B -> C): 7.52 -> 7.55 at 16q, the West's mean delay at 28q 0.37 -> 0.32. A remaining limitation: a
node-specific pre_cut (if a future control were destination-directed, e.g. a US-only ban) would need its own row; none of the six
rows is one today.

## Checks

`tests/test_mt_methods.py`, `test_phase8b_chain.py` (slow reproduction included), `test_mt2_methods.py`, `test_phase8_stb.py`,
`test_phase8b_svc.py`: 73 passed. `pipeline.checks --only lint types plan params`: plan ok (234 deviations, 0 problems), params ok;
lint fails on `pipeline/reports/decision_brief.py:23` (import order, I001, in RP3's in-progress edit, not in the lines I touched) and
types fails with 24 errors in files I did not touch (bseries, heldslices, p8bout, pipeline/corpus/*, derivations/apply_rederive);
none in west.py, bwest.py or phase2.py.

## Files changed (nothing committed)

- `model/west.py` (node `direct` under node_depth), `model/bwest.py` (`cz_node` under node_depth)
- `configs/toy.yaml` (west_perf fleet; node_depth net; variants west_perf_embodied with defect, `&wperf_emb`, node_depth_stated
  `&fix080_old`; `*fix080_old` in 40 chain variants; chain8b_mt2w, chain8b_fix079, chain8b_mt3w; two chain steps)
- `configs/phase8b_changes.yaml` (MT3 west perf fleet, FIX-080)
- `analysis_plan/deviations.yaml` (D252; D250 status_now)
- `docs/reorg/FIX_LOG.md` (FIX-080), `docs/ODD.md`
- `pipeline/reports/decision_brief.py` (BESIDE_SPECS labels of west_perf_embodied and west_perf_fleet only)
- `pipeline/reports/model_card.py` (the West compute-per-watt bullet only)
- `tests/test_mt_methods.py`, `tests/test_phase8b_chain.py`
