# Definition card: `hbm_depo.depo_kit.k`
Card written 2026-10-22 from `model/china.py:part_specs` (lines 102-129), `_parts` (565-566), `_step_cohort` (577-614),
`model/bchina.py:_part_static` (1083), `model/core.py:weibull_bins` (290-305) and `initial_ages` (308-319), `configs/toy.yaml`
(`china.parts` depo_kit, 754, `follow_vendors`; `china.groups.hbm_depo`, 689) and `params/china_hbm.csv:29-33, 39-42, 105, 138-142`.

- **What the model does with it.** Weibull shape of the service life of the deposition/plating wear kit (part `depo_kit`)
  of the Western HBM deposition tools (TSV liner/seed deposition, Cu fill): with the mean life `mean_yr` (1 | 2 | 4 years),
  `k` sets each age bin's chance of failing in a quarter (`weibull_bins`, core.py:290-305; china.py:565; bchina.py:1083) and
  the age profile of the kits installed at t=0, each the younger of its tool's age and a draw from the stationary age
  distribution (`initial_ages`, core.py:308-319). k = 1 gives a constant failure rate (no wear-out); higher k bunches
  replacements near the mean life, so after a cut on the part's lever the timing of the replacement wave that stock,
  repairs and domestic supply must cover depends on k. The part follows its tools' vendors (US and JP shares of the group,
  B21; the remainder on no lever). Unit: dimensionless. Current 1 | 2 | 4, judgement, no evidence row (note: "Placeholder;
  own row so Morris reports it separately. No ledger or search value."). It acts at central.
- **Observable.** The spread of service lives of the kit, at China's HBM deposition and plating tools: e.g. the
  coefficient of variation of time between replacements, which maps one-to-one onto k (CV about 1.0 at k = 1, 0.52 at
  k = 2, 0.28 at k = 4), or a replacement interval stated as a mean and a range. Population: liner/seed PVD and ECP tools
  on TSV/HBM lines.
- **Denominator.** None (a shape parameter); if a CV is found, it is the standard deviation of kit life over its mean.
- **As-of.** Current practice (2025-2027); maintenance schedules change little.
- **Records, most primary first.** OEM preventive-maintenance schedules and kit specifications (Applied Materials, Lam
  process kits, ACM Research plating-cell parts) giving replacement by RF-kWh, wafer count or calendar time; parts-cleaning
  and refurbishment providers' disclosures (kit cycle times); fab maintenance or procurement records with quantities per
  year per tool; reliability literature (SEMI E10 data, conference papers on PVD shield and ECP anode life).
- **Known traps.** Mean life (`mean_yr`) is a different row; a stated PM interval gives the mean, not the spread, unless the
  spread of actual replacements is also given; replacement on a fixed schedule is nearly deterministic (CV near 0, k well
  above 4), while unplanned failures of the same kit are not; kits of front-end PVD/CVD tools are analogues, not the
  population.

### For Quinn
- "Kit" mixes scheduled replacement (process shields, anodes: replaced on a usage count, near-deterministic) and random
  failure; the model treats every replacement as a Weibull failure at full use. If the kit is replaced on a schedule, the
  right k lies above the range's top (4); the range covers only failure-like behaviour.
- **Decided (2026-10-23, DECISIONS.md D-HC-09, block NT; docs/hillclimb/readings/NT.md):** a definition correction: k is the shape of forced replacement (what governs demand after a cut, when a fab short of kits does not replace on schedule), not of the PM schedule, so the 1-4 range stands. Values unchanged. The t=0 age profile uses the same shape (scheduled practice would give a flatter one): recorded, not changed.
