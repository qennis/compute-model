# Definition card: `west.yttrium.design_lag_q`
Card written 2026-10-22 from `model/west.py:_sites` (lines 266-271, 494-500), `model/bwest.py:_sites` (548, 677-680),
`configs/toy.yaml` (`west_gas_inputs: false` 95-96, `west_design: outside` 126, `west.sites_p3.source_inputs` 808-810),
`docs/RUNLOG.md:970` and `params/west.csv:217-235`.

- **What the model does with it.** Yttrium (thermal-barrier coatings on gas-turbine blades) is an input only under the trial
  flag `west_gas_inputs` (**off by default and in the canonical run**): then the share `west.src.gas.input_dep` (0.3 | 0.6 |
  1) of new gas power needs it. Quarters from the start of a cut on yttrium until `west.yttrium.design_out` (0 | 0.3 | 0.8;
  alternative coatings) takes effect, as a step: from `cut_step + design_lag_q` the remaining cut is multiplied by
  `1 - design_out` (497-498), outside the recovery limit (`west_design: outside`, 499-500). Under the flag a cut is first
  reduced by `pre_cut` (0.3 | 0.7 | 0.95, already withheld) and `reroute` (0 | 0.3 | 0.8). **No retaliation set names
  yttrium**, so the row is not read in any run of the canonical configuration; RUNLOG (970) records the input as inert unless
  yttrium is added to a set (a scenario change, Quinn's call). Unit: quarters. Current 4 | 8 | 16, placeholder.
- **Observable (proxies; counterfactual).** Quarters from a loss of yttrium (yttria, YSZ powder) supply to the first certified
  hot-section parts with an alternative barrier coating (other rare-earth zirconates, gadolinia- or ytterbia-stabilised
  zirconia) shipping in new gas turbines for Western data-centre power. Proxies: (a) turbine makers' statements on evaluating
  or qualifying alternative coatings, with dates (GE Vernova says it is evaluating them); (b) qualification times for coating
  changes in aero-engine and industrial turbines; (c) the 2025-26 episode after MOFCOM Announcement 18: the dates of supply
  loss and of any coating change.
- **Denominator.** None (a duration). Start event: the actual supply loss, not a policy announcement.
- **As-of.** Episode dates; the lag runs from the cut date (the model starts 2027Q1).
- **Records, most primary first.** Turbine makers' filings and earnings calls (GE Vernova, Siemens Energy, Mitsubishi Power);
  thermal-spray powder and coating suppliers' disclosures; peer-reviewed thermal-barrier-coating literature on alternative
  stabilisers and their qualification; US government stockpile or procurement notices for yttrium.
- **Known traps.** An alternative stabiliser that is itself a Chinese-sourced rare earth (gadolinium, ytterbium) does not
  design out Chinese exposure. A laboratory coating is not a certified part. Yttrium in phosphors, lasers or chamber coatings
  is a different use.

### For Quinn
- Not read in the canonical run; its value of information (rank 151, 0.009, claims decision only) is borrowed from the
  `west_adjust` copula factor (rank correlation -0.68); see `west.yttrium.sub_cover`.
