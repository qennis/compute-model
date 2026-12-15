# Definition card: `west.faraday.sub_end_yr`
Card written 2026-10-22 from `model/west.py:_sites` (lines 401-404, 483-490, 532-542), `model/bwest.py:_sites` (550-551, 568),
`core.ramp` (278-282), `configs/toy.yaml` (`west_sub_budget: limit` 119, `west.sites_p3` 813 and 817, phase 6 TC 1209, copula
`west_adjust` 1382-1386) and `params/west.csv:152-165, 182, 186, 265, 281-282`.

- **What the model does with it.** Faraday rotators (terbium-based garnet crystals in the optical isolator of every laser
  transceiver) are an input of the hardware layer `optics` (`west_hardware`, default). Planned diversification: the Chinese
  share a cut can reach is `china_share (0 | 0.6 | 0.95) x (1 - sub_cover x ramp(year, sub_start_yr, sub_end_yr, 0, 1))`
  (483), then `x (1 - pre_cut)` (0 | 0.4 | 0.9; 487). `sub_end_yr` is the calendar year by which the share `sub_cover`
  (0 | 0.5 | 1) of that Chinese share has moved to other crystal suppliers **without any cut**, in a straight line from
  `sub_start_yr` 2027 (no range). Faraday is not in `west.sites.soften_delayed`, so planned diversification stays outside the
  recovery limit (`sum` rule, 403-404). It acts only under a cut on `faraday` (R1, R2w, TC, R4). Unit: calendar year.
  Current 2028 | 2029 | 2033, placeholder. Checked 2026-10-22 on 300 draws of the canonical config: low (2028) to high (2033)
  moves West compute in 15 draws under TC (loss at quarter 16 up 0.06 points on average, at most 6.7) and 21 under R4.
- **Observable.** The year by which plans committed before a cut would have moved the stated share of the Faraday-rotator
  (garnet crystal or film) supply of Western transceiver makers from Chinese to non-Chinese sources. Proxies: capacity
  additions with dates at non-Chinese garnet makers (Japan: Granopt, Shin-Etsu; others), qualification of non-Chinese
  isolators by transceiver makers, and the path of China's share of isolator or garnet supply over time.
- **Denominator.** Faraday rotators (or isolators; state which) used in new Western datacom transceivers, by units.
- **As-of.** Plans known at the cut date (the model starts 2027Q1); the answer is a year, 2027-2035.
- **Records, most primary first.** Garnet and isolator makers' filings and investor materials (Shin-Etsu Chemical, Granopt,
  Coherent, Lumentum, Sumitomo Metal Mining); Japan's and China's trade statistics for garnet crystals and isolators; Japanese
  METI economic-security programme awards; industry analysts (secondary).
- **Known traps.** A non-Chinese crystal maker that buys Chinese terbium is upstream-exposed: that is the allied-node loss
  (`node.JP.faraday.upstream` 0.3 | 0.7 | 1), not diversification. `china_share` is the effective share of hardware that
  depends on Chinese supply, sub-tier included, so a Japanese isolator on Chinese terbium still counts against it. Terbium for
  magnets is a different use; isolator-free or integrated designs are `design_out`.

### For Quinn
- Of group A it is the one parameter that moves West compute under the decisions' set TC, and only in about 5% of draws.
  Its value of information (rank 25, 0.035, policy decision mostly) also includes the `west_adjust` copula factor's signal
  (rank correlation -0.66 with `sample.west_adjust.factor`; `conditional_on_factor` holds only `china_soften` fixed), so its
  own share is not known.
