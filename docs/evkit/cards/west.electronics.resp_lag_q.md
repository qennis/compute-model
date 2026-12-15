# Definition card: `west.electronics.resp_lag_q`
Card written 2026-10-22 from `model/west.py:_sites` (lines 485-493, 529-542; batched twin `model/bwest.py` lines 547, 675,
704-711), `configs/toy.yaml` (`west.sites_p3`, lines 803-814; `phase6.retaliation`, TC/TCf/R4) and `params/west.csv:87-88`.

- **What the model does with it.** `electronics` (sub-tier server and power-gear electronics: PCBs, laminate, MLCCs, power
  supplies) is a site input. Under a cut on it, from step `cut_step + resp_lag_q` the cut left after rerouting is multiplied
  by `1 - west.electronics.alpha` (0 | 0.3 | 1; line 493): the whole response arrives as a step at the lag. Under
  `west_soften_cap supply` (default) what alpha, outbidding and spare capacity together make up is then capped by a straight
  line to 1 at `west.electronics.soften_full_q` (5 | 10 | 16 quarters; electronics is typed, not in `soften_delayed`, so no
  flat start; lines 532-542). Unit: quarters after the cut begins (`scenario.cut_start_q`, central 2027Q3). Current
  2 | 6 | 12, no source, placeholder. Drawn in the copula group `west_adjust` (`down`).
- **Acts only where electronics is cut.** No retaliation set of the decision pairs (TC, TCf, R0) names `electronics`, and the
  allied-node channel needs a direct cut (`cascade x c_Z[electronics]`, line 507), so in the headline the parameter does
  nothing in any draw. It acts in R4 (stress) and the phase-2 `sweeping` set only. A one-at-a-time probe at central
  (2026-10-22, low and high ends, baseline, TC, TCf, R4) moved summed West compute by exactly 0.
- **Observable.** Quarters from the start of a loss of Chinese supply of server-grade sub-tier electronics to Western data-
  centre builders until extra non-Chinese supply (new or converted lines at other makers) arrives at its sustained level.
  Proxies: the 2018-19 Section 301 tariffs and the 2022-25 "China+1" moves (date of tariff or decision to the quarter when
  Thai, Vietnamese, Malaysian or Taiwanese shipments of boards and PSUs to the US rose to a plateau); MLCC makers' capacity
  additions after the 2018 shortage.
- **Denominator.** None (a duration). The response it times is a share of the lost Chinese supply (`alpha`).
- **As-of.** Episodes 2018-2026; the lag runs from the cut date.
- **Records, most primary first.** US Census imports by origin (HS 8534 boards, 8532.24 MLCCs, 8504.40 power supplies,
  monthly); Thai, Vietnamese and Malaysian customs; Taiwanese makers' monthly revenue on MOPS and annual reports (Gold
  Circuit, TTM, Unimicron, Tripod, Delta, Lite-On); Thai BOI project approvals with dates; MLCC makers' investor materials
  (Murata, Samsung Electro-Mechanics, Taiyo Yuden, Yageo); Prismark/IPC (secondary).
- **Known traps.** A board plant moved to South-East Asia that still uses Chinese laminate and glass cloth is not
  non-Chinese supply (`node.SEA.electronics.upstream`, 0.3 | 0.55 | 0.8). Order lead times (MLCC 20+ weeks, `supply_own`'s
  basis) are not a response lag. The time to make up the *whole* loss is `soften_full_q`, not this. Transshipment is
  `reroute`.

### For Quinn
- Inert in every decision pair (TC, TCf, R0): its value of information (rank 12, policy decision only; `alpha` for the same
  input has none) is most likely the `west_adjust` common factor's signal, since the ranking is conditional on the factor only
  for `china_soften` (`analysis_plan.yaml`, `conditional_on_factor`). Research here cannot move the headline; adding
  `west_adjust` to `conditional_on_factor` would show it.
- The lag and the soften limit are two timings of one response: alpha arrives as a step at `resp_lag_q`, then the cap
  releases it along a line to `soften_full_q`. A recorded recovery path ("x% back after k quarters") measures the cap; only
  the date the first extra supply arrives measures the lag.
