# Definition card: `west.optics_module.resp_lag_q`
Card written 2026-10-22 from `model/west.py:_sites` (lines 389-393, 487-493, 529-542, 583-596), `model/bwest.py:_sites` (546-547,
675, 704-711), `configs/toy.yaml` (`west_soften_cap: supply` 106, `west_soften_path: typed` 112, `west.sites_p3` 817, phase 6
retaliation sets 1209-1218, copula `west_adjust` 1382-1386) and `params/west.csv:287-304`.

- **What the model does with it.** `optics_module` (datacom optical modules for AI clusters, by owner) is an input of the
  hardware layer `optics` (`west_hardware`, `west_inputs: p3`). Under a cut on it, from `cut_step + resp_lag_q` the cut left
  after `reroute` (0 | 0.2 | 0.6: Thai plants under other ownership or licence) is multiplied by `1 - alpha` (0 | 0.3 | 1;
  492-493), as a step. Under `west_soften_cap: supply` and `west_soften_path: typed`, alpha, outbidding and spare capacity
  together give back at most `k / soften_full_q` of the rerouted loss k quarters in, with the module's own row
  `west.optics_module.soften_full_q` (8 | 12 | 20; 392, 532-542). The cut is in **R4 only** (no Chinese control on modules
  exists), not in TC, TCf or R0, the sets of the plan's decisions (analysis_plan.yaml 148, 155). Unit: quarters. Current
  2 | 6 | 12, a placeholder copied from `west.faraday.resp_lag_q`. Checked 2026-10-22 on 300 draws of the canonical config:
  low to high moves West compute in no draw under TC, and in 5 under R4 (loss at quarter 16 at most 1.8 points higher).
- **Observable (proxies; counterfactual).** Quarters from a loss of Chinese-owned makers' module supply to Western AI
  clusters to the first added deliveries from other makers (Coherent, Lumentum, Fabrinet-built, Broadcom-sourced, Korean
  and Taiwanese makers) beyond what they had planned. Proxies: (a) module qualification times at hyperscalers for a new
  supplier or new plant; (b) lead times to add module assembly lines (equipment, test capacity); (c) past episodes where a
  large module maker dropped out (shortage dates and the dates others' shipments rose).
- **Denominator.** None (a duration). Start event: the actual loss of supply (an order to firms or a control on parts).
- **As-of.** Episode dates; the lag runs from the cut date (the model starts 2027Q1).
- **Records, most primary first.** Module makers' filings and earnings calls on capacity additions and qualification
  (Coherent, Lumentum, Fabrinet, Innolight, Eoptolink); hyperscaler and switch-vendor statements on supplier qualification;
  industry analysts (Cignal AI, LightCounting; secondary).
- **Known traps.** Rerouting via Thai plants of the same Chinese-owned makers is `reroute`. Capacity planned before the cut is
  `sub_cover`. Laser (InP) supply is a separate input (`inp`): a module maker can add assembly lines and still be laser-bound.
  The row it was copied from (Faraday rotators) is a crystal-growth lag, not an assembly lag.

### For Quinn
- Inert in the decisions' scenarios (acts in R4 only); its value of information (rank 56, 0.024) is borrowed from the
  `west_adjust` copula factor (rank correlation -0.67; `conditional_on_factor` holds only `china_soften` fixed).
