# Definition card: `litho.light_src.delta_q`
Card written 2026-10-22 (from the kit's draft, checked against the current code) from `model/china.py:_parts` (lines 544-551),
`model/bchina.py:_parts` (1106-1113), `model/core.py:lagged` (285-287), `configs/toy.yaml` (`china.parts` light_src_us /
light_src_jp, 734-737; `stochastic` group `china_soften`, 1387-1394) and `params/china_litho.csv:13-26, 54-55, 67`.

- **What the model does with it.** When a cut on a light source's lever (Cymer: US, fleet share `us_share` 0.15 | 0.3 | 0.9;
  Gigaphoton: JP, the rest) creates an import shortfall of light-source parts (excimer laser chambers/modules for the Western
  scanners), extra domestic supply replaces `alpha` (0 | 0.3 | 1) x the shortfall, **delayed by `delta_q` quarters**:
  `a_path = a_baseline + alpha * lagged(shortfall, delta_q)` (china.py:551; bchina.py:1113), the shortfall being the
  baseline's import path x the cut x the share not already cut (546). So it is the lag between the imports stopping and
  the domestic substitute supply responding, in whole quarters; it moves with China's other response lags through the common
  factor `china_soften` (down list `*.delta_q`). Unit: quarters. Current 2 | 6 | 16, judgement, no evidence row (note:
  "Response lag."). It acts at central in every scenario that cuts the US or JP lever on parts (rank 5 by value of
  information).
- **Observable.** Quarters from a supply cut (or a binding refusal to ship) of light-source parts to the first qualified
  volume shipments of a domestic substitute **for this part or a close analogue**. Population: excimer light-source
  chambers/modules for scanners in China. As-of: the episode's dates.
- **Denominator.** None (a duration).
- **As-of.** A cut from 2027 on; analogue episodes dated 2019-2026.
- **Records, most primary first.**
  1. Domestic maker disclosures: Beijing RSLaser (科益虹源) and any rival; prospectus, annual reports, qualification
     announcements ("通过客户验证", "批量供货") with dates; customer names (SMIC, SMEE).
  2. Procurement and tender notices for excimer laser parts or refurbishment in China (ccgp, provincial portals).
  3. Analogue episodes with dates: substitution lags for other scanner and process-tool parts after the 2019-2025 control
     steps (the project's Q7 research on substitutes and its domestic-response rows).
  4. Industry analysts on RSLaser volumes (secondary).
- **Known traps.** A prototype or R&D milestone is not supply responding; a 60 W lab source (P2A-033) is not a production
  scanner source; a lag measured from a policy announcement differs from one measured from an actual shortfall: state which.
  The lag here is to the *start* of the response; how much is replaced is `alpha`, and the cut-independent domestic ramp is
  `dom_share0` / `dom_share_end` / `dom_start_yr` / `dom_end_yr`. Refurbishment of existing chambers is repair (`r`,
  `r_keep`), not domestic new supply.

### For Quinn
- The response is a step: from `delta_q` on, `alpha` of the shortfall arrives at once, with no ramp. Evidence of a gradual
  ramp (first parts at 4 quarters, volume at 12) has no single value here; the card's proxy is the start of qualified volume.
