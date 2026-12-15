# Block MEMT: a capacity-tier chip's inference value by the tier's share of the chips

As of 2026-11-01. Brief: docs/hillclimb/briefs/NIGHT_1101_W2.md (block RTL's finding M3, docs/hillclimb/readings/RTL.md section 2).
Files are in `docs/hillclimb/rederive/MEMT/`:
- `share_effect.py`, with its output in `share_effect_out.txt`; `fleet_probe.diff` (the probe the effect was first measured with);
- `proposals.csv`: 3 rows (2 new, 1 keep);
- `verdicts.csv`: the verifier's pass (section 7).

New rows: `params/hillclimb_memt.csv` (mem.alt_prefill_share, mem.alt_decode_value). No claims and no captures (the HiBL searches in
section 6 found nothing to claim), so no ingest dry-run.

**Finding: the constant value understates China's delay under M by 0.26 months at the median of the delay at 16 quarters (8.75 ->
9.01 at 512 draws; 9.00 -> 9.26 at 256), and the paired change's p95 is 1.13-1.27 months (M) and 0.54-0.59 (M-mix). Above the bar
(0.2 at the median, 0.5 at p95), so the share rule is implemented behind `model.mem_value` (default `share`), with the rule before as
the variant `mem_value_constant` in the robustness set.**

## 1. How the model uses the value (code read)

- `china._chain_output` under `model.memory_tiers`: what the domestic HBM chain is short of the logic chain is made up by imported HBM
  (`drawn`) and then by capacity-tier chips (`fitted`, at most `mem.alt_share_max` of logic output). The HBM-side output is
  `min(HBM chain) + drawn + alt_value x fitted`.
- `alt_value` (china.simulate) = inference share x in_inference + (1 - inference share) x `mem.alt_training_value`, with in_inference
  = `mem.alt_inference_value` lifted toward `mem.alt_b_inference_value` by the better tier. One constant a draw: the 950PR is worth the
  same whether it is 5% or 80% of the chips.
- `mem["alt"]` is the share cap (`mem.alt_share_max`, 0.3 | 1 | 1). At the central headroom the HBM chain supplies about half of
  logic, so in the baseline the capacity tier is already 0.3-0.5 of the quarter's chips, and a cut on HBM tools raises it.

## 2. The rule (block RTL's M3)

In inference a capacity-tier chip on the HBM chip's die prefills at the HBM chip's rate (Huawei: same die, 950PR for prefill, RRTL-015,
A; Rubin CPX for the context phase, RRTL-014, A; Epoch, RRTL-011). While the tier is no more than the prefill share p of the chips it
does only prefill and is worth 1; beyond p the excess decodes at r, the bandwidth ratio. Averaged over the tier:

    v_inf(f) = min(1, p/f) + max(0, 1 - p/f) x r,   f = fitted / (min(HBM chain, logic) + drawn + fitted)

then the better tier lifts v_inf toward `mem.alt_b_inference_value` as before, and the chip's value is inference share x v_inf + (1 -
inference share) x `mem.alt_training_value` (training unchanged). f is the share of the **quarter's chips** (flow basis): Huawei's and
Nvidia's designs pair prefill and decode chips within a deployment (one interconnect domain), so each cohort's split is what the
pairing sees. The fleet basis (f on the installed stock, older HBM chips doing decode) was measured with the probe and gives a larger
effect (M p95 1.45 against 1.27, same draws); it is not implemented (one more state in three paths for a difference inside the
noise of the two seeds). Recorded as a finding (section 8).

Rows (params/hillclimb_memt.csv, notes there):

| Row | low | central | high | Basis |
|---|---|---|---|---|
| mem.alt_prefill_share (p) | 0.2 | 0.42 | 0.6 | DeepSeek's day (RRTL-009, A; RRTL-010, B, derived): 8.25M prefill of 19.60M node-s; low: 2.5x the output tokens (0.23); high: 2x the input (0.59) |
| mem.alt_decode_value (r) | 0.1 | 0.35 | 0.5 | 950PR/950DT 1.6/4 = 0.40 (RASC-002, A), 1.4/4 = 0.35 (RRTL-012, B); 960PR 0.25 (RRTL-011, B); low: LPDDR package, FE9 F5's 0.15; high: large-batch decode partly compute-bound |

Range rule: new rows (no current range). The rule's lowest inference value is 0.2 + 0.8 x 0.1 = 0.28 and its highest 1, against the
constant's 0.3 | 0.6 | 1 (block RTL's widening), so nothing is narrowed. `mem.alt_inference_value` stays (block RTL's proposal
unchanged) and is read by the variant and every old-rule chain set; it is listed unread under share (`model.core.unread_rows`).

## 3. The measured effect (the brief's step 1)

`share_effect.py`: paired toy draws, toy config, phase-6 block, constant (alt_inference_value at block RTL's 0.3 | 0.6 | 1) against
share, M / M-mix / M-full against TC. China's delay on installed compute, months. Measured first with the probe on main's code
(dd373448, numpy path); the flag equals the probe's flow basis bit for bit (the same table at seed 11 from both).

| Scenario | Q | Draws, seed | Constant median | Share median | Change: p5 | median | mean | p95 |
|---|---|---|---|---|---|---|---|---|
| M | 16 | 256, 11 | 9.00 | 9.26 | -0.21 | 0.00 | 0.23 | **1.27** |
| M | 16 | 512, 5 | 8.75 | 9.01 | -0.25 | 0.00 | 0.20 | **1.13** |
| M | 8 | 512, 5 | 0.69 | 0.74 | -0.06 | 0.00 | 0.07 | 0.44 |
| M-mix | 16 | 256, 11 | 1.25 | 1.14 | -0.46 | 0.00 | 0.03 | **0.59** |
| M-mix | 16 | 512, 5 | 1.17 | 1.16 | -0.43 | 0.00 | 0.02 | **0.54** |
| M-full | 16 | 512, 5 | 0.00 | 0.00 | -0.61 | 0.00 | -0.06 | 0.20 |
| M (fleet basis, probe) | 16 | 256, 11 | 9.00 | 9.33 | -0.24 | 0.00 | 0.26 | 1.45 |

The paired change is two-signed: draws whose constant was drawn low (0.3) gain value under share (the tier at or below p is worth
1), draws drawn high lose it as the cut pushes f past p. The median paired change is 0 (draws where memory does not bind, or both
signs), but the delay's median moves +0.26 and its upper tail by 1.1-1.3 months under M. **Decision: implement** (bar 0.2 / 0.5).

## 4. Code

- `model.mem_value`: `share` (configs/toy.yaml) | `constant` (code default, so a config without the key, the backtests, keeps the
  rule before).
- china.py: `_alt_value(mem, t, h)`; `simulate` adds pre, dec, inf, better, bv, tv to `mem` under share; `_chain_output` passes
  h = min(HBM chain, logic).
- bchina.py numpy step: the same arithmetic by draw. bchina_jit.py `_chain_block` and `run_loop`: three new arguments (`mshare`,
  `mshr` (N, 4) = p, r, bv, tv; `mvt` (2, N, T) = inference share, better tier); the same operations in the same order.
- core.unread_rows: under memory_tiers and share, `mem.alt_inference_value` is unread; otherwise the two new rows are.
- sides.CHINA_ONLY: `mem_value`. decision_brief.py: the variant's description.

Config: variant `mem_value_constant` in phase6's specs and analysis_plan.yaml's robustness specs; every old-rule set (pre_hc49,
chain8b_h49c ... chain8b_spl) carries `mem_value: constant`; new `chain8b_tidy: {mem_value: constant}`; the TIDY step now runs
chain8b_tidy and a last step "MEMT share value" runs the default; configs/phase8b_changes.yaml `MEMT share value: [the two rows]`.
**Not written (the lead's):** deviations.yaml, the spec_classes row, the replication snapshot.

## 5. Identity and tests

- **Identity.** With `mem_value: constant`, the worktree's model equals main's (dd373448, `git archive` of model/) byte for byte on the
  same parameter set (16 draws, seed 401): baseline, M, M-mix, M-full on the kernel batch path with `full=True` and 8 draws per
  draw, and on the numpy batch path: **23,360 leaves, 0 differences**.
- **Tests.** New `tests/test_mem_value.py`, 8 tests: config, sets, chain, unread rows; the rule's arithmetic (`_alt_value`); share
  equals constant at p = 0, r = the constant and at p = 1, constant 1 (rtol 1e-12, M and M-mix); batch = per draw at rtol 1e-9
  (share and constant; M and M-mix); kernel = numpy bit for bit (share and constant). Updated: test_near_split,
  test_front_end_split, test_phase8b_chain (the steps, HC49_OLD, the step variants), test_drift_combine, and the old-variant lists of
  test_phase8_stb and test_phase8b_svc.
- Run (`pytest -n 2`, niced, main's runs/ linked read-only for the run): test_mem_value, test_near_split, test_front_end_split,
  test_phase8b_chain, test_drift_combine, test_chip_growth_hbm, test_demand_response, test_batch_china, test_batch_series,
  test_mt_methods, test_screens_ms: **164 passed, 516 skipped, 0 failed**. test_phase8_stb and test_phase8b_svc (full ensembles)
  not run; the lead re-runs them in a full checkout.
- A draw-by-draw bound (share between constant at r and at 1) does not hold on trajectories: a lower output wears tools less, so a
  later quarter can run more of them (seen in one of 4 draws, +0.75%). Not a defect; the endpoint identities are tested instead.

## 6. HiBL's identity (RTL verifier's systemic point)

What the record says:
- Huawei (A): HiBL 1.0 is "our proprietary, low-cost HBM that is more cost-effective than HBM3E and HBM4E" (RHBM2-018); "two
  proprietary HBMs", "separately packaged with the Ascend 950 Die" (RASC-006, B6-024).
- Huawei's white paper (A, RASC-002): 950PR 128 GB at 1.6 TB/s "高速片上内存" (high-speed on-package memory); 950DT 144 GB at 4 TB/s.
- Reuters (RHBM2-024): Huawei does not say where or how HiBL 1.0 or HiZQ 2.0 is made.
- Epoch (RHBM2-013, B6-010, RRTL-011): non-HBM, likely LPDDR-like; the 960PR "likely uses LPDDR".
- Searches tonight (en, zh; "HiBL TSV", "HiBL 堆叠 TSV 结构", teardown): no source states TSV stacking, wire bonding or a teardown; a
  Russian site (serverflow.ru, seen only in a search summary, not opened) describes eight memory packages on the 950PR card and calls
  HiBL an HBM analogue (no structure given). Nothing captured.

Not settled. The arithmetic does not settle it either: if the card carries eight packages (an unopened secondary
site), 1.6 TB/s is 0.2 TB/s a package, above a 128-bit LPDDR5X package (about 0.14-0.17 TB/s) and well within a low-speed TSV stack;
that leans toward something wider than a standard LPDDR package (a wider or custom LPDDR-class part, or a stack), but the package count
and bus width are not on the record, so it does not settle stacking.

What a flag would do (not implemented): `model.alt_tier_tsv: on` would make the capacity tier's supply share the HBM chain's back-end
steps that a stacked part needs (TSV etch and fill, thinning, bonding: hbm_tsv, hbm_thin, hbm_bond): the cap `mem["alt"][t]` would be
scaled by the binding stacked-step group's capacity under the scenario relative to the baseline (`mem.alt_share_max` x min over
those groups of chips_policy / chips_base), so a cut on HBM tools would shrink the capacity tier with the HBM chain instead of leaving
it untouched. The model's premise (china.py: "None of it is touched by a cut on HBM tools") would hold only under off. It would
raise the delay where memory binds; how much is unmeasured. Would settle: a teardown (TechInsights-class) of the 950PR's memory, or a
Huawei/CXMT statement of HiBL's stacking.

## 7. Verification (Fable 5.1)

`verdicts.csv`: 11 items, 7 accept, 4 amend (documentation only), 0 reject.
- **Re-run** at 200 draws, seed 7: M at 16 quarters, delay median 9.69 -> 9.90 (+0.21); paired change p95 1.19 (M), 0.61 (M-mix),
  0.15 (M-full). Clears the bar.
- **Identity:** its own check against its own export of dd373448 (seed 977, 12 draws, kernel and numpy, baseline, M, M-mix, M-full
  and 6 per-draw runs): 16,784 leaves, 0 differences each; under share 4,465 leaves differ (the flag is live).
- **Code:** the three paths do the same operations in the same order; edge cases (f = 0, no chips, p = 0, better tier, no key) fine.
- **Amends, applied:** RRTL-010's grade is B (section 2 table); core.py comment completed; the HiBL bandwidth arithmetic reworded
  (section 6); finding 2's direction is not established (section 8); the prefill row's note says p is a hardware-time share used as a
  share of chips.
- **Caveats noted:** the denominator of f leaves out non-fab compute (imports), which makes f higher (conservative); p is a
  hardware-time share applied as a chip share, which holds under disaggregated serving.

## 8. Findings for the lead

1. **Fleet basis.** f on the installed stock (older HBM chips can decode while new capacity-tier chips prefill) gives a larger effect
   (M p95 1.45 against 1.27). The flow basis is implemented (pairing within a deployment); the fleet basis is the alternative a
   reviewer may ask for (fleet_probe.diff).
2. **Allocation across inference and training.** Capacity-tier chips still go to inference and training pro rata (inference share x
   v_inf + the rest x training value). Sending them to inference first would raise their weight on v_inf but also raise the tier's
   share of the inference fleet (f / inference share), pushing more of it past p; at the centrals the two roughly cancel (0.65
   against 0.69, verifier). Direction not established; not changed.
3. **The training value** (`mem.alt_training_value` 0.05 | 0.3 | 0.5) was not re-examined.
4. **What remains unmeasured:** a decode benchmark of the 950PR against the 950DT (r); Chinese operators' prefill/decode split beyond
   DeepSeek's one day (p); HiBL's construction (section 6).
