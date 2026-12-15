# Verification of R2's work (DUVi-V, pass 2)

**What was checked.**
- Branch `duvi-r2` at `15fa86a`: `cts_assumptions.yaml`, `build_cts_overlay.py`, `decomp.py`, `shapley.py`, `measure_mapping.md`, `decomposition*.csv`, `decomposition_note.md`, `residual_probe.csv`, `published_*.csv`.
- The two runs registered as `comparison`: `runs/duvi-r2-decomp-1000` and `runs/duvi-r2-residual-probe`.

**Sources.**
- The PDF pages (Table 45, pp.114-115, already read in pass 1).
- R1's corrected `assumptions.csv` (`d898e32`). Against R2's copy (`6d3c7f6`) it changes only F08's page and quote, not a value, so the overlay is unaffected.
- `evidence/tables/derivations.csv` and R1's `cts_derivations.csv`.

**Script.** `research/DUVi/verify_r2.py` (run from a duvi-r2 checkout, `--rerun`) does all of the following:
- Re-runs four configurations and the residual probe.
- Rebuilds all 256 resolved configurations.
- Recomputes the Shapley values over all 8! orders.
- Re-reads the report's counterparts from Table 45.

Verdicts: **confirmed**, **corrected** (the fix is in the note), **unsupported** (the claim does not follow from what is cited).

## Summary

**Runs: confirmed and reproducible bit for bit.**
- Registration is right: `config_hash` = SHA-256 of each `config.yaml`; `params_used.csv` = the canonical table; the `uv.lock` hash matches. The overlay inside `config.yaml` is identical to the committed `cts_assumptions.yaml`.
- All 256 `configs/cfg_*.yaml` equal what the committed `decomp.py` builds.
- Re-running four configurations (all theirs, all ours, two mixed) and all five probes reproduces the registered per-draw outputs exactly (difference 0.0).
- One registration gap: the `seeds` column is `{}` although the run used seed 1.
- `git_sha` a1e4bd0 has the same `model/`, `configs/` and `params/` as 6fb0cbb. But the harness was committed only afterwards, and `decomp.py` was edited after the run (12:00, against a run of 11:54-11:58). The exact re-run shows the edit did not change what it computes.

**Shapley arithmetic: confirmed.**
- My permutation recomputation agrees with `decomposition.csv` to 4e-6 (relative; that is the CSV's 6-figure rounding).
- Efficiency holds to 5e-11: the values sum to all-ours less all-theirs.
- The null-player property holds: CONV on every ratio and delay; NONFAB and STOCK on the flow.
- No two blocks are interchangeable, so symmetry imposes nothing further.
- The seven-block (no-reallocation) values, the swap-alone values and the per-draw sign shares in the note all check.
- One overstatement: NONFAB and STOCK "by at most about 2 months" holds only with full reallocation. Without it, NONFAB is -5.3 months at 2033Q4 and -3.8 at 2030Q4.

**The report's figures are read right.**
- 33 / 93 / 0.355 / 54.8 are the P50 sums of Table 45's Baseline components for 2035, and the ratio and log-interpolated delay of those sums.
- Three facts support using them:
  - The report itself builds its totals this way: the Robust "Total" column, and the p.108-109 headlines (153 = 112 + 20 + 21; 309 = 80 + 15 + 214).
  - The sum of medians is the comonotone end. If the components were independent, the medians of the sums would be about 36 and 101, with a ratio of 0.361.
  - The ratio barely depends on the allocation: 0.355 Baseline, 0.356 Mobilization, 0.353 Physical ceiling.
- Two caveats:
  - The stockpile and indigenous columns are Shapley-attributed within the Robust environment (p.114), so the "pace" total mixes environments.
  - The report publishes no Baseline total for the ban or the pace paths; R2 builds them.

**Measure mapping: fair for the ratio and the delay; the absolute comparisons are partly circular.**
- `conv.output_mh100e_q` is calibrated on their 2027 Physical-ceiling output (28 M H100-eq over 298 tools). The growth after 2027 is calibrated on their inputs.
- So F_cut 32.2 vs 33 and F_base 113.6 vs 93 test R2's translation of their model, not our structure's level.
- ratio_F and the delays do not depend on the unit (CONV's Shapley value is exactly 0 on them).

**Two corrections to R2's reading of the residual.**
- (a) The diagnosis "the residual is the qualification lag and the unit calibration" is not supported:
  - The unit cancels from the ratio and the delay.
  - Removing the qualification pipeline (the arrival probe) moves F_cut to 28.7 and the ratio to 0.256, further from the report (33, 0.355), not closer.
  - The F_base residual (+22%) is unchanged by every probe. It matches the report's own inconsistency (R1, reproduction item 6): the published Baseline raises its AI share 6.0x from 2027 to 2035 (implied 0.036 to 0.214), while the stated rule, which R2's overlay follows, gives 7.2x.
- (b) "All theirs" is not wholly theirs: ours stays in every configuration in three places.
  - The import-qualification pipeline (`import_qual: pipeline`, with its fill of imports already in transit at t=0).
  - The idle pool.
  - `ai_inflow: own`.
  - Their imports count from delivery (p.119), and the 2026Q2-Q4 imports are already in the overlay's `litho.N_W0`. So the pipeline's t=0 fill appears to add those late-2026 imports a second time in the ban path. The arrival probe's drop of 3.5 M in F_cut is that size.
  - Question for the lead, not for this comparison: does our own model, whose `litho.N_W0` also includes 2026 imports, count them twice in the same way?

**CTS dependence.**
- One parameter is set at the report's value and not named in R2's independence note: `litho.M0` (22.5 a quarter = their 90 a year). It derives directly from CTS (P2S-002, P2S-003).
- `etch.headroom` (direct) and `litho.A_start` (relayed) are set to structural values, not theirs, so there is no agreement problem.
- On the "ours" side, the two largest blocks rest on parameters whose derivations cite CTS:
  - SERVICE: `litho.covered_share` and the light-source and stage levers (direct); `svc.scanner.*` and `litho.service_loss` (relayed).
  - REALLOC: `realloc.intensity`, `realloc.tools.reach` (direct).
- This is not agreement, but it should be said next to the finding that the service cutoff is the largest block.

## 1. Runs against their registered configs

| Item | R2's value | Checked | Verdict | Note |
|---|---|---|---|---|
| runs.csv rows (role comparison) | 2 rows | both present, role `comparison` | confirmed | |
| config_hash | 5970200ecf38ce9f; 301d3f9a375cca61 | SHA-256[:16] of each `config.yaml`: same | confirmed | |
| param_table_version | f84ff2dbaabe | the canonical table (blocks at ours) | confirmed | The overlay is applied in memory. Per-configuration overrides are in `configs/`. |
| seeds | `{}` | config.yaml has `seed: 1` at top level, so `register` does not find it | corrected | Should read seed 1. |
| git_sha | a1e4bd0 | model/, configs/, params/ identical to 6fb0cbb; harness committed later in 15fa86a; decomp.py modified after the run | confirmed (by re-run) | The exact re-run below shows the committed harness produces the registered outputs. |
| Overlay in config.yaml | `overlay_content` | identical to committed `cts_assumptions.yaml` | confirmed | |
| configs/ (256 files) | resolved config per configuration | rebuilt from `decomp.build`: 0 of 256 differ | confirmed | |
| outputs | 256 x 1,000 draws | draws.parquet: 256,000 rows, 1,000 each | confirmed | |
| Re-run TTTTTTTT, OOOOOOOO, TOOTTOOO, OTTOOTTT | | max difference 0.0 on all 19 numeric outcomes | confirmed | Common random numbers hold. |
| Residual probe, 5 settings | residual_probe.csv | re-run: identical | confirmed | |
| Censoring | not reported | delay_F_q35 censored in 9.2% of draws (all ours) and 30.6% (all ours without reallocation); 0% (all theirs) | added | The medians are still valid (under 50%), but those draws' delays are lower bounds. |

## 2. Overlay against assumptions.csv (corrected) and the PDF

| Parameter (block) | R2's value | Source | Verdict | Note |
|---|---|---|---|---|
| litho.N_W0 (TOOLS) | 333 / 356 / 382 | E01 249/270/294 + E02/E03 28 + F08 56/58/60 (p.113) | confirmed | Excludes 1970i and older (E04, p.117), as the report does. |
| litho.M0 | 22.5 a quarter | F09/F14: 90 a year (p.118) | confirmed | At their value; CTS-derived; not named in the independence note (see summary). |
| litho.A_scale (A_start = A_end = 1) | 0 / 0.972 / 5.317 a quarter | F16 2030/2033/2036, F17 5, 10, 20, then 30/50/100% (p.117); P50 = 35 tools / 36 quarters | confirmed | A flat equivalent with their 2035 count. It puts tools earlier than they arrive, which inflates the stock and delay measures, not the 2035 flow. R2 says so. |
| tau_D_rel 1, qual_lag_q 0, alpha_tool 0 | | 1980i-equivalent; independent of imports (p.117) | confirmed | |
| fleet.logic.ai_fab_share | 0.27 / 0.38 / 0.53 | E17 (p.120) | confirmed | Theirs is a share of the 1980i fleet, ours of the AI-relevant fleet; close enough. |
| ai_inflow_share | 0.38 | F18 (p.119), central only | confirmed | The range 0.27-0.53 is fixed at its central. |
| ai_use_share; ai_use_growth_q | 0.05/0.10/0.20; 0.0677/0.1085/0.1472 | E18; (F20 2030 / E18)^(1/16) - 1 | confirmed | Bookkeeping only in our model (china.py l.136): output growth sits in PERF, so nothing is counted twice. The text has 2026 to 2030; R2 runs 2027Q1 to 2031Q1, a year late. |
| conv.output_mh100e_q (CONV) | 0.090 / 0.233 / 0.596 | fleet x E17 x E18 x (28 M / 298 tools, Table 45 2027 ceiling, p.114), spread over 2027 | confirmed (arithmetic) | Uses one of their outputs as the unit: see section 3. The code comments cite text-file line numbers ("p.306", "p.2xx") as pages. The 910C/H100 factor (`h100e_per_910c`) is defined and never used. |
| etch/track/hbm.headroom 50; P_Z_margin 100 (COMPL) | | F01, D13 (pp.82, 108): lithography the sole constraint | confirmed | etch.headroom derives from CTS (direct). It is set to a sentinel, not their value. |
| conv.chip_growth_q / growth_late_share / break 2031 (PERF) | 0.150/0.205/0.262; 0.041/0.144/0.275 | Table 23 harmonic throughputs (p.86), D11, F04, F19, F20 | corrected (description), confirmed (size) | The description says convergence runs 2027 to 2031 and the 1/3/8% factor only after 2031. Their factor runs from 2026 (p.116), and their 2027 level already holds part of the convergence. The two errors roughly cancel: at the centrals, R2's per-tool growth 2027 to 2035 less the AI-use path is 4.35x, against their 112/28 = 4.0x (Table 45, ceiling). |
| SERVICE theirs | service:NL 0; off:part:stage_optics and gen_spares; china_pre_cut none | p.121: no servicing losses | confirmed | `off:<item>` leaves the item out of the cut (china.py l.745). |
| REALLOC theirs: none; NONFAB: chip_imports false; STOCK: stock_def all | | F10, F21; F01; F03 | confirmed | |
| Not in any block | import_qual pipeline, idle_kinds, ai_inflow own | their p.119: half weight in the delivery year, then full | corrected | These stay at ours in "all theirs". See summary (b). |

## 3. Measure mapping and the comparison table

| Item | R2's value | Checked | Verdict | Note |
|---|---|---|---|---|
| Their 2035 ban total, Baseline | 33 | 24 + 4 + 5, P50s of Table 45 (p.115), read from the PDF | confirmed | |
| Their 2035 pace total, Baseline | 93 | 24 + 4 + 65 | confirmed | The stockpile and indigenous columns are Shapley-attributed within Robust (p.114), so this mixes environments. |
| Their ratio | 0.355 | 33/93 = 0.355; Mobilization 110/309 = 0.356; ceiling 153/434 = 0.353 | confirmed | Insensitive to the allocation, so comparing on Baseline is fair. |
| Sum of medians vs median of sum | treated as the report's number | The report uses sums itself (Robust Total, p.108-109 headlines: 153 = 112+20+21, 309 = 80+15+214, P90s within rounding: 880 vs 877). Independent components give about 36 / 101 / 0.361. | confirmed | 33 / 93 is the comonotone end. The ratio moves by 0.006 at most. |
| Their delay | 54.8 months | log-interpolated lag of 33 on the 2030-2031 pace path (28 to 41): 54.8 | confirmed | Annual totals against our quarterly path at 2035Q4: about a half-year difference in timing. |
| Ours on their assumptions | 32.2 / 113.6 / 0.289 / 60.2 | all-theirs medians from draws.parquet | confirmed | |
| The flow measure F | fab-made AI compute added in 2035 | their annual H100-eq production, Baseline | confirmed (fair) | A flow against a flow, same year. Definitions differ in allocation (our AI subfleet against their share of tools) and in what a chip counts (our cohort efficiency against their 1-8%), both listed by R2. The report's headlines are Physical ceiling and Mobilization, about 4.6x the Baseline in level. Only the ratio carries across. |
| Is the unit circular? | "used as the unit" | conv.output_mh100e_q = their 2027 output per tool (Table 45) x their allocation; PERF from their inputs | corrected | It is circular for F_cut and F_base (and C_*): 32.2 vs 33 and 113.6 vs 93 check R2's translation of their model, not our structure. ratio_F and every delay are not circular through the unit (CONV Shapley 0). They still share TOOLS, which is CTS-derived on both sides. |
| "The residual is the qualification lag and the unit calibration" | (note, reading) | arrival probe: F_cut 28.7, ratio 0.256 (further from 33, 0.355); F_base unchanged by every probe | **unsupported** | The F_base residual (+22%) matches the report's Baseline being below its own stated allocation rule (published share growth 6.0x against the rule's 7.2x; R1 item 6). The ratio residual (-0.066) is not explained by any probe. |

## 4. Decomposition note against the CSVs

| Claim | R2's value | Recomputed | Verdict | Note |
|---|---|---|---|---|
| Shapley table (8 blocks x 4 outcomes) | as printed | permutations over 8! orders, from draws.parquet | confirmed | e.g. ratio_F: TOOLS +0.125, COMPL +0.022, SERVICE -0.513, REALLOC +0.227; sum -0.140 = 0.149 - 0.289. |
| Efficiency | sums to all ours less all theirs | error 5e-11 | confirmed | |
| No reallocation: ratio_F 0.289 to 0.058, SERVICE -0.30, TOOLS +0.05; delay_C_q28 23.5 to 46.5, SERVICE +31.3 | | same | confirmed | |
| SERVICE swapped alone -0.25 on the ratio; 27-51 months | | -0.252; F +27.2 (alone) to +51.0 (Shapley); C q28 +26.7 | confirmed | |
| SERVICE negative, REALLOC positive in 100% of draws | | 1.0 / 1.0 | confirmed | |
| PERF: level -28.6, ratio 0.000, delay +1.6 to +2.9 | | same | confirmed | |
| COMPL +8.9 M; delay about -3 | | +8.86; -3.5 (F), -3.2 (C q28) | confirmed | |
| NONFAB and STOCK "by at most about 2 months" | | -2.2 / -0.2 with full reallocation; without it NONFAB -5.3 (q28), -3.8 (q16) | corrected | True only under full reallocation. |
| delay_C_q16: all ours 0.0 (20.0 without reallocation), all theirs 7.3 | | 0.002, 20.03, 7.34 | confirmed | |
| The service block as the reviewer's third weakness | largest block | confirmed numerically | confirmed, with a caveat | The SERVICE and REALLOC "ours" settings read parameters whose derivations cite CTS (see summary). R2 rightly says this is our model's mechanism, not a test of the report. |

## 5. CTS-dependent parameters in the overlay

| Parameter | Set to | CTS tier (cts_derivations.csv) | Flagged by R2? | Verdict |
|---|---|---|---|---|
| litho.N_W0 | their value | direct | yes | confirmed |
| fleet.logic.ai_fab_share, ai_use_share | their value | direct | yes ("fleet.logic allocation rows") | confirmed |
| fleet.logic.ai_inflow_share | their value | relayed | yes (same) | confirmed |
| **litho.M0** | their value (90 a year) | direct (P2S-002, P2S-003, B14-016, B14-017) | **no** | corrected: add to measure_mapping.md's independence paragraph |
| litho.A_start | 1 (structural) | relayed | no | not at their value; no agreement issue |
| etch.headroom | 50 (sentinel) | direct | no | not at their value; no agreement issue |
| hbm.bond.*, hbm_bond.N_W0, realloc.tools.reach.b21.hbm_bond, ally.leakage.KR (transitive) | not overridden | transitive | yes | confirmed |
