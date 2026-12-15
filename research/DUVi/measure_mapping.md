# DUVi step 3: their outcome measure and ours (DUVi-R2)

**Theirs** (Appendix F, pp.108-121): China's annual AI chip production capacity, in million H100-equivalents a year, bounded by
lithography alone (every other tool, power and demand assumed away), by year to 2035, for five import paths (banned from 2027, the
2024-2025 pace of 90 systems a year, Diminished, Robust, Acceleration) and three allocations (Baseline, Mobilization, Physical
ceiling), P10/P50/P90 of 100,000 draws. It is a flow. It has no stock, no retirement, no servicing or failures (p.121), no
reallocation as a response (the allocation is a scenario input) and no non-fab compute. Its headline comparisons are the 2035
figures: banned imports 87/153/321 at the ceiling, 166/309/642 at the 2024-25 pace under Mobilization (pp.108-109).

**Ours** (docs/MODEL_CARD.md): the headline is the relative delay in months of installed (frontier-usable) compute, China's delay less
the West's, after a cut, in a model normalised to China's own baseline output at 2027Q1. Absolute levels exist only through
`conv.output_mh100e_q` (M H100e a quarter at 2027Q1). The West is not needed for anything the report compares, so the decomposition
runs the China block only (`model.bchina`, the batch twin; checked against `model.china` draw by draw, difference 0).

**The mapping used** (research/DUVi/decomp.py; all for the ban cut at 2027Q1, the Dutch lever at 1, no leakage or lag, no sunset):

| their quantity | our counterpart | how they differ |
|---|---|---|
| production in 2035 with imports banned (Table 45, "Imports banned" + stockpile + indigenous, P50 of components summed; Baseline allocation 33) | `F_cut`: fab-made AI compute added in the four quarters of 2035, ban | ours counts compute per chip made (a generation effect), theirs 910C-equivalents x a performance factor; ours is the AI subfleet, theirs allocation x advanced share; sums of P50s are not P50s of sums |
| same, 2024-25 pace (Baseline 93) | `F_base` (no ban; `litho.M0` at 90 systems a year under their setting) | |
| banned / pace | `ratio_F` | the unit cancels: the only measure not moved by the CONV block |
| (derived) delay of the banned path behind the pace path | `delay_F_q35`, months, `phase2.lag` on the fab output path; theirs the same lag on the Baseline annual totals (54.8 months) | the report has no delay; this is ours applied to its series |
| none (no stock) | `C_cut`, `C_base`, `ratio_C`, `delay_C_q16/q28/q35`: installed compute and its delay, our headline measure | theirs has no retirement, no non-fab streams, counts every chip |

Differences of definition that remain whatever the setting: (1) their draws are P10/P50/P90 of a two-piece distribution over
many correlated inputs; we draw each shared row's P10/P50/P90 as our low/central/high with our sampler (PERT), so the spread under
their assumptions is narrower than theirs and the comparison is of medians; (2) their Mobilization and Physical ceiling are not
reproduced (our baseline output is the AI subfleet at the Baseline allocation; the ceiling has no counterpart); (3) the Baseline
AI-allocation path (their 1/3/8% factor runs from 2026; the convergence sits on a 2027 level that already holds part of it; the two roughly cancel, 4.35x vs 4.0x per-tool growth 2027-2035), the convergence to mature yields by 2031 and the 1/3/8% performance factor are one row in our model
(`conv.chip_growth_q`), calibrated from their inputs (Appendix D tables, F19, F20, F04) in build_cts_overlay.py, so they cannot be
swapped separately; (4) `conv.output_mh100e_q` is calibrated to their per-tool 2027 output (28 M H100e a year over 298 tools at the
Physical ceiling), which is an output of theirs, used as the unit; (5) their indigenous scanners enter as the flat rate that gives their
count by 2035 (earlier than they arrive).

**Independence.** Agreement between our model and the report is not independent wherever our value derives from the report: R1's
assumptions.csv lists them (`our_derives_from_cts`), and the lead's note adds hbm.bond.share_*, hbm_bond.N_W0,
realloc.tools.reach.b21.hbm_bond and ally.leakage.KR. This overlay sets none of those four groups at theirs; they enter the
decomposition only on the "ours" side (COMPL ours reads hbm_bond.N_W0 and hbm.bond.share_*; REALLOC ours reads
realloc.tools.reach.b21.hbm_bond; ally.leakage.KR is not read, the ban has no leakage). The TOOLS block sets litho.M0 (22.5 a quarter, derived directly from CTS), litho.N_W0 and the
fleet.logic allocation rows, which both derive from CTS (E01-E18 of assumptions.csv: "not independent"), at their own values, so
TOOLS-block agreement is by construction.
