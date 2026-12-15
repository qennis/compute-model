# Definition card: `west.src_flex_lag_q`
Card written 2026-10-22 from `model/west.py:_sites` (lines 263-265, 279-281, 299, 359, 557-583; batched twin
`model/bwest.py` lines 373, 415, 749, 762-765), `configs/toy.yaml` (`west.sites_p3`, lines 803-810) and `params/west.csv:61-65`.

- **What the model does with it.** West power comes from three sources sharing the non-China gate by weight: `grid`
  ([redacted range]), `gas` ([redacted range]) and `solar_storage` ([redacted range]). Only `solar_storage` has inputs
  (cells, PV); grid and gas have none (`west_grid_inputs` and `west_gas_inputs` off), so they are the "free" sources (line 265).
  When an input leaves a source short in a step, the share `west.src_flex` ([redacted range]) of that step's unbuilt gate (not the
  backlog) is taken off the source's plan and, `src_flex_lag_q` quarters later (rounded to steps), added to the free sources'
  plan and built at once, split by their gate weights, with no input or capacity check (lines 570-573, 581-583). Unit:
  quarters. Current [redacted range] no source, placeholder. Not in a copula group.
- **Effect.** Acts under TC and TCf (cells are cut, so solar-plus-storage falls short); not in the baseline. A one-at-a-time
  probe at central (2026-10-22): summed West compute under TC +0. [redacted: range reference]  [redacted: range reference]  `src_flex`
  itself -0.67% / +0.46%.
- **Observable.** Quarters between a shortfall in solar-plus-storage power for new data-centre load and the start of
  replacement power from the grid or on-site gas for the same load. Proxies: lead times for the gas options a builder turns to
  (aeroderivative and reciprocating-engine sets, 12-24 months; large frame turbines, years of backlog), for fuel cells, and for
  a larger grid connection (utility large-load tariffs and interconnection studies); dated cases of a data-centre project
  switching power source after a storage or module shortfall.
- **Denominator.** None (a duration). The share moved is `src_flex`, a separate row.
- **As-of.** 2025-2027 lead times, for switches after the cut date.
- **Records, most primary first.** Turbine and engine makers' order and backlog disclosures (GE Vernova, Siemens Energy,
  Mitsubishi Power, Caterpillar, Wärtsilä, Bloom Energy 10-K); utility large-load tariff filings and integrated resource plans
  at state commissions; FERC and ISO interconnection-queue data; LBNL "Queued Up" (secondary but data-based); developers'
  8-Ks and project filings that report a change of power source.
- **Known traps.** A queue time for a *new* interconnection or a new frame turbine is the time to add capacity from scratch,
  not the time to divert power already coming. Time to energise a site on its planned source is the gate, not this. Behind-
  the-meter gas that was planned from the start is baseline, not a switch.

### For Quinn
- The note's reasoning ("turbine and interconnection queues argue for long") treats grid and gas as capacity that must be
  built, but the model adds the moved share on top of their gate with no check, and their limits "sit in the gate" (config,
  line 773). If queues are what bind grid and gas, a switch adds nothing at any lag (`src_flex` near 0); a long lag with a
  large `src_flex` is a different claim (power exists but is slow to divert). The two rows should be read together: evidence
  on queue length bears on `src_flex` as much as on this lag.
- **Decided (2026-10-23, DECISIONS.md D-HC-09, block NT; docs/hillclimb/readings/NT.md):** a definition correction: the lag is the whole delay to energise replacement power for the moved share (the model builds it with no capacity check); queues that stop grid and gas from making up the shortfall belong to west.src_flex. Values unchanged.
