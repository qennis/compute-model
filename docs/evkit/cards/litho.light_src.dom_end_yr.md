# Definition card: `litho.light_src.dom_end_yr`
Card written 2026-10-22 (from the kit's draft, checked against the current code) from `model/china.py:_parts` (lines 535,
544-551), `_step_cohort` (595), the baseline's exogenous paths (1013-1014, 1336), `model/bchina.py:_part_static` (1070),
`model/core.py:ramp` (278-282), `configs/toy.yaml` (`china.parts` light_src_us / light_src_jp, 734-737) and
`params/china_litho.csv:13-26`.

- **What the model does with it.** The domestic share of the baseline's net need for new scanner light-source parts
  (excimer laser chambers/modules; failures less repairs) ramps linearly from `dom_share0` (0) in `dom_start_yr`
  (2027 | 2028 | 2032) to `dom_share_end` (0 | 0 | 1) in **`dom_end_yr`** (2029 | 2031 | 2036) (china.py:535; bchina.py:1070).
  In the baseline that share is bought domestically and the rest imported (595); scenarios replay those paths and cut only
  the imports (544-551, 1013-1014), so a domestic share reached earlier shrinks the imports a cut on the Cymer (US, fleet
  share `us_share` 0.15 | 0.3 | 0.9) or Gigaphoton (JP) lever can take. It is the calendar year the domestic share reaches its
  end level, independent of any cut. Unit: year. Current 2029 | 2031 | 2036, judgement, no evidence row (note gives only the
  overnight widening). At central it has **no effect**: `dom_share_end` is 0 at central; it acts only in draws with a positive
  end share (PERT on 0 | 0 | 1: almost every draw, mean about 1/6), which is why its value of information is small (rank 220).
- **Observable.** The year by which domestic makers supply a stated share of the new excimer light-source chambers/modules
  needed by the installed ArF/KrF scanners in China (or have qualified capacity to). Population: Western scanners in China
  (ASML, Nikon, Canon) with Cymer or Gigaphoton sources.
- **Denominator.** For the end share it times: new light-source parts needed per year by those scanners, net of repairs.
- **As-of.** Calendar year in which the end share is reached.
- **Records, most primary first.** Domestic maker filings and dated capacity or qualification announcements (科益虹源 /
  RSLaser and others); government plans with dated localisation targets for lithography light sources; SMEE scanner shipments
  with domestic sources (dated); dated start-to-share paths of other localised scanner parts as analogues; analyst forecasts
  with method (secondary).
- **Known traps.** A capacity *plan* is not a share achieved; a share of SMEE's own (domestic) scanners is not a share of the
  installed Western fleet's need (domestic tools carry no modelled parts); ArF immersion sources differ from KrF/ArF dry; a
  domestic source that needs a new scanner integration is not a drop-in replacement part; the cut-driven response is
  `alpha` / `delta_q`, not this ramp.

### For Quinn
- Collect only with `dom_share_end` and `dom_start_yr`: the end year alone has no meaning while the end share is 0. Start and
  end years are drawn independently and their ranges overlap; where start >= end, `ramp` jumps to the end share at the start
  year (core.py:280-281).
