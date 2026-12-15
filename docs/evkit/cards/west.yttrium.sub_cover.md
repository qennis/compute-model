# Definition card: `west.yttrium.sub_cover`
Card written 2026-10-22 from `model/west.py:_sites` (lines 266-271, 483), `model/bwest.py:_sites` (374, 550-551, 568),
`configs/toy.yaml` (`west_gas_inputs: false` 95-96, variant `west_grid_gas_inputs` 636, `west.sites_p3.source_inputs` 808-810,
retaliation sets 830-831 and 1209-1218, copula `west_adjust` 1382-1386), `docs/RUNLOG.md:970, 1281` and `params/west.csv:217-235`.

- **What the model does with it.** Yttrium (yttria-stabilised zirconia thermal-barrier coatings on gas-turbine blades) is an
  input only under the trial flag `west_gas_inputs` (**off by default and in the canonical run**): then the share
  `west.src.gas.input_dep` (0.3 | 0.6 | 1) of new gas power needs it (266-271). Under the flag, `sub_cover` is the share of
  the Chinese share (`china_share` 0.5 | 0.9 | 1) moved to non-Chinese supply by plans made before any cut, reached in a
  straight line from `sub_start_yr` (2028, no range) to `sub_end_yr` (2029 | 2030 | 2034): `china_share x (1 - sub_cover x
  ramp(...))` (483). It acts only under a cut on yttrium, and **no retaliation set in the config names yttrium** (none of
  `scenarios`, phase 2, 4, 5, 6); RUNLOG (970, 1281) records the input as inert unless yttrium is added to a set, a scenario
  change and so Quinn's call. Checked 2026-10-22 on 300 draws of the canonical config: low to high moves West compute in no
  draw (TC, R4). Unit: share of the Chinese share. Current 0 | 0.5 | 1, placeholder.
- **Observable.** Of the yttrium oxide (and YSZ powder) that Western gas-turbine makers draw from Chinese supply at 2027Q1, the
  share that non-Chinese supply already committed (financed separation and refining projects, offtake contracts) will
  replace, and by when.
- **Denominator.** Western turbine makers' yttrium use for coatings, by mass of Y2O3, at 2027Q1.
- **As-of.** Plans known at 2027Q1; the share reached by `sub_end_yr`.
- **Records, most primary first.** Rare-earth separation projects outside China with yttrium output and dates (Lynas, Energy
  Fuels, Neo Performance, Iluka, USA Rare Earth: filings and announcements); US DoD and DOE awards for yttrium supply; USGS
  Mineral Commodity Summaries (yttrium: sources, import shares); turbine makers' statements on supply contracts (GE Vernova,
  Siemens Energy, Mitsubishi Power).
- **Known traps.** Heavy rare-earth projects that do not separate yttrium are not supply of it. A stockpile (GE Vernova's
  with the US government) is `stock_months`, not diversification. Yttrium for phosphors, ceramics or chamber coatings is a
  different market (`dc_share` 0.005 | 0.03 | 0.15 is turbines' share).

### For Quinn
- Not read in the canonical run, yet ranked 24th by value of information (0.036, both decisions above noise): its draws
  track `sample.west_adjust.factor` (rank correlation 0.68), whose signal comes from the members that are read, and
  `conditional_on_factor` holds only `china_soften` fixed. The same holds for `west.yttrium.alpha` (rank 70) and
  `west.yttrium.design_lag_q` (151). The ranking should not send research here unless yttrium enters a retaliation set.
