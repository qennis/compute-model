# Block HIP (convergence round 3, 2026-11-02): the HBM tool groups' import pace follows the HBM build-out

Brief: docs/hillclimb/briefs/HIP.md. From blocks HBX and ETR's mechanism finding 1 (readings HBX.md, ETR.md). Deviation D277.
Verifier: Fable 5.1, twice (docs/hillclimb/rederive/HIP/verdicts.csv holds the second pass).

## Revision on the lead's review: one draw for the line
The first version (commit 7a4430d0) drew a separate row hbm.buildout_q (0.1|0.29|0.4, additions held flat after 2028). It measured
the same record as hbm.growth_q (SemiAnalysis's CXMT path, one source) and was drawn apart from it, so the fleet outgrew the
capacity path in 27-50% of draws: one quantity, two draws. The build-out now follows the drawn capacity path; hbm.buildout_q is gone.
Direction chosen: the tools follow growth_q's path (not the reverse), because growth_q is the chain's total-capacity row the per-tool
gain is defined against (FIX-050): at build_rel 1 the fleet built with no lag at full throughput is that path, and the per-tool gain
keeps its meaning as the residual the fleet does not supply (domestic throughput tau_D_rel, qualification lags). Deriving growth_q
from a drawn build-out would have left no row for that residual.

## The rule (model.hbm_import_pace)
- **buildout (default)** (`china.buildout_on`, `china.buildout_pace`; batch `bchina._group_static`): each HBM group (tsv, depo, bond,
  thin, metro) adds `<g>.build_rel x (G(t+1) - G(t)) / dt x n_work` tools a quarter, Western and domestic together, G the chain's
  drawn capacity path (`_grown`: hbm.growth_q, its late share after conv.growth_break_yr). fleet_growth then gives
  1 + build_rel x (G(t) - 1) with no lags. Western imports are `1 / (1 + a(t))` of the additions, a(t) = ramp(A_rel_start, A_rel_end)
  x A_scale, so domestic tools displace imports.
- **Base: the working fleet at t=0**, n_work = N_W0 / (1 + pipe_q x rate(0) / (1 + a(0))) (N_W0 includes imports still qualifying,
  FIX-046; import_backlog on the t=0 rate returns n_work). Built on N_W0, the pipeline at the build-out rate hit the 0.9 x N_W0 cap.
  Under the build-out pace the pipeline holds a larger share of N_W0 at t=0 than under flat (median working fleet 0.70-0.76 of N_W0
  against 0.76-0.83 across the five groups; review AR15 F2), and those tools arrive over the first lag quarters cut or not.
- **Capacity on the path (FX17, review AR15 F1)**: build_rel is tools per unit of wafer starts relative to t=0's ratio; above 1
  (taller stacks need more TSV and bonding steps per wafer) the fleet outgrows the path but the line starts no more wafers, so under
  buildout the HBM groups' per-tool gain is the path over the fleet without the floor at 1 (china.per_tool_gain, floor off): the
  baseline capacity is G(t) whatever build_rel is, and a gain below 1 is the extra tools a wafer needs. Under flat the floor stays.
- **No pullforward on the build-out pace** (its share is of the 2026 customs pace).
- **After 2028**: the additions rise with the compound path until the growth break, then its late share. Record: SemiAnalysis
  30 -> 55 -> 100 kwspm is 0.16 a quarter compound (hbm.growth_q's central); Epoch's tenfold by 2030 over end-2026 is 0.155 compound
  (RAIU-G14's page; RAIU-G12, G13 extrapolate the HBM share to 26/32% in 2029-30); no source states the end. (The first version held
  additions flat after 2028, which sat below the record's 2029-30 path; the one-draw rule follows it.)
- **Requires the chain's growth path** (baseline_growth chain/true); without it, and without the key, the rule before applies.
- **flat (variant hbm_import_flat, the rule before)**: M0_rel x litho.M0/litho.N_W0 x N_W0, flat. Byte for byte equal to main
  50956fc9 (2,790 leaves: series of six pairs, the full batch baseline and scenario, three per-draw runs).

## Rows
- `hbm_{tsv,depo,bond,thin,metro}.build_rel` 0.5|1|2 (judgement): the group's additions per unit of the line's path increment;
  1 = tools scale with wafer starts (RHBX-007's assumption).
- `hbm.growth_q` 0|0.16|0.22 unchanged; its note now says it is also the tools' path under buildout, with the record read as tools
  (wafer starts, no yield: RHBX-007's tools-scale-with-wafers assumption; a yield reading belongs in build_rel below 1). Verifier's
  point, stated in the note: its low end 0 now means no HBM tool imports, so a tool lever loses nothing on the HBM chain in such
  draws (1.4% of draws below 0.05 under PERT); build_rel 2 doubles an exponential path, a generous high.
- **M0_rel** is unread under buildout (core.unread_rows); the quantity it would have to measure is build_rel; its widened highs
  (main: 5.1-7.0 after ETR) are the build-out as a multiple of lithography's pace and stay right for the rule before only.

## Toy run (1,000 draws, seed 1, TC, relative delay at 16 quarters; flat -> buildout; main 50956fc9's rows)
| | median | p5 | p95 | HBM binds at 16q under the cut |
|---|---|---|---|---|
| none | 9.37 -> 9.34 | 2.97 -> 2.97 | 15.92 -> 15.92 | 19.1% -> 23.7% |
| mix | 1.04 -> 1.17 | -0.40 -> -0.35 | 8.19 -> 8.11 | 39.7% -> 45.1% |
| full | 0.00 -> 0.00 | -1.25 -> -1.25 | 1.83 -> 1.90 | 43.4% -> 48.6% |
Baseline HBM binding share: 78% at 2027Q1 under both; q8 47.2% -> 48.8%; q16 33.3% -> 34.3%.
Fleet above the capacity path (tsv / bond / metro): q8 18/23/21% under flat (ETR's widened M0_rel), 4/10/8% under buildout, all of it
from build_rel > 1: with build_rel <= 1, 0 at q8 and q32 and at most 0.5% (bonders) at q16 (the qualification lag carrying pre-break
increments past the growth break). Under the floor at 1 the capacity followed such a fleet (review AR15 F1: 2G - 1 at build_rel 2);
since FX17 the gain is unfloored under buildout and the HBM baseline capacity is the path in every group-draw at every step (before:
6.5/10.2/18.9% of 5,000 group-draws above it at q8/q16/q32, by up to 63%; 1,000 toy draws, seed 1). FX17's toy effects (main
378bab37 -> FX17): medians and p5 unchanged, p95 full 1.90 -> 1.92; HBM binds at 16q under the cut none 23.7 -> 24.1%, mix 45.1 ->
45.8%, full 48.6 -> 49.1%; baseline 34.3 -> 34.6%.

## RF ramp (ETR finding 2; assessment, no code)
`etch.rf_gen.dom_share = ramp(year, dom_start_yr, dom_end_yr, dom_share0, dom_share_end)` with four independent draws (0|0.01|0.12,
0|0.5|1, 2027|2027|2032, 2029|2031|2036). The slope the model uses is never drawn: at the centrals (0.5 - 0.01)/(2031 - 2027) =
12 points a year against the record's ~2.7 (Hengyunchang/Yingjie, all-market share, flat in 2025), and the corners reach 50 a year.
The quantity the record measures is the pace. Proposed fix: `model.rf_ramp: pace` (default) / variant `rf_ramp_endpoints` (the rule
before): draw `etch.rf_gen.dom_pace` (share points a year of replacement generators for the Western etch fleet without a cut; range
from the record, about 0.01|0.03|0.08, widen-only vs the implied pace), keep dom_start_yr and dom_share_end as a ceiling (what can be
qualified on Western chambers), and set dom_share = min(dom_share_end, dom_share0 + pace x max(0, year - start)); dom_end_yr becomes
derived and unread. This is the no-cut ordering policy, so the pre-cut pace applies directly; the faster response to a cut stays in
etch.rf_gen.alpha / delta_q. A comonotonic tie of dom_end_yr to dom_share_end (FIX-051's mechanism) is the cheaper alternative but
keeps the 12-points central, so it is second best.

## Tests
tests/test_hip.py (8): registration (flag, variant, specs, sides, BESIDE_SPECS, chain, unread rows, fallback); the variant reads none
of the new rows (bit for bit); one draw: at build_rel 1 with no lags the fleet is the capacity path (gain 1), at 0.5 the gain is the
path over half its increments, at growth_q 0 no tools are added; the additions identity, working-fleet identity, Western share and
direction; batch = per-draw (both rules); kernel = numpy (both rules). Chain/old-rule lists updated in test_phase8b_chain,
test_fx13, test_phase8_stb, test_phase8b_svc; replication snapshot regenerated.
