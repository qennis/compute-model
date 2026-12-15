# Hill-climb, block CS: a consumable's stock cover as its own observable row

Brief: hbm_thin.wheel_blade.cover_scale ranks second by value of information (0.094, a judgement) but questionnaires 7 and 8 called it
not observable: the model multiplies it by the common stock.cover_months, so the quantity an expert or a record can state is the
product, the months of grinding-wheel and dicing-blade stock China holds. Deviations D226 (structure) and D227 (robustness set); registered as D224 and D225 on this branch and renumbered at the merge of main (block SO took D224 and D225).

## 1. What the rows are in the code

`model/china.py` `_parts` and `model/bchina.py` `_part_static` set each part's pool at t=0 as
`pool_per_slot = stock.cover_months x <part>.cover_scale / 12 x 1 / mean_yr`, so the pool is `stock.cover_months x cover_scale` months
of the part's own gross failures (its use, for a consumable). stock.cover_months (6 | 12 | 24) is shared by every part; neither
wheel_blade's cover_scale (0.1 | 1 | 3) nor the common row is in a copula group. wheel_blade is a flow consumable (mean life 0.02-0.25
years) with pi = 1, so its dedicated spares are zero and the pool is all it has.

## 2. The change

- `model.core.cover_months(p, cfg, prefix, cover_scale)`: under `model.consumable_cover own` (the new default) a part with a row
  `<prefix>.cover_months` reads it directly; any other part, and every part under `scaled` (variant `consumable_cover_scaled`, the rule
  before), reads `stock.cover_months x cover_scale`. A config without the key reads scaled (the backtest configs; none has an HBM part).
  Called by both the per-draw and the batch block (the batch's per-P cache is keyed on the model block, so the two settings never share).
- One row is added: `hbm_thin.wheel_blade.cover_months`, params/china_hillclimb_cs.csv, 0.6 | 12 | 72 months of gross failures,
  judgement, grade C (evidence B12-076-c1, P1A-018, B12-079-c1, B12-075; campaign c9's notes in the reason).
- hbm_thin.wheel_blade.cover_scale keeps its values; its note and reason now say it is read only under scaled.
- configs/toy.yaml stress `infinite stocks`: the suffix `stock.cover_months` became `.cover_months`, which matches the common row and
  the new row (and nothing else), so the removal still empties no pool under own. Unchanged under scaled.

## 3. The row's values

The brief's rule: the old product's range at its ends, rounded outward, no narrowing. 6 x 0.1 = 0.6, 12 x 1 = 12, 24 x 3 = 72, already
round. The central is the product of the centrals and does not move. Its reason:
- B12-076-c1: blades and wheels 3 | 12 | 24 months, own reasoning, no data (cheap, storable, no shelf-life limit known).
- P1A-018: SMIC held more than a year of consumable fab parts in 2020. These are fab parts, not packaging consumables.
- Campaign c9-hbmthin (ledger notes, not evidence rows):
  - China's HS 680421 imports from Japan were 184-226 t a year in 2019-2025 while their value rose (+49% in 2024, +10% in 2025). That
    points to finer wheels and no volume surge.
  - Japan's control ordinance (revision 2026-02-14) lists no blades or wheels, so buyers had no control-driven reason to stockpile.
  - DISCO's consumables lead times were not found. The 12-18 months in cover_scale's note are likely machines'.
  None of these fixes a level, so the evidence moves nothing.

No new evidence was ingested. The c9 notes are annual HS6 tonnage and a recorded absence, which give no months of cover.

## 4. The product before and after (ad hoc, not a run)

The canonical sampler (seed 1, PERT) on the same draws. Before is stock.cover_months x cover_scale, two independent draws; after is
the new row, drawn PERT on its own:

| draws | rule | mean | sd | min | p5 | p25 | p50 | p75 | p95 | max | P(<3) | P(<6) |
|---|---|---|---|---|---|---|---|---|---|---|---|---|
| 400 | before | 15.60 | 8.39 | 1.75 | 4.55 | 9.27 | 14.62 | 20.45 | 33.57 | 44.58 | 0.025 | 0.110 |
| 400 | after | 18.83 | 11.73 | 1.14 | 4.11 | 9.47 | 16.70 | 25.59 | 40.72 | 58.54 | 0.028 | 0.117 |
| 1,000 | before | 15.59 | 8.38 | 1.75 | 4.42 | 9.16 | 14.19 | 20.90 | 31.38 | 47.25 | 0.017 | 0.117 |
| 1,000 | after | 19.76 | 12.00 | 1.12 | 4.11 | 10.11 | 17.72 | 27.56 | 41.09 | 59.51 | 0.026 | 0.109 |

Analytically (400,000 draws), the mean is 15.4 before and 20.1 after, and the 95th percentile 31 before and 43 after.

Reading:
- The low tail, where a cut bites, is about the same (P(<6) about 0.11 both).
- The row is wider at the high end, which is the cost of a single PERT over the product's full support: a widening, as the range rule
  allows.
- The correlation with stock.cover_months was 0.50 before (a factor of the product) and 0.03 after (1,000 draws; independent streams). Wheels and blades no longer move
  with the other parts' pools.

## 5. Bite: the decision pairs before and after (ad hoc, not a run)

200 draws, the lead slice, the canonical sampler (seed 1), the same draws (identical apart from the new row, checked). Before is
consumable_cover_scaled (today's main); after is the default. Relative delay on installed compute, months:

| pair | q | before: mean / p50 / P(>3) | after: mean / p50 / P(>3) | mean change | draws moved | largest move |
|---|---|---|---|---|---|---|
| M, TC | 8 | 1.879 / 1.827 / 0.265 | 1.898 / 1.837 / 0.280 | +0.019 | 29.5% | 3.41 |
| M, TC | 16 | 10.509 / 10.898 / 0.935 | 10.501 / 11.001 / 0.930 | -0.007 | 37.0% | 4.57 |
| M, TC | 28 | 28.660 / 29.188 / 1.000 | 28.660 / 29.187 / 1.000 | -0.001 | 37.5% | 3.94 |
| M-full, TC | 8 | -0.484 / -0.222 / 0.020 | -0.482 / -0.262 / 0.045 | +0.002 | 33.5% | 5.64 |
| M-full, TC | 16 | -0.282 / -0.336 / 0.080 | -0.369 / -0.314 / 0.075 | -0.088 | 52.0% | 10.37 |
| M-full, TC | 28 | 1.684 / 0.002 / 0.240 | 1.604 / 0.001 / 0.220 | -0.081 | 52.5% | 13.21 |
| M-fold, TCf | 8 | 1.759 / 1.539 / 0.220 | 1.782 / 1.539 / 0.235 | +0.023 | 22.0% | 3.51 |
| M-fold, TCf | 16 | 10.311 / 10.682 / 0.955 | 10.305 / 10.495 / 0.955 | -0.006 | 34.5% | 4.57 |
| M-fold, TCf | 28 | 28.281 / 27.950 / 1.000 | 28.274 / 27.950 / 1.000 | -0.007 | 35.0% | 3.94 |
| M-full-fold, TCf | 8 | -0.197 / 0.000 / 0.015 | -0.177 / 0.000 / 0.035 | +0.020 | 25.5% | 4.68 |
| M-full-fold, TCf | 16 | 0.234 / 0.001 / 0.100 | 0.156 / 0.001 / 0.080 | -0.079 | 47.5% | 10.37 |
| M-full-fold, TCf | 28 | 2.028 / 0.004 / 0.240 | 1.955 / 0.007 / 0.230 | -0.073 | 49.5% | 13.21 |

Reading:
- Wheels and blades bind in many draws: 22-53% move, by up to 13 months, because hbm_thin binds when its consumables run out. Higher
  cover in some draws and lower in others largely cancel in the means: at most 0.09 months, and the shares above 3 months move by at
  most 0.025.
- The S. 4281 choice at 16 quarters (enact if the mean exceeds 0) is unchanged for every pair on these draws:
  - M, TC: enact (10.50).
  - M-full, TC: no bill (-0.37).
  - M-fold, TCf: enact (10.31).
  - M-full-fold, TCf: enact (0.16, a margin that was 0.23). Its margin is the thinnest, and the canonical run's 1,000 draws should be
    read for it.

The canonical run is the lead's.

## 6. Other parts with the same evidence shape

- **litho.resist (resist_w, resist_d).** A consumable whose evidence is in its own months: B12-062, resist stocks of 3 | 6 | 12 months
  bounded by shelf life (also P2S-031, P2A-023). The derivation divides those months by the common cover's central (cover_scale 0.25 |
  0.5 | 1). Under the product the resist pool reaches 24 months at the top, beyond a 3-6 month shelf life, so an own row would also
  correct the high end. **Listed, not implemented:** the brief adds a row only for wheel_blade. A resist row, litho.resist.cover_months,
  3 | 6 | 12 or the product's ends 1.5 | 6 | 24, would work under the same setting with no code change.
- The other cover_scale rows (etch.sic_ring, etch.esc, etch.rf_gen, the HBM tool parts, litho.light_src, stage_optics, gen_spares,
  dom_jp_part) are overnight-cycle judgements with no evidence of their own stock. P1A-049 is ESC life, not stock. Nothing to move.

## 7. Structure, chain and robustness

- configs/toy.yaml:
  - `model.consumable_cover: own` after nd_magnet_supply (block SO's setting).
  - The variant `consumable_cover_scaled: &cs_old` before nd_magnet_supply_common.
  - `*cs_old` appended after `*so_old` in every chain variant's merge list (chain7_*, chain8_*, chain8b_*), so each carries both
    blocks' old rules: `chain8b_fix051: {<<: [*so_old, *cs_old]}`.
  - A new `chain8b_so: {<<: [*cs_old]}`.
  - Phase 8b's chain, after the merge of main (block SO): ... FIX-051 on chain8b_fix051 (SO's and CS's old rules), `nd_magnet
    supply_own` on chain8b_so (CS's old rule only), and a last step `consumable cover` on the default model.
- configs/phase8b_changes.yaml: `consumable cover: [hbm_thin.wheel_blade.cover_months]`. The row is new and read only under own, so
  earlier steps do not carry it and no old_rows are needed. cover_scale's values did not move, so it is not listed.
- `consumable_cover_scaled` joins phase6.specs and the plan's robustness_rule.specs (D227; new plan sha256 92d028d4..., the merged plan with both nd_magnet_supply_common and consumable_cover_scaled).
- spec_classes regenerated: consumable_cover_scaled is **superseded on judgement**, so it stays live. D226 records the new default as a
  choice of what the row means, not a finding: the ranges are the same and no record favours one rule. Its wording therefore cites no
  grade or evidence id, so the mechanical classifier reads it as judgement. This is deliberate and stated here; the row's evidence is in
  its derivation.
- Decision brief: PARAM_TEXT gains hbm_thin.wheel_blade.cover_months.

## 8. Tests

- tests/test_consumable_cover.py (6 tests):
  - the switch, variant, robustness set, row values (equal to the product's ends), the chain (every earlier step scaled), and the
    changes file;
  - cover_months on a draw and a batch (own, scaled, a missing key, a part without a row);
  - scaled never reads the row; own with the row set to the product reproduces scaled bit for bit (baseline, every pool, and the cut M);
  - a doubled row moves only wheel_blade's pool;
  - batch equals per-draw under both settings (baseline, M, M-full; compute, chips and two pools, with the row spread over 0.6-72);
  - the stress removal reaches the row.
- tests/test_batch_china.py: the fast set gains `robustness consumable_cover_scaled min`.
- Updated for the new last step (after the merge with block SO): test_phase8b_chain.py (STEPS and every chain variant),
  test_fix051.py (FIX-051 third from last), test_dy_magnet_split.py, test_nd_magnet_split.py, test_nd_magnet_supply.py (SO's step on
  chain8b_so), test_fix050.py, test_import_rate.py and test_leak_runoff.py (chain8b_so a later step); the reproduction tests'
  old-rule lists (test_phase8_stb.py OLD_VARIANTS, test_phase8b_svc.py) carry consumable_cover_scaled.
- `pytest -q -n 4 -m "not snapshot and not slow"`: before the merge 832 passed, 13 skipped, 0 failed; after: see the merge commit. Slow chain tests: skipped here, because the
  reference run's outputs are not in a worktree.
- `pipeline.checks --only lint types secrets raw params plan`: all passed. Ruff is clean on every changed file.
- **Snapshot: `tests/test_snapshots.py::test_small_replication_matches_its_snapshot` fails (largest difference 5.3).** This is
  expected and caused only by the intended change. With `consumable_cover: scaled` the replication matches the snapshot to 3.6e-15
  (checked, then reverted).

## 9. For the lead at merge

- Deviation ids D226 and D227 (main merged in; block SO holds D224, D225). Both carry new_plan_sha256
  92d028d40c90e776c4b82875ad50f5163fb3cf128ff1a480423cba74fd50f788, the merged plan with both blocks' specs.
- The decision pairs in section 5 were computed before the merge (on main without block SO); the two changes act on different blocks
  (China's HBM consumables, the West's magnet supply), so the canonical run is the reading that counts.
- `*cs_old` is appended last in every chain merge list; the chain ends FIX-051 (chain8b_fix051), nd_magnet supply_own (chain8b_so),
  consumable cover (default).
- The canonical run, the chain, and the small-replication snapshot update are yours.
- After the canonical run, the value of information should rank hbm_thin.wheel_blade.cover_months where cover_scale stood.
  cover_scale is no longer read by default, so the "unread rows" marking will flag it.
- The questionnaire (validation/elicitation/questionnaire.yaml, QV's files) can now ask for the months of wheels and blades China's
  HBM packaging lines hold, as T-row hbm_thin.wheel_blade.cover_months, and drop cover_scale's not_observable entry. Not done here.
- pipeline/evidence/research_lists.py line 598 still names cover_scale for the back-end consumables' stock cover; it should name the
  new row. Not done here (research lists are not this block's).
- Optional follow-up: litho.resist.cover_months (section 6).
