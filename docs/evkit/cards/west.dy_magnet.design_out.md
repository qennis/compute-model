# Definition card: `west.dy_magnet.design_out`
Card written 2026-10-22 from `model/west.py:_sites` (lines 485-500, 508-509; batched twin `model/bwest.py` lines 544, 676-684),
`configs/toy.yaml` (`west_design outside`, line 126; `even_rows` `dy_magnet.pre_cut`; `phase6.retaliation` TC) and
`params/west.csv:41, 247, 254-255`. Adopted from the kit draft with corrections (method and grade, the size of its effect).

- **What the model does with it.** `dy_magnet` is a site input (Dy/Tb-grade magnets in cooling motors), cut in TC at
  `retal.TC.depth` (0.1 | 0.9 | 1). The Chinese share it can reach is `china_share` (0 | 0.1 | 0.6: the Dy-grade-dependent
  share of sites x China's Dy/Tb share) less `pre_cut` (0 | 0.1 | 0.5, already withheld). From `design_lag_q` (2 | 6 | 16
  quarters) after the cut begins, the cut left after rerouting and supply response is multiplied by `1 - design_out`
  (line 498), and so is any allied-node loss (line 509; the Japanese node's Dy/Tb upstream is 0.6 | 0.75 | 0.95, cut through
  TC's cascade). Under `west_design outside` (default) it sits outside the recovery limit (line 500). Step, not ramp; applied to
  **the loss the cut leaves, not to all use** (comment, lines 494-495). Unit: share of the unmet magnet need. Current
  0 | 0.7 | 0.95; grade C, transformation of B2-007. Drawn in the copula group `west_adjust` (`up`).
- **Effect.** Small at central: a one-at-a-time probe (2026-10-22) moved summed West compute by 0 in TC and R4 at both ends,
  since at `china_share` 0.1 the Dy cut does not bind. It acts in draws with a high `china_share`.
- **Observable (proxies; counterfactual).** Of the Dy/Tb-grade magnet motors in a Western data-centre site's cooling, the share
  that could be replaced by a qualified Dy-free design (ferrite, induction, Dy-free NdFeB via grain-boundary diffusion,
  synchronous reluctance) within the horizon after a cut. Proxies: (a) catalogue availability of Dy-free or non-PM equivalents
  for each equipment class at the same rating, with efficiency and size penalties; (b) past episodes: how far makers cut Dy per
  magnet or switched motor type after the 2010-11 price spike (Sprecher et al. 2017) and after the 2025 Chinese licensing;
  (c) motor makers' statements of Dy-free product share.
- **Denominator.** The Dy/Tb-dependent magnet need of new Western sites (the part `china_share` counts), by mass or by motor
  count weighted by cooling power.
- **As-of.** The design state at the cut date plus redesign completed within `design_lag_q`; horizon to 2035.
- **Records, most primary first.** Motor and compressor makers' product documentation and press releases on Dy-free lines
  (Danfoss, ebm-papst, Nidec, ABB, Siemens, WEG); magnet makers' disclosures on grain-boundary-diffusion and Dy-free grades
  (Shin-Etsu, Proterial, TDK, VAC); DOE rare-earth permanent magnet supply-chain deep dive (Feb 2022) and DOE motor studies;
  peer-reviewed substitution studies (Sprecher et al. 2017 and successors); auto-industry Dy-reduction episodes as analogues
  only.
- **Known traps.** Dy reduction per magnet (grams) is not redesign of the motor away from Dy-grade magnets; EV traction motors
  are a different temperature class. A product launch is not a qualified, available share. Ferrite already in place is
  exposure, not design-out.

### For Quinn
- The note says "share of a site's rare-earth magnet need"; the code applies it to the unmet loss. These differ unless redesign
  targets exactly the units the cut removed.
- The cited evidence (facility fans are already ferrite) is about **exposure**, the first factor of
  `west.dy_magnet.china_share`, whose note says "0 means Dy-free or ferrite motors suffice". A motor that is already ferrite
  is outside the exposed share; counting it again in design_out double-counts the same fact.
- **Decided (2026-10-23, DECISIONS.md D-HC-09, block NT; docs/hillclimb/readings/NT.md):** a definition correction: the note now says share of the unmet Dy-grade need (as the code applies it) and places the ferrite-fan record with west.dy_magnet.china_share, the exposure row. The row moves decisions in worth_learning.csv (score 0, but read on a decision path), so D-HC-09's 'inert' does not hold for it. Values unchanged: B2-007's range is adopted as it stands, and moving its central needs A/B evidence.
