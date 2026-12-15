# Definition card: `west.yttrium.alpha`
Card written 2026-10-22 from `model/west.py:_sites` (lines 266-271, 487-493, 529-542), `model/bwest.py:_sites` (546-547, 675),
`configs/toy.yaml` (`west_gas_inputs: false` 95-96, `west_soften_cap: supply` 106, `west.sites_p3.source_inputs` 808-810,
copula `west_adjust` 1382-1386), `docs/RUNLOG.md:970` and `params/west.csv:217-235, 245`.

- **What the model does with it.** Under the trial flag `west_gas_inputs` (**off by default and in the canonical run**) the
  share `west.src.gas.input_dep` of new gas power needs yttrium for turbine-blade coatings. Under a cut on yttrium, from
  `resp_lag_q` (4 | 8 | 14 quarters) after the cut begins, the cut left after `pre_cut` (0.3 | 0.7 | 0.95) and `reroute`
  (0 | 0.3 | 0.8) is multiplied by `1 - alpha` (492-493): the share of the lost Chinese supply that other suppliers replace.
  Under `west_soften_cap: supply` the response, outbidding and spare capacity together make up at most `k / soften_full_q`
  of the rerouted loss k quarters in (common row 4 | 20 | 60; yttrium has no own row), so alpha bites only above that line
  (532-542). **No retaliation set names yttrium**, so the row is not read in any run of the canonical configuration (RUNLOG
  970). Checked 2026-10-22 on 300 draws: low to high moves West compute in no draw (TC, R4). Unit: share. Current 0 | 0.3 | 1,
  placeholder.
- **Observable (proxies; counterfactual).** After a Chinese cut on yttrium, the share of the lost Chinese yttrium oxide supply
  to Western turbine and coating makers that non-Chinese producers replace by new output (not already planned). Proxies:
  (a) the 2025-26 episode after MOFCOM Announcement 18: non-Chinese yttrium output and exports to the US and Japan before and
  after, against the Chinese shortfall; (b) restart or expansion lead times at non-Chinese separation plants.
- **Denominator.** The Chinese yttrium supply the cut removed from Western buyers (after rerouting), by mass of Y2O3.
- **As-of.** Measured `resp_lag_q` after the cut start; the episode's dates.
- **Records, most primary first.** Customs data: China's yttrium oxide exports by destination, US and Japanese imports by
  origin (HS 2846.90); producers' filings (Lynas, Energy Fuels, Neo Performance); USGS Mineral Commodity Summaries; trade
  press with tonnages (secondary).
- **Known traps.** Rerouting through third countries is `reroute`, and supply withheld before the cut is `pre_cut`; neither is
  response. Planned projects that would have come anyway are `sub_cover`. Price spikes are not volumes.

### For Quinn
- Not read in the canonical run, yet ranked 70th by value of information (0.021): borrowed from the `west_adjust` copula
  factor (rank correlation 0.65); see `west.yttrium.sub_cover`.
