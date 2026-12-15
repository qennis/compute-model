# Definition card: `west.nd_magnet.design_lag_q`
Card written 2026-10-22 from `model/west.py:_sites` (lines 494-500, 508-509; batched twin `model/bwest.py` lines 548, 676-684),
`configs/toy.yaml` (`west_design outside`, line 126; `phase6.retaliation` TC/TCf/R4) and `params/west.csv:255, 323, 339-340`.
Adopted from the kit draft with corrections (which retaliation cuts it, the cut date, the evidence rows).

- **What the model does with it.** Quarters from the start of a cut on NdFeB magnets beyond the Dy grades (`nd_magnet`, a
  site input: fans, pumps, chillers) until `west.nd_magnet.design_out` (0 | 0.7 | 0.95) takes effect: from step
  `cut_step + design_lag_q` (rounded to steps) the remaining cut and any allied-node loss are multiplied by `1 - design_out`
  (lines 498, 509). A step: all of the redesign arrives at once, outside the recovery limit (`west_design outside`, default,
  line 500). The headline retaliation TC cuts nd_magnet at `retal.TC.depth` (0.1 | 0.9 | 1). Unit: quarters after the cut
  begins (`scenario.cut_start_q`, central 2027Q3). Current 2 | 6 | 16; grade D, transformation of B10-038-c1 and B2-008-c1,
  carried over from `west.dy_magnet.design_lag_q` (whose note cites Dy per magnet falling about half in 12 quarters after
  2010, Sprecher et al. 2017). Drawn in the copula group `west_adjust` (`down`).
- **Effect.** A one-at-a-time probe at central (2026-10-22): summed West compute under TC +0.09% at the low end (2), -2.2% at
  the high end (16); under R4 +2.6% / -5.7%.
- **Observable (proxies; counterfactual).** Quarters from a loss of NdFeB magnet supply to the first volume deliveries of
  redesigned cooling equipment (induction or ferrite-motor fans, pumps, chillers) to Western data-centre sites. Proxies:
  (a) time for fan, pump and chiller makers to ship an existing non-NdFeB variant at volume (catalogue lead times,
  production switch-over announcements); (b) time to certify redesigned equipment (efficiency ratings, AHRI or Eurovent
  listing); (c) dated episodes: makers' responses to the 2010-11 price spike and to the 2025 Chinese licensing
  (announcement to delivery).
- **Denominator.** None (a duration). Name the start event: an actual supply loss, not a policy announcement.
- **As-of.** Episode dates; the lag runs from the cut date.
- **Records, most primary first.** Equipment makers' press releases, product-change notices and earnings calls (ebm-papst,
  Ziehl-Abegg, Danfoss, Trane, Carrier, Johnson Controls, Daikin, Grundfos); certification listings with dates (AHRI,
  Eurovent); trade press on 2025 magnet shortages at motor makers; peer-reviewed substitution studies (Sprecher et al. 2017
  and successors).
- **Known traps.** Automakers' line stoppages in 2025 show the cost of *no* redesign, not its lag. The lead time to deliver an
  already-offered induction product is shorter than the lag to design a new one: say which the evidence measures. Data-centre
  design cycles (site design to commissioning) are longer than equipment switch-overs.

### For Quinn
- The copied evidence measures gradual *Dy per magnet* reduction, a ramp over years; the model reads the lag as the date a whole
  design-out share switches on. A halving over 12 quarters is neither a 6-quarter step nor about non-Dy NdFeB.
- The row's note says nd_magnet "is cut only in the R4 stress test"; since phase 4 the headline TC and TCf cut it. Stale note.
