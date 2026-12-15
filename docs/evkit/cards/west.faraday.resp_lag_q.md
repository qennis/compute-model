# Definition card: `west.faraday.resp_lag_q`
Card written 2026-10-22 from `model/west.py:_sites` (lines 389-393, 487-493, 529-542), `model/bwest.py:_sites` (546-547, 675,
704-711), `configs/toy.yaml` (`west_soften_cap: supply` 106, `west_soften_path: typed` 112, phase 6 TC 1209, copula
`west_adjust` 1382-1386) and `params/west.csv:152-165, 182, 186, 245`.

- **What the model does with it.** Faraday rotators (terbium-garnet crystals in transceiver isolators) are an input of the
  hardware layer `optics`. Under a cut on `faraday` (R1, R2w, TC, R4), from `cut_step + resp_lag_q` the cut left after
  `pre_cut` (0 | 0.4 | 0.9) and `reroute` (0 | 0.2 | 0.8) is multiplied by `1 - alpha` (alpha 0 | 0.3 | 1; 492-493): the lag
  before other suppliers' added output starts replacing lost Chinese supply. A step: all of alpha arrives at once. Under
  `west_soften_cap: supply` (default) alpha, outbidding and spare capacity together give back at most `k / soften_full_q` of
  the rerouted loss k quarters in (faraday has no own `soften_full_q` row, so the common 4 | 20 | 60 and a straight line;
  532-542). Unit: quarters. Current 2 | 6 | 12, no source. Checked 2026-10-22 on 300 draws of the canonical config: low to
  high moves West compute in no draw under TC and in 1 under R4 (by under 0.001 points), consistent with the recovery limit
  holding the response below alpha in those quarters.
- **Observable (proxies; counterfactual).** Quarters from the start of a Chinese cut on terbium (or on garnet crystals) to the
  first added deliveries of Faraday rotators from non-Chinese makers to Western transceiver makers. Proxies: (a) the 2025-26
  episode after MOFCOM Announcement 18 (terbium): dates of the cut and of the first reported added output or new contracts at
  Japanese or other garnet makers; (b) crystal-growth plant and furnace lead times; (c) supplier qualification times at
  transceiver makers.
- **Denominator.** None (a duration). Start event: the actual supply loss.
- **As-of.** Episode dates; the lag runs from the cut date (the model starts 2027Q1).
- **Records, most primary first.** Garnet and isolator makers' filings and calls (Shin-Etsu Chemical, Granopt, Sumitomo Metal
  Mining, Coherent); customs data for terbium compounds and garnet crystals (China exports, Japan and US imports); METI and US
  DoD awards for terbium or garnet capacity; trade press (secondary).
- **Known traps.** Rerouted Chinese terbium (`reroute`) or stocks drawn down (`stock_months`) are not response. Capacity
  planned before the cut is `sub_cover`. Time to an announcement is not time to deliveries. Magnet makers' terbium response
  is a different market.

### For Quinn
- Inert in 300 draws of TC; its value of information (rank 61, 0.022) is borrowed from the `west_adjust` copula factor (rank
  correlation -0.67), as for the other group members (`conditional_on_factor` holds only `china_soften` fixed).
