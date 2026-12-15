# Definition card: `west.optics_module.design_lag_q`
Card written 2026-10-22 from `model/west.py:_sites` (lines 494-500, 504-509), `model/bwest.py:_sites` (548, 677-684),
`configs/toy.yaml` (`west_design: outside` 126, `west.sites_p3` 817, phase 6 retaliation sets 1209-1218, copula `west_adjust`
1382-1386) and `params/west.csv:287, 302-303`.

- **What the model does with it.** Quarters from the start of a cut on optical modules until
  `west.optics_module.design_out` takes effect: from step `cut_step + design_lag_q` (rounded to steps) the remaining cut and
  any allied-node loss are multiplied by `1 - design_out` (497-498, 508-509), outside the recovery limit (`west_design:
  outside`, 499-500). A step: all of the redesign arrives at once. The cut on modules is in **R4 only**, not in TC, TCf or
  R0, the sets of the plan's decisions. Unit: quarters. Current 4 | 8 | 20; a placeholder copied from
  `west.faraday.design_lag_q`. **With `design_out` central 0 this lag has no effect at the centrals**; it acts only in draws
  with a positive design_out (up to 0.5). Checked 2026-10-22 on 300 draws of the canonical config: low to high moves West
  compute in no draw under TC, and in 34 under R4 (loss at quarter 16 at most 2.3 points higher).
- **Observable (proxies; counterfactual).** Quarters from a loss of Chinese-owned module supply to the first volume deployment
  of a redesigned link (more copper, co-packaged optics with non-Chinese lasers, fewer optical ports) in Western AI
  clusters. Proxies: (a) time from a switch or NIC generation's announcement to volume deployment; (b) qualification cycles
  for a new module or cable type at hyperscalers; (c) past episodes where a supplier dropped out and operators changed link
  media (dates of the loss and of the change).
- **Denominator.** None (a duration). Start event: the actual supply loss, not a policy announcement.
- **As-of.** Episode dates; the lag runs from the cut date (the model starts 2027Q1).
- **Records, most primary first.** Hyperscaler engineering papers and talks (OFC, OCP Global Summit) with deployment dates;
  switch and NIC vendors' product timelines (Broadcom, NVIDIA, Marvell); module and cable makers' earnings calls on
  qualification times (Coherent, Lumentum, Credo); analysts (Cignal AI, LightCounting; secondary).
- **Known traps.** Qualifying a second *source* of the same module is supply response (`alpha`, `resp_lag_q`), not redesign.
  A product announcement is not deployment. Designing a new cluster generation from scratch takes longer than changing link
  media in an existing design.

### For Quinn
- The copied lag is a requalification time for a material inside a component (Faraday rotators); here it stands for
  re-architecting cluster links (copper, co-packaged optics), a different process with different evidence.
- Inert in the decisions' scenarios (R4 only); its value of information (rank 93, 0.018) is borrowed from the `west_adjust`
  copula factor (rank correlation -0.66).
