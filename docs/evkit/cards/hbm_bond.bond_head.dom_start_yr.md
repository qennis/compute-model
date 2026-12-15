# Definition card: `hbm_bond.bond_head.dom_start_yr`
Card written 2026-10-22 from `model/china.py:part_specs` (lines 102-129), `_parts` (535, 544-551), `_step_cohort` (595), the
baseline's exogenous paths (1013-1014, 1336), `model/bchina.py:_part_static` (1070) and `_parts` (1106-1113), `model/core.py:ramp`
(278-282), `configs/toy.yaml` (`china.parts` bond_head, 756; `model.hbm_kr_sg`, 411; `model.bond_head_vendors`, 418) and
`params/china_hbm.csv:9-13, 19-22, 106, 143-147`.

- **What the model does with it.** The domestic share of the baseline's net need for new bond heads (failures less repairs)
  ramps linearly from `dom_share0` (0) in **`dom_start_yr`** (2027 | 2028 | 2032) to `dom_share_end` (0 | 0 | 1) in
  `dom_end_yr` (2029 | 2031 | 2036) (china.py:535; bchina.py:1070; `ramp`, core.py:278-282). In the baseline run that share
  is supplied domestically and the rest imported (595); a scenario replays the baseline's domestic and import paths
  (1013-1014, 1336) and cuts only the imports (544-551), so a higher domestic share shrinks the import volume a cut can take.
  It is the calendar year the domestic share starts to rise, independent of any cut. Unit: year (decimal year of the grid).
  At central it has **no effect**, because `dom_share_end` is 0 at central; in the sampled draws (PERT on 0 | 0 | 1, mean
  about 1/6) the end share is almost always positive, so it acts in the ensemble. It matters only for heads on a cut lever:
  under `hbm_kr_sg` (default true) and `bond_head_vendors: all` (default), the part is split by the bonders' vendor shares
  (US 0.1, JP 0.15, KR 0.4, SG 0.25 at central; the remainder on no lever, never cut) and each piece follows its vendor's
  lever (china.py:107-121).
- **Observable.** The first year in which domestic makers supply qualified bond heads (bonding heads and tools for
  thermocompression bonders) in volume for the imported TC bonders at China's HBM lines.
- **Denominator.** None (a date). If a share is found instead, its denominator is new bond heads needed per year (net of
  repairs) on imported bonders at China's HBM lines.
- **As-of.** Calendar year; the evidence should date first qualified volume supply, not an announcement.
- **Records, most primary first.** Chinese parts makers' filings and announcements of bond-head qualification at HBM
  customers ("通过验证", "批量供货"), with dates; tender and procurement notices for bond heads or bonder spares (键合头) at
  CXMT and its packaging lines; Hanmi/ASMPT disclosures on their China spares and service business; dated analogues from
  other localised back-end parts.
- **Known traps.** Domestic TC *bonders* (tools: `hbm_bond.A_rel_*`) are not domestic heads for imported bonders; heads for
  domestic bonders do not count (domestic tools carry no modelled parts); the cut-driven response is `alpha` (0 | 0.3 | 1) and
  `delta_q` (2 | 6 | 16), not this; hybrid bonding is not modelled; R&D samples or a lab bonder are not volume supply.

### For Quinn
- Inert at central (end share 0) and inert in scenarios that cut none of the bonders' vendor levers; its value of
  information (rank 33) comes from draws with a positive end share. Collect it only together with `dom_share_end` and
  `dom_end_yr`.
- Start and end years are drawn independently and their ranges overlap (2027-2032 against 2029-2036); where start >= end,
  `ramp` jumps to the end share at the start year (core.py:280-281).
