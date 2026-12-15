# Definition card: `west.nd_magnet.design_out`
Card written 2026-10-22 from `model/west.py:_sites` (lines 494-500, 508-511; batched twin `model/bwest.py` lines 544, 676-684),
`configs/toy.yaml` (`west_design outside`, line 126; `phase6.retaliation` TC/TCf/R4) and `params/west.csv:254, 323, 339-341`.
Adopted from the kit draft with corrections (which retaliation cuts it, evidence rows, effect at central).

- **What the model does with it.** `nd_magnet` (site input: NdFeB magnets beyond the Dy grades in fans, pumps, chillers) is
  cut in the headline TC and TCf at `retal.TC.depth` (0.1 | 0.9 | 1), and in R4. The Chinese share it reaches is `china_share`
  (0.05 | 0.35 | 0.8: sites that need such magnets x the Chinese share of them, `origin_share` 0.6 | 0.85 | 0.95). From
  `west.nd_magnet.design_lag_q` (2 | 6 | 16 quarters) after the cut begins, the cut remaining after rerouting and supply response
  is multiplied by `1 - design_out` (line 498), outside the recovery limit under `west_design outside` (default, line 500).
  Step, not ramp; applied to **the loss the cut leaves, not to all use** (lines 494-495). Unit: share of the unmet magnet need.
  Current 0 | 0.7 | 0.95; grade C, bounding (B10-039-c1: 0 | 0.7 | 0.95 after the census lowered its low end from 0.5; B2-007,
  the Dy row it was copied from). Drawn in the copula group `west_adjust` (`up`).
- **Effect.** A one-at-a-time probe at central (2026-10-22): summed West compute under TC -3.1% at the low end (0), +0.02% at
  the high end (0.95); under R4 -7.6% / +2.6%. Among the group-B West rows it is the one the headline is most sensitive to at
  central, though it ranks only 174 in the value-of-information list.
- **Observable (proxies; counterfactual).** Of the NdFeB permanent-magnet motors in a new Western site's cooling, the share that
  could be replaced within the horizon after a cut by qualified non-NdFeB designs (induction motors, ferrite PM, synchronous
  reluctance, belt or AC fans) at an accepted efficiency penalty. Proxies: (a) per equipment class, whether a non-NdFeB variant
  exists at the same rating and its efficiency and footprint penalty (efficiency-standard compliance, e.g. fan and motor
  efficiency classes, is the binding constraint to check); (b) the share of the installed base still on induction motors (a
  revealed alternative); (c) episodes after the 2010-11 spike and the 2025 licensing.
- **Denominator.** Non-Dy NdFeB magnet need of new Western sites' cooling (mass, or motor count weighted by power).
- **As-of.** Design state at the cut date; redesign achievable to 2035.
- **Records, most primary first.** Equipment catalogues and datasheets (ebm-papst, Ziehl-Abegg, Danfoss, Trane, Carrier, Johnson
  Controls, Daikin, Grundfos, WEG, ABB, Nidec) giving motor technology and efficiency per model; efficiency regulations (DOE,
  EU ecodesign) that may forbid the induction fallback; DOE motor and magnet studies; peer-reviewed substitution literature
  (Sprecher et al. 2017 and successors).
- **Known traps.** Dy-free NdFeB is still NdFeB (no design-out of this input). Ferrite in a different product (home HVAC) is not
  data-centre redesign. A redesign that raises energy use may break efficiency rules or a site's power budget, which caps it.
  Exposure (sites that never used NdFeB) is not design-out.

### For Quinn
- Copied from the Dy-grade row, whose evidence (ferrite fans, induction chillers, little Dy in drives) is about Dy; non-Dy
  NdFeB is a different, larger use (EC fans, PM chillers) with different alternatives.
- It overlaps the first factor of `west.nd_magnet.china_share` ("sites whose cooling needs NdFeB"): if that factor already
  excludes sites that could use ferrite or induction motors, design_out must be read as redesign of the rest only.
- The row's note says nd_magnet "is cut only in the R4 stress test"; since phase 4 TC and TCf cut it. Stale note.
- **Decided (2026-10-23, DECISIONS.md D-HC-09, block NT; docs/hillclimb/readings/NT.md):** a definition correction: share of the unmet NdFeB need; the copied records' scope (Dy-grade only) and the overlap with china_share's first factor stated in the note; the stale 'cut only in R4' corrected. Values unchanged.
