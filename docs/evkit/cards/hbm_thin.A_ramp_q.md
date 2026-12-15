# Definition card: `hbm_thin.A_ramp_q`
Card written 2026-10-22 (from the kit's draft, checked against the current code) from `model/china.py:_groups` (lines 286,
289-290, 315-319, 321-327, 344, 509, 515), `model/bchina.py:_groups` (773-776), `model/core.py:ramp` (278-282),
`configs/toy.yaml` (`china.groups.hbm_thin`, 692; `model.pullforward` false, 306) and `params/china_hbm.csv:64-68, 77-78, 112-113, 124-125`.

- **What the model does with it.** Baseline domestic deliveries of wafer thinners (grinders) per quarter are
  `a0 = m0 * ramp(quarters, 0, A_ramp_q, A_rel_start, A_rel_end) * A_scale` (china.py:318-319; bchina.py:775-776): a multiple
  of the baseline Western thinner import rate `m0` (286: `M0_rel` x litho's import rate per litho tool x the group's t=0
  fleet) that rises linearly from `A_rel_start` (0.03 | 0.05 | 0.3) at 2027Q1 to `A_rel_end` (0.1 | 0.4 | 1.5)
  **`A_ramp_q`** quarters later, then stays flat (`A_scale` 1). Cut-driven extra tools add on top (`alpha_tool` 0 | 0.85 | 1
  of lost imports after `delta_tool_q` 2 | 6 | 16, 344); domestic tools count after `qual_lag_q` (1 | 6 | 12, 515) at
  `tau_D_rel` (0.2 | 0.5 | 1, 509) of a Western tool's throughput. No flag. Unit: quarters from the model start (2027Q1),
  not from a cut. Current 2 | 4 | 12, judgement, no evidence row ("Own row (was a shared default)"). It acts at central
  (start and end differ), but only on the climb: after the ramp it has no further effect.
- **Observable.** Time from 2027Q1 until domestic thinner deliveries to China's HBM lines, as a ratio to imported
  (DISCO-class) thinner deliveries, stop rising (reach a plateau or a stated target). Proxies: dated projections of domestic
  thinner shipments or localisation that name an end level (map: quarters from 2027Q1 to the year it is reached, as was done
  for `etch.A_ramp_q`); past ramps of domestic grinders since first volume shipments.
- **Denominator.** None (a duration). The ratio it times has baseline Western thinner imports per quarter as denominator.
- **As-of.** Counted from 2027Q1.
- **Records, most primary first.** Hwatsing (华海清科) annual and semi-annual reports (thinner shipments, Versatile-GP300
  orders, customers); tender and award notices for thinning/grinding machines (减薄机) at CXMT and its packaging lines;
  Japan's export statistics and China's customs imports under the HS 8486 heading for grinding/thinning machines (the
  denominator); DISCO investor materials on China sales; broker notes (secondary).
- **Known traps.** Cumulative shipments are not a delivery rate; thinners sold for power devices, CIS or general packaging
  are not HBM lines'; orders or acceptance dates differ from deliveries (`qual_lag_q` is separate); the response lag after
  a cut is `delta_tool_q`, not this; a localisation *share* mixes domestic growth with import decline.

### For Quinn
- It matters only through `A_rel_end - A_rel_start`; its effect scales with that gap, so collect the three together.
- Domestic deliveries are tied to the Western import path `m0`: under the variant `pullforward` (off by default) they fall
  as imports run off (289-290 and 318), which may not be intended.
