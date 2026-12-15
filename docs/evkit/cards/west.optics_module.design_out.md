# Definition card: `west.optics_module.design_out`
Card written 2026-10-22 from `model/west.py:_sites` (lines 450-452, 494-500, 504-509, 583-596), `model/bwest.py:_sites` (544, 548,
677-684), `configs/toy.yaml` (`west_hardware: true` 70, `west_design: outside` 126, `west_inputs: p3` 278, `west.sites_p3` 817,
phase 6 retaliation sets 1209-1218, copula `west_adjust` 1382-1386) and `params/west.csv:150, 205, 287, 302-303`.

- **What the model does with it.** `optics_module` is an input of the hardware layer `optics` (`west_hardware`, default;
  `west_inputs: p3`), cut only in **R4** (no Chinese control on modules exists; not in TC, TCf or R0, the sets of the plan's
  decisions). From `design_lag_q` (4 | 8 | 20 quarters) after the cut begins, the cut remaining after rerouting and supply
  response is multiplied by `1 - design_out` (498), outside the recovery limit under `west_design: outside` (499-500). A step,
  not a ramp; applied to the loss, not to all use. A short optics layer costs `west.hw.optics.essential` (0.2 | 0.6 | 1) of
  compute per unit missing (451-452). Unit: share of the unmet module need. Current 0 | 0 | 0.5 (grade C, B10); **at the
  central (0) it has no effect**, and neither does `design_lag_q`. Checked 2026-10-22 on 300 draws of the canonical config:
  low to high moves West compute in no draw under TC, and in 24 under R4 (loss at quarter 16 at most 2.2 points lower).
- **Observable (proxies; counterfactual).** The share of optical-module need in Western AI clusters that buyers could remove,
  after a cut on Chinese-owned makers, by redesigning links: copper (DAC, AEC) for more in-rack and adjacent-rack links,
  co-packaged optics with non-Chinese external laser sources, topologies with fewer optical ports. Proxies: (a) the reach
  split of cluster links (the share short enough for copper); (b) availability and qualification time of CPO switches with
  non-Chinese laser sources; (c) past episodes of operators switching link media under shortage.
- **Denominator.** Optical-module need (units or ports; state which) per unit of new Western AI hardware.
- **As-of.** Cluster designs at the cut date; redesign achievable within the horizon (to 2035).
- **Records, most primary first.** Hyperscaler and operator network-architecture disclosures (OFC, Hot Interconnects, SIGCOMM
  papers; OCP specifications); switch vendors' CPO availability with dates (Broadcom, NVIDIA); module and cable makers'
  filings on the copper and optics mix (Credo for AEC; Coherent, Lumentum); analysts (Cignal AI, LightCounting; secondary).
- **Known traps.** CPO removes the pluggable but still needs lasers and fibre attach, possibly from the same Chinese-owned
  makers. Moving assembly out of China is rerouting or ownership, not design-out. A baseline forecast of CPO share is not a
  response to a cut. Share of ports is not share of module value.

### For Quinn
- The cited B10 evidence (0.1-0.5 of pluggable demand on co-packaged or linear-drive optics or copper by 2030) is a
  **baseline technology shift** that happens with or without a cut: a change in modules per unit of hardware over time (like
  `west.inp.q_growth`), not a cut-triggered redesign. Linear-drive (LPO) modules are still pluggable modules from the same
  makers, so they are not design-out of this input.
- Inert in the decisions' scenarios (R4 only); its value of information (rank 137, 0.010, claims decision only) is borrowed
  from the `west_adjust` copula factor (rank correlation 0.64).
