# Definition card: `west.inp.supply_ratio0`
Card written 2026-10-22 from `model/west.py:_sites` (lines 300-308, 330-338, 475-481), `model/west.py:simulate` (segments,
105-106), `model/bwest.py:_sites` (416-420, 445-450), `configs/toy.yaml` (`west_supply: own_gate` 77, `west_floor: unsourced`
123, `west.sites_p3.in_gate` 811, robustness variants 518-520) and `params/west.csv:113, 199, 213`.

- **What the model does with it.** Supply capacity for InP (indium phosphide substrates and lasers for transceivers) over
  baseline demand at t=0: under `west_supply: common` the capacity path is `west.supply_slack (1 | 1.5 | 2) x supply_ratio0
  x demand0 x (1 + supply_growth)^t` (west.py:303, 475). **Under the default `west_supply: own_gate` it is not read**: InP
  has a `west.inp.supply_own` row, which replaces the product outright (307), and InP is in `west.sites.in_gate`, so its
  capacity is also floored at the baseline's order (477-481). It is read only in the variants `west_supply_common` (and the
  segments block, `west_mode: segments`). Checked 2026-10-22 on 300 draws of the canonical config: low to high (0.4 to 1.2)
  moves West compute in no draw, baseline or cut (TC, R4). Unit: ratio. Current 0.4 | 0.85 | 1.2, judgement (2026-10-11
  research: demand about 30% above supply).
- **Observable.** For InP used in datacom transceivers (lasers, photodiodes): world supply capacity (substrates or laser
  chips, state which) at 2027Q1 over demand at that date. Below 1 means short before any cut.
- **Denominator.** Demand for the same product and stage at the same date, all buyers (data centres are `dc_share` of it).
- **As-of.** 2027Q1 (the model's t=0).
- **Records, most primary first.** Substrate and laser makers' filings and calls on capacity, utilisation and backlog (AXT,
  Sumitomo Electric, JX Advanced Metals, Coherent, Lumentum); customs statistics for InP wafers (HS 3818 / 8541 lines) for
  the flow; industry analysts on laser supply and demand (LightCounting; secondary).
- **Known traps.** A supplier's "demand exceeds supply" is its own order book, not the market's. Substrate capacity, epi
  capacity and laser-chip capacity are different stages; the binding one is wanted. Indium metal supply is upstream and
  usually not binding. This row and `west.inp.supply_own` share one range and one meaning: evidence for one is evidence for
  the other, but only `supply_own` is read by default.

### For Quinn
- The row is not read under the default (`supply_own` replaces it), yet it ranks 10th by value of information (0.050,
  policy decision only; no copula group, rank correlation with the West factor -0.01), while `west.inp.supply_own`, which
  is read, has 0 (rank 408). The value looks like a permutation-floor false positive; it should not be researched as a
  separate target. Researching `west.inp.supply_own` instead is the meaningful version (same observable).
