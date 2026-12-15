# Definition card: `west.pv.resp_lag_q`
Card written 2026-10-22 from `model/west.py:_sites` (lines 263-265, 485-493, 529-542; batched twin `model/bwest.py` lines
547, 675), `configs/toy.yaml` (`west.sites_p3`, lines 803-814; `phase6.retaliation`, TC/TCf/R4) and `params/west.csv:91-92`.

- **What the model does with it.** `pv` (solar modules with their cells and wafers) is an input of the power source
  `solar_storage` only (with `battery`; the source's gate share is `west.src.solar_storage.share`, 0.02 | 0.12 | 0.4 before
  normalising). Under a cut on PV, from step `cut_step + resp_lag_q` the cut left after rerouting is multiplied by
  `1 - west.pv.alpha` (0 | 0.3 | 1; line 493): a step. Under `west_soften_cap supply` the total made up is then capped by the
  common line to `west.soften_full_q` (4 | 20 | 60; PV has no row of its own). Unit: quarters after the cut begins. Current
  2 | 6 | 12, no source, placeholder. Drawn in the copula group `west_adjust` (`down`).
- **Acts only where PV is cut.** No retaliation set of the decision pairs (TC, TCf, R0) names `pv` and there are no node rows
  for PV, so in the headline it does nothing in any draw. It acts in R4 (stress) and the phase-2 `sweeping` set. A
  one-at-a-time probe at central (2026-10-22) moved summed West compute by exactly 0 in the baseline, TC, TCf and R4.
- **Observable.** Quarters from a loss of Chinese PV supply (modules and the Chinese cells and wafers inside non-Chinese
  modules: the row's `china_share` counts the sub-tier) to US builders until extra non-Chinese supply arrives at its sustained
  level. Proxies: UFLPA detentions from June 2022 (to the quarter US imports from non-detained origins rose); AD/CVD cases on
  Cambodia, Malaysia, Thailand and Vietnam (2024-25: shift of imports to Indonesia, Laos, India); US module and cell
  factories announced after the 2022 IRA, from decision to first shipments.
- **Denominator.** None (a duration).
- **As-of.** Episodes 2018-2026; the lag runs from the cut date.
- **Records, most primary first.** US Census imports by origin (HS 8541.42 cells, 8541.43 modules, monthly); EIA Form 63B
  (US module and cell shipments); CBP UFLPA detention statistics; company filings (First Solar 10-K/10-Q, Canadian Solar 20-F,
  Hanwha Qcells); USITC AD/CVD determinations; SEIA/Wood Mackenzie (secondary).
- **Known traps.** Modules assembled outside China from Chinese cells or wafers are still Chinese sub-tier. Transshipment
  through third countries is `reroute`, not response. Factory announcements are not deliveries. The data-centre load on PV
  is solar-plus-storage power, not utility PV in general.

### For Quinn
- Inert in every decision pair: its value of information (rank 22; `pv.alpha` also ranks 43) is most likely the
  `west_adjust` common factor's signal (the ranking holds the factor fixed only for `china_soften`). Researching it cannot
  move the headline.
- As for every `resp_lag_q`: the step at the lag and the soften limit's line are two timings of one response; a recovery
  path measures the line, not the lag.
