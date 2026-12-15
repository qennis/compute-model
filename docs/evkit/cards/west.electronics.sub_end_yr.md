# Definition card: `west.electronics.sub_end_yr`
Card written 2026-10-22 from `model/west.py:_sites` (lines 483-491, 519, 535-538; batched twin `model/bwest.py` lines 568-569),
`configs/toy.yaml` (line 470; `west.sites_p3`; `phase6.retaliation` TC/TCf/R4) and `params/west.csv:56-60, 236, 253`.

- **What the model does with it.** `electronics` (sub-tier server and power-gear electronics: PCBs, laminate, MLCCs, power
  supplies) is a site input in every run under `west_mode sites` (the default). Planned diversification: the Chinese share a
  cut can reach is `china_share x (1 - sub_cover x ramp(year, sub_start_yr, sub_end_yr, 0, 1))` (line 483), with
  `china_share` 0.15 | 0.45 | 0.8, `sub_cover` 0 | 0.5 | 1 and `sub_start_yr` 2027. `sub_end_yr` is the year by which the share
  `sub_cover` of the Chinese share has moved to planned non-Chinese supply, cut or no cut. Electronics is not in
  `soften_delayed`, so the planned share adds outside the recovery limit (`west_sub_budget limit` binds minerals only). Unit:
  calendar year. Current 2028 | 2029 | 2033, placeholder. Drawn in the copula group `west_adjust` (`down`).
- **Acts only where electronics is cut.** The Chinese share is read only through the cut (`c x china`, lines 519 and 538); the
  baseline never reads it. No retaliation set of the decision pairs (TC, TCf, R0) names `electronics`, so in the headline the
  parameter does nothing in any draw; it acts in R4 and the phase-2 `sweeping` set. A one-at-a-time probe at central
  (2026-10-22) moved summed West compute by exactly 0 in the baseline, TC, TCf and R4.
- **Observable.** The year by which the Chinese share of supply of server-grade boards, laminate, MLCCs and server power
  supplies to Western data-centre builders has fallen by the planned amount, through capacity committed before the cut
  (relocation to Thailand, Vietnam, Malaysia, Mexico, Taiwan). Proxies: dated plant openings in those countries with
  capacity; the path of China's share in US imports of those items.
- **Denominator.** Supply of those items to Western data-centre builders, all origins, with Chinese content in boards
  assembled elsewhere counted as Chinese.
- **As-of.** Plans known before the cut date; the year lies in 2027-2035.
- **Records, most primary first.** US Census imports by origin (HS 8534, 8532.24, 8504.40; monthly series, as in TD-019 and
  TD-012); Thai BOI investment approvals and opening dates; Taiwanese makers' MOPS filings on overseas plants (Gold Circuit,
  Tripod, Unimicron, Delta); Japanese and Korean MLCC makers' capacity plans; Prismark (secondary).
- **Known traps.** A board plant outside China fed by Chinese copper-clad laminate and glass cloth (Thai laminate imports 60%
  Chinese, B10) moves assembly, not the Chinese share; that is the node channel (`node.SEA.electronics`). A response after a
  cut is `alpha`, not planned diversification. China's share of US imports is not China's share of supply.

### For Quinn
- Inert in every decision pair: its value of information (rank 37) is most likely the `west_adjust` common factor's signal
  (the ranking holds the factor fixed only for `china_soften`). Researching it cannot move the headline.
- The note ("Used only with model.west_subtier: true") is stale: under `west_mode sites` electronics is always a site input
  (config line 470) and these rows are read in every run.
