# Definition card: `west.optics_module.sub_end_yr`
Card written 2026-10-22 from `model/west.py:_sites` (lines 261-263, 483-490, 532-538), `model/bwest.py:_sites` (550-551, 568),
`core.ramp` (278-282), `configs/toy.yaml` (`west.sites_p3` 802-818; phase 6 retaliation sets 1209-1218; copula `west_adjust`
1382-1386) and `params/west.csv:287-304`.

- **What the model does with it.** Planned diversification away from Chinese-owned optical-module makers: at each date the
  Chinese share a cut can reach is `china_share x (1 - sub_cover x ramp(year, sub_start_yr, sub_end_yr, 0, 1))` (west.py:483),
  then `x (1 - pre_cut)` (487; no `pre_cut` row for modules, so 0). `sub_end_yr` is the calendar year by which the share
  `sub_cover` (0 | 0.5 | 1) of the Chinese-owned share (`china_share` 0.3 | 0.55 | 0.7) has moved to other makers **without
  any cut**; the ramp starts at `sub_start_yr` 2027 (no range) and is linear. Unit: calendar year. Current 2028 | 2029 | 2033,
  judgement, a row copied from `west.faraday.sub_end_yr`. `optics_module` is an input of the hardware layer `optics`
  (`west_hardware: true`, `west_inputs: p3`); it is not in `west.sites.soften_delayed`, so under `west_sub_budget: limit`
  planned diversification stays outside the recovery limit (the `sum` rule, 403-404, 538). The Chinese share is read only
  under a cut on `optics_module`, which is in **R4 only** (the stress test; no Chinese control on modules exists). It is not
  in TC, TCf or R0, the sets the plan's decisions use (analysis_plan.yaml 148, 155), so it does not act on the ranked
  decisions. Checked 2026-10-22 on 300 draws of the canonical config: low to high moves West compute in no draw under TC,
  and in 58 of 300 under R4 (loss at quarter 16 up by 0.22 points on average, at most 7.3).
- **Observable.** The year at which plans already committed before a cut would have moved the stated share of the West's
  datacom optical-module supply for AI clusters from Chinese-owned makers to other makers. Proxies: financed capacity of
  non-Chinese-owned makers and contract assemblers with in-service dates; hyperscalers' second-source qualifications with
  dates; market-share series by owner over time (fit the end year of the path).
- **Denominator.** For the share being ramped: Western datacom optical modules for AI clusters, by units or by value (state
  which), all owners.
- **As-of.** Plans as known at the cut date (the model starts 2027Q1); the answer is a year, 2027-2035.
- **Records, most primary first.** Filings and capex disclosures of non-Chinese makers and assemblers (Coherent, Lumentum,
  Fabrinet: 10-K, 20-F, earnings calls) and of Chinese-owned makers (Innolight, Eoptolink: A-share annual reports give
  revenue by region and plant location); hyperscaler supplier announcements; market-share series by owner (Cignal AI,
  LightCounting; secondary, state the method).
- **Known traps.** `china_share` here is by **ownership**, not origin: Chinese-owned makers assembling in Thailand lower the
  made-in-China customs share (2.9%) but not this share. Announced capacity is not shipped share. A shift to co-packaged
  optics, linear-drive optics or copper is `design_out` (or a change in use per unit), not diversification. Faraday rotators
  (the row it was copied from) are a different product with a different supplier base.

### For Quinn
- Inert in the decisions' scenarios (TC, TCf, R0); it acts only in R4. Its value of information (rank 7, 0.052) comes
  from the `west_adjust` copula: its draws track `sample.west_adjust.factor` (rank correlation -0.66 in the canonical run's
  draws), and `conditional_on_factor` holds only `china_soften` fixed. Researching it cannot change the ranked decisions;
  holding `west_adjust` fixed too (as phase 8 did for `china_soften`) would show which of its members carry the signal.
