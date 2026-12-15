# Definition card: `west.germanium.design_out`
Card written 2026-10-22 from `model/west.py:_sites` (lines 483-500, 504-509, 529-542), `model/bwest.py:_sites` (544, 548, 677-684),
`configs/toy.yaml` (`west_design: outside` 126, `west.sites_p3` 813 and 817, phase 6 TC 1209) and `params/west.csv:135-148,
185, 190, 195, 207, 251`.

- **What the model does with it.** Germanium (GeCl4, the dopant of Ge-doped silica fibre) is an input of the hardware layer
  `optics` (`west_hardware`, default). Under a cut on germanium (TC, R1, R2w, R4) the Chinese share is first reduced by
  `pre_cut` (0.4 | 0.8 | 0.97, already withheld; 487), the cut by `reroute` (0 | 0.2 | 1; 490), then `alpha` after
  `resp_lag_q` (492-493). From `design_lag_q` (4 | 8 | 20 quarters) after the cut begins, the remaining cut **and** any loss
  through allied suppliers' Chinese upstream (`west_nodes`, 508-509) are multiplied by `1 - design_out` (498), outside the
  recovery limit (`west_design: outside`, 499-500). A step, not a ramp; applied to **the loss, not to all use**. Unit: share
  of the unmet germanium need. Current 0 | 0.3 | 0.8, judgement, no source. Checked 2026-10-22 on 300 draws of the canonical
  config: low to high moves West compute in **no draw** under TC or R4 (germanium's loss does not limit the optics layer in
  those draws, with most of the Chinese share already withheld by `pre_cut`).
- **Observable (proxies; counterfactual).** Of the germanium used per unit of new Western AI hardware (chiefly Ge-doped fibre
  in cluster cabling and transceiver pigtails), the share that could move to germanium-free fibre (pure-silica core with
  fluorine-doped cladding; phosphorus-doped) after a cut. Proxies: (a) existence and qualification of Ge-free fibre types for
  data-centre single-mode and multimode links (ITU-T G.652/G.657, OM3/OM4 equivalents); (b) fibre makers' capacity for them;
  (c) what fibre makers did after the 2023 and 2024 controls (switched dopant, or bought elsewhere).
- **Denominator.** Germanium content per unit of new Western AI hardware (mass), all fibre and optics uses in that layer.
- **As-of.** The cut date (the model starts 2027Q1); redesign achievable within the horizon (to 2035).
- **Records, most primary first.** Fibre makers' datasheets, annual reports and capacity statements (Corning, Prysmian,
  Fujikura, Sumitomo Electric, Furukawa/OFS, YOFC) on pure-silica-core products; ITU-T and IEC fibre standards; USGS Mineral
  Commodity Summaries (germanium end-use split, fibre share); peer-reviewed or industry papers on fluorine-doped fibre for
  data centres.
- **Known traps.** Germanium in infrared optics, satellite solar cells or SiGe chips is a different use. Recycling of
  fibre-production scrap is supply, not design-out. Undersea pure-silica-core fibre exists for loss reasons; its existence is
  not capacity at data-centre volumes. Planned diversification (`sub_cover`) and response (`alpha`) are separate rows.

### For Quinn
- The note defines it as the "share of this input's use per unit of hardware that is designed out"; the code applies it to
  the unmet loss (and to the allied-node loss). Evidence that "x% of use can be Ge-free" maps onto it only if the Ge-free
  designs replace exactly the supply the cut removed.
- Inert in 300 draws of TC and R4; its value of information (rank 14, 0.047) comes from the `west_adjust` copula (rank
  correlation with `sample.west_adjust.factor` 0.68 in the canonical run's draws; `conditional_on_factor` holds only
  `china_soften` fixed).
