# Definition card: `west.electronics.supply_growth`
Card written 2026-10-22 from `model/west.py:_sites` (lines 210-213, 242-244, 300-308, 329-335, 475-481, 524-528; batched twin
`model/bwest.py` lines 560, 567, 667), `configs/toy.yaml` (lines 71-77, 120-123, 470; `west.sites_p3.in_gate`) and
`params/west.csv:57, 236`.

- **What the model does with it.** The supply capacity of an input per quarter is `ratio x demand0 x (1 + supply_growth)^t`
  (line 475), with `demand0` the input's baseline demand at t=0 and, under `west_supply own_gate` (default), `ratio` the
  input's own `west.electronics.supply_own` (0.45 | 0.7 | 1.2). Electronics is in `west.sites.in_gate`, so its capacity is
  never below what the baseline orders that quarter (the floor, lines 477-480): the baseline is never short of electronics by
  itself, whatever this row. `supply_growth` decides when the input's own path passes that floor, i.e. how much spare
  capacity above the baseline's order exists at each date. Spare is used to catch up a backlog after another input's cut has
  held building (`catchup`), and, under a cut on electronics, is Chinese to the share `spare_china` (0 | 0.3 | 0.8). Unit:
  growth per quarter. Current 0.02 | 0.03 | 0.06, placeholder.
- **Effect.** A real but small channel in the headline (catch-up after TC holds sites through cells or magnets). A
  one-at-a-time probe at central (2026-10-22) moved summed West compute by 0 in the baseline, TC, TCf and R4: at central the
  own path (0.7 of t=0 demand) stays near or under the floor.
- **Observable.** Quarterly growth rate of the supply capacity of server-grade boards, laminate, MLCCs and server power
  supplies available to Western data-centre builders (all origins), from 2027.
- **Denominator.** Capacity at 2027Q1 (the row is a growth rate of capacity, not of demand or shipments).
- **As-of.** 2027-2035.
- **Records, most primary first.** Makers' capacity and capex plans in annual reports and investor days (Murata, Samsung
  Electro-Mechanics, Taiyo Yuden, Yageo for MLCCs; Unimicron, Gold Circuit, TTM, Ibiden for boards and substrates; Nittobo for
  T-glass; Delta for PSUs); Taiwanese MOPS filings; Prismark capacity reports (secondary).
- **Known traps.** Shipment or revenue growth is demand-led and is not capacity growth. Growth of the gate (data-centre
  additions) is a separate row (`west.gate_growth`); what matters here is capacity relative to it. Capacity growth for phones
  and autos is in the same total but may not be server grade.

### For Quinn
- The note ("Used only with model.west_subtier: true") is stale: under `west_mode sites` electronics is always a site input
  (config line 470) and this row is read in every run.
- Under `own_gate` the floor already holds the baseline whole, so the row only sizes spare capacity above the baseline's
  orders; evidence of a supply shortage (the `supply_own` basis, MLCC lead times) bears on `supply_own`, not on this growth.
