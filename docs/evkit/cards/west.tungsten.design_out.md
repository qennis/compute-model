# Definition card: `west.tungsten.design_out`
Card written 2026-10-22 from `model/west.py:_sites` (lines 485-500, 501-509; batched twin `model/bwest.py` lines 544, 676-684),
`configs/toy.yaml` (`west.sites_p3.hardware.chips`, line 816; `west_design outside`, line 126; `phase6.retaliation` TC) and
`params/west.csv:149, 166-181, 187, 192, 197, 277-278`. Adopted from the kit draft with corrections (the chips layer's inputs,
the node channel, effect at central).

- **What the model does with it.** Tungsten (contacts, interconnect and WF6 in the fabs that make Western chips) is an input of
  the hardware layer `chips` with hydrogen fluoride (`west_hardware` and `west_inputs p3`, defaults; `essential` 1: a missing
  accelerator costs all its compute). TC cuts it at `retal.TC.depth` (0.1 | 0.9 | 1) and, through `cascade` 1, the Japanese WF6
  makers' Chinese upstream (`node.JP.tungsten.share` 0.2 | 0.5 | 0.8 x `upstream` 0.3 | 0.85 | 0.95). The Chinese share is
  first reduced by `pre_cut` (0.2 | 0.45 | 0.9), the cut by `reroute` (0 | 0.4 | 1) and `alpha`; from `design_lag_q` (4 | 8 | 20
  quarters) after the cut begins the remaining cut and the node loss are multiplied by `1 - design_out` (lines 498, 509),
  outside the recovery limit (`west_design outside`). Step, not ramp; applied to **the loss, not to all use**. Unit: share of the
  unmet tungsten need. Current 0 | 0.3 | 0.8, no source, placeholder. Drawn in the copula group `west_adjust` (`up`).
- **Effect.** Small at central: a one-at-a-time probe (2026-10-22) moved summed West compute by 0 in TC and R4 at both ends
  (at central `pre_cut` and `reroute` leave little to cut). It acts in draws with a low `pre_cut` and `reroute`.
- **Observable (proxies; counterfactual).** Share of tungsten used per wafer (or per accelerator) in the fabs making Western AI
  chips and HBM that could move to other metals (molybdenum, ruthenium, cobalt) within the horizon after a cut, including
  requalification. Proxies: (a) which layers in current leading-edge logic and DRAM still use W (contacts, local interconnect,
  word lines, vias) and which have already moved; (b) tool vendors' Mo and Ru deposition products and fab adoption dates;
  (c) requalification time for a metallisation change at an existing node against a new node; (d) fab responses to the WF6
  shortage after China's tungsten control (Japan's WF6 makers ran about five months on stock, per the `stock_months` note).
- **Denominator.** Tungsten (contained W, or WF6 mass) per unit of new Western AI hardware, all fab uses.
- **As-of.** Process state at the cut date; redesign achievable to 2035.
- **Records, most primary first.** Fab and foundry technical disclosures (IEDM and VLSI Symposium papers by TSMC, Samsung, SK
  hynix, Micron, Intel); equipment makers' product releases and earnings calls (Lam Research, Applied Materials, Tokyo
  Electron) on Mo and Ru metallisation; IRDS roadmap; WF6 makers' disclosures (Kanto Denka, Central Glass, SK specialty,
  Merck/Versum); USGS tungsten data.
- **Known traps.** Moving to Mo at a *new* node is baseline roadmap, not redesign triggered by the cut. Cutting tools and
  carbide are most tungsten demand and irrelevant here. Lower W use per wafer from scaling is not design-out unless it follows
  the cut.

### For Quinn
- The note defines it as "share of this input's use per unit of hardware that is designed out"; the code applies it to the
  unmet loss. Evidence of "x% of W layers can move to Mo/Ru/Co" maps onto the parameter only if those layers are the ones the
  cut leaves short.
- **Decided (2026-10-23, DECISIONS.md D-HC-09, block NT; docs/hillclimb/readings/NT.md):** a definition correction: share of the unmet need, as the code applies it (and the same wording fixed on west.inp, .gallium and .faraday design_out, all on decision paths). Values unchanged.
