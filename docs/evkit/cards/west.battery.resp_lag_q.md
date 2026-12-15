# Definition card: `west.battery.resp_lag_q`
Card written 2026-10-22 from `model/west.py:_sites` (lines 485-493, 529-551; batched twin `model/bwest.py` lines 547, 675),
`configs/toy.yaml` (`west.sites_p3`, lines 803-814; `phase6.retaliation` TC, TCf, TC6) and `params/west.csv:18-23, 84`.

- **What the model does with it.** `battery` (lithium cells) is a site input (UPS, `q_site` 0.005 | 0.04 | 0.5) and an input
  of the `solar_storage` power source. The headline retaliation TC cuts it at `retal.TC.depth` (0.1 | 0.9 | 1), cascading to
  the Korean and Japanese cell makers' Chinese upstream (`node.KR.battery.upstream` 0.66 | 0.8 | 0.93). From step
  `cut_step + resp_lag_q` the direct cut left after rerouting is multiplied by `1 - west.battery.alpha` (0 | 0.3 | 1; line 493),
  as a step; the total made up by alpha, outbidding and spare capacity is capped by the common line to `west.soften_full_q`
  (4 | 20 | 60; cells have no row of their own, no flat start). Unit: quarters after the cut begins. Current 2 | 6 | 12, no
  source, placeholder. Drawn in the copula group `west_adjust` (`down`).
- **Effect.** Acts in TC and TCf. A one-at-a-time probe at central (2026-10-22) moved summed West compute by 0: at central the
  UPS alternative (`site_alt` 0.7 after 2 quarters), cell stocks, spare capacity (`supply_own` 1.8, of which Chinese
  `spare_china` 0.9) and moving solar-plus-storage shortfall to grid and gas (`src_flex`) absorb the cut; it matters in draws
  where those are small.
- **Observable.** Quarters from a loss of Chinese lithium-cell supply (LFP for UPS and storage) to US data-centre builders
  until extra non-Chinese cell supply arrives at its sustained level. Proxies: the October 2025 MOFCOM controls on cells and
  anode material (Announcement No. 58, suspended) and the 2023 graphite licensing; US Section 301 tariffs on Chinese non-EV
  lithium batteries (25% from 2026); dates from decision to first ESS-cell output at US and Korean lines converted to LFP
  (LG Energy Solution Michigan, Samsung SDI/StarPlus, SK On, AESC, Tesla Nevada).
- **Denominator.** None (a duration).
- **As-of.** Episodes 2023-2026; the lag runs from the cut date.
- **Records, most primary first.** Cell makers' quarterly reports and conference calls (LGES, Samsung SDI, SK On; Tesla
  10-K); US Census imports by origin (HS 8507.60, monthly); EIA battery storage data; DOE Loan Programs Office notices;
  USTR Section 301 notices; BNEF or Benchmark (secondary).
- **Known traps.** Cells made in Korea, Japan or the US with Chinese graphite or cathode are Chinese upstream (the node rows),
  not a response. Packs and racks are not cells. The UPS fallback to lead-acid or nickel-zinc is `site_alt`, a separate row.
  Capacity announced for EVs is not ESS/UPS supply.

### For Quinn
- The step at `resp_lag_q` and the soften limit's line (`west.soften_full_q`) are two timings of one response: a recovery
  path ("x% back after k quarters") measures the line; only the date extra supply first arrives measures the lag.
