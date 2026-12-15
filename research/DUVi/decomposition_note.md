# DUVi step 4: decomposition of the gap (DUVi-R2)

**What was run.** Eight blocks (research/DUVi/cts_assumptions.yaml): TOOLS (fleet, imports, domestic scanners, allocation), CONV
(conversion level), COMPL (complementary bottlenecks and power), PERF (output per tool over time), SERVICE (servicing and spares
denial), REALLOC (reallocation response), NONFAB (non-fab streams), STOCK (frontier-usable vs all chips). All 2^8 = 256
configurations, 1,000 draws each, same draws throughout (common random numbers), China block only, lead slice (p central, defect-
limited), ban at 2027Q1. Shapley values of swapping each block from theirs to ours on the median over draws
(decomposition.csv; the mean, the swap-alone and swap-back effects and the seven-block version with REALLOC held at "none", our
no-reallocation headline, are columns; per-draw Shapley values with 5-95% ranges in decomposition_by_draw.csv). Run folder
runs/duvi-r2-decomp-1000 (role comparison); diagnostics on the all-theirs configuration in runs/duvi-r2-residual-probe.

**Our model on their assumptions vs their own numbers (Baseline allocation, 2035, medians).** F_cut 32.2 vs 33 M H100e; F_base 113.6
vs 93; ratio banned/pace 0.289 vs 0.355; delay of the banned path 60.2 vs 54.8 months. The absolute figures (32.2 vs 33, 113.6 vs 93)
are circular: the unit (conv.output_mh100e_q) is calibrated on their 2027 output, so they do not test our structure. Only the ratio and the
delays do (they do not depend on the unit): -0.066 and +5.3 months. The F_base gap (+22%) is unchanged by every probe and matches the
report's own inconsistency: its published Baseline raises the AI share 6.0x from 2027 to 2035, its stated rule 7.2x (R1, reproduction
item 6; verification_R2.md), and the overlay follows the stated rule. Probes (residual_probe.csv): imports productive on arrival lowers
F_cut to 28.7 and the ratio to 0.256, further from the report; part failures and the idle pool move nothing.
"All theirs" still holds three pieces of our model: the import-qualification pipeline, the idle pool (idle_tools is already false by default) and
ai_inflow own. With them set to their old rules on top of all-theirs (runs/duvi-r2-theirs-structure-probe, theirs_structure_probe.csv):
F_cut 32.2 -> 28.7, ratio 0.289 -> 0.256, delay_F_q35 60.2 -> 61.7, delay_C_q28 23.5 -> 26.0 months, F_base unchanged. Question for the lead
(not fixed): the overlay's fleet litho.N_W0 already contains the late-2026 imports, while the pipeline releases imports in transit at t=0, so the
ban path may count them twice (the verifier puts it at about 3.5 M in F_cut).

**Shapley values, median (all theirs -> all ours; REALLOC at full priority).**

| block | F_cut (M H100e/yr; 32.2 -> 6.7) | ratio_F (0.289 -> 0.149) | delay_F_q35 (60 -> 74 mo) | delay_C_q28 (23.5 -> 17.0 mo) |
|---|---|---|---|---|
| TOOLS | +4.5 | +0.125 | -11.9 | -6.6 |
| CONV | +9.1 | 0.000 | 0.0 | 0.0 |
| COMPL | +8.9 | +0.022 | -3.5 | -3.2 |
| PERF | -28.6 | 0.000 | +2.9 | +1.6 |
| SERVICE | -38.3 | -0.513 | +51.0 | +26.7 |
| REALLOC | +18.9 | +0.227 | -24.3 | -22.7 |
| NONFAB | 0 | 0 | 0 | -2.2 |
| STOCK | 0 | 0 | 0 | -0.2 |

With REALLOC held at none (our headline reading; 128 configurations): ratio_F 0.289 -> 0.058, SERVICE -0.30, TOOLS +0.05; delay_C_q28
23.5 -> 46.5 months, SERVICE +31.3 (shapley_no_realloc columns).

**Reading.**
1. The reviewer's third weakness (no service cutoff) is the largest single block: adding servicing and spares denial to the same
   import ban lowers the banned-to-no-ban ratio of 2035 fab output, 0.29 under their setting, by 0.25 (this block swapped alone; Shapley -0.51 with full-priority reallocation, -0.30 without) and adds 27-51 months of delay. It is negative in 100% of draws.
   This is our model's mechanism (scanner subsystem drift, spares cut), not a test of the report's claim.
2. The reallocation response offsets about half of it (+0.23 on the ratio, -22 to -24 months), positive in every draw. Their model has no response.
3. The first weakness (a single performance factor; their 1/3/8% factor runs from 2026, not only after 2031, and the full convergence sits on a 2027 level that already holds part of it; the two roughly cancel, 4.35x against 4.0x per-tool growth 2027-2035): PERF moves the level of output (-28.6 M H100e) but not the ratio (0.000) and
   only +1.6 to +2.9 months of delay: a growth path common to the baseline and the ban cancels in relative measures. The factor matters for
   absolute claims (the comparison to the US), not for what the ban does. Caveat: in our model the growth row also carries yield and
   allocation growth, so this block is all three.
4. Inputs (TOOLS) matter more than conversion: CONV is exactly zero on every relative measure (our model is normalised); COMPL
   (their assumption that only lithography binds) raises the ban's output by +8.9 M but changes delay by only -3 months, because with etch or
   HBM binding in the baseline the cut bites later (delay_C_q16 is ~0 in all-ours).
5. NONFAB and STOCK act on the stock and delay only (zero on the flow); by at most about 2 months with full reallocation, but NONFAB is -5.3 months at 2033Q4 without it.
6. Delay at 2030 (q16) in all-ours is 0.0 months with full-priority reallocation (20.0 without), in all-theirs 7.3.

**Limits.** The ban is one policy for all configurations (not the bill as written: no leakage, lag, other levers, retaliation, West). PERF,
TOOLS and CONV settings are calibrated from their inputs and, for the unit, one of their outputs; their P10/P90 become our low/high. The
indigenous path is a flat equivalent. Blocks interact (swap-alone differs from Shapley, e.g. SERVICE -0.25 vs -0.51 on the ratio). Not independent:
see measure_mapping.md (the TOOLS rows derive from CTS; hbm.bond.share_*, hbm_bond.N_W0, realloc.tools.reach.b21.hbm_bond enter on the ours side only).
No change to our model is proposed from this; nothing was tuned.

Censoring: delay_F_q35 is censored (below everything the baseline showed) in 9.2% of all-ours draws and 30.6% of all-ours without reallocation, 0% of all-theirs; those draws' delays are lower bounds, the medians stay valid (under 50%).
